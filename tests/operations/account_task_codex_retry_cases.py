"""Codex 失败原因和任务实例回归。"""
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch
from core.codex import retry_service as codex_retry_service


class CodexRetryCases:
    def test_missing_log_uses_fallback_without_loading_task_events(self):
        from core.codex.retry_log import prepare_retry_log

        with (
            tempfile.TemporaryDirectory() as tempdir,
            patch.object(codex_retry_service.account_task_store, "get_task_log_file", return_value=None) as read_path,
            patch.object(codex_retry_service.account_task_store, "get_task") as detail,
        ):
            fallback = Path(tempdir) / "nested" / "default.log"
            for task_id in (None, 101):
                with self.subTest(task_id=task_id):
                    path = prepare_retry_log(None, task_id, fallback=lambda: fallback, clear_log=True)
                    self.assertEqual(fallback, path)
                    self.assertEqual("", path.read_text(encoding="utf-8"))
                    path.write_text("原有记录", encoding="utf-8")
            read_path.assert_called_once_with(101)
            detail.assert_not_called()

    def test_inline_workspace_conflict_finishes_task_with_specific_cause(self):
        from core.codex.workspace_policy import CodexWorkspaceError

        parent = Mock(
            task_type="codex_retry",
            claimed_run={"account_id": 9, "email_snapshot": "a@example.com"},
        )
        with (
            patch("core.operations.concurrency.current_execution", return_value=parent),
            patch("core.operations.concurrency.validate_execution", return_value=True),
            patch.object(codex_retry_service.db, "get_account_by_email", return_value={"id": 9}),
            patch.object(codex_retry_service.db, "update_account_codex_status"),
            patch.object(codex_retry_service.account_task_store, "start_task"),
            patch.object(codex_retry_service.account_task_store, "finish_task") as finish,
            patch("core.codex.workspace_target.resolve_workspace_target", side_effect=CodexWorkspaceError(
                "codex_workspace_ambiguous", "账号存在多个已确认 Team 归属",
            )),
            patch("core.codex.oauth.run_codex_oauth") as oauth,
        ):
            result = codex_retry_service.run_worker("a@example.com", task_id=101)

        self.assertFalse(result["ok"])
        self.assertEqual(result["cause_code"], "codex_workspace_ambiguous")
        self.assertEqual(finish.call_args.args[0], 101)
        self.assertEqual(finish.call_args.kwargs["status"], "failed")
        self.assertEqual(
            finish.call_args.kwargs["result_summary"]["cause_code"],
            "codex_workspace_ambiguous",
        )
        oauth.assert_not_called()


    def test_worker_preserves_workspace_failure_cause_and_target(self):
        target = {"kind": "team", "workspace_id": "target-workspace", "team_id": "1", "name": "测试团队"}
        failure = {
            "ok": False, "status": "failed", "message": "凭证工作区不符",
            "cause_code": "codex_workspace_mismatch", "error_category": "auth",
            "callback_url": "sensitive", "access_token": "synthetic-private-token",
        }
        with (
            tempfile.TemporaryDirectory() as tempdir,
            patch.object(codex_retry_service.db, "get_account_by_email", return_value={"id": 9, "email": "a@example.com"}),
            patch.object(codex_retry_service.db, "update_account_codex_status"),
            patch.object(codex_retry_service.account_task_store, "create_task", return_value=101),
            patch.object(codex_retry_service.account_task_store, "start_task"),
            patch.object(codex_retry_service.account_task_store, "get_task") as get_task,
            patch.object(codex_retry_service.account_task_store, "get_task_log_file") as read_path,
            patch.object(codex_retry_service.account_task_store, "append_event"),
            patch.object(codex_retry_service.account_task_store, "finish_task") as finish,
            patch("config.reload_all"),
            patch("config.codex.CODEX_OAUTH_DRIVER", "protocol"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=Mock(
                proxy_url="", provider="test", region="", mode="direct",
                public_dict=lambda: {"network_route": "test", "proxy_used": False},
            )),
            patch("core.codex.oauth.run_codex_oauth", return_value=failure),
        ):
            result = codex_retry_service._run_worker_legacy(
                "a@example.com", target_log_path=Path(tempdir) / "codex.log", workspace_target=target,
            )
            get_task.assert_not_called()
            read_path.assert_not_called()
            self.assertTrue((Path(tempdir) / "codex.log").is_file())
        self.assertFalse(result["ok"])
        summary = finish.call_args.kwargs["result_summary"]
        self.assertEqual(summary["cause_code"], "codex_workspace_mismatch")
        self.assertEqual(summary["workspace_target"], target)
        self.assertNotIn("callback_url", summary)
        self.assertNotIn("access_token", summary)
        self.assertNotIn("diagnostic", summary)
        diagnostic = finish.call_args.kwargs["diagnostic"]
        self.assertEqual("codex_workspace_mismatch", diagnostic["primary"]["reason_code"])
        self.assertEqual("workspace_select", diagnostic["primary"]["location"]["operation"])
        self.assertNotIn("synthetic-private-token", str(diagnostic))


    def test_worker_records_sanitized_task_instance(self):
        with (
            tempfile.TemporaryDirectory() as tempdir,
            patch.object(codex_retry_service.db, "get_account_by_email", return_value={"id": 9, "email": "a@example.com"}),
            patch.object(codex_retry_service.db, "update_account_codex_status"),
            patch.object(codex_retry_service.account_task_store, "create_task", return_value=101) as create_task,
            patch.object(codex_retry_service.account_task_store, "start_task") as start_task,
            patch.object(codex_retry_service.account_task_store, "get_task_log_file",
                         return_value=str(Path(tempdir) / "stored.log")) as read_path,
            patch.object(codex_retry_service.account_task_store, "get_task") as get_task,
            patch.object(codex_retry_service.account_task_store, "append_event") as append_event,
            patch.object(codex_retry_service.account_task_store, "finish_task") as finish_task,
            patch("config.reload_all"),
            patch("config.codex.CODEX_OAUTH_DRIVER", "protocol"),
            patch(
                "core.proxy.account_routes.acquire_account_proxy",
                return_value=Mock(
                    proxy_url="http://proxy.example",
                    provider="test",
                    region="US",
                    mode="pool",
                    public_dict=lambda: {"network_route": "test", "proxy_used": True},
                    release=Mock(),
                ),
            ),
            patch(
                "core.codex.oauth.run_codex_oauth",
                return_value={"ok": True, "status": "success", "file_path": "/tmp/credential.json", "callback_url": "sensitive"},
            ),
        ):
            result = codex_retry_service._run_worker_legacy("a@example.com", task_trigger="manual")
            read_path.assert_called_once_with(101)
            get_task.assert_not_called()
            self.assertTrue((Path(tempdir) / "stored.log").is_file())

        self.assertTrue(result["ok"])
        create_task.assert_called_once_with(
            task_type="codex_retry",
            account_id=9,
            email="a@example.com",
            trigger="manual",
        )
        start_task.assert_called_once_with(101, message="开始补跑 Codex OAuth 授权")
        self.assertTrue(any(call.kwargs.get("stage") == "oauth_result" for call in append_event.call_args_list))
        self.assertEqual("success", finish_task.call_args.kwargs["status"])
        self.assertNotIn("callback_url", finish_task.call_args.kwargs["result_summary"])
