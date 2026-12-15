"""按场景拆分的回归用例；由原测试类组合并收集。"""

from __future__ import annotations
import copy
import unittest
from contextlib import ExitStack
from unittest.mock import Mock, patch
from core import db
from core.operations import task_gateway
from core.registration import service as registration_service
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import registration_retry_driver_dbfacts1


class RegistrationRetryDriverTestsCases1:
    def test_roxy_resume_overrides_only_new_child_snapshot(self):
        source, account, attempt = self._facts()
        original = copy.deepcopy(source)

        with patch("config.register.REGISTRATION_COUNTRY", "US"):
            result, create_call, executor = self._retry(source, account, attempt)

        self.assertTrue(result["ok"])
        self.assertEqual(create_call.kwargs["job_type"], "registration_resume")
        self.assertEqual(create_call.kwargs["email"], "pending@example.test")
        self.assertEqual(create_call.kwargs["account_id"], 44)
        self.assertEqual(
            create_call.kwargs["data"]["config_snapshot"],
            {
                "registration_driver": "roxy",
                "password_enabled": True,
                "password_mode": "password",
                "twofa_enabled": True,
                "proxy_country": "US",
            },
        )
        self.assertEqual(source, original)
        executor.assert_called_once()

    def test_open_source_resume_keeps_frozen_driver_and_password_mode(self):
        for driver in ("protocol_oss", "protocol_oss_2", "roxy_oss"):
            with self.subTest(driver=driver):
                source, account, attempt = self._facts()
                source["config_snapshot"] = {
                    "registration_driver": driver,
                    "password_enabled": True,
                    "password_mode": "password",
                    "twofa_enabled": True,
                }

                result, create_call, executor = self._retry(
                    source,
                    account,
                    attempt,
                    driver_choice=None,
                )

                self.assertTrue(result["ok"])
                snapshot = create_call.kwargs["data"]["config_snapshot"]
                self.assertEqual(snapshot["registration_driver"], "roxy" if driver == "roxy_oss" else "protocol_oss_2")
                self.assertTrue(snapshot["password_enabled"])
                self.assertEqual(snapshot["password_mode"], "password")
                executor.assert_called_once()

    def test_roxy_resume_rejects_non_resume_and_unverified_identity(self):
        for changed, action in (
            ({}, "codex"),
            ({}, "plan_check"),
            ({"account": {"access_token": "already-complete"}}, "registration_resume"),
            (
                {
                    "account": {
                        "extra_json": {"registration_checkpoint": "completed", "account_password": "SavedPassword!123"}
                    }
                },
                "registration_resume",
            ),
            (
                {"account": {"extra_json": {"registration_checkpoint": "email_verification_pending"}}},
                "registration_resume",
            ),
            ({"account": {"email": "different@example.test"}}, "registration_resume"),
            ({"source": {"attempt_id": None}}, "registration_resume"),
            ({"attempt": {"root_job_id": 99}}, "registration_resume"),
            ({"attempt": {"email": "different@example.test"}}, "registration_resume"),
            ({"attempt": {"checkpoint": "core_persisted"}}, "registration_resume"),
        ):
            with self.subTest(changed=changed, action=action):
                source, account, attempt = self._facts()
                source.update(changed.get("source", {}))
                account.update(changed.get("account", {}))
                attempt.update(changed.get("attempt", {}))
                result, create_call, executor = self._retry(source, account, attempt, action=action)
                self.assertFalse(result["ok"])
                self.assertEqual(result["status"], 409)
                self.assertIsNone(create_call)
                executor.assert_not_called()

    def test_roxy_registration_retry_keeps_original_identity_and_new_snapshot_only(self):
        source, _account, attempt = self._facts()
        source["account_id"] = None
        source["config_snapshot"]["registration_driver"] = "protocol_oss_2"
        original = copy.deepcopy(source)

        result, create_call, executor = self._retry(
            source,
            None,
            attempt,
            action="registration",
            debug_enabled=True,
        )

        self.assertTrue(result["ok"], result)
        self.assertEqual(create_call.args, (21,))
        self.assertEqual(create_call.kwargs["job_type"], "registration")
        self.assertEqual(create_call.kwargs["email"], "pending@example.test")
        self.assertEqual(create_call.kwargs["email_source"], "icloud_hide")
        self.assertIsNone(create_call.kwargs["account_id"])
        self.assertEqual(create_call.kwargs["data"]["config_snapshot"]["registration_driver"], "roxy")
        self.assertEqual(source, original)
        self.assertIs(result["job"]["debug_enabled"], True)
        executor.assert_called_once_with(22, account_task_id=None)

    def test_roxy_setup_retry_uses_native_run_and_keeps_original_snapshot(self):
        source, account, attempt = self._facts()
        account["access_token"] = "unit-existing-token"
        source["config_snapshot"].update(registration_driver="protocol_oss_2", twofa_driver="protocol")
        original = copy.deepcopy(source)
        result, call, executor = self._retry(source, account, attempt, action="twofa", debug_enabled=True)
        self.assertTrue(result["ok"], result)
        self.assertEqual(call.kwargs["task_type"], "account_setup_retry")
        self.assertEqual(call.kwargs["config_snapshot"]["password_driver"], "roxy")
        self.assertEqual(call.kwargs["config_snapshot"]["twofa_driver"], "browser")
        self.assertIs(result["debug_enabled"], False)
        self.assertTrue(result["debug_warning"])
        self.assertEqual(call.kwargs["account_id"], 44)
        self.assertEqual(result["operation_task_id"], 81)
        self.assertEqual(source, original)
        executor.assert_not_called()

    def test_proto2_setup_retry_does_not_require_browser_or_legacy_worker(self):
        source, account, attempt = self._facts()
        account["access_token"] = "unit-existing-token"
        source["config_snapshot"].update(registration_driver="protocol_oss_2", twofa_driver="protocol")
        with (
            patch("config.deployment.browser_enabled", return_value=False),
            patch(
                "config.account.ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED",
                False,
            ),
        ):
            result, call, executor = self._retry(source, account, attempt, action="twofa", driver_choice=None)
        self.assertTrue(result["ok"], result)
        self.assertEqual(call.kwargs["config_snapshot"]["password_driver"], "protocol")
        self.assertEqual(call.kwargs["config_snapshot"]["twofa_driver"], "protocol")
        self.assertIn("password", call.kwargs["data"]["required_steps"])
        executor.assert_not_called()

    def test_roxy_resume_does_not_reuse_active_protocol_child(self):
        source, account, attempt = self._facts()
        active = {
            "id": 22,
            "status": "pending",
            "job_type": "registration_resume",
            "data": {"config_snapshot": {"registration_driver": "protocol"}},
        }

        result, create_call, executor = self._retry(source, account, attempt, child=active)

        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], 409)
        self.assertIsNotNone(create_call)
        executor.assert_not_called()

    def test_roxy_resume_reuses_active_same_driver_without_resubmission(self):
        source, account, attempt = self._facts()
        active = {
            "id": 22,
            "status": "running",
            "job_type": "registration_resume",
            "config_snapshot": {"registration_driver": "roxy"},
        }
        result, _, executor = self._retry(source, account, attempt, child=active)
        self.assertTrue(result["ok"])
        self.assertTrue(result["reused"])
        self.assertEqual(result["job"]["id"], 22)
        executor.assert_not_called()

    def test_single_job_retry_api_passes_roxy_choice(self):
        client = create_app(auth_code="test-auth").test_client()
        with patch("webui.routes.job_routes.mutations.svc.retry_job", return_value={"ok": True, "created": True}) as retry:
            response = client.post(
                "/api/jobs/21/retry",
                json={"registration_driver": "roxy", "workers": 2},
                headers={"X-Auth-Code": "test-auth"},
            )

        self.assertEqual(response.status_code, 200)
        retry.assert_called_once_with(21, workers=2, registration_driver="roxy")

    def test_single_job_retry_api_rejects_unknown_driver(self):
        client = create_app(auth_code="test-auth").test_client()
        with patch("webui.routes.job_routes.mutations.svc.retry_job") as retry:
            response = client.post(
                "/api/jobs/21/retry",
                json={"registration_driver": "unknown"},
                headers={"X-Auth-Code": "test-auth"},
            )

        self.assertEqual(response.status_code, 400)
        retry.assert_not_called()

    def test_single_retry_can_enable_capture_without_changing_source(self):
        source, account, attempt = self._facts()
        original = copy.deepcopy(source)
        submitted_jobs = []
        executor = Mock()
        executor.side_effect = lambda job_id, **_kwargs: submitted_jobs.append(copy.deepcopy(db.get_job(job_id)))
        result, _, executor = self._retry(source, account, attempt, debug_enabled=True, executor=executor)
        self.assertTrue(result["ok"])
        self.assertEqual(source, original)
        self.assertIs(result["job"]["debug_enabled"], True)
        self.assertTrue(result["job"]["debug_policy"]["hold_on_failure"])
        executor.assert_called_once()
        self.assertIs(submitted_jobs[0]["debug_enabled"], True)

    def test_missing_debug_option_still_inherits_source_capture(self):
        source, account, attempt = self._facts()
        source["debug_enabled"] = True
        result, _, executor = self._retry(source, account, attempt)
        self.assertTrue(result["ok"])
        self.assertIs(result["job"]["debug_enabled"], True)
        executor.assert_called_once()

    def test_explicit_debug_off_overrides_inherited_capture(self):
        source, account, attempt = self._facts()
        source["debug_enabled"] = True
        debug_patch = Mock()
        result, _, _ = self._retry(source, account, attempt, debug_patch=debug_patch, debug_enabled=False)
        self.assertTrue(result["ok"])
        debug_patch.assert_not_called()

    def test_debug_setup_failure_closes_child_without_submitting_executor(self):
        for debug_patch in (
            Mock(return_value=False),
            Mock(return_value=True),
            Mock(side_effect=RuntimeError("测试调试元数据保存失败")),
        ):
            with self.subTest(debug_patch=debug_patch):
                source, account, attempt = self._facts()
                original = copy.deepcopy(source)
                result, _, executor = self._retry(
                    source,
                    account,
                    attempt,
                    debug_patch=debug_patch,
                    debug_enabled=True,
                )
                self.assertFalse(result["ok"])
                self.assertEqual(result["status"], 500)
                self.assertEqual(result["job"]["status"], "failed")
                self.assertTrue(result["job"]["completed_at"])
                self.assertEqual(source, original)
                executor.assert_not_called()

    def test_debug_retry_does_not_reuse_an_active_run_without_capture(self):
        source, account, attempt = self._facts()
        child = {
            "id": 22,
            "status": "running",
            "job_type": "registration_resume",
            "config_snapshot": {"registration_driver": "roxy"},
        }
        result, _, executor = self._retry(source, account, attempt, child=child, debug_enabled=True)
        self.assertEqual(result["status"], 409)
        executor.assert_not_called()
