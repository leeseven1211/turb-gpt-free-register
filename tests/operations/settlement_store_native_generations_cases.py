"""原生回执与迟到动作对后续 Run 代次和资源的围栏用例。"""
from __future__ import annotations

from unittest.mock import patch
from core.operations.settlement_contracts import OperationSettlementConflict
from core.storage.operations import common, settlements
from core.storage.operations import settlement_receipts
from core.storage.operations import store
from core.storage import postgres
from psycopg.rows import dict_row
import uuid
from tests.storage_support import record_fixtures


class NativeGenerationCases:
    def test_s07_old_terminal_confirmation_preserves_new_run_generation_and_resources(self):
        task,run,origin=self._leased_claim()
        first_intent=self._intent(origin,status='failed',error='original observed failure')
        first=settlements.submit_intent(first_intent,domain=self.domain)
        newer=store.retry_runtime_task(task['id'])
        current_task=store.get_task(task['id'],include_events=False)
        _,new_run,new_origin=self._claim(current_task)
        token=store.acquire_account_lease(account_id=new_run['account_id'],run_id=new_run['id'],resource_family='unit')
        resource=store.register_resource(new_run['id'],resource_type='browser',external_id='generation-two',
            detail={'execution_id':new_origin['execution_id']})
        before=self._execution_snapshot(task['id'],newer['id'])
        for _ in range(3):
            self.assertEqual(first['receipt_id'],settlements.submit_intent(first_intent,domain=self.domain)['receipt_id'])
        self.assertEqual(before,self._execution_snapshot(task['id'],newer['id']))
        with self.assertRaises(OperationSettlementConflict):
            settlements.submit_intent(self._intent(origin,status='success'),domain=self.domain)
        self.assertEqual(before,self._execution_snapshot(task['id'],newer['id']))
        self.assertEqual(token,before['leases'][0]['lease_token'])
        self.assertEqual(resource['id'],before['resources'][0]['id'])

    def test_s12_old_defer_readback_preserves_same_run_g2_queued_running_and_terminal(self):
        for state in ('queued','running','terminal'):
            with self.subTest(state=state):
                task,run,origin=self._leased_claim(task_type='plan_check',data={
                    'continuation_pending':True,
                    'original_order_id':'existing-order','original_request_id':'existing-request'})
                first_intent=self._intent(origin,kind='defer',reason='poll original order',
                    delay_seconds=0,stage='remote_sync',data={'original_order_id':'existing-order'})
                first=settlements.submit_intent(first_intent,domain=self.domain)
                _,_,next_origin=self._claim(task)
                token=store.acquire_account_lease(account_id=run['account_id'],run_id=run['id'],resource_family='unit')
                next_origin.update(lease_token=token,lease_requirement='final')
                if state=='queued':
                    second_intent=self._intent(next_origin,kind='defer',reason='next generation poll',
                        delay_seconds=0,stage='remote_sync',data={'original_order_id':'existing-order'})
                    settlements.submit_intent(second_intent,domain=self.domain)
                else:
                    if state=='terminal':
                        settlements.submit_intent(self._intent(next_origin,status='success'),domain=self.domain)
                store.register_resource(run['id'],resource_type='provider_reference',external_id='existing-order',
                    detail={'execution_id':next_origin['execution_id']})
                before=self._execution_snapshot(task['id'],run['id'])
                counts=self._transition_counts(run['id'])
                self.assertEqual('queued' if state=='queued' else 'running' if state=='running' else 'success',
                                 before['run'][0]['status'])
                with patch.object(settlement_receipts,'_first_write_fence',side_effect=AssertionError('late defer rewrote G2')):
                    late=settlements.submit_intent(first_intent,domain=self.domain)
                    exact=settlements.read_receipt(first_intent,domain=self.domain)
                self.assertEqual(first['receipt_id'],late['receipt_id'])
                self.assertEqual(first['transition_event_uuid'],exact['transition_event_uuid'])
                self.assertEqual(before,self._execution_snapshot(task['id'],run['id']))
                self.assertEqual(counts,self._transition_counts(run['id']))
                self.assertEqual('existing-order',before['run'][0]['data']['original_order_id'])
                self.assertEqual('existing-request',before['run'][0]['data']['original_request_id'])

    def test_s07_uncommitted_old_execution_is_fenced_without_touching_successor_facts(self):
        from core.operations.settlement_contracts import OperationSettlementFenced
        task,run,origin=self._leased_claim()
        old_intent=self._intent(origin,status='success',result_summary={'observed':'old result'})
        new_execution=uuid.uuid4().hex
        new_token=uuid.uuid4().hex
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            # Explicit authoritative generation replacement for a fence
            # probe, not an inferred old-commit or business replay.
            cur.execute(f"UPDATE {common._table('operation_runs')} SET execution_id=%s WHERE id=%s",
                        (new_execution,run['id']))
            cur.execute(f"UPDATE {common._table('account_operation_leases')} SET lease_token=%s WHERE run_id=%s",
                        (new_token,run['id']))
        store.register_resource(run['id'],resource_type='browser',external_id='successor-browser',
            detail={'execution_id':new_execution})
        before=self._execution_snapshot(task['id'],run['id'])
        with self.assertRaises(OperationSettlementFenced):
            settlements.submit_intent(old_intent,domain=self.domain)
        self.assertIsNone(settlements.read_receipt(old_intent,domain=self.domain))
        self.assertEqual(before,self._execution_snapshot(task['id'],run['id']))
        self.assertEqual(0,self._transition_counts(run['id'])['receipts'])

    def test_old_run_readback_never_overwrites_new_current_task(self):
        task,run,origin=self._claim()
        intent=self._intent(origin,status='failed',error='original failure')
        first=settlements.submit_intent(intent,domain=self.domain)
        retry=store.retry_runtime_task(int(task['id']))
        newer=int(retry['id'])
        settlements.submit_intent(intent,domain=self.domain)
        self.assertEqual(newer,store.get_task(int(task['id']))['last_run_id'])
        self.assertEqual(first['receipt_id'],settlements.read_receipt(intent,domain=self.domain)['receipt_id'])

    def test_original_token_deleted_atomically_readback_preserves_successor_token(self):
        from core.storage import records
        account_id = record_fixtures.create_account({'email':'exact-token@example.test'})
        task = store.create_runtime_task(task_type='plan_check',account_id=account_id,
            email='exact-token@example.test',trigger='test',resource_family='unit')
        task,run,origin = self._claim(task)
        token = store.acquire_account_lease(account_id=account_id,run_id=run['id'],resource_family='unit')
        origin.update(lease_token=token,lease_requirement='final')
        intent = self._intent(origin)
        receipt = settlements.submit_intent(intent,domain=self.domain)
        self.assertEqual('deleted_exact_token',receipt['lease_disposition'])
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            cur.execute(f"SELECT count(*) n FROM {common._table('account_operation_leases')} WHERE lease_token=%s",(token,))
            self.assertEqual(0,cur.fetchone()['n'])
            cur.execute(f'''INSERT INTO {common._table('account_operation_leases')}
                    (account_id,resource_family,run_id,lease_token,expires_at)
                    VALUES (%s,'unit',%s,'successor-token',now()+interval '10 minutes')''',(account_id,run['id']))
        settlements.submit_intent(intent,domain=self.domain)
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            cur.execute(f"SELECT lease_token FROM {common._table('account_operation_leases')} WHERE run_id=%s",(run['id'],))
            self.assertEqual('successor-token',cur.fetchone()['lease_token'])

    def test_old_child_receipt_cannot_publish_dependency_for_new_current_run(self):
        parent=store.create_runtime_task(task_type='account_setup_retry',account_id=None,
            email='parent@example.test',trigger='test',resource_family='parent-unit')
        child,run,origin=self._claim()
        store.register_task_dependency(parent_source_system=parent['source_system'],
            parent_source_id=str(parent['id']),child_source_system=child['source_system'],
            child_source_id=str(child['id']),dependency_type='completion_child',
            payload={'parent_run_id':parent['run']['id']})
        intent=self._intent(origin)
        receipt=settlements.submit_intent(intent,domain=self.domain)
        store.retry_runtime_task(child['id'])
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            cur.execute(f'''SELECT * FROM {common._table('operation_settlement_cleanup')}
                    WHERE receipt_id=%s AND action_kind='dependency_ready' ''',(receipt['receipt_id'],))
            job=dict(cur.fetchone())
        outcome=settlements._execute_cleanup(job,domain=self.domain)
        self.assertEqual('superseded',outcome['state'])
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            cur.execute(f'''SELECT status FROM {common._table('operation_task_dependencies')}
                    WHERE child_source_id=%s''',(str(child['id']),))
            self.assertEqual('waiting',cur.fetchone()['status'])

    def test_disposition_blocks_later_original_resource_but_not_new_run_resource(self):
        from core.operations import settlement
        task,run,origin=self._claim()
        intent=self._intent(origin)
        store.finish_run(run['id'],status='stopped',message='administrative stop')
        with patch.object(settlement,'superseded_handoff_ready',return_value=True):
            proof=settlements.reconcile_superseded(intent,domain=self.domain)
        self.assertEqual('no_blocking_resources',proof['result']['resource_disposition'])
        self.assertFalse(settlements.cleanup_blocks_permit(
            origin['permit_id'],origin['execution_id'],domain=self.domain))
        original_resource=store.register_resource(run['id'],resource_type='sms_lease',
            external_id='original-late-resource',detail={'execution_id':origin['execution_id']})
        self.assertTrue(settlements.cleanup_blocks_permit(
            origin['permit_id'],origin['execution_id'],domain=self.domain))
        store.release_resource(original_resource['id'],state='released')
        newer=store.retry_runtime_task(task['id'])
        store.register_resource(newer['id'],resource_type='sms_lease',external_id='newer-run-resource')
        self.assertFalse(settlements.cleanup_blocks_permit(
            origin['permit_id'],origin['execution_id'],domain=self.domain))
