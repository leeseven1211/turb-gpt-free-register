"""母号移除确认后的停用成员、外部成员与本地占用回归。"""
from datetime import timedelta

from core.storage import records
from core.storage.teams import repository as store
from tests.support_pg import PostgresTestCase
from tests.teams import test_storage_member_leave as leave_fixture
from tests.storage_support import other_records


class TeamMemberRemoveStorageTests(PostgresTestCase):
    setUp = leave_fixture.TeamMemberLeaveStorageTests.setUp
    bind = leave_fixture.TeamMemberLeaveStorageTests.bind
    invitation = leave_fixture.TeamMemberLeaveStorageTests.invitation
    owner = leave_fixture.TeamMemberLeaveStorageTests.owner

    def apply(self, **changes):
        arguments = {
            'account_id': self.accounts[1], 'remote_user_id': 'leaving-user',
            'workspace_id': self.team['workspace_id'], 'checked_at': self.checked,
            'task_id': 123, 'run_id': 456,
        }
        return store.apply_member_remove_receipt(
            self.team['id'], self.member['id'], **{**arguments, **changes},
        )

    def test_deactivated_target_is_removed_without_target_authentication(self):
        invitation = self.invitation()
        other_records.update_account( self.accounts[1], {'account_status': 'deactivated'})
        result = self.apply()
        self.assertEqual('left', result['member']['membership_state'])
        self.assertTrue(result['local_binding_released'])
        self.assertIsNone(result['reason_code'])
        self.assertIsNone(self.owner())
        saved = store.get_invitation(self.team['id'], invitation['id'])
        self.assertFalse(saved['active'])
        self.assertFalse(saved['seat_reserved'])
        self.assertEqual('left', saved['membership_state'])
        self.assertEqual(0, store.get_team(self.team['id'])['confirmed_member_count'])
        self.assertTrue(other_records.snapshot_account( self.accounts[1]))

    def external(self):
        store.apply_sync_snapshot(
            self.team['id'], workspace_id=self.team['workspace_id'],
            manager_account_id=self.team['manager_account_id'],
            manager_revision=self.team['manager_revision'], members=[{
                'remote_user_id': 'external-user', 'email': 'external@example.test', 'role': 'member',
            }], members_complete=True, invitations_complete=True, observed_at=self.at,
        )
        return store.list_members(self.team['id'], {'q': 'external@example.test'})['items'][0]

    def test_unlinked_external_member_and_completed_invitation_are_released(self):
        external = self.external()
        self.assertIsNone(external['account_id'])
        with store.transaction() as conn:
            invitation = store._one(conn, f"""
                INSERT INTO {store.table('team_invitations')}
                    (team_id,target_key,email_snapshot,invite_only,invitation_state,
                     membership_state,execution_status,active,seat_reserved,last_verified_at)
                VALUES (%s,'external','external@example.test',TRUE,'accepted',
                        'joined','success',TRUE,TRUE,%s) RETURNING *
            """, (self.team['id'], self.at))
        result = store.apply_member_remove_receipt(
            self.team['id'], external['id'], account_id=None, remote_user_id='external-user',
            workspace_id=self.team['workspace_id'], checked_at=self.checked, task_id=123, run_id=456,
        )
        self.assertEqual('left', result['member']['membership_state'])
        self.assertTrue(result['local_binding_released'])
        saved = store.get_invitation(self.team['id'], invitation['id'])
        self.assertFalse(saved['active'])
        self.assertFalse(saved['seat_reserved'])

    def test_pending_invitation_keeps_its_separate_occupation(self):
        invitation = self.invitation(state='pending', execution='none')
        result = self.apply()
        self.assertEqual('left', result['member']['membership_state'])
        self.assertFalse(result['local_binding_released'])
        self.assertEqual('team_member_remove_invitation_active', result['reason_code'])
        self.assertIsNotNone(self.owner())
        self.assertTrue(store.get_invitation(self.team['id'], invitation['id'])['seat_reserved'])

    def test_late_receipt_preserves_newer_confirmed_membership(self):
        later = self.checked + timedelta(seconds=1)
        with store.transaction() as conn:
            store._one(conn, f"UPDATE {store.table('team_members')} SET last_verified_at=%s "
                       'WHERE id=%s RETURNING id', (later, self.member['id']))
        result = self.apply()
        self.assertTrue(result['superseded'])
        self.assertEqual('joined', result['member']['membership_state'])
        self.assertEqual('team_member_remove_newer_evidence', result['reason_code'])
        self.assertIsNotNone(self.owner())

    def test_fixed_target_identity_is_checked_before_writeback(self):
        for changes in ({'remote_user_id': 'replacement'}, {'account_id': None}):
            with self.subTest(changes=changes), self.assertRaises(store.TeamError) as caught:
                self.apply(**changes)
            self.assertEqual('team_member_remove_target_changed', caught.exception.code)
        self.assertEqual('joined', store.get_member(
            self.team['id'], self.member['id'])['membership_state'])

    def test_target_becoming_manager_is_preserved(self):
        with store.transaction() as conn:
            store._one(conn, f"UPDATE {store.table('team_workspaces')} SET manager_account_id=%s "
                       'WHERE id=%s RETURNING id', (self.accounts[1], self.team['id']))
        with self.assertRaises(store.TeamError) as caught:
            self.apply()
        self.assertEqual('team_member_remove_manager', caught.exception.code)
        self.assertEqual('joined', store.get_member(
            self.team['id'], self.member['id'])['membership_state'])
        self.assertIsNotNone(self.owner())

    def test_repeated_projection_is_idempotent(self):
        self.invitation(linked=False)
        self.assertTrue(self.apply()['local_binding_released'])
        result = self.apply()
        self.assertTrue(result['local_binding_released'])
        self.assertEqual(self.checked, result['member']['last_verified_at'])
        self.assertIsNone(self.owner())

    def save_receipt(self, key, *, kind='member_remove', **changes):
        facts = {
            'member_id': self.member['id'], 'account_id': self.accounts[1],
            'remote_user_id': 'leaving-user', 'verified': True, 'checked_at': self.checked,
            **changes,
        }
        return store.save_execution_receipt(
            self.team['id'], request_key=key, workspace_id=self.team['workspace_id'],
            manager_account_id=self.team['manager_account_id'],
            manager_revision=self.team['manager_revision'], execution_fence=456, kind=kind, facts=facts,
        )

    def find_receipt(self, **changes):
        return store.find_member_remove_receipt(
            self.team['id'], self.member['id'], **{
                'account_id': self.accounts[1], 'remote_user_id': 'leaving-user',
                'workspace_id': self.team['workspace_id'], **changes,
            },
        )

    def test_recovery_finds_only_independent_verified_exact_target_receipt(self):
        self.save_receipt('correct')
        self.save_receipt('self-leave', kind='member_leave')
        self.save_receipt('wrong-account', account_id=self.accounts[2])
        self.save_receipt('wrong-user', remote_user_id='replacement')
        self.save_receipt('unverified', verified=False)
        self.save_receipt('invalid-time', checked_at='bad-time')
        self.assertEqual('correct', self.find_receipt()['request_key'])
        self.assertIsNone(self.find_receipt(account_id=None))

    def test_external_receipt_preserves_explicit_null_account_identity(self):
        self.save_receipt('external-receipt', account_id=None)
        self.assertEqual('external-receipt', self.find_receipt(account_id=None)['request_key'])
        self.assertIsNone(self.find_receipt())

    def test_old_join_parent_terminally_settles_remaining_remove_occupation(self):
        invitation = self.invitation(execution='running')
        self.save_receipt('active-join-removal')
        self.assertFalse(self.apply()['local_binding_released'])
        settled = store.update_invitation(
            self.team['id'], invitation['id'], changes={'execution_status': 'failed', 'active': False},
        )
        self.assertFalse(settled['active'])
        self.assertFalse(settled['seat_reserved'])
        self.assertEqual('left', settled['membership_state'])
        self.assertIsNone(self.owner())

    def test_newer_join_evidence_keeps_its_occupation_after_old_remove(self):
        invitation = self.invitation(execution='running')
        self.save_receipt('old-removal')
        self.apply()
        with store.transaction() as conn:
            store._one(conn, f"UPDATE {store.table('team_invitations')} "
                       "SET membership_state='joined',last_verified_at=%s WHERE id=%s RETURNING id",
                       (self.checked + timedelta(seconds=5), invitation['id']))
        settled = store.update_invitation(
            self.team['id'], invitation['id'], changes={'execution_status': 'success', 'active': False},
        )
        self.assertTrue(settled['seat_reserved'])
        self.assertEqual('joined', settled['membership_state'])
        self.assertIsNotNone(self.owner())

    def test_external_join_terminal_releases_independent_remove_occupation(self):
        member = self.external()
        with store.transaction() as conn:
            invitation = store._one(conn, f"""
                INSERT INTO {store.table('team_invitations')}
                    (team_id,target_key,email_snapshot,invite_only,invitation_state,
                     membership_state,execution_status,active,seat_reserved,last_verified_at)
                VALUES (%s,'external-running','external@example.test',TRUE,'accepted',
                        'joined','running',TRUE,TRUE,%s) RETURNING *
            """, (self.team['id'], self.at))
        self.save_receipt('external-running-remove', member_id=member['id'], account_id=None,
                          remote_user_id='external-user')
        saved = store.apply_member_remove_receipt(
            self.team['id'], member['id'], account_id=None, remote_user_id='external-user',
            workspace_id=self.team['workspace_id'], checked_at=self.checked, task_id=123, run_id=456,
        )
        self.assertFalse(saved['local_binding_released'])
        settled = store.update_invitation(
            self.team['id'], invitation['id'], changes={'execution_status': 'failed', 'active': False},
        )
        self.assertFalse(settled['seat_reserved'])
        self.assertEqual('left', settled['membership_state'])
