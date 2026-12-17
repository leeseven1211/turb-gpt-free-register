"""注册结果与邮箱终态共用的收尾断言。"""

from unittest.mock import patch

from core.registration import service as svc


class EmailReleaseResultCases:
    def _assert_no_separate_terminal_update(self, update):
        for call in update.call_args_list:
            self.assertEqual(len(call.args), 1)
            self.assertNotIn("status", call.kwargs)
            self.assertNotIn("completed_at", call.kwargs)

    def test_success_combines_finish_and_job_result(self):
        with patch.object(svc, "_mark_completed_registration_email"):
            _, _, finish, update = self._run_job(
                capture_job_updates=True,
                result={
                    "success": True, "core_persisted": True, "postprocess_success": True,
                    "email": "alias@icloud.com", "account_id": 42, "access_token": "synthetic",
                },
            )
        finish.assert_called_once_with(
            1, success=True, status="success", email="alias@icloud.com", account_id=42, error="",
        )
        self._assert_no_separate_terminal_update(update)

    def test_stop_after_result_combines_finish_and_job_result(self):
        release, _, finish, update = self._run_job(
            capture_job_updates=True, stop_after_result=True,
            result={"success": False, "email": "alias@icloud.com", "error": "browser failed"},
        )
        finish.assert_called_once_with(
            1, success=False, detail="用户手动停止", failure_state="stopped", status="stopped", error="用户手动停止",
        )
        self._assert_no_separate_terminal_update(update)
        release.assert_not_called()

    def test_returned_failure_is_not_released_twice_by_service(self):
        release_email, _update_progress, _finish_progress = self._run_job(
            result={"success": False, "email": "alias@icloud.com", "error": "browser failed"}
        )
        release_email.assert_not_called()

    def test_failed_core_write_keeps_email_and_does_not_finish_as_success(self):
        with patch.object(svc, "_mark_registration_result") as mark_success, patch.object(
            svc, "_mark_completed_registration_email"
        ) as mark_email_used, patch.object(svc, "_retain_job_email") as retain:
            _release, _progress, finish_progress, update_job = self._run_job(
                capture_job_updates=True,
                result={
                    "success": False, "core_persisted": False,
                    "email": "alias@icloud.com", "account_id": 42,
                    "access_token": "memory-only-token", "error": "核心账号保存失败",
                },
            )
        mark_success.assert_not_called()
        mark_email_used.assert_not_called()
        retain.assert_called_once()
        finish_progress.assert_called_once_with(
            1, success=False, status="failed", detail="核心账号保存失败", error="核心账号保存失败",
            email="alias@icloud.com", account_id=42,
        )
        self._assert_no_separate_terminal_update(update_job)

    def test_saved_account_with_unknown_remote_result_is_not_partial_success(self):
        with patch.object(svc, "_mark_registration_request_unknown") as mark_unknown, patch.object(
            svc, "_mark_registration_result"
        ) as mark_success:
            _release_email, _update_progress, finish_progress, update_job = self._run_job(
                capture_job_updates=True,
                result={
                    "success": False,
                    "email": "alias@icloud.com",
                    "account_id": 42,
                    "access_token": "",
                    "request_unknown": True,
                    "register_response_confirmed": True,
                    "cause_code": "email_otp_no_mail",
                    "error_code": "request_unknown",
                    "error": "等待窗口内未收到验证码邮件：ForwardIMAPNoMailTimeout",
                },
            )

        message = "request_unknown: 等待窗口内未收到验证码邮件：ForwardIMAPNoMailTimeout"
        finish_progress.assert_called_once_with(
            1, success=False, status="failed", email="alias@icloud.com", account_id=42,
            detail=message, error=message,
        )
        self._assert_no_separate_terminal_update(update_job)
        mark_success.assert_not_called()
        self.assertTrue(mark_unknown.call_args.kwargs["facts"]["register_response_confirmed"])
        self.assertEqual("email_otp_no_mail", mark_unknown.call_args.kwargs["facts"]["cause_code"])

    def test_email_submission_timeout_does_not_write_password_checkpoint(self):
        with patch.object(svc, "_mark_registration_request_unknown") as mark_unknown:
            release, _, finish, update = self._run_job(
                capture_job_updates=True,
                result={"success": False, "email": "alias@icloud.com", "request_unknown": True,
                        "email_submission_unconfirmed": True, "error": "邮箱提交超时"},
            )
        mark_unknown.assert_not_called()
        release.assert_not_called()
        finish.assert_called_once_with(
            1, success=False, detail="request_unknown: 邮箱提交超时", status="failed",
            email="alias@icloud.com", account_id=None, error="request_unknown: 邮箱提交超时",
        )
        self._assert_no_separate_terminal_update(update)

    def test_returned_success_closes_initial_registration_email(self):
        with patch("core.email.provider.release_email", return_value="icloud_hide") as release:
            self._run_job(
                result={
                    "success": True,
                    "registration_success": True,
                    "postprocess_success": True,
                    "email": "alias@icloud.com",
                    "account_id": 42,
                    "access_token": "token",
                }
            )

        release.assert_called_once_with(
            "alias@icloud.com",
            status="used",
            note="注册已完成，已绑定账号 #42",
            source="icloud_hide",
        )

    def test_confirmed_codex_deactivation_marks_original_source_failed_not_used(self):
        with (
            patch("core.email.provider.mark_email_permanently_unusable") as mark_unusable,
            patch("core.email.provider.release_email") as release_email,
            patch.object(svc, "_retain_job_email") as retain_email,
            patch.object(svc, "_mark_registration_attempt_deactivated") as mark_attempt,
        ):
            self._run_job(
                result={
                    "success": True,
                    "registration_success": True,
                    "postprocess_success": False,
                    "partial_success": True,
                    "email": "alias@icloud.com",
                    "account_id": 42,
                    "access_token": "token",
                    "codex": {
                        "status": "deactivated",
                        "email_permanently_unusable": True,
                        "account_unusable_error_code": "account_deactivated",
                        "message": "账号已废（account_deactivated）",
                    },
                    "error": "Codex 未完成: 账号已废（account_deactivated）",
                }
            )

        mark_unusable.assert_called_once_with(
            "alias@icloud.com",
            source="icloud_hide",
            note="上游明确确认账号永久失效: 账号已废（account_deactivated）",
        )
        release_email.assert_not_called()
        retain_email.assert_not_called()
        mark_attempt.assert_called_once_with(
            42,
            "账号已废（account_deactivated）",
            error_code="account_deactivated",
        )

    def test_stop_after_explicit_deactivation_does_not_skip_terminal_state(self):
        with (
            patch("core.email.provider.mark_email_permanently_unusable") as mark_unusable,
            patch.object(svc, "_mark_registration_attempt_deactivated") as mark_attempt,
        ):
            _release_email, _update_progress, finish_progress, update_job = self._run_job(
                stop_after_result=True,
                capture_job_updates=True,
                result={
                    "success": True,
                    "registration_success": True,
                    "postprocess_success": False,
                    "partial_success": True,
                    "email": "alias@icloud.com",
                    "account_id": 42,
                    "access_token": "token",
                    "codex": {
                        "status": "deactivated",
                        "email_permanently_unusable": True,
                        "account_unusable_error_code": "account_deactivated",
                        "message": "账号已废（account_deactivated）",
                    },
                },
            )

        mark_unusable.assert_called_once()
        mark_attempt.assert_called_once()
        finish_progress.assert_called_once_with(
            1, success=False, status="failed", email="alias@icloud.com", account_id=42,
            detail="账号已废（account_deactivated）", error="账号已废（account_deactivated）",
        )
        self._assert_no_separate_terminal_update(update_job)

    def test_saved_pending_account_fails_current_stage_before_skipping_rest(self):
        _release_email, update_progress, finish_progress = self._run_job(
            result={
                "success": False,
                "registration_pending": True,
                "email": "alias@icloud.com",
                "account_id": 42,
                "access_token": "",
                "error": "验证码等待超时",
            }
        )

        matching = [
            call for call in update_progress.call_args_list
            if call.args[:2] == (1, "email_otp")
            and call.kwargs.get("state") == "failed"
            and call.kwargs.get("detail") == "验证码等待超时"
        ]
        self.assertEqual(len(matching), 1)
        failed_call = matching[0]
        self.assertEqual(failed_call.kwargs.get("route_attempt_no"), 1)
        self.assertTrue(failed_call.kwargs.get("step_instance_id"))
        # 兼容旧任务没有 operation run 的情况，但字段必须保留在事件中。
        self.assertIn("operation_run_id", failed_call.kwargs)
        finish_progress.assert_called_once_with(
            1, success=False, detail="验证码等待超时", status="failed",
            email="alias@icloud.com", account_id=42, error="验证码等待超时",
        )
