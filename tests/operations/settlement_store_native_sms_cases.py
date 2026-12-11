"""原生 PostgreSQL 短信资源清理、原凭据与防重放用例。"""
from __future__ import annotations

from unittest.mock import patch
from core.operations.settlement_contracts import OperationSettlementConflict
from core.storage.operations import common, settlements
from core.storage.operations import store, schema, permits
from core.storage import postgres
import uuid


class NativeSmsCases:
    def test_completed_grizzly_sms_cleanup_accepts_persisted_completion_without_repeating_provider(self):
        from core.operations import settlement
        task, run, origin = self._claim()
        resource = store.register_resource(
            run['id'], resource_type='sms_activation', provider='grizzly',
            external_id='completed-original-activation',
        )
        intent = self._intent(origin)
        receipt = settlements.submit_intent(intent, domain=self.domain)
        store.release_resource(resource['id'], state='completed')
        before = self._execution_snapshot(task['id'], run['id'])
        with patch.object(settlement, 'cleanup_handoff_ready', return_value=True):
            settlements.mark_cleanup_handoff(origin, domain=self.domain)
        with patch('core.sms.provider.complete',
                   side_effect=AssertionError('不得重放已完成的接码操作')), \
             patch('core.sms.provider.cancel',
                   side_effect=AssertionError('不得取消已完成的接码操作')):
            for _ in range(8):
                outcome = settlements.run_cleanup_once(
                    domain=self.domain, permit_id=origin['permit_id'],
                    execution_id=origin['execution_id'],
                )
                if outcome is None:
                    break
                self.assertEqual('done', outcome['state'], outcome)
        self.assertFalse(settlements.cleanup_blocks_permit(
            origin['permit_id'], origin['execution_id'], domain=self.domain))
        self.assertEqual(before, self._execution_snapshot(task['id'], run['id']))
        self.assertEqual(receipt['receipt_id'],
                         settlements.read_receipt(intent, domain=self.domain)['receipt_id'])

    def test_grizzly_sms_completed_before_terminal_receipt_does_not_retain_resource_cleanup(self):
        _, run, origin = self._claim()
        resource = store.register_resource(
            run['id'], resource_type='sms_activation', provider='grizzly',
            external_id='completed-before-terminal',
        )
        store.release_resource(resource['id'], state='completed')
        settlements.submit_intent(self._intent(origin), domain=self.domain)
        jobs = settlements.pending_cleanup(domain=self.domain)
        self.assertFalse(any(job['action_kind'] == 'resource_release' for job in jobs))

    def test_grizzly_sms_recovery_finishes_original_cleanup_and_releases_only_original_permit(self):
        from core.storage.operations import recovery
        task, run, origin = self._claim()
        owner = {**origin['owner'], 'pid': 1073741823,
                 'process_start': 'sms-completed-exited-fixture'}
        origin['owner'] = owner
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f'''UPDATE {permits._permit_table(self.schema)}
                    SET owner=%s::jsonb,metadata=%s::jsonb WHERE permit_id=%s''',
                (settlements._json(owner),
                 settlements._json({'settlement_ticket': origin}), origin['permit_id']))
        self.assertEqual('exited', permits.owner_liveness(owner))
        resource = store.register_resource(
            run['id'], resource_type='sms_activation', provider='grizzly',
            external_id='original-exited-activation',
        )
        intent = self._intent(origin)
        receipt = settlements.submit_intent(intent, domain=self.domain)
        store.release_resource(resource['id'], state='completed')
        before = self._execution_snapshot(task['id'], run['id'])
        self.assertTrue(settlements.cleanup_blocks_permit(
            origin['permit_id'], origin['execution_id'], domain=self.domain))
        with patch('core.sms.provider.complete',
                   side_effect=AssertionError('不得重放已完成的接码操作')), \
             patch('core.sms.provider.cancel',
                   side_effect=AssertionError('不得取消已完成的接码操作')):
            result = recovery.recover_participating_executions(limit=1)
        self.assertEqual(1, result['released'], result)
        self.assertEqual(0, result['recovered'], result)
        self.assertFalse(settlements.cleanup_blocks_permit(
            origin['permit_id'], origin['execution_id'], domain=self.domain))
        after = self._execution_snapshot(task['id'], run['id'])
        self.assertEqual({k: v for k, v in before.items() if k != 'permits'},
                         {k: v for k, v in after.items() if k != 'permits'})
        self.assertEqual('released', after['permits'][0]['state'])
        self.assertIsNotNone(after['permits'][0]['released_at'])
        self.assertEqual(receipt['receipt_id'],
                         settlements.read_receipt(intent, domain=self.domain)['receipt_id'])

    def test_grizzly_sms_exact_cleanup_and_permit_apis_do_not_initialize_or_scan_other_executions(self):
        from core.storage.operations import recovery
        task, run, origin = self._claim()
        owner = {**origin['owner'], 'pid': 1073741823,
                 'process_start': 'sms-exact-cleanup-exited-fixture'}
        origin['owner'] = owner
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f'''UPDATE {permits._permit_table(self.schema)}
                    SET owner=%s::jsonb,metadata=%s::jsonb WHERE permit_id=%s''',
                (settlements._json(owner),
                 settlements._json({'settlement_ticket': origin}), origin['permit_id']))
        self.assertEqual('exited', permits.owner_liveness(owner))
        resource = store.register_resource(
            run['id'], resource_type='sms_activation', provider='grizzly',
            external_id='exact-completed-activation',
        )
        settlements.submit_intent(self._intent(origin), domain=self.domain)
        store.release_resource(resource['id'], state='completed')
        before = self._execution_snapshot(task['id'], run['id'])
        with patch.object(schema, 'init_operation_schema',
                          side_effect=AssertionError('精确维护不得初始化 schema')), \
             patch.object(permits, 'ensure_tables',
                          side_effect=AssertionError('精确维护不得初始化许可表')), \
             patch.object(recovery, 'recover_participating_executions',
                          side_effect=AssertionError('精确维护不得扫描其他执行')), \
             patch.object(permits, 'recover_execution_permits',
                          side_effect=AssertionError('精确维护不得全量回收许可')), \
             patch('core.sms.provider.complete',
                   side_effect=AssertionError('不得重放接码操作')), \
             patch('core.sms.provider.cancel',
                   side_effect=AssertionError('不得取消已完成的接码操作')), \
             common.settlement_scope(self.domain):
            for _ in range(8):
                outcome = settlements.run_cleanup_once(
                    domain=self.domain, permit_id=origin['permit_id'],
                    execution_id=origin['execution_id'],
                )
                if outcome is None:
                    break
                self.assertEqual('done', outcome['state'], outcome)
            self.assertTrue(permits.release(
                origin['permit_id'], origin['execution_id'],
                reason='settlement_recovery_confirmed',
                schema=self.domain.permit_schema, database_url=self.domain.database_url,
            ))
        after = self._execution_snapshot(task['id'], run['id'])
        self.assertEqual({k: v for k, v in before.items() if k != 'permits'},
                         {k: v for k, v in after.items() if k != 'permits'})
        self.assertEqual('released', after['permits'][0]['state'])
        self.assertIsNotNone(after['permits'][0]['released_at'])

    def test_sms_completion_proof_never_accepts_unconfirmed_or_other_resource_types(self):
        from core.operations import settlement
        for resource_type, provider, state, released in (
            ('sms_activation', 'grizzly', 'completed', False),
            ('sms_activation', 'grizzly', 'cancel_pending', True),
            ('sms_activation', 'grizzly', 'cancelled', True),
            ('sms_activation', 'l', 'completed', True),
            ('sms_activation', 'h', 'completed', True),
            ('browser', 'grizzly', 'completed', True),
        ):
            with self.subTest(resource_type=resource_type, provider=provider,
                              state=state, released=released):
                _, run, origin = self._claim()
                settlements.submit_intent(self._intent(origin), domain=self.domain)
                with patch.object(settlement, 'cleanup_handoff_ready', return_value=True):
                    settlements.mark_cleanup_handoff(origin, domain=self.domain)
                for _ in range(8):
                    if settlements.run_cleanup_once(
                            domain=self.domain, permit_id=origin['permit_id'],
                            execution_id=origin['execution_id']) is None:
                        break
                resource = store.register_resource(
                    run['id'], resource_type=resource_type, provider=provider,
                    external_id=uuid.uuid4().hex,
                )
                if released:
                    store.release_resource(resource['id'], state=state)
                else:
                    with postgres.connect() as conn, conn.cursor() as cur:
                        cur.execute(f'''UPDATE {common._table('operation_resources')}
                                SET state=%s WHERE id=%s''', (state, resource['id']))
                job = {'action_kind': 'resource_release', 'run_id': run['id'],
                       'payload': {'resource_id': resource['id'],
                                   'resource_uuid': resource['resource_uuid'],
                                   'external_id': resource['external_id']}}
                with self.assertRaisesRegex(ValueError, 'physical_resource_release_unproved'):
                    settlements._execute_cleanup(job, domain=self.domain)
                self.assertTrue(settlements.cleanup_blocks_permit(
                    origin['permit_id'], origin['execution_id'], domain=self.domain))

    def test_completed_grizzly_sms_proof_still_rejects_changed_resource_identity(self):
        _, run, _ = self._claim()
        resource = store.register_resource(
            run['id'], resource_type='sms_activation', provider='grizzly',
            external_id='original-activation',
        )
        store.release_resource(resource['id'], state='completed')
        for field, changed in (
            ('resource_id', resource['id'] + 1),
            ('resource_uuid', 'another-resource'),
            ('external_id', 'another-activation'),
            ('execution_id', 'another-execution'),
        ):
            with self.subTest(field=field):
                payload = {'resource_id': resource['id'],
                           'resource_uuid': resource['resource_uuid'],
                           'external_id': resource['external_id'], field: changed}
                job = {'action_kind': 'resource_release', 'run_id': run['id'],
                       'payload': payload}
                with self.assertRaises((ValueError, OperationSettlementConflict)):
                    settlements._execute_cleanup(job, domain=self.domain)
