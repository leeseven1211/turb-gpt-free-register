"""独立注册的执行互斥、驱动身份与运行上下文。"""

from unittest.mock import patch

from core.operations import concurrency
from core.registration import admission, service
from core.registration.standalone import run_protocol_in_context
from core.storage import registration
from core.storage.registration import standalone as registration_standalone
from tests.registration.support_protocol_standalone import ProtocolStandaloneCase


class ProtocolStandaloneTests(ProtocolStandaloneCase):
    def test_active_run_cannot_be_stolen(self):
        attempt = registration_standalone.prepare_attempt(self.email)
        run = registration.start_run(attempt["id"], execution_id="other-execution", initial_status="running")
        self.legacy_release_fixture.expect_active_run_conflict(run)
        with self.assertRaisesRegex(RuntimeError, "活动执行"):
            run_protocol_in_context(lambda **kwargs: self.fail("不应调用驱动"), {"email": self.email})
        self.assertEqual(registration.get_run(run["id"])["status"], "running")

    def test_existing_web_task_chain_is_not_replaced_by_cli(self):
        original = registration.create_attempt(self.email, driver="protocol")
        with self.assertRaisesRegex(RuntimeError, "原任务"):
            run_protocol_in_context(lambda **kwargs: self.fail("不应调用驱动"), {"email": self.email})
        self.assertEqual(registration.list_runs(original["id"]), [])

    def test_existing_cli_attempt_rejects_source_or_driver_switch(self):
        registration_standalone.prepare_attempt(
            self.email, email_source="outlook", entrypoint="protocol_cli", driver="protocol",
        )
        with self.assertRaisesRegex(RuntimeError, "邮箱来源不一致"):
            registration_standalone.prepare_attempt(
                self.email, email_source="remail", entrypoint="protocol_cli", driver="protocol",
            )
        with self.assertRaisesRegex(RuntimeError, "驱动不一致"):
            registration_standalone.prepare_attempt(
                self.email, email_source="outlook", entrypoint="protocol_cli", driver="roxy",
            )

    def test_existing_complete_context_does_not_create_another_attempt(self):
        context = admission.try_admit_cli(batch_id="parent-context", index=1, batch_workers=1, driver="protocol_oss_2").context
        self.assertIsNotNone(context)
        for key, value in {"attempt_id": 11, "run_id": 12, "execution_id": context.execution_id, "job_id": 13}.items():
            setattr(service._THREAD_CTX, key, value)
        expected = {"registration_success": True}
        with concurrency.execution_scope(context), patch.object(registration_standalone, "prepare_attempt") as prepare:
            self.assertIs(run_protocol_in_context(lambda **kwargs: expected, {"email": self.email}), expected)
        prepare.assert_not_called()

    def test_complete_legacy_facts_without_a_valid_permit_cannot_bypass_admission(self):
        for key, value in {"attempt_id": 11, "run_id": 12, "execution_id": "expired", "job_id": 13}.items():
            setattr(service._THREAD_CTX, key, value)
        with self.assertRaisesRegex(RuntimeError, "有效的并发许可"):
            run_protocol_in_context(lambda **_kwargs: self.fail("不应绕过共享许可"), {"email": self.email})

    def test_roxy_cli_without_context_persists_driver_identity_and_unknown_run(self):
        from core.registration import dispatcher
        seen = {}

        def roxy(**kwargs):
            facts = service.registration_fact_context()
            seen.update(facts)
            registration.advance_checkpoint(
                facts["attempt_id"], "password_request_started",
                run_id=facts["run_id"], execution_id=facts["execution_id"],
            )
            return {
                "success": False,
                "registration_success": False,
                "request_unknown": True,
                "error_code": "request_unknown",
                "cause_code": "otp_network_name_not_resolved",
                "error": "Roxy 提交结果待核验",
            }

        with patch.object(dispatcher._roxy_cfg, "REGISTRATION_DRIVER", "roxy"), patch(
            "core.registration.roxy.run_roxy_registration", side_effect=roxy,
        ):
            result = dispatcher.run_registration(
                email=self.email, name="Fixture", birthday="1990-01-01",
            )

        self.assertTrue(result["request_unknown"])
        self.assertIsNotNone(seen["attempt_id"])
        self.assertIsNotNone(seen["run_id"])
        self.assertTrue(seen["execution_id"])
        attempt = registration_standalone.prepare_attempt(
            self.email, entrypoint="roxy_cli", driver="roxy",
        )
        self.assertEqual(attempt["driver"], "roxy")
        self.assertEqual(attempt["data"]["entrypoint"], "roxy_cli")
        runs = registration.list_runs(attempt["id"])
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]["status"], "request_unknown")
        self.assertEqual(runs[0]["error_code"], "request_unknown")
        self.assertIsNone(runs[0]["job_id"])
        diagnostic = runs[0]["data"]["standalone_diagnostic"]
        self.assertEqual("otp_network_name_not_resolved", diagnostic["primary"]["reason_code"])
        self.assertEqual(str(seen["attempt_id"]), diagnostic["scope"]["attempt_id"])
        self.assertEqual(seen["execution_id"], diagnostic["scope"]["execution_id"])
        self.assertIsNone(diagnostic["scope"]["run_id"])
        self.assertEqual("roxy", runs[0]["result_summary"]["registration_diagnostic_source"]["driver"])
        self.assertEqual("Roxy 提交结果待核验", result["error"])
        self.assertEqual(
            registration.get_attempt(attempt["id"])["remote_identity_state"],
            "request_unknown",
        )

    def test_rust_cli_persists_named_source_without_operation_run(self):
        from core.registration.standalone import run_registration_in_context

        result = {"success": False, "cause_code": "sentinel_rs_email_source_unsupported",
                  "error_code": "registration_failed", "error": "内核不支持合成邮箱来源"}
        seen = []

        def driver(**kwargs):
            seen.append(service.registration_fact_context())
            return result

        selected = run_registration_in_context(
            driver, {"email": self.email}, driver_name="sentinel_rs", entrypoint="rust_cli",
        )
        self.assertIs(result, selected)
        self.assertEqual(1, len(seen))
        facts = seen[0]
        run = registration.get_run(facts["run_id"])
        self.assertIsNone(run["job_id"])
        self.assertEqual(run["result_summary"]["registration_diagnostic_source"]["driver"], "sentinel_rs")
        self.assertEqual(run["data"]["standalone_diagnostic"]["primary"]["reason_code"],
                         "sentinel_rs_email_source_unsupported")

    def test_partial_context_fails_before_driver_and_db_mutation(self):
        service._THREAD_CTX.job_id = 13
        with patch.object(registration_standalone, "prepare_attempt") as prepare, self.assertRaisesRegex(RuntimeError, "不完整"):
            run_protocol_in_context(lambda **kwargs: self.fail("不应调用驱动"), {"email": self.email})
        prepare.assert_not_called()

    def test_success_closes_run_and_blocks_second_registration(self):
        def success(**kwargs):
            facts = service.registration_fact_context()
            registration.persist_core_account(
                facts["attempt_id"], access_token="fixture-access-token",
                account={"email": self.email}, run_id=facts["run_id"], execution_id=facts["execution_id"],
            )
            return {"registration_success": True, "postprocess_success": True}

        run_protocol_in_context(success, {"email": self.email})
        with self.assertRaisesRegex(RuntimeError, "核心账号已保存"):
            run_protocol_in_context(success, {"email": self.email})

    def test_cli_native_run_traffic_scope_is_created_and_reset(self):
        from core.network import protocol_traffic
        from core.operations import run_log as task_run_log
        before = task_run_log.current_context()
        outer_traffic = protocol_traffic._CORRELATION.get()
        def inspect_scope(**kwargs):
            facts = service.registration_fact_context()
            capture = protocol_traffic.ProtocolTrafficCapture.for_current_context()
            self.assertIsNotNone(capture)
            self.assertEqual(capture.correlation["registration_attempt_id"], facts["attempt_id"])
            self.assertEqual(capture.correlation["registration_run_id"], facts["run_id"])
            self.assertNotIn("operation_run_id", capture.correlation)
            self.assertNotIn("operation_task_id", capture.correlation)
            self.assertEqual(task_run_log.current_context()["stage"], "registration")
            return {"registration_success": False}
        with task_run_log.stage_context("legacy", task_id=911, run_id=922), protocol_traffic.correlation_context(operation_task_id=911, operation_run_id=922, purpose="legacy"):
            previous_log = task_run_log.current_context()
            previous_traffic = dict(protocol_traffic._CORRELATION.get())
            run_protocol_in_context(inspect_scope, {"email": self.email})
            self.assertEqual(task_run_log.current_context(), previous_log)
            self.assertEqual(protocol_traffic._CORRELATION.get(), previous_traffic)
        self.assertEqual(task_run_log.current_context(), before)
        self.assertEqual(protocol_traffic._CORRELATION.get(), outer_traffic)

    def test_finish_failure_preserves_driver_exception_and_clears_scopes(self):
        from core.network import protocol_traffic
        from core.operations import run_log as task_run_log
        original = TimeoutError("合成原始提交异常")
        def disconnected(**kwargs):
            self._save_password()
            raise original
        before = task_run_log.current_context()
        with patch.object(registration, "finish_run", side_effect=RuntimeError("合成写入失败")), self.assertRaises(TimeoutError) as raised:
            run_protocol_in_context(disconnected, {"email": self.email})
        self.assertIs(raised.exception, original)
        self.assertTrue(all(value is None for value in service.registration_fact_context().values()))
        self.assertEqual(task_run_log.current_context(), before)
        self.assertIsNone(protocol_traffic._CORRELATION.get())
