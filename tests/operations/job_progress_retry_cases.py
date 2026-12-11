"""注册重跑受理、原任务身份及后处理资格用例。"""

from unittest.mock import patch
from core import db
from core.registration import service as registration_service


class JobProgressRetryCases:
    def test_skipped_codex_is_not_offered_as_codex_retry(self):
        job = {
            "id": 11,
            "status": "success",
            "account_id": 42,
            "progress_steps": {
                "codex": {"state": "skipped"},
                "twofa": {"state": "success"},
            },
        }
        account = {
            "id": 42,
            "email": "skipped@example.com",
            "access_token": "saved-token",
            # 兼容历史上误写成 failed 的账号字段：任务进度明确 skipped 时，
            # UI 仍不能把它展示成 Codex 失败。
            "codex_status": "failed",
            "plan_check_status": "success",
            "totp_secret": "JBSWY3DPEHPK3PXP",
            "extra_json": '{"account_password":"AccountPassword!123","account_password_state":"confirmed"}',
        }
        with patch.object(db, "get_successful_retry_for_job", return_value=None), patch.object(
            registration_service, "_account_for_job", return_value=account
        ):
            info = registration_service.get_retry_info(job)

        self.assertFalse(info["retryable"])
        self.assertEqual(info["retry_action"], None)
        self.assertIn("跳过", info["retry_reason"])

    def test_registration_codex_retry_delegates_to_native_operation_without_legacy_job(self):
        source = {"id": 17, "status": "partial_success", "email": "native@example.com", "account_id": 42}
        account = {"id": 42, "email": "native@example.com", "codex_status": "failed"}
        with (
            patch.object(db, "get_job", return_value=source),
            patch.object(registration_service, "get_retry_info", return_value={
                "retryable": True, "retry_action": "codex",
            }),
            patch.object(registration_service, "_account_for_job", return_value=account),
            patch("core.operation_task_store.find_task_by_source", return_value={"id": 700}),
            patch("core.codex.operation_service.submit", return_value={
                "accepted": True, "task_id": 701, "run_id": 702,
            }) as submit,
            patch.object(db, "create_retry_job") as legacy_create,
        ):
            result = registration_service.retry_job(17)

        self.assertTrue(result["ok"])
        self.assertEqual(701, result["operation_task_id"])
        self.assertEqual(702, result["run_id"])
        submit.assert_called_once_with(
            "native@example.com", trigger="registration_job_retry", parent_task_id=700,
            source_job_id=17,
        )
        legacy_create.assert_not_called()

    def test_partial_success_with_codex_failure_is_retryable(self):
        job = {
            "id": 9,
            "status": "partial_success",
            "account_id": 42,
            "progress_steps": {
                "codex": {"state": "failed"},
                "twofa": {"state": "success"},
            },
        }
        account = {"id": 42, "email": "demo@example.com", "codex_status": "failed"}
        with patch.object(db, "get_successful_retry_for_job", return_value=None), patch.object(
            registration_service, "_account_for_job", return_value=account
        ):
            info = registration_service.get_retry_info(job)

        self.assertEqual(info["display_status"], "partial_success")
        self.assertTrue(info["retryable"])
        self.assertEqual(info["retry_action"], "codex")

    def test_twofa_only_failure_offers_dedicated_twofa_retry(self):
        job = {
            "id": 10,
            "status": "partial_success",
            "account_id": 43,
            "progress_steps": {
                "codex": {"state": "success"},
                "twofa": {"state": "failed"},
            },
        }
        account = {"id": 43, "email": "twofa@example.com", "codex_status": "success"}
        with patch.object(db, "get_successful_retry_for_job", return_value=None), patch.object(
            registration_service, "_account_for_job", return_value=account
        ):
            info = registration_service.get_retry_info(job)

        self.assertEqual(info["display_status"], "partial_success")
        self.assertTrue(info["retryable"])
        self.assertEqual(info["retry_action"], "twofa")
        self.assertEqual(info["retry_label"], "重试 2FA")

    def test_successful_codex_account_with_missing_setup_offers_account_setup_retry(self):
        job = {
            "id": 12,
            "status": "success",
            "account_id": 45,
            "progress_steps": {"codex": {"state": "success"}},
        }
        account = {
            "id": 45,
            "email": "setup@example.com",
            "access_token": "saved-token",
            "codex_status": "success",
            "plan_check_status": "failed",
            "totp_secret": "",
            "extra_json": "{}",
        }
        with patch.object(db, "get_successful_retry_for_job", return_value=None), patch.object(
            registration_service, "_account_for_job", return_value=account
        ):
            info = registration_service.get_retry_info(job)

        self.assertEqual(info["display_status"], "partial_success")
        self.assertTrue(info["retryable"])
        self.assertEqual(info["retry_action"], "twofa")
        self.assertEqual(info["retry_label"], "补齐账号配置")

    def test_confirmed_account_password_counts_as_current_password(self):
        job = {
            "id": 13,
            "status": "partial_success",
            "account_id": 46,
            "progress_steps": {"codex": {"state": "success"}, "twofa": {"state": "success"}},
        }
        account = {
            "id": 46,
            "email": "new-password@example.com",
            "access_token": "saved-token",
            "codex_status": "success",
            "plan_check_status": "success",
            "totp_secret": "JBSWY3DPEHPK3PXP",
            "extra_json": '{"account_password":"AccountPassword!123","account_password_state":"confirmed"}',
        }
        with patch.object(db, "get_successful_retry_for_job", return_value=None), patch.object(
            registration_service, "_account_for_job", return_value=account
        ):
            info = registration_service.get_retry_info(job)

        self.assertFalse(info["retryable"])
        self.assertEqual(info["retry_reason"], "账号和 Codex 授权均已完成")

    def test_pending_email_verification_account_resumes_saved_login(self):
        job = {
            "id": 11,
            "attempt_id": 70, "email": "pending@example.com",
            "status": "partial_success",
            "account_id": 44,
            "progress_steps": {"email_otp": {"state": "failed"}},
        }
        account = {
            "id": 44,
            "email": "pending@example.com",
            "access_token": "",
            "extra_json": (
                '{"registration_checkpoint":"email_verification_pending",'
                '"registration_password":"StoredPassword!123"}'
            ),
        }
        with patch.object(db, "get_successful_retry_for_job", return_value=None), patch.object(
            registration_service, "_account_for_job", return_value=account
        ), patch.object(
            registration_service, "_read_linked_attempt_for_job", return_value=({
                "id": 70, "source_root_job_id": 11, "account_id": 44,
                "email_snapshot": "pending@example.com", "checkpoint": "otp_started",
                "target_status": "email_verification_pending",
            }, False)
        ):
            info = registration_service.get_retry_info(job)

        self.assertTrue(info["retryable"])
        self.assertEqual(info["retry_action"], "registration_resume")
        self.assertEqual(info["retry_label"], "继续邮箱验证")
