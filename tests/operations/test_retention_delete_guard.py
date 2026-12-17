"""隔离库中核验归档保护和清理后的历史快照。"""
from tests.storage_support import operations_stream_mutations as mutations
from tests.operations.support_retention_stream import RetentionStreamFixture
from tests.storage_support import retention_delete_guard as facts
from core.storage.operations import store


class RetentionDeleteGuardTests(RetentionStreamFixture):
    def test_ownership_protects_both_references_until_purge(self):
        target = facts.prepare_references()
        tasks = self._seed_tasks(4)
        self._seed_run(tasks[-1], 1)  # 错开两张表的主键，查错列时不能碰巧命中。
        pairs = []
        for number, (task, relation) in enumerate(zip(tasks, (
            "owned_root", "owned_child", "owned_continuation", "external_blocker",
        )), 1):
            run = self._seed_run(task, number + 10)
            facts.attach(target, task, run, relation)
            if relation == "external_blocker":
                self.assertEqual(1, facts.deletion_outcome(task, run))
                self.assertEqual(1, facts.deletion_outcome(task))
            else:
                self.assertEqual("protected", facts.deletion_outcome(task, run))
                self.assertEqual("protected", facts.deletion_outcome(task))
                pairs.append((task, run))
        expected = [(t, r, t, r) for t, r in pairs]
        expected.append((None, None, tasks[-1], run))
        self.assertEqual(expected, facts.references())
        facts.mark_purge()
        for task, run in pairs:
            self.assertEqual(1, facts.deletion_outcome(task, run))
            self.assertEqual(1, facts.deletion_outcome(task))
        self.assertEqual([(None, None, t, r) for _, _, t, r in expected], facts.references())

    def test_external_task_delete_keeps_snapshots_and_detaches_both_keys(self):
        target = facts.prepare_references()
        task = self._seed_tasks(1)[0]
        run = self._seed_run(task)
        facts.attach(target, task, run, "external_blocker")
        self.assertTrue(facts.rejects_live_detach(task))
        self.assertEqual(1, facts.deletion_outcome(task))
        self.assertEqual([(None, None, task, run)], facts.references())

    def test_purge_allows_cascade_but_preserves_history(self):
        target = facts.prepare_references()
        task = self._seed_tasks(1)[0]
        run = self._seed_run(task)
        facts.attach(target, task, run, "owned_root")
        facts.mark_purge()
        self.assertTrue(facts.rejects_live_detach(task))
        self.assertEqual(1, facts.deletion_outcome(task))
        self.assertEqual([(None, None, task, run)], facts.references())

    def test_task_only_reference_is_protected(self):
        target = facts.prepare_references()
        task = self._seed_tasks(1)[0]
        facts.attach(target, task, None, "owned_root")
        self.assertEqual("protected", facts.deletion_outcome(task))
        self.assertEqual([(task, None, task, 999)], facts.references())

    def test_conflicts_skip_archive_and_advance_to_next_page(self):
        first, second, normal = self._seed_tasks(3)
        mutations.cross_link_event(second, self._seed_run(first))
        result = store.cleanup_terminal_history(retention_days=7, limit=2, archive=self.fail)
        self.assertEqual(2, result["inconsistent_tasks"])
        self.assertIsNotNone(result["next_cursor"])
        archives = []
        result = store.cleanup_terminal_history(retention_days=7, limit=2, archive=archives.append,
                                                after=result["next_cursor"])
        self.assertEqual([normal], [r["id"] for r in archives[0]["tasks"]])
        self.assertEqual((2, 1), self._retained_rows())

    def test_generic_plan_and_history_500(self):
        target = facts.prepare_references()
        ids = self._seed_tasks(500)
        facts.populate_runs(ids)
        deleted, scans, elapsed = facts.generic_plan_probe(target, ids)
        print(f"归档试删 {deleted}，关联表顺扫 {scans[0]}，顺扫返回 {scans[1]}，索引扫描 {scans[2]}，索引取行 {scans[3]}，耗时 {elapsed} 秒")
        self.assertEqual(500, deleted)
        self.assertEqual((500, 0), self._retained_rows())
        self.assertLess(scans[1] + scans[3], len(ids))
        self.assertEqual(0, scans[0])
        self.assertGreaterEqual(scans[2], 2 * len(ids))

        archived, runs = [], []

        def capture(snapshot):
            archived.extend(row["id"] for row in snapshot["tasks"])
            runs.extend(row["task_id"] for row in snapshot["runs"])

        cursor = None
        for _ in range(20):
            result = store.cleanup_terminal_history(retention_days=7, archive=capture, after=cursor)
            self.assertFalse(result.get("retry"))
            cursor = result["next_cursor"]
            if cursor is None:
                break
        self.assertIsNone(cursor)
        self.assertCountEqual(ids, archived)
        self.assertCountEqual(ids, runs)
        self.assertEqual((0, 0), self._retained_rows())
        self.assertEqual(5000, len(facts.references()))
