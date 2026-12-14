"""原生 2FA worker 上报回归。"""
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch
from core.codex import retry_service as codex_retry_service


class CodexWorkerCases:
    def test_native_twofa_worker_skips_legacy_task_store_and_reports_stage(self):
        with tempfile.TemporaryDirectory() as tempdir:
            route = Mock(
                proxy_url="http://proxy.example",
                provider="test",
                region="US",
                mode="pool",
                public_dict=lambda: {"network_route": "test", "proxy_used": True},
                release=Mock(),
            )
            setup_fn = Mock(side_effect=lambda *_args, step_results=None, **_kwargs: (
                lambda *_a, **_kw: step_results.update({"password": {"ok": True, "status": "success"}}) or True
            ))
            with (
                patch.object(codex_retry_service.db, "get_account_by_email", return_value={
                    "id": 9, "email": "native@example.com", "access_token": "tok", "totp_secret": "", "extra_json": "{}",
                }),
                patch.object(codex_retry_service.account_task_store, "create_task", side_effect=AssertionError("unexpected create_task")),
                patch.object(codex_retry_service.account_task_store, "start_task", side_effect=AssertionError("unexpected start_task")),
                patch.object(codex_retry_service.account_task_store, "get_task", side_effect=AssertionError("unexpected get_task")),
                patch.object(codex_retry_service.account_task_store, "append_event", side_effect=AssertionError("unexpected append_event")),
                patch.object(codex_retry_service.account_task_store, "finish_task", side_effect=AssertionError("unexpected finish_task")),
                patch.object(codex_retry_service, "report_stage") as report_stage,
                patch.object(codex_retry_service, "_build_roxy_account_setup", side_effect=lambda *a, **kw: setup_fn(*a, **kw)),
                patch("config.reload_all"),
                patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
                patch(
                    "core.codex.roxy.oauth.run_roxy_chatgpt_account_action",
                    side_effect=lambda *_a, action=None, **_kw: action(Mock(), {}),
                ),
            ):
                result = codex_retry_service.run_twofa_worker(
                    "native@example.com",
                    clear_log=False,
                    target_log_path=Path(tempdir) / "native.log",
                    task_id=0,
                    manage_task=False,
                    steps={"password"},
                    password_driver_override="roxy",
                )

            self.assertTrue(result["ok"])
            report_stage.assert_called()
