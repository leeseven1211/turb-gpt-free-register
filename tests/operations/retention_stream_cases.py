"""流式归档的stream回归。"""
from core.storage.operations import store
from tests.storage_support import operations_stream_mutations as fixture


class RetentionStreamCases:
    def test_archive_callback_releases_business_tables_and_preserves_v1(self):
        task_id = self._seed_task()
        run_id = self._seed_run(task_id)
        expected = {}

        def observe_legacy(snapshot):
            expected.update(snapshot)
            raise ValueError("读取旧快照后回滚")

        with self.assertRaisesRegex(ValueError, "读取旧快照后回滚"):
            store.cleanup_terminal_history(retention_days=7, archive=observe_legacy)

        def archive_stream(metadata, sections, *, check_cancel):
            self.assertIsNone(check_cancel)
            self.assertEqual(1, metadata["version"])
            self.assertEqual(list(expected)[4:], list(sections))
            # Stop in the middle of an event page, exactly where the original cursor held its transaction.
            first_event = next(sections["events"])
            fixture.verify_archive_released_locks(task_id, run_id)
            self.assertEqual((1, 5), self._retained_rows())
            for name, rows in sections.items():
                self.assertIs(iter(rows), rows)
                self.assertEqual(expected[name], [first_event, *rows] if name == "events" else list(rows))
            return {"verified": True}

        result = store.cleanup_terminal_history(retention_days=7, archive_stream=archive_stream)

        self.assertEqual(1, result["deleted_tasks"])
        self.assertEqual({"verified": True}, result["archive"])
        self.assertEqual((0, 0), self._retained_rows())


    def test_return_before_consuming_all_sections_rolls_back(self):
        self._seed_task()

        def archive_stream(_metadata, sections, *, check_cancel):
            next(sections["events"])
            return {"verified": True}

        with self.assertRaisesRegex(RuntimeError, "归档分段未完整读取"):
            store.cleanup_terminal_history(retention_days=7, archive_stream=archive_stream)
        self.assertEqual((1, 5), self._retained_rows())


    def test_archive_exception_preserves_candidate_and_its_events(self):
        self._seed_task()

        def archive_stream(_metadata, sections, *, check_cancel):
            next(sections["events"])
            raise OSError("归档写入失败")

        with self.assertRaisesRegex(OSError, "归档写入失败"):
            store.cleanup_terminal_history(retention_days=7, archive_stream=archive_stream)
        self.assertEqual((1, 5), self._retained_rows())


    def test_stop_after_archive_consumption_rolls_back_before_delete(self):
        self._seed_task()
        stopping = False

        def check_cancel():
            if stopping:
                raise InterruptedError("归档已停止")

        def archive_stream(_metadata, sections, *, check_cancel):
            nonlocal stopping
            for rows in sections.values():
                list(rows)
            stopping = True
            return {"verified": True}

        with self.assertRaisesRegex(InterruptedError, "归档已停止"):
            store.cleanup_terminal_history(
                retention_days=7,
                archive_stream=archive_stream,
                check_cancel=check_cancel,
            )
        self.assertEqual((1, 5), self._retained_rows())
