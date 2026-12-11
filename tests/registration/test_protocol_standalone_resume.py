"""独立注册恢复原凭据、任务链及终态。"""

from unittest.mock import patch

from core.registration import service
from core.registration.standalone import run_protocol_in_context
from core.storage import registration
from core.storage.registration import standalone as registration_standalone
from tests.registration.support_protocol_standalone import ProtocolStandaloneCase


class ProtocolStandaloneResumeTests(ProtocolStandaloneCase):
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
