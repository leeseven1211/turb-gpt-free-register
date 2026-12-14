"""Team 实体保持原事务、版本与查询次数。"""
from core.storage import records
from core.storage.teams import repository as teams
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase


class OrmTeamTests(PostgresTestCase):
    def setUp(self):
        records.init()
        teams.init()
        teams.get_probe(-1)

    def test_probe_mapping_revision_and_caller_rollback(self):
        account_id = records.insert_row(records.ACCOUNTS, {'email': 'probe@example.test'})
        with mapped_operations() as mapped, query_count() as count:
            probe = teams.create_probe(manager_account_id=account_id)
            updated = teams.update_probe(probe['id'], status='running', stage='manager_auth')
            loaded = teams.get_probe(probe['id'])
        self.assertEqual(count.count, 5)
        self.assertEqual(updated['revision'], probe['revision'] + 1)
        self.assertEqual(loaded['manager_email'], 'probe@example.test')
        self.assertIn('team_binding_probes', mapped['write'])
        self.assertIn('team_binding_probes', mapped['select'])
        with self.assertRaisesRegex(RuntimeError, '回滚'):
            with records.transaction() as connection:
                teams.update_probe(probe['id'], status='failed', conn=connection)
                raise RuntimeError('回滚')
        self.assertEqual(teams.get_probe(probe['id'])['status'], 'running')

    def test_auth_context_and_request_receipt_keep_same_owner_and_rollback(self):
        account_id = records.insert_row(records.ACCOUNTS, {'email': 'auth-context@example.test'})
        probe = teams.create_probe(manager_account_id=account_id)
        probe = teams.update_probe(probe['id'], status='success', workspaces=[{
            'workspace_id': 'synthetic-workspace', 'workspace_type': 'team', 'can_manage': True,
        }])
        team = teams.bind_team(manager_account_id=account_id, workspace_id='synthetic-workspace',
                               probe_id=probe['id'], probe_revision=probe['revision'])['team']
        with mapped_operations() as mapped, query_count() as count:
            saved = teams.put_auth_context(team['id'], account_id, workspace_id=team['workspace_id'],
                identity_ref='synthetic', encrypted_context='synthetic-envelope')
            loaded = teams.get_auth_context(team['id'], account_id)
            found = teams.find_auth_context(account_id, team['workspace_id'])
        self.assertEqual(count.count, 4)
        self.assertEqual(saved, loaded)
        self.assertEqual(loaded, found)
        self.assertEqual(mapped['write'], ['team_auth_contexts'])
        with self.assertRaisesRegex(RuntimeError, '回滚'):
            with records.transaction() as connection:
                teams.put_auth_context(team['id'], account_id, workspace_id=team['workspace_id'],
                    identity_ref='rolledback', encrypted_context='synthetic-envelope', conn=connection)
                teams.save_request_receipt('synthetic', path='/synthetic', fingerprint='synthetic',
                    response={'synthetic': True}, status_code=200, conn=connection)
                raise RuntimeError('回滚')
        self.assertEqual(teams.get_auth_context(team['id'], account_id), saved)
        self.assertIsNone(teams.request_receipt('synthetic', path='/synthetic', fingerprint='synthetic'))
