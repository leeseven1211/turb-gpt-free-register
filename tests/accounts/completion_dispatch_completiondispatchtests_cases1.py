from unittest.mock import patch
from core.operations import task_gateway
from core.storage.operations import store as operation
from webui import runtime
from tests.storage_support import account_record_fixtures
from tests.storage_support import completion_dispatch_completiondispatchtests_cases1_observations1
from tests.storage_support import completion_dispatch_completiondispatchtests_cases1_nested_observations1




class CompletionDispatchTestsCases1:
    def test_native_setup_passes_valid_country_and_real_execution_fence(self):
        email = "country-fence@example.test"
        account_id = account_record_fixtures.create_account({
            "email": email, "access_token": "synthetic-at", "plan_check_status": "success",
        })
        task_gateway.register_operation_handler(
            "account_setup_retry", runtime._handle_native_account_setup,
            source_systems=("webui_runtime",), config_allowlist=runtime._RUNTIME_CONFIG_ALLOWLIST,
        )
        for country, expected in (("JP", True), ("invalid", False)):
            with self.subTest(country=country):
                queued = task_gateway.submit_durable_operation(
                    task_type="account_setup_retry", account_id=account_id, email=email,
                    source_system="webui_runtime", source_id=f"country-fence:{country}",
                    data={"steps": ["plan_check"], "proxy_country_override": country},
                    config_snapshot={}, config_allowlist=tuple(runtime._RUNTIME_CONFIG_ALLOWLIST), dispatch=False,
                )
                self.setup_worker.reset_mock()
                self.setup_worker.return_value = {"ok": True, "status": "success"}
                task_gateway._execute_operation_handler("account_setup_retry", int(queued["run_id"]))
                if expected:
                    options = self.setup_worker.call_args.kwargs
                    self.assertEqual("JP", options["proxy_country_override"])
                    fence = options["execution_fence"]
                    self.assertEqual(int(queued["run_id"]), fence["run_id"])
                    self.assertTrue(fence["execution_id"])
                    self.assertTrue(fence["lease_token"])
                else:
                    self.setup_worker.assert_not_called()

    def test_persisted_password_change_recovers_reset_intent_without_changing_setup(self):
        for task_type, completion_auth, expected_reset in (
            ("password_change", False, True),
            ("password_setup", False, False),
            ("account_setup_retry", True, False),
        ):
            with self.subTest(task_type=task_type):
                email = f"{task_type}@example.test"
                account_id = account_record_fixtures.create_account({
                    "email": email,
                    "access_token": "synthetic-at",
                    "extra_json": {"account_password": "synthetic-password", "account_password_state": "confirmed"},
                })
                task_gateway.register_operation_handler(
                    task_type, runtime._handle_native_account_setup,
                    source_systems=("webui_runtime",),
                    config_allowlist=runtime._RUNTIME_CONFIG_ALLOWLIST,
                )
                queued = task_gateway.submit_durable_operation(
                    task_type=task_type, account_id=account_id, email=email,
                    source_system="webui_runtime", source_id=f"reset-intent:{task_type}",
                    data={
                        "steps": ["password"],
                        "completion_auth": completion_auth,
                        "force_password_reset": expected_reset,
                    },
                    config_snapshot={}, config_allowlist=tuple(runtime._RUNTIME_CONFIG_ALLOWLIST),
                    dispatch=False,
                )
                persisted = operation.get_run(int(queued["run_id"]))
                # 真实持久化会去掉含 password 的键，改密意图仍须从任务类型恢复。
                self.assertNotIn("force_password_reset", persisted["data"])
                self.setup_worker.reset_mock()
                self.setup_worker.return_value = {"ok": True, "status": "success"}

                result = task_gateway._execute_operation_handler(task_type, int(queued["run_id"]))

                self.assertEqual("success", result["status"])
                self.assertEqual(expected_reset, self.setup_worker.call_args.kwargs["force_password_reset"])

    def test_coordinator_dispatches_setup_child_with_real_storage(self):
        email = "completion-dispatch@example.test"
        account_id = account_record_fixtures.create_account({
            "email": email,
            "access_token": "synthetic-access-token",
            "codex_status": "failed",
            "created_at": "2026-10-30T10:00:00",
            "updated_at": "2026-10-30T10:00:00",
        })
        snapshot = {
            "twofa_driver": "browser",
            "codex_driver": "browser",
            "config_snapshot_revision": 37,
        }
        queued = task_gateway.submit_durable_operation(
            task_type="account_completion",
            account_id=account_id,
            email=email,
            source_system="webui_runtime",
            source_id="completion-dispatch-parent",
            trigger="manual_account_completion",
            resource_family="completion_coordinator",
            data={"planned_steps": ["password", "twofa", "codex"]},
            config_snapshot=snapshot,
            config_allowlist=tuple(runtime._RUNTIME_CONFIG_ALLOWLIST),
            dispatch=False,
        )
        self.assertTrue(queued["accepted"])

        result = task_gateway._execute_operation_handler(
            "account_completion", int(queued["run_id"]),
        )
        self.settlement_fixture.wait_for_run_released(int(queued["run_id"]))

        self.assertEqual("partial_success", result["status"])
        parent = operation.get_run(int(queued["run_id"]))
        self.assertEqual("partial_success", parent["status"])
        self.assertEqual("completion_coordinator", parent["resource_family"])
        child_id = int(parent["result_summary"]["account_setup"]["task_id"])
        child = operation.get_task(child_id, include_events=False)
        self.assertEqual("account_setup_retry", child["task_type"])
        self.assertEqual("queued", child["status"])
        child_run = operation.get_run(int(child["last_run_id"]))
        self.assertEqual("queued", child_run["status"])
        self.assertEqual("openai_interactive", child_run["resource_family"])
        self.assertEqual(["password", "twofa"], child_run["data"]["steps"])
        self.assertTrue(child_run["data"]["completion_auth"])
        self.assertEqual(parent["data"]["config_snapshot"], child_run["data"]["config_snapshot"])
        self.assertEqual("browser", child_run["data"]["config_snapshot"]["twofa_driver"])
        self.assertEqual("browser", child_run["data"]["config_snapshot"]["codex_driver"])
        self.setup_worker.assert_not_called()
        observed_1, dependencies = completion_dispatch_completiondispatchtests_cases1_nested_observations1.coordinator_dispatches_setup_child_with_real_storage_observations_25(queued)
        self.assertEqual(0, observed_1)
        self.assertEqual(1, len(dependencies))
        child_system, child_source, status, payload = dependencies[0]
        self.assertEqual("webui_runtime", child_system)
        self.assertEqual(str(child_id), child_source)
        self.assertEqual("waiting", status)
        self.assertEqual(["codex"], payload["remaining_steps"])

        # 子任务排队期间开始注册时，实际远端操作前仍须退队等待。
        account_record_fixtures.create_registration_job({
            "job_type": "registration", "status": "running",
            "account_id": account_id, "email": email,
        })
        task_gateway.register_operation_handler(
            "account_setup_retry", runtime._handle_native_account_setup,
            source_systems=("webui_runtime",),
            config_allowlist=runtime._RUNTIME_CONFIG_ALLOWLIST,
        )
        blocked = task_gateway._execute_operation_handler("account_setup_retry", int(child["last_run_id"]))
        self.assertEqual("deferred", blocked["status"])
        self.assertEqual("queued", operation.get_run(int(child["last_run_id"]))["status"])
        self.setup_worker.assert_not_called()
        operation.finish_run(int(child["last_run_id"]), status="success", result_summary={"ok": True})
        observed_1 = completion_dispatch_completiondispatchtests_cases1_observations1.coordinator_dispatches_setup_child_with_real_storage_observations_39(queued)
        self.assertEqual('ready', observed_1)

    def test_registration_starting_during_refresh_handoff_requeues_parent(self):
        email = "completion-race@example.test"
        account_id = account_record_fixtures.create_account({"email": email, "access_token": ""})
        queued = task_gateway.submit_durable_operation(
            task_type="account_completion", account_id=account_id, email=email,
            source_system="webui_runtime", source_id="completion-refresh-race",
            trigger="manual_account_completion", resource_family="completion_coordinator",
            data={"planned_steps": ["refresh_at"]},
            config_snapshot={"refresh_at_enabled": True},
            config_allowlist=tuple(runtime._RUNTIME_CONFIG_ALLOWLIST), dispatch=False,
        )
        with patch("core.accounts.completion.active_registration_job", side_effect=[None, {"id": 836, "status": "running"}]):
            result = task_gateway._execute_operation_handler("account_completion", int(queued["run_id"]))
        self.assertEqual("deferred", result["status"])
        parent = operation.get_run(int(queued["run_id"]))
        self.assertEqual("queued", parent["status"])
        self.assertFalse((parent.get("result_summary") or {}).get("awaiting_steps"))
        observed_1 = completion_dispatch_completiondispatchtests_cases1_observations1.registration_starting_during_refresh_handoff_requeues_parent_observations_9(queued)
        self.assertEqual(0, observed_1)

    def test_native_setup_family_conflict_ignores_colliding_legacy_id_and_resumes_to_success(self):
        self._complete_setup_behind_native_blocker(legacy_collision=True)

    def test_native_setup_blocker_finishing_before_lookup_still_resumes_to_success(self):
        self._complete_setup_behind_native_blocker(finish_before="lookup")

    def test_native_setup_blocker_finishing_before_dependency_still_resumes_to_success(self):
        self._complete_setup_behind_native_blocker(finish_before="dependency")

    def test_setup_child_finishing_before_handoff_still_wakes_parent(self):
        email = "completion-fast@example.test"
        account_id = account_record_fixtures.create_account({"email": email, "access_token": "synthetic-at"})
        parent = task_gateway.submit_durable_operation(
            task_type="account_completion", account_id=account_id, email=email,
            source_system="webui_runtime", source_id="completion-fast-parent",
            resource_family="completion_coordinator", data={"planned_steps": ["twofa"]},
            config_snapshot={}, config_allowlist=tuple(runtime._RUNTIME_CONFIG_ALLOWLIST), dispatch=False,
        )
        original_submit = runtime.account_task_store.submit_durable_operation

        def fast_setup(**kwargs):
            child = original_submit(**kwargs)
            operation.finish_run(int(child["run_id"]), status="success", result_summary={"ok": True})
            return child

        with patch.object(runtime.account_task_store, "submit_durable_operation", side_effect=fast_setup):
            result = task_gateway._execute_operation_handler("account_completion", int(parent["run_id"]))
            self.settlement_fixture.wait_for_run_released(int(parent["run_id"]))
        self.assertEqual("partial_success", result["status"])
        observed_1 = completion_dispatch_completiondispatchtests_cases1_observations1.setup_child_finishing_before_handoff_still_wakes_parent_observations_8(parent)
        self.assertEqual('ready', observed_1)
