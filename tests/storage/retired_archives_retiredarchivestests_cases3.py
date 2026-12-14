"""RetiredArchivesTests 的分组测试；原测试类保留收集身份和生命周期。"""

from __future__ import annotations
from tests.storage_support import retired_state_facts as retired_state
import gzip
import importlib
import os
from unittest.mock import patch
from tests.storage_support import retired_archives_legacy_facts1


class RetiredArchivesTestsCases3:
    def test_crc_corruption_never_deletes_even_a_fully_retired_archive(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="extract_link")], runs=[]))
        content = bytearray(path.read_bytes())
        content[-8] ^= 0xFF
        path.write_bytes(content)
        self.schedule()
        with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
            self.module().drain_archives()
        self.assertEqual(path.read_bytes(), bytes(content))
        self.assertEqual(self.pending()[0]["attempts"], 1)

    def test_source_replaced_during_rewrite_is_preserved_and_retried(self):
        path = self.archive(
            dict(tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")], runs=[]), 1
        )
        other = self.archive(dict(tasks=[dict(id=3, task_type="refresh_at")], runs=[]), 2)
        replacement = other.read_bytes()
        other.unlink()
        self.schedule()
        module = self.module()
        original_check = module._unchanged
        count = 0

        def replace_during_second_check(directory, raw, name, version):
            nonlocal count
            count += 1
            if count == 2:
                other.write_bytes(replacement)
                os.replace(other, path)
            original_check(directory, raw, name, version)

        with patch.object(module, "_unchanged", side_effect=replace_during_second_check):
            with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
                module.drain_archives()
        self.assertEqual(path.read_bytes(), replacement)
        self.assertEqual(self.pending()[0]["attempts"], 1)
        module.drain_archives()
        self.assertEqual(path.read_bytes(), replacement)
        self.assertEqual(self.pending(), [])

    def test_streams_large_log_arrays_without_unbounded_reads_or_json_load(self):
        chunks = [dict(run_id=12, task_id=2, kind="chunk", index=index, data="YQ==" * 50000) for index in range(10)]
        path = self.archive(
            dict(
                run_logs=[dict(run_id=11, task_id=1, data="b2xk"), *chunks],
                runs=[dict(id=11, task_id=1), dict(id=12, task_id=2)],
                tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")],
            )
        )
        self.schedule()
        original_read = gzip.GzipFile.read

        def bounded_read(stream, size=-1):
            if size < 0 or size > 64 * 1024:
                raise AssertionError("归档读取必须分块")
            return original_read(stream, size)

        with (
            patch("json.load", side_effect=AssertionError("不能整档读取 JSON")),
            patch.object(gzip.GzipFile, "read", bounded_read),
        ):
            self.module().drain_archives()
        self.assertEqual(self.read(path)["run_logs"], chunks)

    def test_limits_reject_oversized_files_and_values_without_modifying_original(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="extract_link", extra="x" * 500)], runs=[]))
        original = path.read_bytes()
        self.schedule()
        for limit in ("_MAX_COMPRESSED", "_MAX_VALUE", "_MAX_EXPANDED"):
            with self.subTest(limit=limit), patch.object(self.module(), limit, 64):
                with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
                    self.module().drain_archives()
                self.assertEqual(path.read_bytes(), original)

    def test_scalar_float_across_read_boundary_in_unknown_array_is_preserved(self):
        path = self.archive(dict(tasks=[], runs=[]))
        prefix = '{"version":1,"tasks":[{"id":1,"task_type":"extract_link"},{"id":2,"task_type":"refresh_at"}],"runs":[],"padding":"'
        suffix = '","extension":['
        padding = "x" * ((64 - (len(prefix) + len(suffix) + len("1.")) % 64) % 64)
        text = prefix + padding + suffix + "1.25,1e30]}"
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            stream.write(text)
        self.schedule()
        with patch.object(self.module(), "_CHUNK", 64):
            self.module().drain_archives()
        self.assertEqual(self.read(path)["extension"], [1.25, 1e30])

    def test_conflicting_task_and_run_identity_is_rejected_before_any_file_changes(self):
        self.schedule()
        cases = (
            (
                dict(id=2, task_type="refresh_at", task_uuid="same"),
                dict(id=1, task_type="extract_link", task_uuid="same"),
                [],
                [],
            ),
            (
                dict(id=2, task_type="refresh_at"),
                dict(id=1, task_type="extract_link"),
                [dict(id=11, task_id=2)],
                [dict(id=11, task_id=1)],
            ),
            (
                dict(id=2, task_type="refresh_at"),
                dict(id=1, task_type="extract_link"),
                [dict(id=12, task_id=2, run_uuid="same")],
                [dict(id=11, task_id=1, run_uuid="same")],
            ),
        )
        for keep_task, old_task, keep_runs, old_runs in cases:
            with self.subTest(keep_runs=keep_runs):
                retired_state.clear_archive_pending()
                retired_state.clear_archive_identities()
                a = self.archive(dict(tasks=[old_task], runs=old_runs), 1)
                b = self.archive(dict(tasks=[keep_task], runs=keep_runs), 2)
                original = (a.read_bytes(), b.read_bytes())
                self.schedule()
                with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
                    self.module().drain_archives()
                self.assertEqual((a.read_bytes(), b.read_bytes()), original)
                self.assertIn(
                    "retired_features_archive_conflicting_identity", [row["last_error_code"] for row in self.pending()]
                )

    def test_database_error_releases_session_lock_and_preserves_retry_marker(self):
        path = self.archive(
            dict(tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")], runs=[])
        )
        original = path.read_bytes()
        self.schedule()

        from tests.storage_support.archive_lock_probe import archive_lock_probe, failed_lookup

        with archive_lock_probe() as observer:
            with patch.object(self.module(), "_scope", side_effect=failed_lookup):
                with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
                    self.module().drain_archives()
            self.assertTrue(observer.acquired(), "数据库错误后不能把会话锁留在连接池")
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.pending()[0]["last_error_code"], "DivisionByZero")
        self.module().drain_archives()
        self.assertEqual(self.read(path)["tasks"], [dict(id=2, task_type="refresh_at")])

    def test_pending_files_bridge_drains_archives_without_bootstrap_queue(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="extract_link")], runs=[]))
        self.schedule()
        self.assertIsNone(
            retired_archives_legacy_facts1.pending_files_bridge_drains_archives_without_bootstrap_queue_statement_1()[
                0
            ]["name"]
        )
        importlib.import_module("core.storage.retired_features").drain_pending_files()
        self.assertFalse(path.exists())
        self.assertEqual(self.pending(), [])

    def test_run_with_conflicting_task_id_and_uuid_is_preserved(self):
        path = self.archive(
            dict(
                tasks=[
                    dict(id=1, task_uuid="old", task_type="extract_link"),
                    dict(id=2, task_uuid="keep", task_type="refresh_at"),
                ],
                runs=[dict(id=11, task_id=2, task_uuid="old")],
            )
        )
        original = path.read_bytes()
        self.schedule()
        with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
            self.module().drain_archives()
        self.assertEqual(path.read_bytes(), original)
