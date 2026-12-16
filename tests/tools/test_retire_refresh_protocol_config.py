"""旧配置 bootstrap 清理仅删除完整赋值，保留其他原始字节。"""
from contextlib import ExitStack, nullcontext
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch

from tools.maintenance.retire_refresh_protocol_config import retire, strip_retired_assignments


class RetiredBootstrapAssignmentsTests(TestCase):
    def test_preserves_other_secret_values_comments_and_crlf(self):
        kept = b'# note\r\nDATABASE_URL="private-fixture"\r\nOTHER=keep\r\n'
        source = kept + b'export OPENAI_PROTOCOL_VERSION="v3"\r\n'
        cleaned, keys = strip_retired_assignments(source)
        self.assertEqual(cleaned, kept)
        self.assertEqual(keys, ["OPENAI_PROTOCOL_VERSION"])

    def test_removes_duplicate_and_multiline_retired_binding(self):
        source = b"# keep\nACCOUNT_AUTH_V2_ENABLED='false\nignored'\nOPENAI_PROTOCOL_VERSION=v1\nOPENAI_PROTOCOL_VERSION=v3\nEND=yes"
        cleaned, keys = strip_retired_assignments(source)
        self.assertEqual(cleaned, b"# keep\nEND=yes")
        self.assertEqual(keys, ["ACCOUNT_AUTH_V2_ENABLED", "OPENAI_PROTOCOL_VERSION"])

    def test_no_assignment_is_byte_identical(self):
        source = b"# OPENAI_PROTOCOL_VERSION=v2\nNAME='OPENAI_PROTOCOL_VERSION=v3'\n\n"
        self.assertEqual(strip_retired_assignments(source), (source, []))

    def test_invalid_binding_refuses_cleanup(self):
        with self.assertRaisesRegex(ValueError, "bootstrap_parse_failed"):
            strip_retired_assignments(b"BROKEN='\nOPENAI_PROTOCOL_VERSION=v3\n")


class RetirementOrchestrationTests(TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="refresh-retirement-test-"))
        self.addCleanup(self.clean_files)
        self.path = self.folder / ".env"
        self.before = b"OTHER=private-fixture\r\nOPENAI_PROTOCOL_VERSION=v3\r\n"
        self.path.write_bytes(self.before)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch("config.env_loader.env_path", return_value=self.path))
        self.lock = self.stack.enter_context(patch("config.env_loader.env_file_lock", return_value=nullcontext()))
        self.stack.enter_context(patch("core.storage.runtime_config.read_snapshot", return_value=({"OPENAI_PROTOCOL_VERSION": "v3"}, 7)))
        self.command = self.stack.enter_context(patch(
            "core.storage.runtime_config.retire_refresh_protocol_config",
            return_value={"changed": True, "retired_keys": ["OPENAI_PROTOCOL_VERSION"], "revision": 8},
        ))

    def clean_files(self):
        for item in self.folder.iterdir():
            item.unlink()
        self.folder.rmdir()

    def test_preview_never_locks_writes_or_returns_raw_values(self):
        report = retire()
        self.assertFalse(report["applied"])
        self.command.assert_not_called()
        self.lock.assert_not_called()
        self.assertEqual(self.path.read_bytes(), self.before)
        self.assertEqual(list(self.folder.iterdir()), [self.path])
        self.assertNotIn("private-fixture", str(report))
        self.assertNotIn("v3", str(report))

    def test_revision_conflict_preserves_bootstrap_without_command(self):
        report = retire(apply=True, expected_revision=6)
        self.assertEqual(report["reason"], "revision_conflict")
        self.command.assert_not_called()
        self.assertEqual(self.path.read_bytes(), self.before)

    def test_database_cas_failure_never_rewrites_bootstrap(self):
        self.command.side_effect = RuntimeError("fixture CAS conflict")
        with self.assertRaisesRegex(RuntimeError, "fixture CAS conflict"):
            retire(apply=True, expected_revision=7)
        self.assertEqual(self.path.read_bytes(), self.before)

    def test_success_preserves_other_bytes_and_private_backup(self):
        report = retire(apply=True, expected_revision=7)
        self.assertTrue(report["ok"])
        self.assertTrue(report["applied"])
        self.command.assert_called_once_with(expected_revision=7, expected_values={"OPENAI_PROTOCOL_VERSION": "v3"})
        self.assertEqual(self.path.read_bytes(), b"OTHER=private-fixture\r\n")
        backups = list(self.folder.glob(".env.before-refresh-retirement-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), self.before)
        self.assertEqual(backups[0].stat().st_mode & 0o777, 0o600)

    def test_file_replace_failure_reports_committed_database(self):
        with patch.object(Path, "replace", side_effect=PermissionError("fixture denied")):
            report = retire(apply=True, expected_revision=7)
        self.assertFalse(report["ok"])
        self.assertTrue(report["applied"])
        self.assertEqual(report["reason"], "bootstrap_cleanup_failed")
        self.assertEqual(report["database"]["revision"], 8)
        self.assertEqual(self.path.read_bytes(), self.before)

    def test_post_commit_read_failure_reports_partial_and_keeps_primary_reason(self):
        read = Path.read_bytes
        denied = False

        def read_current(path):
            if path == self.path and denied:
                raise PermissionError("fixture read denied")
            return read(path)

        def command(**kwargs):
            nonlocal denied
            denied = True
            return {"revision": 8}

        self.command.side_effect = command
        with patch.object(Path, "read_bytes", read_current), patch.object(Path, "unlink", side_effect=PermissionError("fixture cleanup denied")):
            report = retire(apply=True, expected_revision=7)
        self.assertFalse(report["ok"])
        self.assertTrue(report["applied"])
        self.assertEqual(report["database"]["revision"], 8)
        self.assertEqual(report["reason"], "bootstrap_cleanup_failed")
