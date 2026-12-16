"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from unittest.mock import patch
from core.bulk_operations import catalog, results
from core.operations import concurrency_policy, task_gateway


class BulkResultTestsPart1:
    def test_active_query_has_no_failure_or_country_result(self):
        for status in ("queued", "running", "waiting", "pending_submit", "waiting_account"):
            with self.subTest(status=status):
                value = results.project_one({"run": {"status": status}}, operation_key="plan_check")
                self.assertEqual(value["result"]["query_outcome"], "pending")
                self.assertEqual(value["contribution"]["dimensions"], {})

    def test_success_requires_current_operation_confirmation(self):
        for key in catalog.BATCH_OPERATIONS:
            with self.subTest(key=key):
                value = results.project_one({"run": {"status": "success"}}, operation_key=key)
                self.assertEqual(value["state"], "failed")
                self.assertTrue(value["reason"]["code"].endswith("missing"))

    def test_setup_receipt_list_is_confirmed_without_guessing_change_kind(self):
        value = results.project_one({"run": {"status": "success", "result_summary": {
            "setup_step_receipts": [{"step": "password", "ok": True, "receipt_state": "confirmed"}]}}},
            operation_key="password_setup")
        self.assertEqual(value["state"], "success")
        self.assertEqual(value["result"]["confirmation"], "confirmed")
        self.assertEqual(value["result"]["change_kind"], "not_recorded")

    def test_old_completed_dependency_does_not_finish_new_parent_handoff(self):
        value = results.project_one({"run": {"id": 20, "status": "partial_success", "result_summary": {
            "awaiting_steps": ["codex"]}}, "dependencies": [{"parent_run_id": 10, "status": "completed"}]},
            operation_key="account_completion")
        self.assertEqual(value["state"], "waiting")

    def test_completion_catalog_freezes_child_execution_from_one_revision(self):
        snapshot = {"revision": 42, "values": {"ACCOUNT_COMPLETION_PASSWORD_ENABLED": True,
            "ACCOUNT_COMPLETION_PLAN_CHECK_ENABLED": True, "ACCOUNT_COMPLETION_2FA_ENABLED": True,
            "ACCOUNT_COMPLETION_CODEX_ENABLED": True, "ACCOUNT_COMPLETION_REFRESH_AT_ENABLED": True,
            "ACCOUNT_CODEX_DRIVER": "protocol", "CODEX_OAUTH_DRIVER": "protocol",
            "ACCOUNT_AT_REFRESH_DRIVER": "protocol", "PLAN_CHECK_COUNTRIES": ["JP"],
            "PLAN_CHECK_TIMEOUT": 17}}
        with patch("config.schema.non_sensitive_snapshot", return_value=snapshot):
            captured = catalog.capture_settings("account_completion")
        children = captured["config_snapshot"]["child_execution"]
        self.assertEqual(captured["config_revision"], "42")
        self.assertEqual(children["plan_check"]["countries"], ["JP"])
        self.assertEqual(children["plan_check"]["plan_check_timeout"], 17)
        self.assertEqual(children["refresh_at"]["config_snapshot_revision"], 42)
        self.assertEqual(children["codex"]["config_snapshot_revision"], 42)

    def test_managed_batch_scope_reads_limit_inside_policy_connection(self):
        from types import SimpleNamespace
        from unittest.mock import Mock, sentinel
        from config.concurrency import policy_values
        from core.operations import concurrency

        events = []

        def managed_limit(run_id):
            self.assertEqual(9, run_id)
            events.append("managed_limit")
            return {"batch_id": 70, "desired_workers": 1}

        work = SimpleNamespace(managed_batch_limit=Mock(side_effect=managed_limit))

        def read_policy(current):
            self.assertIs(work, current)
            events.append("policy")
            return policy_values({}), 12, False

        args = task_gateway._operation_admission_arguments({"id": 9, "task_type": "plan_check", "account_id": 2,
            "batch_id": 70, "resource_family": "openai_interactive", "data": {"bulk_target_round_id": 6}})
        self.assertTrue(callable(args["extra_scopes"]))
        provider = concurrency._scope_policy(concurrency.resolve_admission_class("plan_check"),
                                            extra_scopes=args["extra_scopes"])
        work.managed_batch_limit.assert_not_called()
        with (patch("core.storage.operations.admission_work.admission_work", return_value=work) as adapt,
              patch.object(concurrency_policy, "_policy", side_effect=read_policy) as policy):
            scopes, revision, blockers = provider(sentinel.policy_connection)
        adapt.assert_called_once_with(sentinel.policy_connection)
        policy.assert_called_once_with(work)
        work.managed_batch_limit.assert_called_once_with(9)
        self.assertEqual(["policy", "managed_limit"], events)
        self.assertEqual(12, revision)
        self.assertEqual([], blockers)
        self.assertIn({"kind": "account", "key": "2:openai_interactive", "limit": 1}, scopes)
        self.assertIn({"kind": "batch", "key": "operation:70", "limit": 1}, scopes)

    def test_parameters_reject_silent_overrides_and_bool(self):
        for value in (True, -841, 841, "-480"):
            with self.assertRaises(catalog.ParameterError):
                catalog.normalize_parameters("plan_check", {"timezone_offset_min": value})
        with self.assertRaises(catalog.ParameterError):
            catalog.normalize_parameters("plan_check", {"countries": ["RAND"]})
        self.assertEqual(catalog.normalize_parameters("plan_check"), {})

    def test_failed_query_does_not_count_previous_no_offer(self):
        value = results.project_one({"run": {"status": "failed", "result_summary": {"ok": True, "plus_promo_kind": "none", "current_plan_type": "free"}}}, operation_key="plan_check")
        self.assertFalse(value["result"]["confirmed_no_offer"])
        self.assertEqual(value["result"]["plus_offer_kind"], "unknown")

    def test_partial_parent_waits_for_dependency(self):
        value = results.project_one({"run": {"status": "partial_success"}, "dependencies": [{"status": "ready"}]}, operation_key="account_completion")
        self.assertEqual(value["state"], "waiting")
        self.assertFalse(value["terminal"])

    def test_unmapped_status_is_explicit_contract_error(self):
        value = results.project_one({"run": {"status": "future_status"}}, operation_key="password_setup")
        self.assertEqual(value["reason"]["code"], "adapter_status_unmapped")
        self.assertTrue(value["actions"]["retry"]["available"])
