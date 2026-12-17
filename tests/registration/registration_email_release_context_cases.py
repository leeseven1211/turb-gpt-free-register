"""核对重试子任务无法恢复邮箱时的处理。"""

import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core.registration import service as svc
from core.operations import run_log as task_run_log


class EmailReleaseContextCases:
    def test_retry_child_with_source_different_from_root_is_rejected_before_restore(self):
        child = {
            "id": 2,
            "status": "pending",
            "email_source": "outlook",
            "job_type": "registration",
            "parent_job_id": 1,
            "root_job_id": 1,
            "email": "held@icloud.com",
        }
        root = {
            "id": 1,
            "status": "failed",
            "email_source": "icloud_hide",
            "job_type": "registration",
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

        with tempfile.TemporaryDirectory() as td, patch.object(
            task_run_log, "_LOG_ROOT", Path(td)
        ), patch.object(
            svc.db, "get_job", side_effect=lambda candidate_id: root if candidate_id == 1 else child
        ), patch.object(svc.db, "update_job") as update_job, patch.object(
            svc.db, "update_job_progress"
        ), patch.object(svc.db, "finish_job_progress"), patch.object(
            svc, "_claim_job_for_worker", return_value=True
        ), patch.object(svc.db, "update_account_registration_proxy"), patch.object(
            svc, "_prepare_registration_args"
        ) as prepare_args, patch(
            "core.email.provider.restore_email_context"
        ) as restore_email, patch(
            "core.proxy.provider.acquire_registration_proxy", return_value=proxy
        ), patch(
            "core.proxy.provider.release_proxy"
        ), patch(
            "core.proxy.provider.mask_endpoint", return_value="masked"
        ), patch(
            "core.proxy.provider.mask_ip", return_value="masked"
        ), patch(
            "core.registration.dispatcher.run_registration"
        ) as run_registration:
            svc._run_one_job(2, str(Path(td) / "job.log"))

        prepare_args.assert_not_called()
        restore_email.assert_not_called()
        run_registration.assert_not_called()
        self.assertTrue(
            any("邮箱来源与根任务不一致" in str(call.kwargs.get("error") or "") for call in update_job.call_args_list)
        )

    def test_retry_child_with_lost_temporary_context_fails_without_acquiring_another(self):
        job = {
            "id": 2,
            "status": "pending",
            "email_source": "gptmail",
            "job_type": "registration",
            "parent_job_id": 1,
            "root_job_id": 1,
            "email": "held@gptmail.test",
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

        with tempfile.TemporaryDirectory() as td, patch.object(
            task_run_log, "_LOG_ROOT", Path(td)
        ), patch.object(
            svc.db, "get_job", return_value=job
        ), patch.object(svc.db, "update_job") as update_job, patch.object(
            svc.db, "update_job_progress"
        ), patch.object(svc.db, "finish_job_progress"), patch.object(
            svc, "_claim_job_for_worker", return_value=True
        ), patch.object(svc.db, "update_account_registration_proxy"), patch.object(
            svc, "_account_for_job", return_value=None
        ), patch(
            "core.email.provider.restore_email_context",
            side_effect=RuntimeError("原 GPTMail 上下文不可恢复，不能改用其他邮箱重跑"),
        ) as restore_email, patch.object(
            svc, "_prepare_registration_args"
        ) as prepare_args, patch.object(
            svc, "_retain_job_email"
        ) as retain_email, patch(
            "core.proxy.provider.acquire_registration_proxy", return_value=proxy
        ), patch(
            "core.proxy.provider.release_proxy"
        ), patch(
            "core.proxy.provider.mask_endpoint", return_value="masked"
        ), patch(
            "core.proxy.provider.mask_ip", return_value="masked"
        ), patch(
            "core.registration.dispatcher.run_registration"
        ) as run_registration:
            svc._run_one_job(2, str(Path(td) / "job.log"))

        restore_email.assert_called_once_with(
            "held@gptmail.test",
            source="gptmail",
            purpose="registration_retry",
        )
        prepare_args.assert_not_called()
        run_registration.assert_not_called()
        retain_email.assert_called_once()
        self.assertTrue(
            any("不能改用其他邮箱重跑" in str(call.kwargs.get("error") or "") for call in update_job.call_args_list)
        )

    def test_retry_child_with_ambiguous_source_fails_without_switching_source(self):
        job = {
            "id": 2,
            "status": "pending",
            "email_source": "icloud_hide,outlook",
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

        with tempfile.TemporaryDirectory() as td, patch.object(
            task_run_log, "_LOG_ROOT", Path(td)
        ), patch.object(
            svc.db, "get_job", return_value=job
        ), patch.object(svc.db, "update_job") as update_job, patch.object(
            svc.db, "update_job_progress"
        ), patch.object(svc.db, "finish_job_progress"), patch.object(
            svc, "_claim_job_for_worker", return_value=True
        ), patch.object(
            svc, "_prepare_registration_args"
        ) as prepare_args, patch.object(
            svc, "_retain_job_email"
        ), patch(
            "core.proxy.provider.acquire_registration_proxy", return_value=proxy
        ), patch(
            "core.proxy.provider.release_proxy"
        ), patch(
            "core.proxy.provider.mask_endpoint", return_value="masked"
        ), patch(
            "core.proxy.provider.mask_ip", return_value="masked"
        ), patch(
            "core.registration.dispatcher.run_registration"
        ) as run_registration:
            svc._run_one_job(2, str(Path(td) / "job.log"))

        prepare_args.assert_not_called()
        run_registration.assert_not_called()
        self.assertTrue(
            any("原邮箱来源不明确" in str(call.kwargs.get("error") or "") for call in update_job.call_args_list)
        )
