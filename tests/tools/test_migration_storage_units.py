"""迁移事务保持提交围栏、回执失败回滚和历史身份替换入口。"""
from contextlib import contextmanager
from unittest import TestCase
from unittest.mock import Mock, patch
from core import db
from core.storage.migrations import codex_files, hme_inbox_cutover, legacy_collections, runtime_configuration
from tools.migrations.migrate_runtime_config import MigrationError


class MigrationStorageUnitTests(TestCase):
    def test_codex_identity_uses_the_existing_dynamic_compatibility_entry(self):
        with patch.object(db, '_codex_identity_lock_key', return_value=('synthetic-lock', ('email_plan', 'UPPER', 'PLUS'))):
            self.assertEqual(codex_files._identity('codex-synthetic.json', {}),
                             ('synthetic-lock', ('email_plan', 'upper', 'plus')))

    def test_collection_verify_preserves_source_fields_and_reports_missing_identity(self):
        spec = Mock(name='synthetic', unique=())
        with patch.object(legacy_collections.record_store, 'list_rows', return_value=[{'id': 7, 'value': 'stored'}]):
            problems = legacy_collections.do_verify('synthetic', spec, [{'id': 7, 'value': 'source'}], 'fixture')
            self.assertEqual(len(problems), 1)
            self.assertIn('value', problems[0])
            missing = legacy_collections.do_verify('synthetic', spec, [{'id': 8}], 'fixture')
            self.assertEqual(len(missing), 1)
            self.assertIn('表里缺失', missing[0])

    def test_collection_public_migration_rejects_external_table_definitions_before_access(self):
        with patch.object(legacy_collections, 'do_apply') as apply, \
                patch.object(legacy_collections, 'do_verify') as verify, \
                patch.object(legacy_collections, 'existing_count') as count:
            for target in (Mock(name='other_table'), 'other_table'):
                with self.subTest(target_type=type(target).__name__):
                    for action in (lambda: legacy_collections.apply_collection(target, [], 'fixture'),
                                   lambda: legacy_collections.verify_collection(target, [], 'fixture'),
                                   lambda: legacy_collections.migration_count(target)):
                        with self.assertRaises((ValueError, KeyError)):
                            action()
            apply.assert_not_called()
            verify.assert_not_called()
            count.assert_not_called()

    def test_runtime_conflict_rolls_back_the_same_activation_transaction(self):
        state = {'committed': False}
        connection = object()
        @contextmanager
        def transaction():
            yield connection
            state['committed'] = True
        with patch.object(runtime_configuration.store, 'transaction', transaction), \
                patch.object(runtime_configuration.store, 'ensure_tables'), \
                patch.object(runtime_configuration.store, 'write_values') as write, \
                patch.object(runtime_configuration.store, 'read_values', return_value={'TEST_KEY': 'existing'}):
            with self.assertRaisesRegex(MigrationError, 'database_conflict'):
                runtime_configuration.persist({'TEST_KEY': 'changed'}, migration_error=MigrationError)
            self.assertFalse(state['committed'])
            self.assertEqual(write.call_count, 1)
            self.assertEqual(write.call_args.kwargs['conn'], connection)

    def test_runtime_replay_and_write_verification_share_one_transaction(self):
        connection = object()
        @contextmanager
        def transaction():
            yield connection
        with patch.object(runtime_configuration.store, 'transaction', transaction), \
                patch.object(runtime_configuration.store, 'ensure_tables'), \
                patch.object(runtime_configuration.store, 'write_values', return_value=[]) as write, \
                patch.object(runtime_configuration.store, 'read_values', return_value={'TEST_KEY': 'same'}):
            self.assertEqual(runtime_configuration.persist({'TEST_KEY': 'same'}, migration_error=MigrationError), [])
            self.assertEqual(write.call_count, 2)
            self.assertTrue(all(call.kwargs['conn'] is connection for call in write.call_args_list))

    def test_hme_preview_does_not_initialize_or_save_external_files(self):
        connection = Mock()
        secret, receipt = Mock(), Mock()
        with patch.object(hme_inbox_cutover.records, 'init') as init, \
                patch.object(hme_inbox_cutover.postgres, 'connect') as connect, \
                patch.object(hme_inbox_cutover, 'plan_cutover', return_value={'synthetic': True}) as plan:
            connect.return_value.__enter__.return_value = connection
            result = hme_inbox_cutover.execute(apply=False, api_base='https://fixture.test/v1',
                mailbox_email='fixture@example.test', credential_ref='SYNTHETIC',
                include_unpinned_parents=False, save_secret=secret, save_receipt=receipt)
            self.assertEqual(result, {'synthetic': True})
            self.assertIs(plan.call_args.kwargs['conn'], connection)
            init.assert_not_called()
            secret.assert_not_called()
            receipt.assert_not_called()

    def test_hme_receipt_failure_is_inside_the_cutover_transaction(self):
        connection = Mock()
        secret = Mock()
        receipt = Mock(side_effect=OSError('synthetic receipt failure'))
        with patch.object(hme_inbox_cutover.records, 'init'), \
                patch.object(hme_inbox_cutover.postgres, 'connect') as connect, \
                patch.object(hme_inbox_cutover, 'plan_cutover', return_value={'synthetic': True}), \
                patch.object(hme_inbox_cutover, 'apply_cutover', return_value={'receipt': True}):
            connect.return_value.__enter__.return_value = connection
            with self.assertRaises(OSError):
                hme_inbox_cutover.execute(apply=True, api_base='https://fixture.test/v1',
                    mailbox_email='fixture@example.test', credential_ref='SYNTHETIC',
                    include_unpinned_parents=False, save_secret=secret, save_receipt=receipt)
            self.assertIs(connect.return_value.__exit__.call_args.args[0], OSError)
            secret.assert_called_once_with()
