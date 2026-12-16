"""Team 等待读模型使用固定运行事实，保持业务状态和持久数据不变。"""
from unittest.mock import patch

from core import account_task_store, operation_task_store
from core.operations import query_service
from core.operations.contracts import OperationQuery
from tests.storage_support.operations_query_facts import query_facts_snapshot
from tests.storage_support.team_wait_facts import create_waiting_case
from tests.support_pg import PostgresTestCase


class TeamWaitingReasonTests(PostgresTestCase):
    def setUp(self):
        self.schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self.schema_patch.start()
        account_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()

    def tearDown(self):
        self.schema_patch.stop()

    def test_list_and_detail_report_waiting_child_without_changing_queued_status(self):
        parent_id, run_ids, _, _ = create_waiting_case()
        before = query_facts_snapshot()
        response = query_service.list_operations(OperationQuery(include_batches=False))
        self.assertEqual(1, response["total"])
        self.assertEqual("waiting_child", response["items"][0]["waiting_reason"])
        self.assertEqual("queued", response["items"][0]["status"])
        detail = query_service.get_operation(parent_id, include_events=False)
        self.assertEqual("waiting_child", detail["waiting_reason"])
        self.assertEqual(run_ids[0], detail["runs"][0]["id"])
        self.assertEqual("waiting_child", detail["runs"][0]["waiting_reason"])
        self.assertEqual(before, query_facts_snapshot())

    def test_last_member_terminal_waits_for_summary(self):
        parent_id, _, _, _ = create_waiting_case(child_status="success")
        self.assertEqual("waiting_summary", query_service.get_operation(parent_id, include_events=False)["waiting_reason"])

    def test_remaining_members_and_foreign_round_do_not_claim_summary_complete(self):
        parent_id, _, _, _ = create_waiting_case(child_status="success", total=2)
        self.assertEqual("waiting_child", query_service.get_operation(parent_id, include_events=False)["waiting_reason"])

    def test_foreign_round_cannot_supply_summary(self):
        parent_id, _, _, _ = create_waiting_case(child_status="success", child_round_matches=False)
        self.assertEqual("waiting_child", query_service.get_operation(parent_id, include_events=False)["waiting_reason"])

    def test_missing_fixed_member_count_does_not_imply_summary(self):
        parent_id, _, _, _ = create_waiting_case(child_status="success", total=None)
        self.assertEqual("waiting_child", query_service.get_operation(parent_id, include_events=False)["waiting_reason"])

    def test_execution_pause_is_preserved_even_when_child_finished(self):
        parent_id, _, _, _ = create_waiting_case(reason="runtime_execution_paused", child_status="success")
        self.assertEqual("runtime_execution_paused", query_service.get_operation(parent_id, include_events=False)["waiting_reason"])

    def test_actual_account_wait_is_preserved(self):
        parent_id, _, _, _ = create_waiting_case(reason="waiting_account")
        self.assertEqual("waiting_account", query_service.get_operation(parent_id, include_events=False)["waiting_reason"])

    def test_interrupted_child_keeps_waiting_for_recovery(self):
        parent_id, _, _, _ = create_waiting_case(child_status="interrupted")
        self.assertEqual("waiting_child", query_service.get_operation(parent_id, include_events=False)["waiting_reason"])

    def test_restart_recoverable_child_does_not_report_summary(self):
        parent_id, _, _, _ = create_waiting_case(child_status="attention_required",
                                               child_summary={"recovery_reason": "worker_restart"})
        self.assertEqual("waiting_child", query_service.get_operation(parent_id, include_events=False)["waiting_reason"])

    def test_manager_change_still_waits_for_new_child(self):
        parent_id, _, _, _ = create_waiting_case(child_status="success", child_summary={"manager_changed": True})
        self.assertEqual("waiting_child", query_service.get_operation(parent_id, include_events=False)["waiting_reason"])

    def test_terminal_new_run_does_not_inherit_old_waiting_reason(self):
        parent_id, _, _, _ = create_waiting_case(newer_run=True)
        detail = query_service.get_operation(parent_id, include_events=False)
        self.assertEqual("success", detail["status"])
        self.assertIsNone(detail["waiting_reason"])
        self.assertEqual("waiting_child", detail["runs"][0]["waiting_reason"])
        self.assertIsNone(detail["runs"][1]["waiting_reason"])

    def test_non_team_task_keeps_legacy_read_shape(self):
        parent_id, _, _, _ = create_waiting_case(source="native_operations")
        detail = query_service.get_operation(parent_id, include_events=False)
        self.assertNotIn("waiting_reason", detail)
        self.assertNotIn("waiting_reason", detail["runs"][0])
