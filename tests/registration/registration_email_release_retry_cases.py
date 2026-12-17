"""重试时沿用根任务的邮箱来源和领取归属。"""

import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.registration import service as svc
from core.operations import run_log as task_run_log


class EmailReleaseRetryCases:
    def test_normal_registration_retry_preserves_source_email(self):
        source = {
            "id": 31,
            "status": "failed",
            "job_type": "registration",
            "batch_id": "original-batch",
            "batch_index": 3,
            "batch_size": 10,
            "batch_workers": 4,
            "email_source": "icloud_hide",
            "email": "held@icloud.com",
        }
        retry_job = {
            "id": 32,
            "status": "pending",
            "job_type": "registration",
            "batch_id": "original-batch",
            "batch_index": 3,
            "batch_size": 10,
            "batch_workers": 4,
            "log_file": "/tmp/retry.log",
        }
        executor = Mock()

        with patch.object(svc.db, "get_job", return_value=source), patch.object(
            svc, "get_retry_info", return_value={"retryable": True, "retry_action": "registration"}
        ), patch.object(svc, "_account_for_job", return_value=None), patch.object(
            svc.db, "create_retry_job", return_value=(retry_job, True)
        ) as create_retry, patch.object(svc, "_enqueue_job", new=executor):
            result = svc.retry_job(31)

        self.assertTrue(result["ok"])
        self.assertEqual(create_retry.call_args.kwargs["job_type"], "registration")
        self.assertEqual(create_retry.call_args.kwargs["email"], "held@icloud.com")
        self.assertIsNone(create_retry.call_args.kwargs["account_id"])
        executor.assert_called_once_with(32, account_task_id=None)

    def test_normal_registration_retry_uses_root_email_source(self):
        source = {
            "id": 32,
            "root_job_id": 31,
            "status": "failed",
            "job_type": "registration",
            "email_source": "",
            "email": "changed@icloud.com",
        }
        root = {
            "id": 31,
            "status": "failed",
            "job_type": "registration",
            "email_source": "icloud_hide",
            "email": "held@icloud.com",
        }
        retry_job = {"id": 33, "status": "pending", "job_type": "registration", "log_file": "/tmp/retry.log"}
        executor = Mock()

        with patch.object(svc.db, "get_job", side_effect=[source, root]), patch.object(
            svc, "get_retry_info", return_value={"retryable": True, "retry_action": "registration"}
        ), patch.object(svc, "_account_for_job", return_value=None), patch.object(
            svc.db, "create_retry_job", return_value=(retry_job, True)
        ) as create_retry, patch.object(svc, "_enqueue_job", new=executor):
            result = svc.retry_job(32)

        self.assertTrue(result["ok"])
        self.assertEqual(create_retry.call_args.kwargs["email_source"], "icloud_hide")
        self.assertEqual(create_retry.call_args.kwargs["email"], "held@icloud.com")

    def test_normal_registration_retry_without_root_email_source_is_rejected(self):
        source = {
            "id": 32,
            "root_job_id": 31,
            "status": "failed",
            "job_type": "registration",
            "email_source": "icloud_hide",
            "email": "held@icloud.com",
        }
        root = {
            "id": 31,
            "status": "failed",
            "job_type": "registration",
            "email_source": "",
            "email": "held@icloud.com",
        }

        with patch.object(svc.db, "get_job", side_effect=[source, root]), patch.object(
            svc, "get_retry_info", return_value={"retryable": True, "retry_action": "registration"}
        ), patch.object(svc, "_account_for_job", return_value=None), patch.object(
            svc.db, "create_retry_job"
        ) as create_retry:
            result = svc.retry_job(32)

        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], 409)
        self.assertIn("原邮箱来源", result["error"])
        create_retry.assert_not_called()

    def test_normal_registration_retry_without_original_email_reacquires_email(self):
        source = {
            "id": 31,
            "status": "failed",
            "job_type": "registration",
            "batch_id": "original-batch",
            "batch_index": 3,
            "batch_size": 10,
            "batch_workers": 4,
            "email_source": "icloud_hide",
        }
        retry_row = {
            "id": 32,
            "status": "pending",
            "job_type": "registration",
            "batch_id": "original-batch",
            "batch_index": 3,
            "batch_size": 10,
            "batch_workers": 4,
            "log_file": "/tmp/retry.log",
        }
        executor = Mock()

        with patch.object(svc.db, "get_job", return_value=source), patch.object(
            svc, "get_retry_info", return_value={"retryable": True, "retry_action": "registration"}
        ), patch.object(svc, "_account_for_job", return_value=None), patch.object(
            svc.db, "create_retry_job", return_value=(retry_row, True)
        ) as create_retry, patch.object(svc, "_enqueue_job", new=executor):
            result = svc.retry_job(31)

        self.assertTrue(result["ok"])
        self.assertIsNone(create_retry.call_args.kwargs["email"])
        executor.assert_called_once_with(32, account_task_id=None)

    def test_retry_child_reuses_stored_email_without_acquiring_another(self):
        job = {
            "id": 2,
            "status": "pending",
            "email_source": "icloud_hide",
            "job_type": "registration",
            "parent_job_id": 1,
            "root_job_id": 1,
            "email": "held@icloud.com",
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
        result = {
            "success": True,
            "registration_success": True,
            "postprocess_success": True,
            "email": "held@icloud.com",
            "account_id": 42,
            "access_token": "token",
        }

        with tempfile.TemporaryDirectory() as td, patch.object(
            task_run_log, "_LOG_ROOT", Path(td)
        ), patch.object(
            svc.db, "get_job", return_value=job
        ), patch.object(svc.db, "update_job"), patch.object(
            svc.db, "update_job_progress"
        ), patch.object(svc.db, "finish_job_progress"), patch.object(
            svc, "_claim_job_for_worker", return_value=True
        ), patch.object(svc.db, "update_account_registration_proxy"), patch.object(
            svc, "_account_for_job", return_value=None
        ), patch(
            "core.email.provider.restore_email_context", return_value="icloud_hide"
        ) as restore_email, patch.object(
            svc, "_prepare_registration_args", return_value=("new@icloud.com", "Test", "1990-01-01")
        ) as prepare_args, patch.object(
            svc, "_mark_completed_registration_email", return_value=True
        ), patch(
            "core.proxy.provider.acquire_registration_proxy", return_value=proxy
        ), patch(
            "core.proxy.provider.release_proxy"
        ), patch(
            "core.proxy.provider.mask_endpoint", return_value="masked"
        ), patch(
            "core.proxy.provider.mask_ip", return_value="masked"
        ), patch(
            "core.registration.dispatcher.run_registration", return_value=result
        ) as run_registration:
            svc._run_one_job(2, str(Path(td) / "job.log"))

        prepare_args.assert_not_called()
        restore_email.assert_called_once_with(
            "held@icloud.com",
            source="icloud_hide",
            purpose="registration_retry",
        )
        self.assertEqual(run_registration.call_args.kwargs["email"], "held@icloud.com")
        self.assertEqual(run_registration.call_args.kwargs["email_source"], "icloud_hide")

    def test_retry_child_without_email_acquires_a_new_email(self):
        job = {
            "id": 2,
            "status": "pending",
            "email_source": "icloud_hide",
            "job_type": "registration",
            "parent_job_id": 1,
            "root_job_id": 1,
            "batch_id": "original-batch",
            "email": None,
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
        result = {
            "success": True,
            "registration_success": True,
            "postprocess_success": True,
            "email": "new@icloud.com",
            "account_id": 42,
            "access_token": "token",
        }

        with tempfile.TemporaryDirectory() as td, patch.object(
            task_run_log, "_LOG_ROOT", Path(td)
        ), patch.object(
            svc.db, "get_job", return_value=job
        ), patch.object(svc.db, "update_job"), patch.object(
            svc.db, "update_job_progress"
        ), patch.object(svc.db, "finish_job_progress"), patch.object(
            svc, "_claim_job_for_worker", return_value=True
        ), patch.object(svc.db, "update_account_registration_proxy"), patch.object(
            svc, "_account_for_job", return_value=None
        ), patch.object(
            svc, "_prepare_registration_args", return_value=("new@icloud.com", "Test", "1990-01-01")
        ) as prepare_args, patch(
            "core.email.provider.restore_email_context"
        ) as restore_email, patch.object(
            svc, "_mark_completed_registration_email", return_value=True
        ), patch(
            "core.proxy.provider.acquire_registration_proxy", return_value=proxy
        ), patch(
            "core.proxy.provider.release_proxy"
        ), patch(
            "core.proxy.provider.mask_endpoint", return_value="masked"
        ), patch(
            "core.proxy.provider.mask_ip", return_value="masked"
        ), patch(
            "core.registration.dispatcher.run_registration", return_value=result
        ) as run_registration:
            svc._run_one_job(2, str(Path(td) / "job.log"))

        prepare_args.assert_called_once_with(
            "icloud_hide", batch_id="original-batch", job_id=2,
            owner_kind="registration_root", owner_id=1, acquisition_id="registration:1",
        )
        restore_email.assert_not_called()
        self.assertEqual(run_registration.call_args.kwargs["email"], "new@icloud.com")
