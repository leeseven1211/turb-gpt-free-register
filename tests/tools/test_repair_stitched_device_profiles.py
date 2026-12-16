"""隔离测试：验证历史缝合设备画像修复 CLI 与纯 ORM 存储层的扫描、修复、幂等、并发围栏及回滚语义。"""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cryptography.fernet import Fernet

from config.browser import validate_browser_profile
from core.accounts.device_profile_service import build_protocol_identity, resolve_account_device_identity
from core.storage import postgres
from core.storage.migrations import repair_stitched_device_payload as payload_mod
from tests.storage_support import stitched_device_repair as fixture
from tests.support_pg import PostgresTestCase
from tools.migrations import repair_stitched_device_profiles as tool


class StitchedDeviceProfileRepairTests(PostgresTestCase):
    def setUp(self):
        self.key = Fernet.generate_key().decode()
        self.cipher = Fernet(self.key.encode("ascii"))
        self.key_patch = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": self.key})
        self.key_patch.start()
        self.addCleanup(self.key_patch.stop)
        self.config = tool.Config(postgres.database_url(), self.schema, self.key, "synthetic")
        self.ids = fixture.prepare_stitched_fixture(self.cipher)

    def _run_dry(self, root: Path, prefix: str = "s1"):
        m, r = root / f"{prefix}-manifest.json", root / f"{prefix}-dry.json"
        return m, tool.run(self.config, m, r, apply=False)

    def test_dry_run_apply_verify_idempotent_and_rollback(self):
        before1 = fixture.read_profile_state(self.ids["stitched1"], self.cipher)
        before2 = fixture.read_profile_state(self.ids["stitched2"], self.cipher)
        before_mac = fixture.read_profile_state(self.ids["cleanmac"], self.cipher)
        before_sb = fixture.read_profile_state(self.ids["cleanbackfill"], self.cipher)

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest_path, dry = self._run_dry(root, "first")
            self.assertEqual(dry["total_profiles"], 5)
            self.assertEqual(dry["candidate_count"], 3)
            self.assertEqual(dry["candidate_unarchived"], 2)
            self.assertEqual(dry["candidate_archived"], 1)
            self.assertEqual(dry["unexpired_bad_session_count"], 1)
            self.assertEqual(stat.S_IMODE(manifest_path.stat().st_mode), 0o600)
            self.assertEqual(fixture.read_profile_state(self.ids["stitched1"], self.cipher)["raw_ciphertext"], before1["raw_ciphertext"])

            backup_path, apply_receipt = root / "backup.json", root / "apply.json"
            applied = tool.run(self.config, manifest_path, apply_receipt, backup_path=backup_path, apply=True)
            self.assertTrue(applied["completed"])
            self.assertEqual(applied["results"], {"repaired": 3})
            self.assertEqual(applied["sessions_invalidated"], 1)
            self.assertEqual(stat.S_IMODE(backup_path.stat().st_mode), 0o600)
            backup_text = backup_path.read_text(encoding="utf-8")
            self.assertNotIn("@example.test", backup_text)

            for key, did, expect_sess in (("stitched1", "did-1", True), ("stitched2", "did-2", False), ("stitched3", "did-3", False)):
                after = fixture.read_profile_state(self.ids[key], self.cipher)
                self.assertEqual(after["source"], "legacy_extra_json")
                self.assertEqual(after["last_used_at"], fixture.STAMP_USED)
                self.assertEqual(after["has_session"], expect_sess)
                env = after["envelope"]
                self.assertEqual(env["payload"]["device_id"], did)
                self.assertEqual(env["provenance"]["source_kind"], "legacy_extra_json")
                self.assertEqual(env["provenance"]["repair_policy"], payload_mod._POLICY_NAME)
                bp = env["payload"]["browser_profile"]
                self.assertEqual(bp["browser_os"], "Windows")
                self.assertEqual(bp["chrome_major"], "152")
                self.assertEqual(validate_browser_profile(bp), [])
                ident = resolve_account_device_identity(self.ids[key], f"{key}@example.test", allow_backfill=False)
                self.assertIsNotNone(ident)
                self.assertEqual(validate_browser_profile(ident["browser_profile"]), [])
                self.assertEqual(ident["chrome_identity"]["impersonate"], "chrome152")

            self.assertEqual(fixture.read_profile_state(self.ids["cleanmac"], self.cipher)["raw_ciphertext"], before_mac["raw_ciphertext"])
            after_sb = fixture.read_profile_state(self.ids["cleanbackfill"], self.cipher)
            self.assertEqual(after_sb["raw_ciphertext"], before_sb["raw_ciphertext"])
            self.assertTrue(after_sb["has_session"])

            _, post_dry = self._run_dry(root, "post")
            self.assertEqual(post_dry["candidate_count"], 0)
            self.assertEqual(post_dry["unexpired_bad_session_count"], 0)

            replay = tool.run(self.config, manifest_path, root / "replay.json", backup_path=root / "backup2.json", apply=True)
            self.assertEqual(replay["results"], {"profile_changed": 3})

            # 回滚前置改写 stitched1，验证只回滚未被二次修改的行并跳过 stitched1。
            fixture.mutate_profile_cipher(self.ids["stitched1"], before_mac["raw_ciphertext"])
            rb = tool.run(self.config, None, root / "rb.json", backup_path=backup_path, rollback=True)
            self.assertEqual(rb["results"], {"profile_changed_after_repair": 1, "restored": 2})
            self.assertEqual(rb["sessions_restored"], 1)

            rb2 = fixture.read_profile_state(self.ids["stitched2"], self.cipher)
            self.assertEqual(rb2["raw_ciphertext"], before2["raw_ciphertext"])
            self.assertEqual(rb2["updated_at"], before2["updated_at"])
            self.assertTrue(rb2["has_session"])

    def test_concurrency_guards_and_cli_help(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest_path, _ = self._run_dry(root, "guard")
            fixture.mutate_email(self.ids["stitched1"], "moved@example.test")
            fixture.mutate_profile_cipher(self.ids["stitched2"], "tampered")
            applied = tool.run(self.config, manifest_path, root / "apply.json", backup_path=root / "bak.json", apply=True)
            self.assertEqual(applied["results"], {"account_changed": 1, "profile_changed": 1, "repaired": 1})
            self.assertEqual(applied["sessions_invalidated"], 0)

        script = Path(__file__).resolve().parents[2] / "tools" / "migrations" / "repair_stitched_device_profiles.py"
        help_res = subprocess.run(
            [sys.executable, "-B", str(script), "--help"],
            cwd="/tmp", env=dict(os.environ, PYTHON_DOTENV_DISABLED="1"),
            text=True, capture_output=True, timeout=30,
        )
        self.assertEqual(help_res.returncode, 0, help_res.stderr)
        self.assertIn("--rollback", help_res.stdout)
