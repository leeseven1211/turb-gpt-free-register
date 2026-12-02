"""独立协议入口的持久意图、执行互斥与凭据恢复契约。"""
from unittest.mock import patch
import errno
import socket

from core.registration import service as service
from core.operations import concurrency
from core.registration import admission
from core.registration.standalone import run_protocol_in_context
from core.storage import registration
from core.storage.registration import standalone as registration_standalone
from tests.support_pg import PostgresTestCase
from tests.support_runtime import standalone_owner_fixture


class ProtocolStandaloneTests(PostgresTestCase):
    def test_cli_resume_with_token_queues_the_shared_password_completion(self):
        from core import account_task_store
        from core.storage.operations import store
        from core.operations import task_gateway
        from core.registration.standalone import run_registration_in_context

        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        self.enterContext(patch.object(task_gateway, "notify_dispatch"))
        account_task_store.init()
        store.reset_ready()
        store.init()

        def disconnected(**kwargs):
            self._save_password()
            raise TimeoutError("合成注册提交后网络中断")

        kwargs = {"email": self.email, "registration_options": {"password_enabled": True}}
        with self.assertRaises(TimeoutError):
            run_registration_in_context(disconnected, kwargs, driver_name="protocol_oss_2")

        def resumed(**kwargs):
            account_id = service.persist_registration_core(
                email=self.email, access_token="fixture-cli-token",
                extra={"account_password": "fixture-original-password", "account_password_state": "candidate"},
            )
            return {"success": True, "registration_success": True, "core_persisted": True,
                    "postprocess_success": False, "partial_success": True, "account_id": account_id,
                    "email": self.email, "access_token": "fixture-cli-token",
                    "cause_code": "registration_password_unconfirmed", "error": "原密码尚未确认生效"}

        result = run_registration_in_context(resumed, kwargs, driver_name="protocol_oss_2")
        self.assertTrue(result["completion_handoff"]["accepted"])
        task = store.get_task(result["completion_handoff"]["task_id"], include_events=False)
        self.assertEqual("password_setup", task["task_type"])
        self.assertEqual(["password"], task["runs"][-1]["data"]["steps"])
        self.assertEqual("queued", task["status"])

    def test_protocol2_unknown_write_can_resume_same_attempt_with_original_password(self):
        from core.registration.standalone import run_registration_in_context

        seen = []

        def disconnected(**kwargs):
            seen.append(self._save_password())
            raise TimeoutError("协议2合成无响应")

        kwargs = {"email": self.email, "name": "测试姓名", "email_source": "icloud_hide"}
        with self.assertRaises(TimeoutError):
            run_registration_in_context(disconnected, kwargs, driver_name="protocol_oss_2")
        first = seen[0]
        self.assertEqual(registration.get_attempt(first["attempt_id"])["driver"], "protocol_oss_2")
        self.assertEqual(registration.get_run(first["run_id"])["status"], "request_unknown")
        self.assertEqual(registration.get_run(first["run_id"])["action_type"], "registration")

        def resume(**restored):
            from core.registration.protocol_oss_2.runtime import _registration_intent_from_facts

            facts = service.registration_fact_context()
            run = registration.get_run(facts["run_id"])
            self.assertEqual(run["action_type"], "registration_resume")
            self.assertEqual(run["run_no"], 2)
            self.assertEqual(_registration_intent_from_facts(facts), "resume")
            self.assertEqual(restored["existing_password"], "fixture-original-password")
            self.assertEqual(restored["email_source"], "icloud_hide")
            self.assertEqual(service.registration_fact_context()["attempt_id"], first["attempt_id"])
            return {"status": "request_unknown", "registration_success": False}

        run_registration_in_context(resume, kwargs, driver_name="protocol_oss_2")
        self.assertEqual(len(registration.list_runs(first["attempt_id"])), 2)

    def setUp(self):
        super().setUp()
        self.enterContext(standalone_owner_fixture())
        self.email = f"standalone-{self._testMethodName}@example.test"
        self.original = service.registration_fact_context()
        for key in self.original:
            setattr(service._THREAD_CTX, key, None)
        self.addCleanup(self._restore_context)

    def _restore_context(self):
        for key, value in self.original.items():
            setattr(service._THREAD_CTX, key, value)

    def _save_password(self, state="started"):
        facts = service.registration_fact_context()
        registration.save_password_checkpoint(
            facts["attempt_id"], email=self.email, password="fixture-original-password",
            state=state, run_id=facts["run_id"], execution_id=facts["execution_id"],
        )
        return facts

    def test_protocol2_preauth_failure_retries_password_registration_in_same_attempt(self):
        """尚未提交密码的网络失败不应让下一次执行跳过前置密码。"""
        seen = []

        def preauth_failed(**kwargs):
            facts = service.registration_fact_context()
            seen.append(facts)
            self.assertEqual(registration.get_run(facts["run_id"])["action_type"], "registration")
            raise TimeoutError("合成预认证网络失败")

        with self.assertRaises(TimeoutError):
            run_protocol_in_context(preauth_failed, {"email": self.email})
        first = seen[0]
        attempt = registration.get_attempt(first["attempt_id"])
        self.assertEqual(attempt["checkpoint"], "auth_started")
        self.assertEqual(attempt["remote_identity_state"], "not_started")
        self.assertEqual(attempt["remote_account_state"], "not_started")
        self.assertFalse(registration.get_private_resume_context(first["attempt_id"], email=self.email))

        def retry(**kwargs):
            from core.registration.protocol_oss_2.runtime import _registration_intent_from_facts

            facts = service.registration_fact_context()
            run = registration.get_run(facts["run_id"])
            self.assertEqual(facts["attempt_id"], first["attempt_id"])
            self.assertEqual(run["run_no"], 2)
            self.assertEqual(run["action_type"], "registration")
            self.assertEqual(_registration_intent_from_facts(facts), "signup")
            self.assertNotIn("existing_password", kwargs)
            return {"status": "failed", "registration_success": False}

        run_protocol_in_context(retry, {"email": self.email})
        self.assertEqual(len(registration.list_runs(first["attempt_id"])), 2)

    def test_exception_after_submission_keeps_same_attempt_and_original_password(self):
        seen = []

        def disconnected(**kwargs):
            seen.append(self._save_password())
            raise TimeoutError("合成提交无响应")

        with self.assertRaises(TimeoutError):
            run_protocol_in_context(disconnected, {"email": self.email, "name": "Fixture"})
        first = seen[0]
        self.assertEqual(registration.get_run(first["run_id"])["status"], "request_unknown")
        self.assertTrue(all(value is None for value in service.registration_fact_context().values()))

        def resume(**kwargs):
            self.assertEqual(kwargs["existing_password"], "fixture-original-password")
            self.assertEqual(service.registration_fact_context()["attempt_id"], first["attempt_id"])
            return {"status": "request_unknown", "registration_success": False}

        run_protocol_in_context(resume, {"email": self.email, "name": "Fixture"})
        self.assertEqual(len(registration.list_runs(first["attempt_id"])), 2)
        self.assertNotIn("private_context", registration.get_attempt(first["attempt_id"]))

    def test_prepared_password_is_reused_without_claiming_remote_confirmation(self):
        def prepare(**kwargs):
            self._save_password("prepared")
            raise RuntimeError("合成提交前中断")

        with self.assertRaises(RuntimeError):
            run_protocol_in_context(prepare, {"email": self.email})
        attempt = registration_standalone.prepare_attempt(self.email)
        self.assertIsNone(attempt.get("account_id"))
        self.assertEqual(registration.list_runs(attempt["id"])[0]["status"], "interrupted")
        self.assertEqual(attempt["checkpoint"], "auth_started")
        self.assertEqual(attempt["remote_identity_state"], "not_started")
        self.assertEqual(attempt["remote_account_state"], "not_started")

        def resume(**kwargs):
            from core.registration.protocol_oss_2.runtime import _registration_intent_from_facts

            facts = service.registration_fact_context()
            run = registration.get_run(facts["run_id"])
            self.assertEqual(facts["attempt_id"], attempt["id"])
            self.assertEqual(run["action_type"], "registration")
            self.assertEqual(run["run_no"], 2)
            self.assertEqual(_registration_intent_from_facts(facts), "signup")
            self.assertEqual(kwargs["existing_password"], "fixture-original-password")
            return {"status": "failed", "registration_success": False}

        run_protocol_in_context(resume, {"email": self.email})
        self.assertEqual(registration.list_runs(attempt["id"])[0]["status"], "failed")

    def test_active_run_cannot_be_stolen(self):
        attempt = registration_standalone.prepare_attempt(self.email)
        run = registration.start_run(attempt["id"], execution_id="other-execution", initial_status="running")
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

    def test_cli_resume_without_source_reuses_attempt_source(self):
        registration_standalone.prepare_attempt(
            self.email, email_source="remail", entrypoint="protocol_cli", driver="protocol",
        )

        seen_sources = []

        def driver(**kwargs):
            seen_sources.append(kwargs.get("email_source"))
            return {"registration_success": False, "status": "failed"}

        run_protocol_in_context(driver, {"email": self.email, "name": "Fixture", "email_source": None})
        self.assertEqual(seen_sources, ["remail"])

    def test_existing_complete_context_does_not_create_another_attempt(self):
        context = admission.try_admit_cli(batch_id="parent-context", index=1, batch_workers=1, driver="protocol_oss_2").context
        self.assertIsNotNone(context)
        self.addCleanup(concurrency.release_execution, context)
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

    def test_roxy_preauth_retry_preserves_existing_resume_action(self):
        """proto2 的预认证重试分支不能改变 Roxy 的原判断。"""
        from core.registration.standalone import run_registration_in_context

        seen = []

        def fail_before_submission(**kwargs):
            facts = service.registration_fact_context()
            seen.append(facts)
            self.assertEqual(registration.get_run(facts["run_id"])["action_type"], "registration")
            raise TimeoutError("合成 Roxy 预认证失败")

        with self.assertRaises(TimeoutError):
            run_registration_in_context(
                fail_before_submission, {"email": self.email}, entrypoint="roxy_cli", driver_name="roxy",
            )
        first = seen[0]

        def retry(**kwargs):
            facts = service.registration_fact_context()
            run = registration.get_run(facts["run_id"])
            self.assertEqual(facts["attempt_id"], first["attempt_id"])
            self.assertEqual(run["run_no"], 2)
            self.assertEqual(run["action_type"], "registration_resume")
            return {"status": "failed", "registration_success": False}

        run_registration_in_context(
            retry, {"email": self.email}, entrypoint="roxy_cli", driver_name="roxy",
        )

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

    def _start_old_cli_run(self, *, state="started", host=None, pid=812345, data=None):
        attempt = registration_standalone.prepare_attempt(self.email)
        run = registration.start_run(
            attempt["id"], execution_id="old-cli", worker_pid=pid, initial_status="running",
            data=data if data is not None else {"entrypoint": "protocol_cli", "worker_host": host or socket.gethostname()},
        )
        if state:
            registration.save_password_checkpoint(
                attempt["id"], email=self.email, password="fixture-original-password", state=state,
                run_id=run["id"], execution_id="old-cli",
            )
        return attempt, run

    def test_dead_local_cli_run_recovers_only_same_attempt_and_reuses_password(self):
        attempt, run = self._start_old_cli_run()
        other = registration_standalone.prepare_attempt("other-" + self.email)
        other_run = registration.start_run(other["id"], execution_id="other-cli", worker_pid=912345, initial_status="running",
            data={"entrypoint": "protocol_cli", "worker_host": socket.gethostname()})
        def resume(**kwargs):
            self.assertEqual(kwargs["existing_password"], "fixture-original-password")
            self.assertEqual(service.registration_fact_context()["attempt_id"], attempt["id"])
            return {"registration_success": False, "request_unknown": True}
        with patch.object(registration_standalone.os, "kill", side_effect=ProcessLookupError(errno.ESRCH, "旧进程已退出")) as probe, patch.object(registration, "recover_interrupted_runs") as global_recovery:
            run_protocol_in_context(resume, {"email": self.email})
        probe.assert_called_once_with(812345, 0)
        global_recovery.assert_not_called()
        self.assertEqual(registration.get_run(run["id"])["status"], "request_unknown")
        self.assertEqual(registration.get_run(other_run["id"])["status"], "running")
        self.assertEqual(registration.get_attempt(attempt["id"])["target_status"], "request_unknown")
        self.assertEqual(len(registration.list_runs(attempt["id"])), 2)

    def test_dead_prepared_run_stays_interrupted_and_does_not_claim_submission(self):
        attempt, run = self._start_old_cli_run(state="prepared")
        with patch.object(registration_standalone.os, "kill", side_effect=ProcessLookupError(errno.ESRCH, "已退出")):
            registration_standalone.prepare_attempt(self.email)
        self.assertEqual(registration.get_run(run["id"])["status"], "interrupted")
        self.assertEqual(registration.get_attempt(attempt["id"])["remote_account_state"], "not_started")

    def test_live_pid_or_permission_denied_does_not_allow_takeover(self):
        _, run = self._start_old_cli_run()
        for error in (None, PermissionError(errno.EPERM, "无法确认 PID")):
            with self.subTest(error=type(error).__name__), patch.object(registration_standalone.os, "kill", side_effect=error), self.assertRaisesRegex(RuntimeError, "活动执行"):
                run_protocol_in_context(lambda **kwargs: self.fail("不应抢占驱动"), {"email": self.email})
        self.assertEqual(registration.get_run(run["id"])["status"], "running")

    def test_foreign_host_or_legacy_owner_is_never_recovered_by_local_pid(self):
        _, run = self._start_old_cli_run(host="foreign-worker-host")
        with patch.object(registration_standalone.os, "kill") as probe, self.assertRaisesRegex(RuntimeError, "活动执行"):
            run_protocol_in_context(lambda **kwargs: self.fail("不应抢占驱动"), {"email": self.email})
        probe.assert_not_called()
        self.assertEqual(registration.get_run(run["id"])["status"], "running")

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

    def test_stop_after_submission_keeps_original_password_and_unknown_run(self):
        seen = []
        def stopped(**kwargs):
            seen.append(self._save_password())
            raise service.StopRequested("合成用户停止")
        with self.assertRaises(service.StopRequested):
            run_protocol_in_context(stopped, {"email": self.email})
        self.assertEqual(registration.get_run(seen[0]["run_id"])["status"], "request_unknown")
        self.assertEqual(registration.get_private_resume_context(seen[0]["attempt_id"], email=self.email)["password"], "fixture-original-password")
        self.assertTrue(all(value is None for value in service.registration_fact_context().values()))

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

    def test_dead_cli_with_saved_core_closes_run_and_never_repeats_driver(self):
        attempt, run = self._start_old_cli_run()
        registration.persist_core_account(
            attempt["id"], access_token="fixture-access-token", account={"email": self.email},
            run_id=run["id"], execution_id="old-cli",
        )
        with patch.object(registration_standalone.os, "kill", side_effect=ProcessLookupError(errno.ESRCH, "已退出")), self.assertRaisesRegex(RuntimeError, "核心账号已保存"):
            run_protocol_in_context(lambda **kwargs: self.fail("已有核心账号不能再次注册"), {"email": self.email})
        self.assertEqual(registration.get_run(run["id"])["status"], "partial_success")
        self.assertTrue(registration.get_run(run["id"])["result_summary"]["registration_success"])
        self.assertEqual(len(registration.list_runs(attempt["id"])), 1)
        self.assertEqual(registration.get_attempt(attempt["id"])["local_account_state"], "persisted")

    def test_stop_after_core_saved_keeps_partial_success(self):
        seen = []
        def stop_postprocess(**kwargs):
            facts = self._save_password("confirmed")
            seen.append(facts)
            registration.persist_core_account(
                facts["attempt_id"], access_token="fixture-access-token", account={"email": self.email},
                run_id=facts["run_id"], execution_id=facts["execution_id"],
            )
            raise service.StopRequested("合成后处理停止")
        with self.assertRaises(service.StopRequested):
            run_protocol_in_context(stop_postprocess, {"email": self.email})
        self.assertEqual(registration.get_run(seen[0]["run_id"])["status"], "partial_success")
        self.assertTrue(registration.get_run(seen[0]["run_id"])["result_summary"]["registration_success"])
        self.assertEqual(registration.get_attempt(seen[0]["attempt_id"])["local_account_state"], "persisted")

    def test_reported_partial_without_core_does_not_claim_registration_success(self):
        run_protocol_in_context(lambda **kwargs: {"status": "partial_success", "registration_success": False}, {"email": self.email})
        attempt = registration_standalone.prepare_attempt(self.email)
        self.assertFalse(registration.list_runs(attempt["id"])[0]["result_summary"]["registration_success"])

    def test_unpersisted_core_overrides_success_claims_in_cli_result(self):
        run_protocol_in_context(lambda **kwargs: {
            "success": True, "registration_success": True,
            "status": "partial_success",
            "postprocess_success": True, "core_persisted": False,
            "account_id": 44, "access_token": "memory-only-token",
        }, {"email": self.email})
        attempt = registration_standalone.prepare_attempt(self.email)
        run = registration.list_runs(attempt["id"])[0]
        self.assertEqual(run["status"], "failed")
        self.assertFalse(run["result_summary"]["registration_success"])
        self.assertFalse(run["result_summary"]["postprocess_success"])

    def test_saved_core_reports_partial_success_after_driver_error(self):
        seen = []
        def fail_postprocess(**kwargs):
            facts = service.registration_fact_context()
            seen.append(facts)
            persisted = registration.persist_core_account(
                facts["attempt_id"], access_token="fixture-access-token",
                account={"email": self.email}, run_id=facts["run_id"],
                execution_id=facts["execution_id"],
            )
            return {"success": False, "core_persisted": True,
                    "account_id": persisted["account_id"], "error": "离线后处理故障"}

        run_protocol_in_context(fail_postprocess, {"email": self.email})
        run = registration.get_run(seen[0]["run_id"])
        self.assertEqual(run["status"], "partial_success")
        self.assertTrue(run["result_summary"]["registration_success"])
