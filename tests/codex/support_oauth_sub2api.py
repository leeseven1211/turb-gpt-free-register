"""运行原生 OAuth Run，使用固定授权响应与替身 Sub2API 客户端。"""
import os
import tempfile
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch

from core import account_task_store
from core.codex import oauth, operation_service as service
from core.integrations.sub2api import client as sub2api_client
from core.operations import run_log
from core.storage import codex as codex_store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import other_records
from tests.storage_support import integration_record_reads
from tests.storage_support import integration_lifecycle


class OAuthSub2ApiCase(PostgresTestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        log_root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(run_log, "_LOG_ROOT", log_root))
        stack.enter_context(patch.object(run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        stack.enter_context(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        stack.enter_context(patch.object(account_task_store, "_SCHEMA", self.schema))
        stack.enter_context(patch.object(account_task_store, "_READY_KEY", ""))
        stack.enter_context(patch.object(service, "_feature_ready", return_value=(True, "")))
        stack.enter_context(patch.object(sub2api_client, "configured_backend_identity", return_value="backend-test"))
        integration_lifecycle.initialize_legacy_task_store()
        # Each native test truncates the capability marker but retains readiness.
        integration_lifecycle.operation_reset_ready()
        integration_lifecycle.operation_init()
        install_native_settlement_fixture(self)
        self.email = "oauth-sub2api@example.test"
        self.account_id = other_records.create_account( {
            "email": self.email, "account_status": "active",
        })
        self.filename = "codex-oauth-sub2api@example.test-free.json"
        self.credential = {
            "email": self.email, "type": "codex", "account_id": "oauth-account",
            "access_token": "synthetic-new-access", "refresh_token": "synthetic-new-refresh",
        }

    def _execute(self, *, enabled=True, confirmed=True, sync_error=None, credential=None, cancelled=False, saved_snapshot=True, targets=None):
        task = service.operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=self.account_id, email=self.email,
            data={"config_snapshot": {"oauth_driver": "protocol", "auto_upload_sub2api": enabled},
                  **({"sub2api_targets": targets} if targets else {})} if saved_snapshot else {},
        )
        route = Mock(proxy_url=None, provider="test", mode="direct", region="")
        route.public_dict.return_value = {"network_route": "test-direct"}
        cancellation = {"requested": False}

        def authorize(*args, **kwargs):
            if confirmed:
                codex_store.save_codex_credential_record(self.filename, credential or self.credential)
            cancellation["requested"] = cancelled
            return {
                "ok": confirmed, "status": "success" if confirmed else "failed",
                "credential_confirmed": confirmed,
                "file_path": f"/logical/credentials/{self.filename}" if confirmed else None,
                "message": "Codex 凭证已保存" if confirmed else "授权失败",
            }

        with (
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch.object(service, "_config_snapshot", return_value={"oauth_driver": "protocol", "auto_upload_sub2api": True}),
            patch.object(oauth, "run_codex_oauth", side_effect=authorize) as grant,
            patch.object(service.CancellationToken, "requested", side_effect=lambda **kwargs: cancellation["requested"]),
            patch.object(
                sub2api_client, "upload_and_enable_configured_codex_oauth_credential",
                create=True, side_effect=sync_error,
                return_value={"ok": True, "uploaded": True, "enabled": True, "sub2api_account_id": 42,
                              "backend_identity": "backend-test"},
            ) as upload,
        ):
            self._oauth_grant = grant
            self._sub2api_upload = upload
            run_id = int(task["run"]["id"])
            returned = service._execute_run(run_id)
            self.settlement_fixture.wait_for_run_released(run_id)
        run = service.operation_task_store.get_run(int(task["run"]["id"]))
        row = integration_record_reads.find_codex_credential_by_filename( self.filename)
        return returned, run, row, upload
