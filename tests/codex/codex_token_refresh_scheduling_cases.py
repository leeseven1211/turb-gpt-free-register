"""CodexOauthMetadataTests：scheduling 场景，沿用原测试类收集与夹具。"""
import json
from unittest.mock import patch
from core.codex import token_refresh_service as service


class CodexTokenRefreshSchedulingCases:
    def test_sub2_sync_skips_linked_deactivated_account(self):
        row = {
            "filename": "codex-sync-dead.json",
            "email": "sync-dead@example.com",
            "sub2_uploaded_count": 1,
        }
        with (
            patch.object(service._cfg, "CODEX_TOKEN_AUTO_SYNC_SUB2API", True),
            patch.object(service.db, "get_codex_account", return_value=row),
            patch.object(service.db, "get_account_by_email", return_value={"account_status": "deactivated"}),
            patch.object(service.db, "read_codex_credential", return_value=(
                json.dumps({"email": "sync-dead@example.com", "refresh_token": "refresh"}),
                row["filename"],
            )),
            patch.object(service.db, "mark_codex_sub2_uploaded"),
            patch("core.integrations.sub2api.client.upload_configured_codex_oauth_credential") as upload,
        ):
            result = service._sync_sub2_if_needed(row["filename"])

        self.assertEqual("blocked", result["status"])
        self.assertEqual("account_deactivated", result["error_code"])
        upload.assert_not_called()
