"""任务读取的transactions主题回归。"""
from core import operation_task_store
from tests.storage_support import operations_read_datasets as read_facts
from tests.storage_support import operations_read_probes as probe


class OperationReadTransactionsCases:
    def test_public_lists_disable_jit_only_for_their_own_read_transactions(self):
        original = probe.current_jit()
        with probe.trace_jit_modes() as modes:
            for filters in ({}, {"status": "failed"}, {"status": "failed", "result": "超时"}):
                with self.subTest(filters=filters):
                    modes.clear()
                    operation_task_store.list_tasks(public_status=True, page_size=20, **filters)
                    self.assertEqual({"列表": "off", "筛选统计": "off"}, modes)
            modes.clear()
            operation_task_store.list_tasks(public_status=True, status="running", include_facets=False, page=2)
            self.assertEqual({"列表": "off"}, modes)
            modes.clear()
            operation_task_store.list_tasks(public_status=False, page_size=20, task_type="report")
            self.assertEqual({"列表": original, "筛选统计": original}, modes)
            modes.clear()
            self.assertEqual("on", probe.list_with_caller_jit_on())
            self.assertEqual({"列表": "on", "筛选统计": "on"}, modes)
        self.assertEqual(original, probe.current_jit())


    def test_only_public_running_pages_without_facets_or_other_filters_prescreen(self):
        defaults = dict(public_status=True, include_facets=False, status="running", page_size=3)
        with probe.trace_running_candidates() as recorded:
            for page in (1, 40):
                recorded.clear()
                operation_task_store.list_tasks(**defaults, page=page)
                self.assertEqual([("running", 3, (page - 1) * 3)], recorded)
            for filters in (
                {"status": " RUNNING "}, {"status": "queued"}, {"public_status": False},
                {"include_facets": True}, {"task_type": "x"}, {"source": "x"}, {"q": " "},
                {"batch_id": 0}, {"task_id": "#1"}, {"target": "x"}, {"target_status": "ready"},
                {"batch": "x"}, {"run_count": "0"}, {"stage": "x"}, {"result": "x"},
                {"created_from": "2020-01-01"}, {"created_to": "2030-01-01"},
            ):
                with self.subTest(filters=filters):
                    recorded.clear()
                    operation_task_store.list_tasks(**(defaults | filters))
                    self.assertEqual([], recorded)


    def test_running_pages_match_full_projection_with_mixed_historical_sources(self):
        read_facts.seed_mixed_running_sources()

        # The full query also normalizes the filter. Compare every display field as well as
        # checking a hand-derived page order, including equal sort times and the empty page.
        expected_pages = [[(2, 21), (7, 71)], [(3, None), (8, 81)], [], []]
        for page, expected in enumerate(expected_pages, 1):
            with self.subTest(page=page):
                options = dict(page=page, page_size=2, include_facets=False, public_status=True)
                full = operation_task_store.list_tasks(status=" RUNNING ", **options)
                actual = operation_task_store.list_tasks(status="running", **options)
                self.assertEqual(4, actual["total"])
                self.assertEqual(expected, [(i["id"], i["last_run_id"]) for i in actual["items"]])
                self.assertEqual(full, actual)
