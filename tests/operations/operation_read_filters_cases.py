"""任务读取的filters主题回归。"""
from core import operation_task_store
from tests.storage_support import operations_read_datasets as read_facts


class OperationReadFiltersCases:
    def test_run_count_facets_and_active_run_selection_keep_their_semantics(self):
        task = operation_task_store.create_runtime_task(
            task_type="read-optimization",
            account_id=901,
            email="read-optimization@example.test",
            trigger="test",
        )
        current_run = task["run"]
        for attempt in range(3):
            operation_task_store.finish_run(
                int(current_run["id"]),
                status="failed",
                error=f"synthetic failure {attempt}",
            )
            current_run = operation_task_store.retry_runtime_task(
                int(task["id"]), trigger=f"retry-{attempt + 1}",
            )

        listed = operation_task_store.list_tasks(page_size=10, task_id=str(task["id"]))

        self.assertEqual(1, listed["total"])
        item = listed["items"][0]
        self.assertEqual(4, item["run_count"])
        self.assertEqual("queued", item["status"])
        self.assertEqual(int(current_run["id"]), int(item["last_run_id"]))
        self.assertEqual(
            [{"value": "4+", "count": 1}],
            listed["facets"]["run_count"],
        )


    def test_each_dependent_filter_builds_all_facets_without_missing_aliases(self):
        task = operation_task_store.create_runtime_task(
            task_type="read-filter-optimization",
            account_id=902,
            email="read-filter-optimization@example.test",
            trigger="test",
        )
        current_run = task["run"]
        for attempt in range(3):
            operation_task_store.finish_run(
                int(current_run["id"]),
                status="failed",
                error=f"synthetic result marker {attempt}",
            )
            current_run = operation_task_store.retry_runtime_task(
                int(task["id"]), trigger=f"retry-{attempt + 1}",
            )
        operation_task_store.finish_run(
            int(current_run["id"]),
            status="failed",
            error="synthetic result marker final",
        )

        filter_cases = (
            ("q", {"q": "read-filter-optimization@example.test"}),
            ("result", {"result": "synthetic result marker final"}),
            ("status", {"status": "failed"}),
            ("stage", {"stage": "complete"}),
            ("run_count", {"run_count": "4+"}),
        )
        for name, filters in filter_cases:
            with self.subTest(filter=name):
                listed = operation_task_store.list_tasks(page_size=10, **filters)
                self.assertEqual(1, listed["total"])
                self.assertEqual(1, len(listed["items"]))
                self.assertEqual(
                    {"task_type", "status", "target_status", "stage", "run_count"},
                    set(listed["facets"]),
                )


    def test_public_page_prefers_latest_run_while_internal_detail_keeps_active(self):
        task = operation_task_store.create_runtime_task(
            task_type="read-active-priority", account_id=None, email="active-priority@example.test")
        active_id = task["run"]["id"]
        newer_id = read_facts.append_newer_terminal_run(task)
        listed = operation_task_store.list_tasks(page_size=10, include_facets=False, public_status=True)
        item = next(value for value in listed["items"] if value["id"] == task["id"])
        self.assertEqual(newer_id, item["last_run_id"])
        self.assertEqual("failed", item["status"])
        self.assertEqual(2, item["run_count"])
        internal = operation_task_store.get_task(task["id"], include_events=False)
        self.assertEqual(active_id, internal["last_run_id"])
        self.assertEqual("queued", internal["status"])


    def test_source_identity_gate_preserves_collisions_missing_rows_and_nulls(self):
        # Both legacy sources may have the same numeric ID. A missing row in
        # the requested source must never borrow fields from the other source.
        fields, rows_by_shape = read_facts.source_identity_shapes()
        full, narrow = rows_by_shape
        self.assertEqual(
            [{key: row[key] for key in ("id", *fields)} for row in full], narrow,
        )
        self.assertEqual(
            ["queued", "failed", "waiting", "waiting", None, "waiting", "failed"],
            [row["effective_status"] for row in narrow],
        )
        self.assertEqual(
            ["queued", "complete", "probe", "probe", "probe", "probe", "complete"],
            [row["effective_progress_stage"] for row in narrow],
        )
        self.assertEqual(
            ["registration-error", "account-error", "raw-native", "raw-missing", None,
             "raw-null-source", "raw-null-id"],
            [row["effective_error_message"] for row in narrow],
        )
        self.assertTrue(narrow[0]["effective_created_at_sort"])
        self.assertTrue(narrow[1]["effective_created_at_sort"])
        self.assertTrue(all(row["effective_created_at_sort"] is None for row in narrow[2:]))


    def test_filters_and_facets_match_baseline_sql_for_mixed_terminal_and_active_tasks(self):
        for index in range(8):
            task = operation_task_store.create_runtime_task(task_type="plan_check" if index % 2 else "live_check",
                account_id=None, email=f"read-mixed-{index}@example.test", trigger="read-fixture")
            if index % 3:
                operation_task_store.finish_run(task["run"]["id"], status="success" if index % 2 else "failed",
                                                result_summary={"marker": f"fixture-{index}"})
            if index % 4 == 0:
                operation_task_store.finish_run(task["run"]["id"], status="failed")
                operation_task_store.retry_runtime_task(task["id"])
        for filters in ({}, {"status": "queued"}, {"status": "success"}, {"stage": "complete"},
                        {"task_type": "plan_check", "status": "success"}, {"run_count": "2"},
                        {"q": "read-mixed"}, {"result": "fixture"}, {"target": "mixed-2"},
                        {"created_from": "2020-01-01", "created_to": "2099-01-01"}):
            with self.subTest(filters=filters):
                expected = self._reference_list(filters)
                actual = operation_task_store.list_tasks(page_size=3, **filters)
                self.assertEqual(expected["total"], actual["total"])
                self.assertEqual(expected["facets"], actual["facets"])
                keys = ("id", "last_run_id", "status", "run_count", "current_stage")
                self.assertEqual([[item.get(key) for key in keys] for item in expected["items"]],
                                 [[item.get(key) for key in keys] for item in actual["items"]])
