import json
from unittest.mock import patch
from core.accounts.liveness import service as live_check_service
from core.operations import task_gateway
from core.storage.operations import store as operation
from webui import runtime
from tests.storage_support import account_record_fixtures
from tests.storage_support import completion_dispatch_completiondispatchtests_cases2_observations1
from tests.storage_support import completion_dispatch_completiondispatchtests_cases2_nested_scenario




class CompletionDispatchTestsCases2:
    def test_historical_incomplete_account_dispatches_refresh_child_with_real_storage(self):
        email = "completion-refresh@example.test"
        account_id = account_record_fixtures.create_account({
            "email": email,
            "access_token": "",
            "extra_json": json.dumps({
                "registration_checkpoint": "email_verification_pending",
                "account_password": "synthetic-password",
            }),
            "created_at": "2026-10-30T10:00:00",
            "updated_at": "2026-10-30T10:00:00",
        })
        settings = {
            "refresh_at_enabled": True,
            "password_enabled": False,
            "plan_check_enabled": True,
            "twofa_enabled": False,
            "codex_enabled": False,
        }
        snapshot = {**settings, "at_refresh_driver": "roxy"}
        queued = task_gateway.submit_durable_operation(
            task_type="account_completion",
            account_id=account_id,
            email=email,
            source_system="webui_runtime",
            source_id="completion-refresh-parent",
            trigger="manual_account_completion",
            resource_family="completion_coordinator",
            data={"planned_steps": ["refresh_at", "plan_check"]},
            config_snapshot=snapshot,
            config_allowlist=tuple(runtime._RUNTIME_CONFIG_ALLOWLIST),
            dispatch=False,
        )
        self.assertTrue(queued["accepted"])

        with (
            patch("config.account.completion_settings", return_value=settings),
            patch.object(live_check_service, "get_config_snapshot", return_value={"ACCOUNT_AT_REFRESH_DRIVER": "roxy"}),
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "_run_live_check") as remote_worker,
            patch("core.registration.service.retry_job") as registration_retry,
        ):
            result = task_gateway._execute_operation_handler(
                "account_completion", int(queued["run_id"]),
            )
            self.settlement_fixture.wait_for_run_released(int(queued["run_id"]))

        self.assertEqual("partial_success", result["status"])
        parent = operation.get_run(int(queued["run_id"]))
        self.assertEqual("partial_success", parent["status"])
        child_id = int(parent["result_summary"]["refresh_at"]["task_id"])
        child = operation.get_task(child_id, include_events=False)
        self.assertEqual("token_refresh", child["task_type"])
        self.assertEqual("queued", child["status"])
        child_run = operation.get_run(int(child["last_run_id"]))
        self.assertEqual("queued", child_run["status"])
        self.assertEqual("openai_interactive", child_run["resource_family"])
        # 用真实存储验证补全认证标记经过统一脱敏后仍保留。
        self.assertTrue(child_run["data"]["completion_auth"])
        self.assertTrue(child_run["data"]["force_refresh"])
        registration_retry.assert_not_called()
        remote_worker.assert_not_called()
        self.setup_worker.assert_not_called()

        dependencies = completion_dispatch_completiondispatchtests_cases2_nested_scenario.historical_incomplete_account_dispatches_refresh_child_with_real_storage_database_25(queued)
        self.assertEqual(1, len(dependencies))
        child_system, child_source, status, payload = dependencies[0]
        self.assertEqual("native_operations", child_system)
        self.assertEqual(str(child_id), child_source)
        self.assertEqual("waiting", status)
        self.assertEqual(["plan_check"], payload["remaining_steps"])
        account_record_fixtures.update_account(account_id, {"access_token": "synthetic-refreshed-at"})
        operation.finish_run(int(child["last_run_id"]), status="success", result_summary={"ok": True})
        observed_1 = completion_dispatch_completiondispatchtests_cases2_observations1.historical_incomplete_account_dispatches_refresh_child_with_real_storage_observations_32(queued)
        self.assertEqual('ready', observed_1)

        # 逐次消费真实依赖，刷新、配置、空计划收口形成完整的持久续接链。
        refresh_dependency = operation.list_ready_task_dependencies()[0]
        runtime._handle_ready_completion_dependency(operation.claim_task_dependency(refresh_dependency["id"]))
        resumed = operation.get_task(int(queued["task_id"]), include_events=False)
        setup_result = task_gateway._execute_operation_handler("account_completion", int(resumed["last_run_id"]))
        self.settlement_fixture.wait_for_run_released(int(resumed["last_run_id"]))
        self.assertEqual("partial_success", setup_result["status"])
        setup_id = int(operation.get_run(int(resumed["last_run_id"]))["result_summary"]["account_setup"]["task_id"])
        setup = operation.get_task(setup_id, include_events=False)
        self.assertEqual(["plan_check"], operation.get_run(int(setup["last_run_id"]))["data"]["steps"])
        account_record_fixtures.update_account(account_id, {"plan_check_status": "success"})
        operation.finish_run(int(setup["last_run_id"]), status="success", result_summary={"ok": True})
        setup_dependency = operation.list_ready_task_dependencies()[0]
        runtime._handle_ready_completion_dependency(operation.claim_task_dependency(setup_dependency["id"]))
        closing = operation.get_task(int(queued["task_id"]), include_events=False)
        finished = task_gateway._execute_operation_handler("account_completion", int(closing["last_run_id"]))
        self.assertEqual("success", finished["status"])
        final_parent = operation.get_task(int(queued["task_id"]), include_events=False)
        self.assertEqual("success", final_parent["status"])
        self.assertFalse(final_parent["result_summary"].get("awaiting_steps"))
        self.assertEqual([], operation.list_ready_task_dependencies())
