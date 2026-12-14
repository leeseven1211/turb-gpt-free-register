"""离线清理继任、阻断证据与扫描公平性用例。"""
from __future__ import annotations

from unittest.mock import MagicMock, patch
from core.operations.settlement_contracts import seal_intent
from core.storage.operations import common, settlements, settlement_cleanup_queue
from core.storage.operations import settlement_reconciliation
from tests.operations.settlement_store_offline_support import make_intent
from tests.storage_support import settlement_orm_boundary as offline_orm


class OfflineCleanupCases:
    def test_typed_cleanup_rejects_unknown_callable_and_private_data(self):
        base = make_intent()
        for obligation in (
            {'action_kind':'invoke_handler','resource_identity':'one','payload':{}},
            {'action_kind':'run_log','resource_identity':'one','payload':{'password':'private'}},
        ):
            with self.assertRaises(ValueError):
                settlements._obligations(seal_intent(kind='terminal',origin=base.origin,payload=base.payload,obligations=(obligation,)))

    def test_cleanup_claim_cannot_adopt_live_callback_or_unknown_process(self):
        from core.storage.operations import permits
        owner = {'host_id':'foreign','pid':12345,'process_start':'old'}
        with patch.object(permits, 'current_owner', return_value={'host_id':'local','pid':1}), \
             patch.object(permits, 'owner_liveness', return_value='unverified'):
            self.assertFalse(settlements._cleanup_handoff_ready({'owner':owner}))
        with patch.object(permits, 'current_owner', return_value={'host_id':'local','pid':1}), \
             patch.object(permits, 'owner_liveness', return_value='exited'):
            self.assertTrue(settlements._cleanup_handoff_ready({'owner':owner}))

    def test_receipt_missing_does_not_infer_no_resource_disposition(self):
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        offline_orm.bind_connection(conn)
        cur.fetchone.side_effect = [None]
        self.assertTrue(settlements.cleanup_blocks_permit('p','e',domain=self.domain,conn=conn))

    def test_cleanup_log_append_before_ack_retry_uses_original_event_once(self):
        import tempfile
        from pathlib import Path
        from core.operations import run_log
        with tempfile.TemporaryDirectory() as directory, patch.object(run_log, '_LOG_ROOT', Path(directory)):
            path = Path(directory) / 'run.jsonl'
            job = {'action_kind':'run_log','payload':{'log_file':str(path),'level':'INFO',
                   'message':'original','event_uuid':'one-event','task_id':1,'run_id':1}}
            settlements._execute_cleanup(job, domain=self.domain)
            settlements._execute_cleanup(job, domain=self.domain)
            self.assertEqual(1, len(path.read_text().splitlines()))

    def test_live_superseded_requires_irreversible_local_handoff_before_database(self):
        from core.operations import settlement
        helper = getattr(settlements,'reconcile_superseded',lambda *args,**kwargs: {'unsafe':True})
        with patch.object(settlement,'superseded_handoff_ready',return_value=False,create=True), \
             patch.object(settlement_reconciliation,'read_receipt',return_value=None), \
             patch.object(settlement_reconciliation,'read_disposition',return_value=None), \
             patch.object(common,'_connect') as connect:
            self.assertIsNone(helper(make_intent(),domain=self.domain))
            connect.assert_not_called()

    def test_independent_disposition_cannot_ignore_cancel_pending_resource(self):
        from core.operations.settlement_contracts import OperationSettlementFenced
        cur=MagicMock()
        offline_orm.bind_cursor(cur)
        cur.fetchone.return_value=None
        cur.fetchall.return_value=[{'id':5,'resource_uuid':'sms-old','state':'cancel_pending'}]
        ticket=dict(make_intent().origin)
        result={'status':'interrupted','event_uuid':'authority-event','original_intent_committed':False,
                'resource_disposition':'no_blocking_resources','recovery_reason':'worker_exit_confirmed'}
        with self.assertRaises(OperationSettlementFenced):
            settlements.write_disposition(cur,ticket=ticket,result=result)
        features = offline_orm.unfinished_resource_features(cur)
        self.assertIn("released_resources_excluded", features)

    def test_live_first_page_does_not_starve_later_handoff_cleanup(self):
        conn=MagicMock()
        conn.__enter__.return_value=conn
        cur=conn.cursor.return_value.__enter__.return_value
        offline_orm.bind_connection(conn)
        initial=[{'id':index,'origin':{},'handoff_receipt_id':None} for index in range(1,33)]
        eligible={'id':33,'origin':{},'handoff_receipt_id':1,'settlement_actual_result':{}}
        cur.fetchall.side_effect=[initial,[eligible]]
        cur.fetchone.return_value={'id':33}
        settlements._CLEANUP_SCAN_CURSORS.pop(self.domain.domain_id,None)
        with patch.object(common,'_connect',return_value=conn), \
             patch.object(settlement_cleanup_queue,'_cleanup_handoff_ready',return_value=False):
            self.assertIsNone(settlements._claim_cleanup(domain=self.domain))
            claimed=settlements._claim_cleanup(domain=self.domain)
        self.assertEqual(33,claimed['id'])
        selects=[call for call in cur.execute.call_args_list if 'JOIN' in str(call.args[0])]
        self.assertEqual(32,offline_orm.cleanup_scan_cursor(selects[1]))

    def test_independent_no_resources_proof_does_not_ignore_new_original_resource(self):
        conn=MagicMock()
        cur=conn.cursor.return_value.__enter__.return_value
        offline_orm.bind_connection(conn)
        intent=make_intent()
        ticket={**dict(intent.origin),'version':1}
        result={'original_intent_committed':False,'resource_disposition':'no_blocking_resources'}
        disposition={'id':8,'run_id':1,'run_uuid':'run-one','domain_id':self.domain.domain_id,
                     'execution_id':'exec-1','permit_id':'permit-exec-1','ticket_id':'ticket-exec-1',
                     'disposition_kind':'orphan_recovery','original_intent_committed':False,
                     'result':result,'result_digest':settlements._digest(result)}
        cur.fetchone.side_effect=[
            {'metadata':{'settlement_ticket':ticket}},None,disposition,
            {'id':4,'resource_uuid':'late-original-resource','state':'cancel_pending'},
        ]
        self.assertTrue(settlements.cleanup_blocks_permit(
            'permit-exec-1','exec-1',domain=self.domain,conn=conn))
