"""退役任务的离线归档按精确关系清理，测试只使用临时目录和隔离 schema。"""
from __future__ import annotations

import base64
import gzip
import importlib
import json
import os
from pathlib import Path
import stat
import tempfile
from unittest.mock import patch

from psycopg.rows import dict_row
from core.storage import postgres
from tests.support_pg import PostgresTestCase


class RetiredArchivesTests(PostgresTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.archive_root = self.root / "task-center-archives"
        self.archive_root.mkdir()
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {"TASK_RUN_LOG_ROOT": str(self.root),
                               "TURB_LEGACY_LOG_ROOTS": "[]"}).start()

    def module(self):
        try:
            return importlib.import_module("core.storage.retired_archives")
        except ImportError:
            self.fail("缺少退役任务的离线归档清理实现")

    def sql(self, statement, parameters=()):
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute(statement, parameters)
            return cur.fetchall() if cur.description else []

    def archive(self, body, serial=1):
        path = self.archive_root / f"task-center-20261210T010203Z-{serial:08x}.json.gz"
        value = dict(version=1, created_at="2026-12-10T01:02:03Z", cutoff="2026-11-10", retention_days=30)
        value.update(body)
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, separators=(",", ":"))
        return path

    def read(self, path):
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            return json.load(stream)

    def schedule(self):
        with postgres.connect(row_factory=dict_row) as conn:
            return self.module().schedule_archives(conn)

    def pending(self):
        return self.sql(f"SELECT path,attempts,last_error_code FROM {postgres.qualified('retired_feature_archive_cleanup')} ORDER BY path")

    def test_mixed_archive_removes_only_retired_relations_and_keeps_original_log_chunks(self):
        keep_log = [dict(run_id=12, task_id=2, log_ref="run:12", kind="chunk", index=0,
                         encoding="base64", data=base64.b64encode(b"keep\x00\xffpassword=original").decode()),
                    dict(run_id=12, task_id=2, log_ref="run:12", kind="manifest", available=True,
                         chunks=1, size=28, sha256="original", source_version=[1, 2, 3])]
        keep_task = dict(id=2, task_uuid="keep-task", task_type="c2a_auto_inspection", batch_id=7,
                         source_system="account_action_tasks", source_id="42", arbitrary={"password": "unchanged"})
        path = self.archive(dict(
            tasks=[dict(id=1, task_uuid="old-task", task_type="account_inspection", batch_id=7,
                        source_system="account_action_tasks", source_id="41"), keep_task],
            runs=[dict(id=11, run_uuid="old-run", task_id=1, batch_id=7),
                  dict(id=12, run_uuid="keep-run", task_id=2, batch_id=7)],
            events=[dict(id=21, task_id=1, run_id=11), dict(id=22, task_id=2, run_id=12)],
            resources=[dict(id=31, run_id=11), dict(id=32, run_id=12, account_id=1)],
            leases=[dict(run_id=11, account_id=2), dict(run_id=12, account_id=1)],
            batch_items=[dict(id=41, batch_id=7, task_id=1), dict(id=42, batch_id=7, task_id=2)],
            batches=[dict(id=7, batch_type="account_inspection", details="共享批次")],
            projection_queue=[dict(id=51, batch_id=7)],
            dependencies=[dict(id=61, parent_source_system="account_action_tasks", parent_source_id="41"),
                          dict(id=62, parent_source_system="accounts", parent_source_id="1")],
            diagnostic_revisions=[dict(id=71, run_uuid="old-run"), dict(id=72, run_uuid="keep-run")],
            diagnostic_manifests=[dict(id=81, task_uuid="old-task"), dict(id=82, task_uuid="keep-task")],
            provider_jobs=[dict(id=91, run_id=11)], payment_orders=[dict(id=92, task_id=1)],
            run_logs=[dict(run_id=11, task_id=1, log_ref="run:11", kind="chunk", data="b2xk"), *keep_log],
            extension=[dict(account_id=1, content="未知段原样保留")], extra_metadata={"password": "保留"}))
        path.chmod(0o640)
        self.assertEqual(self.schedule(), 1)
        self.assertEqual(len(self.read(path)["tasks"]), 2, "调度事务不能修改文件")
        self.module().drain_archives()
        result = self.read(path)
        self.assertEqual(result["tasks"], [keep_task])
        for section, expected in (("runs", 12), ("events", 22), ("resources", 32),
                                  ("batch_items", 42), ("diagnostic_revisions", 72),
                                  ("diagnostic_manifests", 82), ("dependencies", 62)):
            self.assertEqual([row["id"] for row in result[section]], [expected], section)
        self.assertEqual(result["leases"], [dict(run_id=12, account_id=1)])
        self.assertEqual(result["batches"], [dict(id=7, batch_type="account_inspection", details="共享批次")])
        self.assertEqual(result["projection_queue"], [dict(id=51, batch_id=7)])
        self.assertEqual(result["provider_jobs"], [])
        self.assertEqual(result["payment_orders"], [])
        self.assertEqual(result["run_logs"], keep_log)
        self.assertEqual(result["extension"], [dict(account_id=1, content="未知段原样保留")])
        self.assertEqual(result["extra_metadata"], {"password": "保留"})
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o640)
        self.assertEqual(self.pending(), [])
        original = path.read_bytes()
        self.schedule()
        self.module().drain_archives()
        self.assertEqual(path.read_bytes(), original, "重复执行不能重写无退役内容的文件")

    def test_entirely_retired_archive_is_unlinked_one_file_at_a_time(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="extract_link", batch_id=7)],
                                 runs=[dict(id=11, task_id=1)], events=[dict(task_id=1, run_id=11)],
                                 batches=[dict(id=7, batch_type="extract_link")],
                                 projection_queue=[dict(batch_id=7)], run_logs=[dict(log_ref="run:11", data="b2xk")]))
        self.schedule()
        self.module().drain_archives()
        self.assertFalse(path.exists())
        self.assertTrue(self.archive_root.is_dir())
        self.assertEqual(self.pending(), [])
        self.module().drain_archives()

    def test_unchanged_archive_keeps_exact_compressed_bytes_and_inode(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="refresh_at")],
                                 runs=[dict(id=11, task_id=1)], run_logs=[dict(run_id=11, data="b2xk")]))
        original, inode = path.read_bytes(), path.stat().st_ino
        self.schedule()
        self.module().drain_archives()
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(path.stat().st_ino, inode)

    def test_old_dedicated_provider_sections_are_removed_without_account_id_guessing(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="refresh_at")], runs=[],
                                 provider_jobs=[dict(account_id=1, result="退役专属表")],
                                 payment_orders=[dict(id=20, account_id=1)],
                                 resources=[dict(id=1, account_id=1)], extension=[dict(task_type="extract_link")]))
        self.schedule()
        self.module().drain_archives()
        result = self.read(path)
        self.assertEqual(result["provider_jobs"], [])
        self.assertEqual(result["payment_orders"], [])
        self.assertEqual(result["resources"], [dict(id=1, account_id=1)])
        self.assertEqual(result["extension"], [dict(task_type="extract_link")])

    def test_failed_transaction_does_not_schedule_and_does_not_modify_archive(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="extract_link")], runs=[]))
        self.schedule()
        self.sql(f"DELETE FROM {postgres.qualified('retired_feature_archive_cleanup')}")
        with self.assertRaisesRegex(RuntimeError, "回滚"):
            with postgres.connect(row_factory=dict_row) as conn:
                self.module().schedule_archives(conn)
                raise RuntimeError("回滚")
        self.assertEqual(self.pending(), [])
        self.module().drain_archives()
        self.assertTrue(path.exists())

    def test_failed_replace_preserves_original_and_durable_retry(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")], runs=[]))
        original = path.read_bytes()
        self.schedule()
        with patch("core.storage.retired_archives.os.replace", side_effect=PermissionError("不可替换")):
            with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
                self.module().drain_archives()
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.pending(), [dict(path=str(path), attempts=1, last_error_code="PermissionError")])
        self.module().drain_archives()
        self.assertEqual(self.read(path)["tasks"], [dict(id=2, task_type="refresh_at")])
        self.assertEqual(self.pending(), [])
        self.assertEqual(list(self.archive_root.iterdir()), [path])

    def test_invalid_archive_is_preserved_and_retryable(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="extract_link")], runs=[]))
        with gzip.open(path, "wb") as stream:
            stream.write(b'{"version":1,"tasks":[{"id":1,"task_type":"extract_link"}],"runs":[]}trailing')
        original = path.read_bytes()
        self.schedule()
        with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
            self.module().drain_archives()
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.pending()[0]["attempts"], 1)

    def test_discovery_is_direct_and_rejects_symlinked_archive_directory_and_files(self):
        valid = self.archive(dict(tasks=[dict(id=1, task_type="refresh_at")], runs=[]))
        nested = self.archive_root / "nested"
        nested.mkdir()
        nested_file = nested / "task-center-20261210T010203Z-00000002.json.gz"
        nested_file.write_bytes(valid.read_bytes())
        unrelated = self.archive_root / "unrelated.json.gz"
        unrelated.write_bytes(valid.read_bytes())
        outside = self.root / "outside.json.gz"
        outside.write_bytes(valid.read_bytes())
        link = self.archive_root / "task-center-20261210T010203Z-00000003.json.gz"
        link.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "retired_features_archive_path"):
            self.schedule()
        self.assertTrue(outside.exists())
        link.unlink()
        self.assertEqual(self.schedule(), 1)
        self.module().drain_archives()
        self.assertEqual(nested_file.read_bytes(), valid.read_bytes())
        legacy = self.root / "legacy"
        legacy.mkdir()
        (legacy / "task-center-archives").symlink_to(self.archive_root, target_is_directory=True)
        with patch.dict(os.environ, {"TURB_LEGACY_LOG_ROOTS": json.dumps([str(legacy)])}):
            with self.assertRaisesRegex(ValueError, "retired_features_archive_path"):
                self.schedule()

    def test_queued_outside_path_cannot_be_used_to_delete_any_file(self):
        self.schedule()
        outside = self.root / "task-center-20261210T010203Z-00000001.json.gz"
        outside.write_bytes("保留".encode())
        self.sql(f"INSERT INTO {postgres.qualified('retired_feature_archive_cleanup')}(path) VALUES (%s)", (str(outside),))
        with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
            self.module().drain_archives()
        self.assertEqual(outside.read_bytes(), "保留".encode())

    def test_new_database_without_queue_is_safe(self):
        self.module().drain_archives()

    def test_event_only_fragments_use_other_archive_identity_in_both_file_orders(self):
        for offset, final_serial, fragment_serial in ((0, 1, 2), (100, 4, 3)):
            with self.subTest(final_serial=final_serial):
                final = self.archive(dict(tasks=[dict(id=1 + offset, task_type="extract_link")],
                                          runs=[dict(id=11 + offset, task_id=1 + offset)]), final_serial)
                fragment = self.archive(dict(tasks=[], runs=[], events=[
                    dict(id=21, task_id=1 + offset, run_id=11 + offset), dict(id=22, task_id=2 + offset)]), fragment_serial)
                self.schedule()
                self.module().drain_archives()
                self.assertFalse(final.exists())
                self.assertEqual(self.read(fragment)["events"], [dict(id=22, task_id=2 + offset)])
                self.assertEqual(self.sql(f"SELECT * FROM {postgres.qualified('retired_feature_archive_identities')}"), [])

    def test_partial_retry_keeps_cross_archive_identity_after_final_archive_was_deleted(self):
        final = self.archive(dict(tasks=[dict(id=1, task_type="extract_link")], runs=[dict(id=11, task_id=1)]), 1)
        fragment = self.archive(dict(tasks=[], runs=[], events=[dict(task_id=1, run_id=11), dict(task_id=2)]), 2)
        self.schedule()
        with patch("core.storage.retired_archives.os.replace", side_effect=PermissionError("暂不可替换")):
            with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
                self.module().drain_archives()
        self.assertFalse(final.exists())
        self.assertTrue(fragment.exists())
        self.assertTrue(self.sql(f"SELECT * FROM {postgres.qualified('retired_feature_archive_identities')}"))
        self.module().drain_archives()
        self.assertEqual(self.read(fragment)["events"], [dict(task_id=2)])
        self.assertEqual(self.sql(f"SELECT * FROM {postgres.qualified('retired_feature_archive_identities')}"), [])

    def test_retry_after_mixed_replace_before_queue_commit_keeps_original_identity(self):
        mixed = self.archive(dict(tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")],
                                  runs=[dict(id=11, task_id=1), dict(id=12, task_id=2)]), 1)
        fragment = self.archive(dict(tasks=[], runs=[], events=[dict(task_id=1, run_id=11), dict(task_id=2, run_id=12)]), 2)
        self.schedule()
        replace = os.replace
        def published_before_interrupt(*args, **kwargs):
            replace(*args, **kwargs)
            raise OSError("已发布，但尚未提交队列删除")
        with patch("core.storage.retired_archives.os.replace", side_effect=published_before_interrupt):
            with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
                self.module().drain_archives()
        self.assertEqual(self.read(mixed)["tasks"], [dict(id=2, task_type="refresh_at")])
        self.assertEqual(len(self.read(fragment)["events"]), 2)
        self.assertEqual(len(self.pending()), 2)
        self.module().drain_archives()
        self.assertEqual(self.read(fragment)["events"], [dict(task_id=2, run_id=12)])
        self.assertEqual(self.pending(), [])

    def test_shared_batch_referenced_by_other_archive_is_preserved(self):
        old = self.archive(dict(tasks=[dict(id=1, task_type="extract_link", batch_id=7)], runs=[],
                                batches=[dict(id=7, batch_type="extract_link")], projection_queue=[dict(batch_id=7)]), 1)
        kept = self.archive(dict(tasks=[dict(id=2, task_type="refresh_at", batch_id=7)], runs=[]), 2)
        original = kept.read_bytes()
        self.schedule()
        self.module().drain_archives()
        self.assertEqual(self.read(old)["tasks"], [])
        self.assertEqual(self.read(old)["batches"], [dict(id=7, batch_type="extract_link")])
        self.assertEqual(self.read(old)["projection_queue"], [dict(batch_id=7)])
        self.assertEqual(kept.read_bytes(), original)

    def test_unknown_array_values_and_real_old_payment_section_are_preserved_or_removed_precisely(self):
        extension = [None, False, 0, "", ["未知嵌套"], {"task_id": 1}]
        path = self.archive(dict(runs=[dict(id=11, task_id=1)], events=[dict(task_id=1)],
                                 tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")],
                                 extension=extension, extract_link_payment_orders=[dict(id=1, task_id=1)]))
        self.schedule()
        self.module().drain_archives()
        result = self.read(path)
        self.assertEqual(result["extension"], extension)
        self.assertEqual(result["extract_link_payment_orders"], [])
        self.assertEqual(result["events"], [])

    def test_crc_corruption_never_deletes_even_a_fully_retired_archive(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="extract_link")], runs=[]))
        content = bytearray(path.read_bytes())
        content[-8] ^= 0xff
        path.write_bytes(content)
        self.schedule()
        with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
            self.module().drain_archives()
        self.assertEqual(path.read_bytes(), bytes(content))
        self.assertEqual(self.pending()[0]["attempts"], 1)

    def test_source_replaced_during_rewrite_is_preserved_and_retried(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")], runs=[]), 1)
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
        path = self.archive(dict(run_logs=[dict(run_id=11, task_id=1, data="b2xk"), *chunks],
                                 runs=[dict(id=11, task_id=1), dict(id=12, task_id=2)],
                                 tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")]))
        self.schedule()
        original_read = gzip.GzipFile.read
        def bounded_read(stream, size=-1):
            if size < 0 or size > 64 * 1024:
                raise AssertionError("归档读取必须分块")
            return original_read(stream, size)
        with patch("json.load", side_effect=AssertionError("不能整档读取 JSON")), patch.object(gzip.GzipFile, "read", bounded_read):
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
        text = prefix + padding + suffix + '1.25,1e30]}'
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            stream.write(text)
        self.schedule()
        with patch.object(self.module(), "_CHUNK", 64):
            self.module().drain_archives()
        self.assertEqual(self.read(path)["extension"], [1.25, 1e30])

    def test_conflicting_task_and_run_identity_is_rejected_before_any_file_changes(self):
        self.schedule()
        cases = (
            (dict(id=2, task_type="refresh_at", task_uuid="same"), dict(id=1, task_type="extract_link", task_uuid="same"), [], []),
            (dict(id=2, task_type="refresh_at"), dict(id=1, task_type="extract_link"), [dict(id=11, task_id=2)], [dict(id=11, task_id=1)]),
            (dict(id=2, task_type="refresh_at"), dict(id=1, task_type="extract_link"), [dict(id=12, task_id=2, run_uuid="same")], [dict(id=11, task_id=1, run_uuid="same")]),
        )
        for keep_task, old_task, keep_runs, old_runs in cases:
            with self.subTest(keep_runs=keep_runs):
                self.sql(f"DELETE FROM {postgres.qualified('retired_feature_archive_cleanup')}")
                self.sql(f"DELETE FROM {postgres.qualified('retired_feature_archive_identities')}")
                a = self.archive(dict(tasks=[old_task], runs=old_runs), 1)
                b = self.archive(dict(tasks=[keep_task], runs=keep_runs), 2)
                original = (a.read_bytes(), b.read_bytes())
                self.schedule()
                with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
                    self.module().drain_archives()
                self.assertEqual((a.read_bytes(), b.read_bytes()), original)
                self.assertIn("retired_features_archive_conflicting_identity", [row["last_error_code"] for row in self.pending()])

    def test_database_error_releases_session_lock_and_preserves_retry_marker(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")], runs=[]))
        original = path.read_bytes()
        self.schedule()
        def failed_lookup(conn, values, sources):
            with conn.cursor() as cur:
                cur.execute("SELECT 1/0")
        with postgres.connect(row_factory=dict_row) as observer:
            with patch.object(self.module(), "_scope", side_effect=failed_lookup):
                with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
                    self.module().drain_archives()
            with observer.cursor() as cur:
                key = postgres.qualified("retired_feature_archive_cleanup")
                cur.execute("SELECT pg_try_advisory_lock(hashtext(%s)) AS acquired", (key,))
                self.assertTrue(cur.fetchone()["acquired"], "数据库错误后不能把会话锁留在连接池")
                cur.execute("SELECT pg_advisory_unlock(hashtext(%s))", (key,))
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.pending()[0]["last_error_code"], "DivisionByZero")
        self.module().drain_archives()
        self.assertEqual(self.read(path)["tasks"], [dict(id=2, task_type="refresh_at")])

    def test_pending_files_bridge_drains_archives_without_bootstrap_queue(self):
        path = self.archive(dict(tasks=[dict(id=1, task_type="extract_link")], runs=[]))
        self.schedule()
        self.assertIsNone(self.sql("SELECT to_regclass(%s) AS name", (postgres.qualified("retired_feature_bootstrap_cleanup"),))[0]["name"])
        importlib.import_module("core.storage.retired_features").drain_pending_files()
        self.assertFalse(path.exists())
        self.assertEqual(self.pending(), [])

    def test_run_with_conflicting_task_id_and_uuid_is_preserved(self):
        path = self.archive(dict(tasks=[dict(id=1, task_uuid="old", task_type="extract_link"),
                                        dict(id=2, task_uuid="keep", task_type="refresh_at")],
                                 runs=[dict(id=11, task_id=2, task_uuid="old")]))
        original = path.read_bytes()
        self.schedule()
        with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
            self.module().drain_archives()
        self.assertEqual(path.read_bytes(), original)

    def test_event_with_retired_run_and_kept_task_uuid_is_preserved(self):
        path = self.archive(dict(tasks=[dict(id=1, task_uuid="old", task_type="extract_link"),
                                        dict(id=2, task_uuid="keep", task_type="refresh_at")],
                                 runs=[dict(id=11, task_id=1)], events=[dict(run_id=11, task_uuid="keep")]))
        original = path.read_bytes()
        self.schedule()
        with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
            self.module().drain_archives()
        self.assertEqual(path.read_bytes(), original)
