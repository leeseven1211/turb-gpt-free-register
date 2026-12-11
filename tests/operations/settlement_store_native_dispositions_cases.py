"""原生回执修订、行政处置和非阻塞清理用例。"""
from __future__ import annotations

from unittest.mock import patch
from core.operations.settlement_contracts import seal_intent
from core.storage.operations import common, settlements, settlement_cleanup_worker
from core.storage.operations import store, permits
from core.storage import postgres
from psycopg.rows import dict_row


class NativeDispositionCases:
    def test_diagnostic_correction_does_not_rewrite_original_receipt(self):
        from core.operations import runtime as operation_runtime
        from core.storage.operations.observations import record_native_observation

        _, run, origin = self._claim()
        with common.settlement_scope(self.domain):
            event = record_native_observation(
                run["id"], execution_id=origin["execution_id"], stage="twofa", message="原证据",
                diagnostic={"last_observed_stage": "twofa"},
            )
        intent = self._intent(
            origin, status="failed", error="原错误正文",
            result_summary={"cause_code": "legacy_reason", "remote_receipt": "old_receipt"},
            diagnostic={
                "actions": [{"operation": "mfa_activate", "submission": "not_submitted"}],
                "primary": {"kind": "error", "reason_code": "twofa_prior_activation_unconfirmed",
                            "evidence": {"refs": [{"kind": "event", "event_id": str(event["id"])}]}},
            },
        )
        first = settlements.submit_intent(intent, domain=self.domain)
        original = first["actual_result"]
        self.assertEqual(1, original["diagnostic_revision"])
        self.assertEqual("legacy_reason", original["result_summary"]["cause_code"])
        self.assertEqual("old_receipt", original["result_summary"]["remote_receipt"])
        self.assertEqual("原错误正文", original["error_message"])
        self.assertEqual("twofa_prior_activation_unconfirmed", original["diagnostic"]["primary"]["reason_code"])
        self.assertEqual("not_submitted", original["diagnostic"]["actions"][0]["submission"])
        self.assertEqual(str(event["id"]), original["diagnostic"]["primary"]["evidence"]["refs"][0]["event_id"])
        self.assertEqual(operation_runtime.DIAGNOSTIC_OBSERVATION_EVENT_TYPE, event["event_type"])

        # 在隔离 schema 中模拟后续诊断修订，保留同一业务终态。
        revised = {**original["diagnostic"], "origin": "correction", "primary": None}
        with common.settlement_scope(self.domain), common._connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {common._table('operation_runs')} "
                "SET diagnostic=%s::jsonb, diagnostic_revision=2, diagnostic_updated_at=now() WHERE id=%s",
                (settlements._json(revised), int(run["id"])),
            )
        current = store.get_run(run["id"])
        self.assertEqual(2, current["diagnostic_revision"])
        self.assertEqual(revised, current["diagnostic"])
        replay = settlements.submit_intent(intent, domain=self.domain)
        self.assertEqual(first["receipt_id"], replay["receipt_id"])
        self.assertEqual(original, replay["actual_result"])
        self.assertEqual(2, store.get_run(run["id"])["diagnostic_revision"])

    def test_live_administrative_terminal_has_distinct_authority_backed_disposition(self):
        from core.operations import settlement
        from core.operations.settlement_contracts import OperationSettlementFenced
        task,run,origin = self._claim()
        intent = self._intent(origin,status='success')
        # Administrative legacy terminal is an independent authority. It
        # must never be represented as delivery of the frozen success.
        store.finish_run(run['id'],status='stopped',message='administrator stopped')
        with self.assertRaises(OperationSettlementFenced):
            settlements.submit_intent(intent,domain=self.domain)
        with patch.object(settlement,'superseded_handoff_ready',return_value=False):
            self.assertIsNone(settlements.reconcile_superseded(intent,domain=self.domain))
        with patch.object(settlement,'superseded_handoff_ready',return_value=True):
            proof = settlements.reconcile_superseded(intent,domain=self.domain)
        self.assertEqual('live_superseded',proof['disposition_kind'])
        self.assertFalse(proof['original_intent_committed'])
        self.assertEqual('stopped',proof['result']['status'])
        self.assertEqual(intent.request_digest,proof['request_digest'])
        self.assertIsNone(settlements.read_receipt(intent,domain=self.domain))
        self.assertFalse(settlements.cleanup_blocks_permit(
            origin['permit_id'],origin['execution_id'],domain=self.domain))
        # Repeated proof is pure readback after original scope cleanup.
        with patch.object(settlement,'superseded_handoff_ready',side_effect=AssertionError('proof rechecked live state')):
            again = settlements.reconcile_superseded(intent,domain=self.domain)
        self.assertEqual(proof['id'],again['id'])

    def test_nonblocking_cleanup_survives_permit_release_and_registry_pruning(self):
        from core.operations import settlement
        task,run,origin=self._claim()
        obligation={'action_kind':'completion_dependency','resource_identity':'existing-child-one',
                    'payload':{'parent_task_id':task['id'],'parent_run_id':run['id'],'child_task_id':123},
                    'blocks_permit':False}
        intent=seal_intent(kind='terminal',origin=origin,payload={'status':'success'},obligations=(obligation,))
        settlements.submit_intent(intent,domain=self.domain)
        with patch.object(settlement,'cleanup_handoff_ready',return_value=True):
            settlements.mark_cleanup_handoff(origin,domain=self.domain)
        # Simulate first typed local tail outage before ACK.
        with patch.object(settlement_cleanup_worker,'_execute_cleanup',side_effect=OSError('local store unavailable')):
            result=settlements.run_cleanup_once(domain=self.domain,permit_id=origin['permit_id'],execution_id=origin['execution_id'])
            self.assertEqual('pending',result['state'])
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            cur.execute(f"UPDATE {permits._permit_table(self.schema)} SET released_at=now(),state='released' WHERE permit_id=%s",(origin['permit_id'],))
            cur.execute(f"UPDATE {common._table('operation_settlement_cleanup')} SET next_attempt_at=now() WHERE permit_id=%s",(origin['permit_id'],))
        with patch.object(settlement,'cleanup_handoff_ready',return_value=False), \
             patch.object(settlement_cleanup_worker,'_execute_cleanup',return_value=None) as apply:
            result=settlements.run_cleanup_once(domain=self.domain)
        self.assertEqual('done',result['state'])
        apply.assert_called_once()
