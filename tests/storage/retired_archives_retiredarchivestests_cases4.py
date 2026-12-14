"""RetiredArchivesTests 的分组测试；原测试类保留收集身份和生命周期。"""

from __future__ import annotations


class RetiredArchivesTestsCases4:
    def test_event_with_retired_run_and_kept_task_uuid_is_preserved(self):
        path = self.archive(
            dict(
                tasks=[
                    dict(id=1, task_uuid="old", task_type="extract_link"),
                    dict(id=2, task_uuid="keep", task_type="refresh_at"),
                ],
                runs=[dict(id=11, task_id=1)],
                events=[dict(run_id=11, task_uuid="keep")],
            )
        )
        original = path.read_bytes()
        self.schedule()
        with self.assertRaisesRegex(RuntimeError, "retired_features_archive_cleanup_failed"):
            self.module().drain_archives()
        self.assertEqual(path.read_bytes(), original)
