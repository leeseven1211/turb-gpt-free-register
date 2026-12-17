"""注册邮箱与代理线路重试的配合。"""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core.registration import service as svc
from core.operations import run_log as task_run_log


class EmailReleaseProxyCases:
    def test_transient_proxy_failure_reuses_original_email_on_new_route(self):
        job = {
            "id": 1,
            "status": "pending",
            "email_source": "icloud_hide",
        }
        proxy1 = SimpleNamespace(
            provider="1024proxy",
            endpoint="1.1.1.1:8080",
            exit_ip="1.1.1.1",
            region="US",
            acquired_at=SimpleNamespace(isoformat=lambda **_kwargs: "2026-08-13T00:00:00"),
            expires_at=None,
            proxy_url="http://1.1.1.1:8080",
        )
        proxy2 = SimpleNamespace(
            provider="1024proxy",
            endpoint="2.2.2.2:8080",
            exit_ip="2.2.2.2",
            region="US",
            acquired_at=SimpleNamespace(isoformat=lambda **_kwargs: "2026-08-13T00:00:01"),
            expires_at=None,
            proxy_url="http://2.2.2.2:8080",
        )
        transient = {
            "success": False,
            "email": "alias@icloud.com",
            "error": "RuntimeError: 邮箱提交/认证跳转超过总预算 60 秒，ERR_TUNNEL_CONNECTION_FAILED",
        }
        success = {
            "success": True,
            "registration_success": True,
            "postprocess_success": True,
            "email": "alias@icloud.com",
            "account_id": 42,
            "access_token": "token",
        }

        with tempfile.TemporaryDirectory() as td, patch.object(
            task_run_log, "_LOG_ROOT", Path(td)
        ), patch.object(
            svc.db, "get_job", return_value=job
        ), patch.object(svc.db, "update_job"), patch.object(
            svc.db, "update_job_progress"
        ) as update_progress, patch.object(svc.db, "finish_job_progress"), patch.object(
            svc.db, "begin_job_route_attempt"
        ) as begin_route_attempt, patch.object(
            svc, "_claim_job_for_worker", return_value=True
        ), patch.object(svc.db, "update_account_registration_proxy"), patch.object(
            svc, "_prepare_registration_args", return_value=("alias@icloud.com", "Test", "1990-01-01")
        ) as prepare_args, patch.object(
            svc, "_registration_proxy_retry_limit", return_value=1), patch.object(
            svc, "_registration_proxy_retry_delay", return_value=0
        ), patch(
            "core.proxy.provider.acquire_registration_proxy", side_effect=[proxy1, proxy2]
        ) as acquire_proxy, patch(
            "core.proxy.provider.release_proxy"
        ) as release_proxy, patch(
            "core.proxy.provider.mask_endpoint", return_value="masked"
        ), patch(
            "core.proxy.provider.mask_ip", return_value="masked"
        ), patch(
            "core.registration.dispatcher.run_registration", side_effect=[transient, success]
        ) as run_registration:
            svc._run_one_job(1, str(Path(td) / "job.log"))

        self.assertEqual(run_registration.call_count, 2)
        begin_route_attempt.assert_called_once()
        self.assertEqual(acquire_proxy.call_count, 2)
        self.assertEqual(prepare_args.call_count, 1)
        self.assertEqual(
            [call.kwargs["email"] for call in run_registration.call_args_list],
            ["alias@icloud.com", "alias@icloud.com"],
        )
        self.assertEqual(
            [call.kwargs["email_source"] for call in run_registration.call_args_list],
            ["icloud_hide", "icloud_hide"],
        )
        self.assertNotIn("batch_id", acquire_proxy.call_args_list[1].kwargs)
        release_proxy.assert_any_call(proxy1, reason="registration_proxy_retry_1", fault=False)
        release_proxy.assert_any_call(proxy2, reason="pending")
        stage_transitions = [
            (call.args[1], call.kwargs.get("state"))
            for call in update_progress.call_args_list
        ]
        self.assertEqual(stage_transitions, [
            ("network", "running"),
            ("network", "success"),
            ("email", "running"),
            ("email", "success"),
            ("network", "running"),
            ("network", "success"),
            ("email", "running"),
            ("email", "success"),
        ])

    def test_proxy_acquisition_failure_is_returned_without_outer_retry(self):
        acquire_proxy = unittest.mock.Mock(
            side_effect=RuntimeError("代理池暂时没有符合要求的可用线路")
        )
        with patch.object(svc.db, "update_job"), patch.object(
            svc.db, "update_job_progress"
        ) as update_progress, patch.object(
            svc.db, "begin_job_route_attempt"
        ) as begin_route_attempt, patch.object(
            svc, "_registration_proxy_retry_limit", return_value=1
        ), patch.object(
            svc, "_registration_proxy_retry_delay", return_value=0
        ), patch.object(
            svc, "check_stop_requested"
        ), patch.object(svc.time, "sleep"):
            with self.assertRaisesRegex(RuntimeError, "代理池"):
                svc._acquire_registration_proxy_with_retries(
                    acquire_proxy=acquire_proxy,
                    job_id=17,
                    batch_id=None,
                    batch_size=1,
                    batch_workers=1,
                    progress_callback=None,
                    log_logger=svc.logger,
                )

        self.assertEqual(acquire_proxy.call_count, 1)
        begin_route_attempt.assert_not_called()
        update_progress.assert_not_called()

    def test_manual_registration_retry_uses_independent_proxy_allocation(self):
        job = {
            "id": 2,
            "status": "pending",
            "job_type": "registration",
            "parent_job_id": 1,
            "root_job_id": 1,
            "batch_id": "source-batch",
            "batch_index": 3,
            "batch_size": 5,
            "batch_workers": 5,
            "email_source": "icloud_hide",
            "email": "alias@icloud.com",
        }
        proxy = SimpleNamespace(
            provider="1024proxy",
            endpoint="2.2.2.2:8080",
            exit_ip="2.2.2.2",
            region="US",
            acquired_at=SimpleNamespace(isoformat=lambda **_kwargs: "2026-08-13T00:00:00"),
            expires_at=None,
            proxy_url="http://2.2.2.2:8080",
        )
        result = {
            "success": True,
            "registration_success": True,
            "postprocess_success": True,
            "email": "alias@icloud.com",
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
        ), patch.object(svc.db, "update_account_registration_proxy"), patch(
            "core.email.provider.restore_email_context", return_value="icloud_hide"
        ) as restore_email, patch.object(
            svc, "_prepare_registration_args", return_value=("alias@icloud.com", "Test", "1990-01-01")
        ) as prepare_args, patch.object(svc, "_retain_job_email"), patch(
            "core.proxy.provider.acquire_registration_proxy", return_value=proxy
        ) as acquire_proxy, patch(
            "core.proxy.provider.release_proxy"
        ), patch(
            "core.proxy.provider.finalize_registration_proxy_batch"
        ) as finalize_batch, patch(
            "core.proxy.provider.mask_endpoint", return_value="masked"
        ), patch(
            "core.proxy.provider.mask_ip", return_value="masked"
        ), patch(
            "core.registration.dispatcher.run_registration", return_value=result
        ):
            svc._run_one_job(2, str(Path(td) / "job.log"))

        acquire_proxy.assert_called_once()
        acquire_kwargs = acquire_proxy.call_args.kwargs
        self.assertNotIn("batch_id", acquire_kwargs)
        self.assertEqual(acquire_kwargs["job_id"], 2)
        self.assertEqual(acquire_kwargs["registration_job_id"], 2)
        finalize_batch.assert_not_called()
        prepare_args.assert_not_called()
        restore_email.assert_called_once_with(
            "alias@icloud.com",
            source="icloud_hide",
            purpose="registration_retry",
        )
