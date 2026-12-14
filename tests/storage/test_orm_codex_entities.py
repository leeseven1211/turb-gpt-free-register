"""Codex 仓储必须通过实体查询，并保留集合和乐观版本契约。"""
from core.storage import records as rs
from core.storage.codex import bulk_reads, bulk_submission, refresh_markers, workspace_metadata
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase


class ORMCodexEntitiesTests(PostgresTestCase):
    def setUp(self):
        rs.init()
        self.filename = 'codex-synthetic@example.test-free.json'
        self.account_id = rs.insert_row(rs.ACCOUNTS, {
            'email': 'synthetic@example.test', 'chatgpt_session': {'synthetic': True},
        })
        self.credential_id = rs.insert_row(rs.CODEX_CREDENTIALS, {
            'filename': self.filename, 'email': 'synthetic@example.test',
            'content': {'email': 'synthetic@example.test'}, 'preserved': '中文',
        })

    def test_bulk_snapshot_and_submission_use_one_mapped_read_each(self):
        with rs.transaction() as conn, mapped_operations() as mapped, query_count() as count:
            snapshot = bulk_reads.read_many([self.filename, self.filename, '../invalid'])
            credentials = bulk_submission.credentials(conn, filenames=[self.filename])
            accounts = bulk_submission.accounts(conn, account_ids=[self.account_id], for_update=False)
        self.assertEqual(count.count, 3)
        self.assertEqual(mapped['select'], ['codex_credentials', 'codex_credentials', 'registered_accounts'])
        self.assertEqual(snapshot, {self.filename: {'email': 'synthetic@example.test'}})
        self.assertEqual(credentials[0]['preserved'], '中文')
        self.assertEqual(accounts[0]['id'], self.account_id)

    def test_settlement_marker_update_keeps_version_and_filename_guards(self):
        with rs.transaction() as conn:
            with mapped_operations() as mapped, query_count() as count:
                row = refresh_markers.read_settlement_marker(conn, self.filename, for_update=True)
                self.assertTrue(refresh_markers.patch_settlement_marker(conn, row, {'marker': 'first'}))
                wrong_name = dict(row, filename='codex-other-free.json')
                self.assertFalse(refresh_markers.patch_settlement_marker(conn, wrong_name, {'marker': 'bad'}))
            self.assertEqual(count.count, 3)
            self.assertEqual(mapped['select'], ['codex_credentials'])
            self.assertEqual(mapped['write'], ['codex_credentials'] * 2)
        with rs.transaction() as conn:
            rs.patch_row(rs.CODEX_CREDENTIALS, self.credential_id, {'marker': 'newer'}, conn=conn)
        with rs.transaction() as conn:
            self.assertFalse(refresh_markers.patch_settlement_marker(conn, row, {'marker': 'stale'}))
        self.assertEqual(rs.get_row(rs.CODEX_CREDENTIALS, self.credential_id)['marker'], 'newer')

    def test_account_session_is_a_mapped_projection(self):
        with rs.transaction() as conn, mapped_operations() as mapped, query_count() as count:
            session = workspace_metadata._account_session(conn, 'synthetic@example.test')
        self.assertEqual(session, {'synthetic': True})
        self.assertEqual(count.count, 1)
        self.assertEqual(mapped['select'], ['registered_accounts'])
