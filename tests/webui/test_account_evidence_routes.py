"""账号设备证据与查活日志的只读 HTTP 契约。"""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from webui.app import create_app


class AccountEvidenceRoutesTests(unittest.TestCase):
    def setUp(self):
        app = create_app(auth_code="evidence-route-test")
        app.config["TESTING"] = True
        self.client = app.test_client()
        self.headers = {"X-Auth-Code": "evidence-route-test"}
        self.account = {"id": 42, "email": " evidence@example.test "}

    def get(self, path, **query):
        return self.client.get(path, query_string=query, headers=self.headers)

    def log_file(self, content=None):
        with tempfile.NamedTemporaryFile(prefix="turb-evidence-", delete=False) as file:
            path = Path(file.name)
            if content is not None:
                file.write(content)
        self.addCleanup(path.unlink, missing_ok=True)
        if content is None:
            path.unlink()
        return path

    def test_device_evidence_returns_all_items_and_combined_coverage(self):
        items = [
            {"capture_kind": "registration", "missing_fields": ["timezone", "ip", 7]},
            {"capture_kind": "operation", "missing_fields": ["ip", "locale"]},
        ]
        with patch("core.db.get_account", return_value=self.account) as account, patch(
            "core.storage.accounts.device_snapshots.list_snapshot_metadata", return_value=items,
        ) as metadata:
            response = self.get("/api/accounts/42/device-evidence")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {
            "ok": True, "account_id": 42, "kind": None, "items": items,
            "coverage": {"available": True, "captured_count": 2,
                         "missing_fields": ["ip", "locale", "timezone"]},
        })
        account.assert_called_once_with(42)
        metadata.assert_called_once_with(42, "evidence@example.test")

    def test_device_evidence_kind_filters_items_and_coverage(self):
        registration = {"capture_kind": "registration", "missing_fields": ["ip"]}
        operation = {"capture_kind": "operation", "missing_fields": ["timezone"]}
        with patch("core.db.get_account", return_value=self.account), patch(
            "core.storage.accounts.device_snapshots.list_snapshot_metadata",
            return_value=[registration, operation],
        ):
            for kind, item in (("registration", registration), ("operation", operation)):
                with self.subTest(kind=kind):
                    response = self.get("/api/accounts/42/device-evidence", kind=f" {kind.upper()} ")
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.get_json(), {
                        "ok": True, "account_id": 42, "kind": kind, "items": [item],
                        "coverage": {"available": True, "captured_count": 1,
                                     "missing_fields": item["missing_fields"]},
                    })

    def test_device_evidence_missing_account_is_404_without_metadata_read(self):
        with patch("core.db.get_account", return_value=None), patch(
            "core.storage.accounts.device_snapshots.list_snapshot_metadata",
        ) as metadata:
            response = self.get("/api/accounts/42/device-evidence")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json(), {"ok": False, "error": "账号不存在"})
        metadata.assert_not_called()

    def test_device_evidence_invalid_kind_is_400_without_metadata_read(self):
        with patch("core.db.get_account", return_value=self.account), patch(
            "core.storage.accounts.device_snapshots.list_snapshot_metadata",
        ) as metadata:
            response = self.get("/api/accounts/42/device-evidence", kind="unknown")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json(), {
            "ok": False, "error": "kind 只支持 registration、operation",
        })
        metadata.assert_not_called()

    def test_device_evidence_metadata_failure_is_503(self):
        with patch("core.db.get_account", return_value=self.account), patch(
            "core.storage.accounts.device_snapshots.list_snapshot_metadata",
            side_effect=RuntimeError("synthetic metadata error"),
        ), self.assertLogs("webui.app", level="ERROR"):
            response = self.get("/api/accounts/42/device-evidence")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json(), {"ok": False, "error": "设备证据读取失败"})

    def test_live_check_log_empty_email_is_400_without_log_lookup(self):
        with patch("core.accounts.liveness.protocol.legacy.log_path") as log_path, patch(
            "core.accounts.liveness.service.is_checking",
        ) as checking:
            response = self.get("/api/accounts/live-check-log", email="  ")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json(), {"ok": False, "error": "email 为空"})
        log_path.assert_not_called()
        checking.assert_not_called()

    def test_live_check_log_missing_file_returns_running_state(self):
        with patch("core.accounts.liveness.protocol.legacy.log_path", return_value=self.log_file()) as log_path, patch(
            "core.accounts.liveness.service.is_checking", return_value=True,
        ) as checking:
            response = self.get("/api/accounts/live-check-log", email=" log@example.test ")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"ok": True, "log": "", "running": True})
        log_path.assert_called_once_with("log@example.test")
        checking.assert_called_once_with("log@example.test")

    def test_live_check_log_returns_last_80000_bytes_with_utf8_replacement(self):
        # 截断位置落在“设”的最后一个字节，尾部保留 79,999 个 ASCII 字节。
        path = self.log_file("前文设".encode("utf-8") + b"x" * 79_999)
        with patch("core.accounts.liveness.protocol.legacy.log_path", return_value=path) as log_path, patch(
            "core.accounts.liveness.service.is_checking", return_value=False,
        ) as checking:
            response = self.get("/api/accounts/live-check-log", email="log@example.test")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {
            "ok": True, "log": "\ufffd" + "x" * 79_999, "running": False,
        })
        log_path.assert_called_once_with("log@example.test")
        checking.assert_called_once_with("log@example.test")
