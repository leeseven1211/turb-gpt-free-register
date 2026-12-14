"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from unittest.mock import patch
from core.accounts import operation_settings
from core.bulk_operations import adapters
from core.operations import concurrency_policy, task_gateway
from core.storage import records
from core.storage.operations import store
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import bulk_adapters_scenario
from tests.storage_support import bulk_adapters_facts as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import record_fixtures


class ManagedAdapterTestsPart1:
    def setUp(self):
        super().setUp()
        from core import account_task_store
        self.stack.enter_context(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.stack.enter_context(patch.object(account_task_store, "_READY_KEY", ""))
        account_task_store.init()
        from core.storage.operations import bulk
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()
        self.stack.enter_context(patch("core.bulk_operations.catalog.capture_settings", return_value={"config_revision": "12", "effective_settings": {}}))

    def batch(self, key="plan_check", count=1):
        from core.storage.operations import bulk
        import uuid
        selection = bulk.create_selection(request_key=uuid.uuid4().hex, source={"kind": "ids", "ids": list(range(1, count + 1))},
            operation_key=key, parameters={}, config_revision="12", config_snapshot=self.context(key)["config_snapshot"])
        selection = bulk.freeze_selection(selection["id"])
        return bulk.create_batch(request_key=uuid.uuid4().hex, selection_id=selection["id"], selection_revision=1,
            operation_key=key, parameters={}, config_revision="12", max_concurrency=64)

    def test_projected_management_target_keeps_selected_run_canonical_diagnostic(self):
        from core.operations.diagnostics.adapters.aggregates import problem
        from core.storage.operations import bulk

        batch = self.batch()
        self.assertEqual(bulk.process_batch(batch["id"], adapters.submit_chunk)["submitted"], 1)
        with facts.scope_1():
            observed_3 = facts.projected_management_target_keeps_selected_run_canonical_diagnostic_facts_3()
            run = dict(observed_3)
        store.finish_run(run["id"], status="failed", diagnostic={
            "primary": problem("network_dns_failed", component="openai")})
        bulk.project_pending()
        target = bulk_adapters_scenario.projected_management_target_keeps_selected_run_canonical_diagnostic_database_8(batch)
        self.assertEqual("ready", target.get("diagnostic_state"))
        self.assertEqual("network_dns_failed", target["diagnostic"]["primary"]["reason_code"])
        self.assertEqual(str(run["id"]), target["diagnostic"]["scope"]["run_id"])

    def test_actual_process_claim_finish_and_retry_keeps_task_identity(self):
        from core.storage.operations import bulk
        batch = self.batch()
        self.assertEqual(bulk.process_batch(batch["id"], adapters.submit_chunk)["submitted"], 1)
        with facts.scope_1():
            observed_5 = facts.actual_process_claim_finish_and_retry_keeps_task_identity_facts_5()
            original = dict(observed_5)
        claimed = store.claim_run(original["id"], execution_id="isolated-owner", worker_pid=1)
        self.assertEqual(claimed["status"], "running")
        bulk.project_pending()
        self.assertEqual(bulk.get_batch(batch["id"])["counts"]["running"], 1)
        store.finish_run(original["id"], status="failed", error="测试网络超时")
        bulk.project_pending()
        self.assertEqual(bulk.get_batch(batch["id"])["counts"]["failed"], 1)
        retry = bulk.create_round(batch["id"], request_key="retry-one", source={"view": "current"}, selection={"kind": "result_filter", "outcomes": ["failed"]})
        bulk.freeze_round(retry["id"])
        # 套餐业务本轮失败回写与worker一致，允许新的主动查询。
        record_fixtures.update_account(1, changes={"plan_check_status": "failed"})
        self.assertEqual(bulk.process_batch(batch["id"], adapters.submit_chunk)["submitted"], 1)
        runs = bulk_adapters_scenario.actual_process_claim_finish_and_retry_keeps_task_identity_database_16()
        self.assertEqual([row["task_id"] for row in runs], [original["task_id"], original["task_id"]])
        self.assertEqual([row["run_no"] for row in runs], [1, 2])

    def test_control_prevents_claim_and_settles_queue(self):
        from core.storage.operations import bulk
        batch = self.batch()
        bulk.process_batch(batch["id"], adapters.submit_chunk)
        command = bulk.request_control(batch["id"], request_key="stop-before-claim", action="cancel_not_started", expected_control_revision=1)
        run_id = bulk_adapters_scenario.control_prevents_claim_and_settles_queue_database_5()
        with self.assertRaises(bulk.BulkError):
            store.claim_run(run_id, execution_id="must-not-start", worker_pid=1)
        bulk.settle_control(command["id"])
        bulk.project_pending()
        self.assertEqual(store.get_run(run_id)["status"], "cancelled")
        self.assertEqual(bulk.get_batch(batch["id"])["counts"]["cancelled"], 1)

    def test_full_submission_hundred_accounts_has_bounded_sql(self):
        from core.storage.operations import bulk
        from psycopg import Cursor
        batch = self.batch(count=100)
        bulk.materialize_targets(batch["id"], limit=100)
        statements = []
        original = Cursor.execute
        def measured(cursor, query, params=None, **kwargs):
            statements.append(str(query))
            return original(cursor, query, params, **kwargs)
        with patch.object(Cursor, "execute", measured):
            value = bulk.process_batch(batch["id"], adapters.submit_chunk, limit=100)
        self.assertEqual(value["submitted"], 100)
        self.assertLessEqual(len(statements), 40, f"实际SQL数量 {len(statements)}")

    def test_missing_dependency_recovers_from_parent_handoff_without_duplicate_child(self):
        from core.bulk_operations import execution
        from core.storage.operations import bulk
        batch = self.batch("account_completion")
        bulk.process_batch(batch["id"], adapters.submit_chunk)
        with facts.scope_1():
            observed_7 = facts.missing_dependency_recovers_from_parent_handoff_without_duplicate_child_facts_7()
            parent = dict(observed_7)
        store.claim_run(parent["id"], execution_id="handoff-parent", worker_pid=1)
        target = bulk.lock_managed_target
        with store._connect() as conn:
            target(conn, parent["id"])
            child = store.create_runtime_task(task_type="password_setup", account_id=1, email="bulk-1@example.test",
                source_system="webui_runtime", source_id="managed-handoff-child", data={"steps": ["password"]}, conn=conn)
            bulk.inherit_managed_run(conn, child["run"]["id"], source_run_id=parent["id"],
                                     step_key="password_setup", parent_task_id=parent["task_id"])
        store.finish_run(child["run"]["id"], status="success", result_summary={"setup_step_receipts": [
            {"step": "password", "ok": True, "receipt_state": "confirmed"}]})
        store.finish_run(parent["id"], status="partial_success", result_summary={"awaiting_steps": ["account_setup"],
            "completion_handoff": {"child_source_system": "webui_runtime", "child_source_id": str(child["id"]),
                                   "remaining_steps": []}})
        bulk.project_pending()
        self.assertEqual(bulk.get_batch(batch["id"])["counts"]["waiting"], 1)
        self.assertEqual(execution.repair_pending_handoffs(), 1)
        self.assertEqual(execution.repair_pending_handoffs(), 0)
        ready = store.list_ready_task_dependencies()
        self.assertEqual(len(ready), 1)
        self.assertEqual(ready[0]["child_status"], "success")
        self.assertEqual(ready[0]["payload"]["parent_run_id"], parent["id"])
        with facts.scope_1():
            observed_9 = facts.missing_dependency_recovers_from_parent_handoff_without_duplicate_child_facts_9()
            self.assertEqual(observed_9["n"], 2)

    def test_retention_skips_managed_history_and_still_cleans_old_ordinary_task(self):
        from core.storage.operations import bulk
        batch = self.batch()
        bulk.process_batch(batch["id"], adapters.submit_chunk)
        with facts.scope_1():
            observed_11 = facts.retention_skips_managed_history_and_still_cleans_old_ordinary_task_facts_11()
            managed = dict(observed_11)
        store.finish_run(managed["id"], status="failed", error="isolated_failure")
        ordinary = store.create_runtime_task(task_type="plan_check", account_id=2, email="bulk-2@example.test")
        store.finish_run(ordinary["run"]["id"], status="failed", error="isolated_failure")
        bulk_adapters_scenario.retention_skips_managed_history_and_still_cleans_old_ordinary_task_database_8()
        result = store.cleanup_terminal_history(retention_days=7, limit=100, archive=lambda _snapshot: {"verified": True})
        self.assertEqual(result["deleted_tasks"], 1)
        self.assertIsNotNone(store.get_task(managed["task_id"]))
        self.assertIsNone(store.get_task(ordinary["id"]))

    def test_actual_completion_child_and_continuation_stay_in_same_round(self):
        from core.storage.operations import bulk
        from webui import runtime
        settings = {"config_snapshot_revision": 12, "password_enabled": False, "plan_check_enabled": False,
                    "twofa_enabled": True, "codex_enabled": False, "refresh_at_enabled": False,
                    "twofa_driver": "protocol", "bulk_execution_frozen": True}
        with patch.object(self, "context", return_value={"config_snapshot": settings}):
            batch = self.batch("account_completion")
        bulk.process_batch(batch["id"], adapters.submit_chunk)
        with facts.scope_1():
            observed_13 = facts.actual_completion_child_and_continuation_stay_in_same_round_facts_13()
            original = dict(observed_13)
        for registry in ("_OPERATION_HANDLERS", "_OPERATION_HANDLER_ALLOWLISTS", "_OPERATION_ACTIONS", "_OPERATION_ACTION_SOURCES", "_DISPATCH_HANDLERS", "_DISPATCH_CAPACITY_HANDLERS"):
            self.stack.enter_context(patch.dict(getattr(task_gateway, registry), {}))
        task_gateway.register_operation_handler("account_completion", runtime._handle_native_account_completion,
            source_systems=("webui_runtime",), config_allowlist=runtime._RUNTIME_CONFIG_ALLOWLIST)
        fixture = install_native_settlement_fixture(self)
        with patch.object(operation_settings, "completion_deployment_unavailable", return_value=None):
            outcome = task_gateway._execute_operation_handler("account_completion", original["id"])
            fixture.wait_for_run_released(int(original["id"]))
        self.assertEqual(outcome["status"], "partial_success")
        with facts.scope_1():
            observed_15 = facts.actual_completion_child_and_continuation_stay_in_same_round_facts_15()
            links = list(observed_15)
        self.assertEqual([link["relation"] for link in links], ["owned_root", "owned_child"])
        self.assertEqual(len({link["target_round_id"] for link in links}), 1)
        child = links[-1]
        self.assertEqual(child["data"]["config_snapshot"]["config_snapshot_revision"], 12)
        bulk.project_pending()
        self.assertEqual(bulk.get_batch(batch["id"])["counts"]["waiting"], 1)
        record_fixtures.update_account(1, changes={"totp_secret": "isolated-material", "totp_enabled": True})
        store.finish_run(child["run_id"], status="success", result_summary={"ok": True})
        dependency = store.list_ready_task_dependencies()[0]
        dependency = store.claim_task_dependency(dependency["id"])
        runtime._handle_ready_completion_dependency(dependency)
        parent = store.get_task(original["task_id"], include_events=False)
        self.assertNotEqual(parent["last_run_id"], original["id"])
        with patch.object(operation_settings, "completion_deployment_unavailable", return_value=None):
            outcome = task_gateway._execute_operation_handler("account_completion", int(parent["last_run_id"]))
            fixture.wait_for_run_released(int(parent["last_run_id"]))
        self.assertEqual(outcome["status"], "success")
        bulk.project_pending()
        self.assertEqual(bulk.get_batch(batch["id"])["counts"]["success"], 1)
        counts = bulk_adapters_scenario.actual_completion_child_and_continuation_stay_in_same_round_database_30()
        self.assertEqual(counts, {"targets": 1, "runs": 3})

    def test_batch_concurrency_is_enforced_by_real_permits(self):
        from config.concurrency import policy_values
        from core.operations import concurrency
        from core.storage.operations import bulk
        batch = self.batch(count=2)
        with facts.scope_1():
            facts.batch_concurrency_is_enforced_by_real_permits_facts_17(batch)
        bulk.process_batch(batch["id"], adapters.submit_chunk)
        run_ids = bulk_adapters_scenario.batch_concurrency_is_enforced_by_real_permits_database_7()
        policy = policy_values({})
        policy.update(GLOBAL_TASK_WORKERS=3, ACCOUNT_PLAN_CHECK_WORKERS=3)
        fixture = install_native_settlement_fixture(self)
        with patch.object(concurrency_policy, "_policy", return_value=(policy, 12, False)):
            first = task_gateway.admit_operation_run(store.get_run(run_ids[0]))
            self.assertTrue(first.admitted)
            try:
                second = task_gateway.admit_operation_run(store.get_run(run_ids[1]))
                self.assertFalse(second.admitted)
                self.assertIn("batch_capacity", second.blocked_by)
                self.assertEqual(store.get_run(run_ids[1])["status"], "queued")
            finally:
                task_gateway.rollback_admission(first.context, reason="fixture_capacity_probe_complete")
                fixture.wait_for_execution_released(first.context)
