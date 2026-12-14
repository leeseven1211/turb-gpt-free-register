"""离线结算回执、精确读回与类型版本用例。"""
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch
from core.operations.settlement_contracts import OperationSettlementConflict
from core.storage.operations import common, settlements
from core.storage.operations import settlement_receipts
from tests.operations.settlement_store_offline_support import _UNIT_DOMAIN_ID, make_intent
from tests.storage_support import settlement_orm_boundary as offline_orm


class OfflineReceiptCases:
    def test_terminal_submission_passes_diagnostic_and_receipt_preserves_deep_reference(self):
        from core.storage.operations import runtime

        diagnostic = {"primary": {"kind": "error", "evidence": {"refs": [{
            "kind": "event", "event_id": "12", "summary": "原证据摘要",
        }]}}}
        intent = make_intent(status="failed", diagnostic=diagnostic, result_summary={"cause_code": "legacy"})
        actual = {
            "id": 1, "task_id": 1, "status": "failed", "terminal_event_id": 9,
            "terminal_event_uuid": "fixture", "result_summary": {"cause_code": "legacy"},
            "diagnostic": diagnostic, "diagnostic_revision": 1,
        }
        conn = MagicMock()
        cursor = conn.cursor.return_value.__enter__.return_value
        offline_orm.bind_connection(conn)
        cursor.fetchone.return_value = {
            "id": 1, "domain_id": _UNIT_DOMAIN_ID, "run_id": 1, "run_uuid": "run-one",
            "execution_id": "exec-1", "permit_id": "permit-exec-1",
        }
        connect = MagicMock()
        connect.__enter__.return_value = conn
        with patch.object(common, "_connect", return_value=connect), \
             patch.object(settlement_receipts, "_read_cur", side_effect=[None, None, {"receipt_id": 1}]), \
             patch.object(settlement_receipts, "_permit_fence", return_value={"metadata": {"settlement_ticket": {"owner": {}}}}), \
             patch.object(settlement_receipts, "_lock_original_managed_target", return_value=None), \
             patch.object(settlement_receipts, "_lock_origin"), \
             patch.object(settlement_receipts, "_first_write_fence", return_value={"task_id": 1, "last_run_id": 1}), \
             patch.object(settlement_receipts, "_verify_domain_cur"), \
             patch.object(runtime, "finish_run", return_value=actual) as finish:
            settlements.submit_intent(intent, domain=self.domain)
        self.assertEqual(diagnostic, finish.call_args.kwargs.get("diagnostic"))
        self.assertEqual({"cause_code": "legacy"}, finish.call_args.kwargs["result_summary"])
        result = offline_orm.persisted_receipt_result(cursor)
        self.assertEqual(diagnostic, result["diagnostic"])
        self.assertEqual(1, result["diagnostic_revision"])
        self.assertEqual({"cause_code": "legacy"}, result["result_summary"])

    def test_exact_receipt_returns_original_snapshot_before_any_fence_or_fact(self):
        intent = make_intent()
        expected = {'status':'success', 'receipt_id':7, 'transition_event_uuid':'original'}
        conn = MagicMock()
        with patch.object(common, '_connect', return_value=conn), \
             patch.object(settlement_receipts, '_read_cur', return_value=expected), \
             patch.object(settlement_receipts, '_permit_fence') as fence, \
             patch('core.bulk_operations.execution.fact_update') as fact:
            self.assertEqual(expected, settlements.submit_intent(intent, domain=self.domain))
            fence.assert_not_called()
            fact.assert_not_called()

    def test_actual_digest_is_independent_of_request_and_readback_rejects_corruption(self):
        intent = make_intent(status='failed')
        actual = {'id':1,'status':'attention_required','result_summary':{'requested_status':'failed'}}
        row = {'id':1,'domain_id':_UNIT_DOMAIN_ID,'run_id':1,'run_uuid':'run-one','execution_id':'exec-1',
               'permit_id':'permit-exec-1','ticket_id':'ticket-exec-1','transition_id':'transition-1',
               'transition_kind':'terminal','request_digest':intent.request_digest,'request_version':1,'actual_version':1,'receipt_version':1,
               'actual_result':actual,'actual_digest':settlements._digest(actual)}
        cursor = MagicMock()
        offline_orm.bind_cursor(cursor)
        cursor.fetchall.return_value = [row]
        result = offline_orm.read_receipt(cursor, intent, dict(intent.origin))
        self.assertEqual(result['status'],'attention_required')
        self.assertNotEqual(intent.request_digest, result['actual_digest'])
        row['actual_result']['status']='success'
        with self.assertRaises(OperationSettlementConflict):
            offline_orm.read_receipt(cursor, intent, dict(intent.origin))

    def test_changed_bulk_ready_key_does_not_drop_original_managed_lock_or_fact(self):
        from core.storage.operations import bulk, bulk_schema, runtime
        intent = make_intent()
        conn = MagicMock()
        cursor = conn.cursor.return_value.__enter__.return_value
        offline_orm.bind_connection(conn)
        connect = MagicMock()
        connect.__enter__.return_value = conn
        sql = []
        def execute(query, params=None):
            sql.append(str(query))
        cursor.execute.side_effect = execute
        def row():
            query = sql[-1]
            if 'operation_batch_run_links' in query:
                return {'id':7,'target_round_id':7}
            if 'SELECT' in query and 'operation_runs' in query:
                return {'id':1,'run_uuid':'run-one','data':{'bulk_target_round_id':7}}
            return {'id':1,'domain_id':_UNIT_DOMAIN_ID,'run_id':1,'run_uuid':'run-one',
                    'execution_id':'exec-1','permit_id':'permit-exec-1'}
        cursor.fetchone.side_effect = row
        with patch.object(common,'_connect',return_value=connect), \
             patch.object(settlement_receipts,'_read_cur',side_effect=[None,None,{'receipt_id':1}]), \
             patch.object(settlement_receipts,'_permit_fence',return_value={'metadata':{'settlement_ticket':{'owner':{}}}}), \
             patch.object(settlement_receipts,'_first_write_fence',return_value={'task_id':1,'last_run_id':1}), \
             patch.object(settlement_receipts,'_verify_domain_cur',return_value={}), \
             patch.object(settlement_receipts,'_lock_origin'), \
             patch.object(runtime,'finish_run',return_value={'id':1,'task_id':1,'status':'success',
                          'terminal_event_id':1,'terminal_event_uuid':'original-event'}), \
             patch.object(bulk_schema,'_READY_KEY','another-domain'), \
             patch.object(bulk,'record_managed_change') as changed:
            settlements.submit_intent(intent,domain=self.domain)
        self.assertTrue(any('operation_batch_run_links' in query and 'FOR UPDATE' in query for query in sql),
                        'original target must remain locked after default domain changes')
        changed.assert_called_once_with(conn,7,event_kind='fact_changed')

    def test_unsupported_actual_receipt_version_is_not_confirmed(self):
        intent=make_intent()
        row={'id':1,'domain_id':_UNIT_DOMAIN_ID,'run_id':1,'run_uuid':'run-one','execution_id':'exec-1',
             'permit_id':'permit-exec-1','ticket_id':'ticket-exec-1','transition_id':'transition-1',
             'transition_kind':'terminal','request_digest':intent.request_digest,'request_version':1,
             'actual_version':2,'receipt_version':1,'actual_result':{},'actual_digest':settlements._digest({})}
        cur=MagicMock()
        offline_orm.bind_cursor(cur)
        cur.fetchall.return_value=[row]
        with self.assertRaises(OperationSettlementConflict):
            offline_orm.read_receipt(cur,intent,dict(intent.origin))
