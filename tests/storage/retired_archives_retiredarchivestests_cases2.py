"""RetiredArchivesTests 的分组测试；原测试类保留收集身份和生命周期。"""

from __future__ import annotations
from tests.storage_support import retired_state_facts as retired_state
import gzip
import json
import os
from unittest.mock import patch


class RetiredArchivesTestsCases2:
    def test_failed_replace_preserves_original_and_durable_retry(self):
        path = self.archive(
            dict(tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")], runs=[])
        )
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
        retired_state.insert_archive_path(str(outside))
        with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
            self.module().drain_archives()
        self.assertEqual(outside.read_bytes(), "保留".encode())

    def test_new_database_without_queue_is_safe(self):
        self.module().drain_archives()

    def test_event_only_fragments_use_other_archive_identity_in_both_file_orders(self):
        for offset, final_serial, fragment_serial in ((0, 1, 2), (100, 4, 3)):
            with self.subTest(final_serial=final_serial):
                final = self.archive(
                    dict(
                        tasks=[dict(id=1 + offset, task_type="extract_link")],
                        runs=[dict(id=11 + offset, task_id=1 + offset)],
                    ),
                    final_serial,
                )
                fragment = self.archive(
                    dict(
                        tasks=[],
                        runs=[],
                        events=[dict(id=21, task_id=1 + offset, run_id=11 + offset), dict(id=22, task_id=2 + offset)],
                    ),
                    fragment_serial,
                )
                self.schedule()
                self.module().drain_archives()
                self.assertFalse(final.exists())
                self.assertEqual(self.read(fragment)["events"], [dict(id=22, task_id=2 + offset)])
                self.assertEqual(retired_state.archive_identities(), [])

    def test_partial_retry_keeps_cross_archive_identity_after_final_archive_was_deleted(self):
        final = self.archive(dict(tasks=[dict(id=1, task_type="extract_link")], runs=[dict(id=11, task_id=1)]), 1)
        fragment = self.archive(dict(tasks=[], runs=[], events=[dict(task_id=1, run_id=11), dict(task_id=2)]), 2)
        self.schedule()
        with patch("core.storage.retired_archives.os.replace", side_effect=PermissionError("暂不可替换")):
            with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
                self.module().drain_archives()
        self.assertFalse(final.exists())
        self.assertTrue(fragment.exists())
        self.assertTrue(retired_state.archive_identities())
        self.module().drain_archives()
        self.assertEqual(self.read(fragment)["events"], [dict(task_id=2)])
        self.assertEqual(retired_state.archive_identities(), [])

    def test_retry_after_mixed_replace_before_queue_commit_keeps_original_identity(self):
        mixed = self.archive(
            dict(
                tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")],
                runs=[dict(id=11, task_id=1), dict(id=12, task_id=2)],
            ),
            1,
        )
        fragment = self.archive(
            dict(tasks=[], runs=[], events=[dict(task_id=1, run_id=11), dict(task_id=2, run_id=12)]), 2
        )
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
        old = self.archive(
            dict(
                tasks=[dict(id=1, task_type="extract_link", batch_id=7)],
                runs=[],
                batches=[dict(id=7, batch_type="extract_link")],
                projection_queue=[dict(batch_id=7)],
            ),
            1,
        )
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
        path = self.archive(
            dict(
                runs=[dict(id=11, task_id=1)],
                events=[dict(task_id=1)],
                tasks=[dict(id=1, task_type="extract_link"), dict(id=2, task_type="refresh_at")],
                extension=extension,
                extract_link_payment_orders=[dict(id=1, task_id=1)],
            )
        )
        self.schedule()
        self.module().drain_archives()
        result = self.read(path)
        self.assertEqual(result["extension"], extension)
        self.assertEqual(result["extract_link_payment_orders"], [])
        self.assertEqual(result["events"], [])
