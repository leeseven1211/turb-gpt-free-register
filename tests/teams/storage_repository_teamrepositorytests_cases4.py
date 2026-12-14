"""按场景拆分的回归用例；由原测试类组合并收集。"""
from __future__ import annotations
import importlib
import importlib.util
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier, local
from types import SimpleNamespace
from unittest.mock import patch
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import storage_repository_dbfacts1


class TeamRepositoryTestsCases4:
    def test_delayed_snapshot_cannot_downgrade_newer_joined_receipt(self):
        team = self.bind()
        self.joined_snapshot(team)
        item = self.accept(team)
        execution = self.store.start_invitation_execution(team["id"], item["invitation_id"], task_id=10, run_id=11)
        snapshot_at = datetime.now(timezone.utc)
        verified_at = snapshot_at + timedelta(seconds=1)
        self.store.save_execution_receipt(
            team["id"], invitation_id=item["invitation_id"], request_key="newer-member",
            workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"], execution_fence=execution["execution_fence"],
            kind="member_verify", facts={
                "membership_state": "joined", "invitation_state": "accepted",
                "remote_user_id": "person-2", "last_verified_at": verified_at.isoformat(),
            },
        )
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"], members=[], invitations=[{
                "remote_invitation_id": "old-invite", "email": "person-2@example.test", "invitation_state": "pending",
            }], members_complete=True, invitations_complete=True, observed_at=snapshot_at,
        )
        self.sync_members(team, [], complete=True, at=snapshot_at + timedelta(milliseconds=500))
        invitation = self.store.get_invitation(team["id"], item["invitation_id"])
        self.assertEqual(invitation["invitation_state"], "accepted")
        self.assertEqual(invitation["membership_state"], "joined")
        self.assertEqual(invitation["last_verified_at"], verified_at)


    def test_member_receipt_without_remote_user_id_reuses_existing_identity(self):
        team = self.bind()
        self.joined_snapshot(team, extra_members=[{
            "remote_user_id": "known-user", "account_id": self.accounts[2], "email": "person-2@example.test",
        }])
        invitation_id = storage_repository_dbfacts1.facts_member_receipt_without_remote_user_id_reuses_existing_identity_11(self.accounts, team)
        self.store.save_execution_receipt(
            team["id"], invitation_id=invitation_id, request_key="no-user-id",
            workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"], execution_fence=1,
            kind="member_verify", facts={"membership_state": "joined"},
        )
        members = self.store.list_members(team["id"])["items"]
        self.assertEqual(len(members), 2)


    def test_retry_request_copies_fixed_targets_in_sql_without_rewriting_old_receipt(self):
        team = self.bind()
        original = self.store.create_join_request(team["id"], targets=[
            {"account_id": self.accounts[2], "email_snapshot": "person-2@example.test"},
            {"account_id": self.accounts[3], "email_snapshot": "person-3@example.test"},
            {"account_id": self.accounts[2], "email_snapshot": "person-2@example.test"},
        ])
        self.store.accept_join_item(team["id"], original["id"], 0)
        copied = self.store.create_retry_join_request(team["id"], original["id"])
        self.assertEqual(copied["operation"], "retry")
        self.assertEqual(copied["counts"]["requested_count"], 3)
        self.assertEqual(copied["counts"]["unique_count"], 2)
        self.assertEqual(copied["counts"]["pending_count"], 2)
        self.assertNotEqual(copied["id"], original["id"])
        before = self.store.list_join_items(team["id"], original["id"])["items"]
        after = self.store.list_join_items(team["id"], copied["id"])["items"]
        self.assertEqual([row["email_snapshot"] for row in before], [row["email_snapshot"] for row in after])
        self.assertEqual(before[0]["acceptance_status"], "accepted")
        self.assertEqual(after[0]["acceptance_status"], "pending")


    def test_continue_external_invitation_uses_frozen_unique_local_identity(self):
        team = self.bind()
        invitation_id = storage_repository_dbfacts1.facts_continue_external_invitation_uses_frozen_unique_local_identity_12(team)
        row = self.store.get_invitation(team["id"], invitation_id)
        request = self.store.create_join_request(team["id"], operation="continue", targets=[{
            "account_id": row["account_id"], "email_snapshot": row["email_snapshot"],
            "input_invitation_id": row["id"],
        }])
        item = self.store.accept_join_item(team["id"], request["id"], 0)
        self.assertEqual(item["acceptance_status"], "accepted")
        self.assertEqual(self.store.get_invitation(team["id"], invitation_id)["account_id"], self.accounts[2])


    def test_execution_receipt_key_cannot_change_original_manager_or_fence(self):
        team = self.bind()
        item = self.accept(team)
        facts = dict(invitation_state="pending")
        arguments = dict(
            invitation_id=item["invitation_id"], request_key="immutable-remote-request",
            workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"], execution_fence=0, kind="invite", facts=facts,
        )
        self.store.save_execution_receipt(team["id"], **arguments)
        with self.assertRaisesRegex(Exception, "回执键冲突"):
            self.store.save_execution_receipt(team["id"], **{**arguments, "execution_fence": 1})


    def test_first_outbox_execution_reference_attaches_unassigned_acceptance_receipts(self):
        team = self.bind()
        request = self.request(team)
        item = self.store.accept_join_item(team["id"], request["id"], 0)
        self.assertIsNone(item["run_id"])
        self.store.update_invitation(team["id"], item["invitation_id"], changes={
            "last_task_id": 10, "last_run_id": 11, "execution_status": "queued",
        })
        attached = self.store.list_join_items(team["id"], request["id"])["items"][0]
        self.assertEqual(attached["task_id"], 10)
        self.assertEqual(attached["run_id"], 11)
        self.store.update_invitation(team["id"], item["invitation_id"], changes={"execution_status": "success"})
        self.assertEqual(self.store.summarize_join_execution(team["id"], request["id"])["success_count"], 1)


    def test_capacity_reads_only_team_identity_emails_instead_of_grouping_all_accounts(self):
        from core.storage.teams.joins import _occupancy_sql
        team = self.bind()
        self.joined_snapshot(team, invitations=[{
            "remote_invitation_id": "outside-only", "email": "outside@example.test", "invitation_state": "pending",
        }])
        plan = storage_repository_dbfacts1.facts_capacity_reads_only_team_identity_emails_instead_of_grouping_all_accounts_13(team)
        def account_rows(node):
            return (node.get("Actual Rows", 0) * node.get("Actual Loops", 1)
                    if node.get("Relation Name") == "registered_accounts" else 0) + sum(
                        account_rows(child) for child in node.get("Plans", []))
        self.assertLess(account_rows(plan), 10, "容量计算扫描了不属于当前Team的账号")


    def test_selection_consumption_respects_independent_operation_schema(self):
        from tests.support_pg import drop_schema
        team = self.bind()
        operation_schema = self.schema + "_ops"
        self.addCleanup(drop_schema, operation_schema)
        storage_repository_dbfacts1.facts_selection_consumption_respects_independent_operation_schema_14(operation_schema)
        with patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": operation_schema}):
            request = self.store.create_join_request(team["id"], targets=[{
                "account_id": self.accounts[2], "email_snapshot": "person-2@example.test",
            }], selection_id=1, selection_revision=1)
        self.assertEqual(request["selection_id"], 1)
        observed_15_0 = storage_repository_dbfacts1.facts_selection_consumption_respects_independent_operation_schema_15(operation_schema)
        self.assertEqual(observed_15_0, 'consumed')


    def test_capacity_reuses_current_transaction_team_snapshot_without_reloading(self):
        team = self.bind()
        self.joined_snapshot(team, seats=3)
        result, queries = storage_repository_dbfacts1.facts_capacity_reuses_current_transaction_team_snapshot_without_reloading_16(team)
        self.assertEqual(result["occupied_count"], 1)
        self.assertEqual(result["available_count"], 2)
        self.assertEqual(len(queries), 1, "已读取Team后只需一次容量事实查询")


    def test_capacity_rejects_another_team_snapshot(self):
        team, other = self.bind(), self.bind(1, "workspace-b")
        with self.assertRaisesRegex(ValueError, "Team.*不符"):
            self.store.get_capacity(team["id"], team=other)


    def test_acceptance_uses_captured_operation_schema_for_parent_cancellation(self):
        from core.operations.runtime import OperationCancelled
        from core.storage.operations import common
        from tests.support_pg import drop_schema

        team = self.bind()
        request = self.request(team)
        operation_schema = self.schema + "_ops"
        self.addCleanup(drop_schema, operation_schema)
        storage_repository_dbfacts1.facts_acceptance_uses_captured_operation_schema_for_parent_cancellation_17(operation_schema)
        self.store.update_join_request(team["id"], request["id"], changes={"task_id": 101, "run_id": 201})
        captured = SimpleNamespace(operation_schema=operation_schema)
        token = common._SETTLEMENT_DOMAIN.set(captured)
        try:
            with patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema + "_wrong"}):
                with self.assertRaises(OperationCancelled):
                    self.store.accept_join_item(team["id"], request["id"], 0)
        finally:
            common._SETTLEMENT_DOMAIN.reset(token)
        item = self.store.list_join_items(team["id"], request["id"])["items"][0]
        self.assertEqual(item["acceptance_status"], "pending")
        self.assertFalse(self.store.get_account_states(team["id"], [self.accounts[2]])[self.accounts[2]]["has_owner"])


    def test_joined_intent_occupies_seat_when_member_row_is_temporarily_missing(self):
        team = self.bind()
        self.joined_snapshot(team, seats=2)
        joined = self.accept(team, 2)
        self.store.update_invitation(team["id"], joined["invitation_id"], changes={
            "invitation_state": "accepted", "membership_state": "joined",
            "seat_reserved": False, "active": False, "execution_status": "success",
        })
        capacity = self.store.get_capacity(team["id"])
        self.assertEqual(capacity["occupied_count"], 2)
        self.assertEqual(capacity["available_count"], 0)
        next_item = self.accept(team, 3)
        reservation = self.store.reserve_capacity(team["id"], next_item["invitation_id"])
        self.assertFalse(reservation["reserved"])
        self.assertEqual(reservation["reason_code"], "waiting_capacity")
