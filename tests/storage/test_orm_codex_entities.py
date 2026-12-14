"""Codex 仓储必须通过实体查询，并保留集合和乐观版本契约。"""
from tests.storage_support import account_record_access as account_facts
from tests.storage_support import record_fixtures as records
from tests.storage_support.orm_codex_work import credential_transaction
from core.storage.codex import bulk_reads
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase


class ORMCodexEntitiesTests(PostgresTestCase):
    def setUp(self):
        account_facts.initialize_record_schema()
        self.filename = 'codex-synthetic@example.test-free.json'
        self.account_id = records.create_account({
            'email': 'synthetic@example.test', 'access_token': 'synthetic',
            'chatgpt_session': {'accessToken': 'synthetic', 'synthetic': True},
        })
        self.credential_id = records.create_codex_credential({
            'filename': self.filename, 'email': 'synthetic@example.test',
            'content': {'email': 'synthetic@example.test'}, 'preserved': '中文',
        })

    def test_bulk_snapshot_and_submission_use_one_mapped_read_each(self):
        with credential_transaction() as work, mapped_operations() as mapped, query_count() as count:
            snapshot = bulk_reads.read_many([self.filename, self.filename, '../invalid'])
            credentials = work.credentials(filenames=[self.filename])
            accounts = work.accounts(account_ids=[self.account_id], for_update=False)
        self.assertEqual(count.count, 3)
        self.assertEqual(mapped['select'], ['codex_credentials', 'codex_credentials', 'registered_accounts'])
        self.assertEqual(snapshot, {self.filename: {'email': 'synthetic@example.test'}})
        self.assertEqual(credentials[0]['preserved'], '中文')
        self.assertEqual(accounts[0]['id'], self.account_id)

    def test_settlement_marker_update_keeps_version_and_filename_guards(self):
        with credential_transaction() as work:
            with mapped_operations() as mapped, query_count() as count:
                row = work.read_marker(self.filename, for_update=True)
                self.assertTrue(work.patch_marker(row, {'marker': 'first'}))
                wrong_name = dict(row, filename='codex-other-free.json')
                self.assertFalse(work.patch_marker(wrong_name, {'marker': 'bad'}))
            self.assertEqual(count.count, 3)
            self.assertEqual(mapped['select'], ['codex_credentials'])
            self.assertEqual(mapped['write'], ['codex_credentials'] * 2)
        with credential_transaction() as work:
            work.update_credential(self.credential_id, {'marker': 'newer'})
        with credential_transaction() as work:
            self.assertFalse(work.patch_marker(row, {'marker': 'stale'}))
        self.assertEqual(records.snapshot_codex_credential(self.credential_id)['marker'], 'newer')

    def test_account_session_is_a_mapped_projection(self):
        with credential_transaction() as work, mapped_operations() as mapped, query_count() as count:
            session = work.account_session('synthetic@example.test')
        self.assertEqual(session, {'accessToken': 'synthetic', 'synthetic': True})
        self.assertEqual(count.count, 1)
        self.assertEqual(mapped['select'], ['registered_accounts'])
