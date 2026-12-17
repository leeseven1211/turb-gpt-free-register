"""注册邮箱释放、收尾和重试的统一测试入口。"""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import call, patch

from core.registration import service as svc
from core.operations import run_log as task_run_log
from tests.registration.registration_email_release_result_cases import EmailReleaseResultCases
from tests.registration.registration_email_release_retry_cases import EmailReleaseRetryCases
from tests.registration.registration_email_release_context_cases import EmailReleaseContextCases
from tests.registration.registration_email_release_proxy_cases import EmailReleaseProxyCases


class RegistrationEmailReleaseTests(
    EmailReleaseResultCases,
    EmailReleaseRetryCases,
    EmailReleaseContextCases,
    EmailReleaseProxyCases,
    unittest.TestCase,
):
    def test_worker_reloads_after_run_initialization_and_reuses_binding_snapshot(self):
        current = {"id": 7, "status": "running", "route_attempt_no": 1}
        claimed = {**current, "execution_id": "first"}
        bound = {**claimed, "attempt_id": 80}
        with (
            patch.object(svc, "_activate_job"),
            patch.object(svc, "_THREAD_CTX", SimpleNamespace()),
            patch.object(svc.db, "get_job", side_effect=[current, claimed, bound]) as read,
            patch.object(svc, "_claim_job_for_worker", return_value=True),
            patch.object(svc, "_ensure_registration_run_context") as start,
            patch.object(svc, "_bind_progress_route_context") as bind,
            patch.object(svc, "_registration_proxy_correlation", return_value={"operation_run_id": 21}) as lookup,
            patch.object(svc, "_registration_proxy_country_for_job", return_value="US") as country,
            patch.object(svc, "_persist_job_progress", side_effect=RuntimeError("启动检查完成")),
            self.assertRaisesRegex(RuntimeError, "启动检查完成"),
        ):
            svc._run_one_job(7, "offline.log")
        self.assertEqual(read.call_args_list, [call(7)] * 3)
        start.assert_called_once_with(claimed)
        lookup.assert_called_once_with(7, bound)
        country.assert_called_once_with(bound)
        self.assertEqual(bind.call_args_list, [call(1)] * 3)

    def test_rejected_worker_rereads_stopping_job_before_any_binding(self):
        with (
            patch.object(svc, "_activate_job"),
            patch.object(svc, "_deactivate_job"),
            patch.object(svc.db, "get_job", side_effect=[{"status": "pending"}, {"status": "stopping"}]) as read,
            patch.object(svc, "_claim_job_for_worker", return_value=False),
            patch.object(svc, "_ensure_registration_run_context") as start,
            patch.object(svc.db, "transition_job_status") as change,
        ):
            svc._run_one_job(7, "offline.log")
        self.assertEqual(read.call_args_list, [call(7)] * 2)
        start.assert_not_called()
        self.assertEqual(change.call_args.args, (7, ("stopping",), "stopped"))

    def test_bind_registration_email_keeps_root_job_lease_on_retry(self):
        previous_attempt_id = getattr(svc._THREAD_CTX, "attempt_id", None)
        previous_job_id = getattr(svc._THREAD_CTX, "job_id", None)
        svc._THREAD_CTX.attempt_id = 8
        svc._THREAD_CTX.job_id = 12
        try:
            with patch("core.storage.registration.create_attempt") as create_attempt:
                svc.bind_registration_email(
                    "held@icloud.com",
                    email_source="icloud_hide",
                    root_job_id=5,
                )
        finally:
            svc._THREAD_CTX.attempt_id = previous_attempt_id
            svc._THREAD_CTX.job_id = previous_job_id

        create_attempt.assert_called_once_with(
            "held@icloud.com",
            email_source="icloud_hide",
            root_job_id=5,
            data={"email_lease_id": "root:5:held@icloud.com"},
        )

    def test_completed_resume_marks_email_used_again(self):
        with patch("core.email.provider.release_email", return_value="icloud_hide") as release:
            changed = svc._mark_completed_resume_email("alias@icloud.com", 347)

        self.assertTrue(changed)
        release.assert_called_once_with(
            "alias@icloud.com",
            status="used",
            note="继续注册已完成，已绑定账号 #347",
        )

    def test_completed_initial_registration_marks_email_used(self):
        with patch("core.email.provider.release_email", return_value="email_butler") as release:
            changed = svc._mark_completed_registration_email("alias@example.com", 348)

        self.assertTrue(changed)
        release.assert_called_once_with(
            "alias@example.com",
            status="used",
            note="注册已完成，已绑定账号 #348",
        )

    def test_completed_registration_uses_verified_task_source(self):
        with patch("core.email.provider.release_email", return_value="icloud_hide") as release:
            changed = svc._mark_completed_registration_email(
                "alias@icloud.com",
                348,
                source="icloud_hide",
            )

        self.assertTrue(changed)
        release.assert_called_once_with(
            "alias@icloud.com",
            status="used",
            note="注册已完成，已绑定账号 #348",
            source="icloud_hide",
        )

    def _run_job(self, result=None, error=None, stop_after_result=False, capture_job_updates=False):
        job = {
            "id": 1,
            "status": "pending",
            "email_source": "icloud_hide",
        }
        proxy = SimpleNamespace(
            provider="test",
            endpoint="127.0.0.1:8080",
            exit_ip="127.0.0.1",
            region="US",
            acquired_at=SimpleNamespace(isoformat=lambda **_kwargs: "2026-08-13T00:00:00"),
            expires_at=None,
            proxy_url="http://127.0.0.1:8080",
        )

        registration_returned = False

        def run_registration(**_kwargs):
            nonlocal registration_returned
            if error is not None:
                raise error
            registration_returned = True
            return result

        def is_stop_requested(_job_id=None):
            return bool(stop_after_result and registration_returned)

        with tempfile.TemporaryDirectory() as td, patch.object(
            task_run_log, "_LOG_ROOT", Path(td)
        ), patch.object(
            svc.db, "get_job", return_value=job
        ), patch.object(svc.db, "update_job") as update_job, patch.object(
            svc.db, "update_job_progress"
        ) as update_progress, patch.object(
            svc.db, "finish_job_progress"
        ) as finish_progress, patch.object(
            svc, "_claim_job_for_worker", return_value=True
        ), patch.object(
            svc.db, "update_account_registration_proxy"
        ), patch.object(
            svc, "is_stop_requested", side_effect=is_stop_requested
        ), patch.object(
            svc, "_prepare_registration_args", return_value=("alias@icloud.com", "Test", "1990-01-01")
        ), patch.object(
            svc, "_release_unconsumed_job_email"
        ) as release_email, patch(
            "core.proxy.provider.acquire_registration_proxy", return_value=proxy
        ), patch(
            "core.proxy.provider.release_proxy"
        ), patch(
            "core.proxy.provider.mask_endpoint", return_value="masked"
        ), patch(
            "core.proxy.provider.mask_ip", return_value="masked"
        ), patch(
            "core.registration.dispatcher.run_registration", side_effect=run_registration
        ):
            svc._run_one_job(1, str(Path(td) / "job.log"))
        if capture_job_updates:
            return release_email, update_progress, finish_progress, update_job
        return release_email, update_progress, finish_progress

    def test_confirmed_deactivation_marks_attempt_and_account_terminal(self):
        previous = {
            name: getattr(svc._THREAD_CTX, name, None)
            for name in ("attempt_id", "run_id", "job_id", "execution_id")
        }
        svc._THREAD_CTX.attempt_id = 18
        svc._THREAD_CTX.run_id = 19
        svc._THREAD_CTX.job_id = 20
        svc._THREAD_CTX.execution_id = "worker-20"
        try:
            with patch("core.storage.registration.advance_checkpoint") as advance, patch.object(
                svc.db, "mark_account_deactivated", return_value=True
            ) as mark_account:
                changed = svc._mark_registration_attempt_deactivated(
                    42,
                    "账号已明确永久失效",
                    error_code="account_deactivated",
                )
        finally:
            for name, value in previous.items():
                if value is None:
                    try:
                        delattr(svc._THREAD_CTX, name)
                    except AttributeError:
                        pass
                else:
                    setattr(svc._THREAD_CTX, name, value)

        self.assertTrue(changed)
        advance.assert_called_once_with(
            18,
            "failed",
            run_id=19,
            job_id=20,
            execution_id="worker-20",
            event_type="account_deactivated",
            level="WARNING",
            message="账号已明确永久失效",
            detail={"account_unusable_error_code": "account_deactivated"},
            remote_identity_state="confirmed",
            remote_account_state="confirmed",
            local_account_state="persisted",
            target_status="deactivated",
        )
        mark_account.assert_called_once_with(
            42,
            "账号已明确永久失效",
            source="registration_postprocess",
        )

    def test_unhandled_registration_exception_retains_original_email(self):
        with patch.object(svc, "_retain_job_email") as retain_email:
            release_email, _update_progress, _finish_progress = self._run_job(
                error=RuntimeError("unexpected crash")
            )

        retain_email.assert_called_once()
        release_email.assert_not_called()

    def test_intermediate_failure_does_not_automatically_disable_email(self):
        with patch("core.email.provider.release_email") as release_email:
            self._run_job(error=RuntimeError("auth.openai.com/log-in/password"))

        release_email.assert_not_called()


if __name__ == "__main__":
    unittest.main()
