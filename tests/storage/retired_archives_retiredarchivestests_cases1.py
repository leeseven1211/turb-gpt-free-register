"""RetiredArchivesTests 的分组测试；原测试类保留收集身份和生命周期。"""

from __future__ import annotations
from tests.storage_support import retired_state_facts as retired_state
import base64
import stat
from tests.storage_support import retired_archives_transaction_facts1


class RetiredArchivesTestsCases1:
    def test_mixed_archive_removes_only_retired_relations_and_keeps_original_log_chunks(self):
        keep_log = [
            dict(
                run_id=12,
                task_id=2,
                log_ref="run:12",
                kind="chunk",
                index=0,
                encoding="base64",
                data=base64.b64encode(b"keep\x00\xffpassword=original").decode(),
            ),
            dict(
                run_id=12,
                task_id=2,
                log_ref="run:12",
                kind="manifest",
                available=True,
                chunks=1,
                size=28,
                sha256="original",
                source_version=[1, 2, 3],
            ),
        ]
        keep_task = dict(
            id=2,
            task_uuid="keep-task",
            task_type="c2a_auto_inspection",
            batch_id=7,
            source_system="account_action_tasks",
            source_id="42",
            arbitrary={"password": "unchanged"},
        )
        path = self.archive(
            dict(
                tasks=[
                    dict(
                        id=1,
                        task_uuid="old-task",
                        task_type="account_inspection",
                        batch_id=7,
                        source_system="account_action_tasks",
                        source_id="41",
                    ),
                    keep_task,
                ],
                runs=[
                    dict(id=11, run_uuid="old-run", task_id=1, batch_id=7),
                    dict(id=12, run_uuid="keep-run", task_id=2, batch_id=7),
                ],
                events=[dict(id=21, task_id=1, run_id=11), dict(id=22, task_id=2, run_id=12)],
                resources=[dict(id=31, run_id=11), dict(id=32, run_id=12, account_id=1)],
                leases=[dict(run_id=11, account_id=2), dict(run_id=12, account_id=1)],
                batch_items=[dict(id=41, batch_id=7, task_id=1), dict(id=42, batch_id=7, task_id=2)],
                batches=[dict(id=7, batch_type="account_inspection", details="共享批次")],
                projection_queue=[dict(id=51, batch_id=7)],
                dependencies=[
                    dict(id=61, parent_source_system="account_action_tasks", parent_source_id="41"),
                    dict(id=62, parent_source_system="accounts", parent_source_id="1"),
                ],
                diagnostic_revisions=[dict(id=71, run_uuid="old-run"), dict(id=72, run_uuid="keep-run")],
                diagnostic_manifests=[dict(id=81, task_uuid="old-task"), dict(id=82, task_uuid="keep-task")],
                provider_jobs=[dict(id=91, run_id=11)],
                payment_orders=[dict(id=92, task_id=1)],
                run_logs=[dict(run_id=11, task_id=1, log_ref="run:11", kind="chunk", data="b2xk"), *keep_log],
                extension=[dict(account_id=1, content="未知段原样保留")],
                extra_metadata={"password": "保留"},
            )
        )
        path.chmod(0o640)
        self.assertEqual(self.schedule(), 1)
        self.assertEqual(len(self.read(path)["tasks"]), 2, "调度事务不能修改文件")
        self.module().drain_archives()
        result = self.read(path)
        self.assertEqual(result["tasks"], [keep_task])
        for section, expected in (
            ("runs", 12),
            ("events", 22),
            ("resources", 32),
            ("batch_items", 42),
            ("diagnostic_revisions", 72),
            ("diagnostic_manifests", 82),
            ("dependencies", 62),
        ):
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
        path = self.archive(
            dict(
                tasks=[dict(id=1, task_type="extract_link", batch_id=7)],
                runs=[dict(id=11, task_id=1)],
                events=[dict(task_id=1, run_id=11)],
                batches=[dict(id=7, batch_type="extract_link")],
                projection_queue=[dict(batch_id=7)],
                run_logs=[dict(log_ref="run:11", data="b2xk")],
            )
        )
        self.schedule()
        self.module().drain_archives()
        self.assertFalse(path.exists())
        self.assertTrue(self.archive_root.is_dir())
        self.assertEqual(self.pending(), [])
        self.module().drain_archives()

    def test_unchanged_archive_keeps_exact_compressed_bytes_and_inode(self):
        path = self.archive(
            dict(
                tasks=[dict(id=1, task_type="refresh_at")],
                runs=[dict(id=11, task_id=1)],
                run_logs=[dict(run_id=11, data="b2xk")],
            )
        )
        original, inode = path.read_bytes(), path.stat().st_ino
        self.schedule()
        self.module().drain_archives()
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(path.stat().st_ino, inode)

    def test_old_dedicated_provider_sections_are_removed_without_account_id_guessing(self):
        path = self.archive(
            dict(
                tasks=[dict(id=1, task_type="refresh_at")],
                runs=[],
                provider_jobs=[dict(account_id=1, result="退役专属表")],
                payment_orders=[dict(id=20, account_id=1)],
                resources=[dict(id=1, account_id=1)],
                extension=[dict(task_type="extract_link")],
            )
        )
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
        retired_state.clear_archive_pending()
        with self.assertRaisesRegex(RuntimeError, "回滚"):
            retired_archives_transaction_facts1.failed_transaction_does_not_schedule_and_does_not_modify_archive_facts_2()
        self.assertEqual(self.pending(), [])
        self.module().drain_archives()
        self.assertTrue(path.exists())
