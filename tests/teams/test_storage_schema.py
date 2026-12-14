# -*- coding: utf-8 -*-
"""Team 领域表的真实 PostgreSQL 约束测试。"""
from __future__ import annotations

import importlib

from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import storage_schema_dbfacts1
from tests.storage_support import storage_schema_dbfacts1_more


class TeamSchemaTests(PostgresTestCase):
    def setUp(self):
        try:
            self.storage_schema = importlib.import_module("core.storage.teams.schema")
        except ModuleNotFoundError:
            self.fail("尚未实现 Team PostgreSQL schema 初始化")
        self.storage_schema.reset_ready()
        self.storage_schema.init()
        self.manager_id = team_registration_records.seed_accounts( [{
            "email": "manager@example.test",
            "created_at": "2026-11-27T00:00:00+00:00",
            "updated_at": "2026-11-27T00:00:00+00:00",
        }])[0]

    def _team(self, workspace_id="workspace-test"):
        return storage_schema_dbfacts1.facts__team_1(self.manager_id, workspace_id)

    def test_initializer_is_idempotent_and_creates_all_domain_tables(self):
        self.storage_schema.init()
        self.storage_schema.ensure_schema()
        expected = {
            "team_workspaces", "team_members", "team_invitations",
            "team_account_ownership", "team_binding_probes",
            "team_request_receipts", "team_join_requests",
            "team_join_request_items", "team_auth_contexts",
            "team_execution_receipts", "team_outbox",
        }
        actual = storage_schema_dbfacts1.facts_initializer_is_idempotent_and_creates_all_domain_tables_2(self.schema)
        self.assertTrue(expected.issubset(actual), expected - actual)

    def test_upgrade_preserves_managed_invites_and_marks_unlinked_invites_external(self):
        team_id = self._team()
        storage_schema_dbfacts1_more.facts_upgrade_preserves_managed_invites_and_marks_unlinked_invites_external_1(self.manager_id, team_id)
        self.storage_schema.reset_ready()
        self.storage_schema.init()
        self.storage_schema.reset_ready()
        self.storage_schema.init()
        observed_2_0, observed_2_1, observed_2_2 = storage_schema_dbfacts1_more.facts_upgrade_preserves_managed_invites_and_marks_unlinked_invites_external_2(team_id)
        self.assertEqual(observed_2_0, observed_2_1)
        self.assertFalse(observed_2_2)

    def test_invitation_reads_preserve_external_mode_after_email_matches_local_account(self):
        from core.storage.teams import reads

        team_id = self._team()
        invitation_id = storage_schema_dbfacts1.facts_invitation_reads_preserve_external_mode_after_email_matches_local_account_5(team_id)
        saved = reads.get_invitation(team_id, invitation_id)
        self.assertEqual(saved["account_id"], self.manager_id)
        self.assertTrue(saved["invite_only"])
        self.assertTrue(reads.list_invitations(team_id)["items"][0]["invite_only"])

    def test_unknown_counts_and_remote_facts_remain_null(self):
        team_id = self._team()
        row = storage_schema_dbfacts1.facts_unknown_counts_and_remote_facts_remain_null_6(team_id)
        self.assertEqual(row, (None, None, None, None, None, False, False))

    def test_zero_purchased_seats_is_valid_but_zero_local_limit_is_rejected(self):
        from psycopg.errors import CheckViolation
        team_id = self._team()
        storage_schema_dbfacts1.facts_zero_purchased_seats_is_valid_but_zero_local_limit_is_rejected_7(team_id)
        with self.assertRaises(CheckViolation):
            storage_schema_dbfacts1.facts_zero_purchased_seats_is_valid_but_zero_local_limit_is_rejected_8(team_id)

    def test_account_business_ownership_is_unique_across_teams(self):
        from psycopg.errors import UniqueViolation
        first, second = self._team("first"), self._team("second")
        storage_schema_dbfacts1.facts_account_business_ownership_is_unique_across_teams_9(first, self.manager_id)
        with self.assertRaises(UniqueViolation):
            storage_schema_dbfacts1.facts_account_business_ownership_is_unique_across_teams_10(self.manager_id, second)

    def test_remote_membership_history_can_preserve_cross_team_facts(self):
        first, second = self._team("first"), self._team("second")
        observed_11_0, observed_11_1 = storage_schema_dbfacts1.facts_remote_membership_history_can_preserve_cross_team_facts_11(first, self.manager_id, second)
        self.assertEqual(observed_11_0, observed_11_1)

    def test_invitation_target_is_unique_within_team(self):
        from psycopg.errors import UniqueViolation
        team_id = self._team()
        storage_schema_dbfacts1.facts_invitation_target_is_unique_within_team_12(team_id)
        with self.assertRaises(UniqueViolation):
            storage_schema_dbfacts1.facts_invitation_target_is_unique_within_team_13(team_id)

    def test_outbox_lease_state_requires_token_and_expiry(self):
        from psycopg.errors import CheckViolation
        with self.assertRaises(CheckViolation):
            storage_schema_dbfacts1.facts_outbox_lease_state_requires_token_and_expiry_14()

    def test_auth_context_cannot_be_saved_for_another_workspace(self):
        from psycopg.errors import ForeignKeyViolation
        team_id = self._team("workspace-correct")
        with self.assertRaises(ForeignKeyViolation):
            storage_schema_dbfacts1.facts_auth_context_cannot_be_saved_for_another_workspace_15(self.manager_id, team_id)

    def test_old_manager_receipt_survives_but_workspace_mismatch_is_rejected(self):
        from psycopg.errors import ForeignKeyViolation
        team_id = self._team("workspace-correct")
        observed_16_0, observed_16_1 = storage_schema_dbfacts1.facts_old_manager_receipt_survives_but_workspace_mismatch_is_rejected_16(self.manager_id, team_id)
        self.assertEqual(observed_16_0, observed_16_1)
        with self.assertRaises(ForeignKeyViolation):
            storage_schema_dbfacts1.facts_old_manager_receipt_survives_but_workspace_mismatch_is_rejected_17(self.manager_id, team_id)

    def test_member_and_invitation_sync_times_can_be_recorded_separately(self):
        team_id = self._team()
        observed_18_0 = storage_schema_dbfacts1.facts_member_and_invitation_sync_times_can_be_recorded_separately_18(team_id)
        self.assertTrue(observed_18_0)

    def test_same_account_cannot_have_two_intents_even_with_different_keys(self):
        from psycopg.errors import UniqueViolation
        team_id = self._team()
        storage_schema_dbfacts1.facts_same_account_cannot_have_two_intents_even_with_different_keys_19(self.manager_id, team_id)
        with self.assertRaises(UniqueViolation):
            storage_schema_dbfacts1.facts_same_account_cannot_have_two_intents_even_with_different_keys_20(self.manager_id, team_id)

    def test_remote_identity_cannot_be_duplicated_via_different_keys(self):
        from psycopg.errors import UniqueViolation
        team_id = self._team()
        cases = (
            ("team_members", storage_schema_dbfacts1.add_member_remote),
            ("team_invitations", storage_schema_dbfacts1.add_invitation_remote),
        )
        for table, create in cases:
            with self.subTest(table=table):
                create(team_id, "first")
                with self.assertRaises(UniqueViolation):
                    create(team_id, "second")

    def test_member_keeps_narrow_latest_execution_status(self):
        team_id = self._team()
        observed_23_0, observed_23_1 = storage_schema_dbfacts1.facts_member_keeps_narrow_latest_execution_status_23(team_id)
        self.assertEqual(observed_23_0, observed_23_1)

    def test_complete_snapshot_absence_counters_start_at_zero_and_reject_negative(self):
        from psycopg.errors import CheckViolation
        team_id = self._team()
        cases = (
            ("team_members", storage_schema_dbfacts1.member_absence_counter, storage_schema_dbfacts1.negative_member_absence),
            ("team_invitations", storage_schema_dbfacts1.invitation_absence_counter, storage_schema_dbfacts1.negative_invitation_absence),
        )
        for table, create, reject in cases:
            with self.subTest(table=table):
                row_id, absent_count = create(team_id)
                self.assertEqual(absent_count, 0)
                with self.assertRaises(CheckViolation):
                    reject(row_id)

    def test_ownership_absence_counter_starts_at_zero_and_rejects_negative(self):
        from psycopg.errors import CheckViolation
        team_id = self._team()
        observed_26_0, observed_26_1 = storage_schema_dbfacts1.facts_ownership_absence_counter_starts_at_zero_and_rejects_negative_26(self.manager_id, team_id)
        self.assertEqual(observed_26_0, observed_26_1)
        with self.assertRaises(CheckViolation):
            storage_schema_dbfacts1.facts_ownership_absence_counter_starts_at_zero_and_rejects_negative_27(self.manager_id)

    def test_processing_index_covers_only_active_execution_states(self):
        row = storage_schema_dbfacts1.facts_processing_index_covers_only_active_execution_states_28(self.schema)
        self.assertIsNotNone(row, "Team 列表的处理中聚合缺少部分覆盖索引")
        definition = row[0]
        self.assertIn("(team_id, account_id, target_key, updated_at)", definition)
        self.assertIn("active", definition)
        for status in ("queued", "running", "waiting", "cancelling", "settling", "stopping"):
            self.assertIn(f"'{status}'", definition)
        self.assertNotIn("'success'", definition)
        self.assertNotIn("'failed'", definition)

    def test_unlinked_email_indexes_match_account_normalization(self):
        definitions = {}
        definitions = storage_schema_dbfacts1.facts_unlinked_email_indexes_match_account_normalization_29(self.schema)
        self.assertEqual(len(definitions), 2, "未关联远端事实缺少规范邮箱部分索引")
        for name, column in (
            ("team_members_unlinked_email_idx", "email"),
            ("team_invitations_unlinked_email_idx", "email_snapshot"),
        ):
            definition = definitions[name]
            self.assertIn(f"lower(btrim(COALESCE({column}, ''::text)))", definition)
            self.assertIn("account_id IS NULL", definition)
        self.assertIn("'joined'", definitions["team_members_unlinked_email_idx"])
