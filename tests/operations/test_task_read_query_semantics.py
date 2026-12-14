"""PG regressions for filtered pages and shared facet queries.

It has no artifact paths or dynamic baseline-source dependency. The oracle is
literal fixture intent: one near-match per self-excluded facet, known page
order and known persisted facts. It never calls the query's SQL builders to
calculate expected IDs/counts/statuses. Large-scale complete-response equality
against saved-before code remains a separate benchmark responsibility.
"""
from __future__ import annotations

from unittest.mock import patch

from core import account_task_store, operation_task_store
from core.operations import query_service
from core.operations.contracts import OperationQuery
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_query_facts as fixture


class TaskReadQuerySemanticsTests(PostgresTestCase):
    def setUp(self):
        self.schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self.schema_patch.start()
        account_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()

    def tearDown(self):
        self.schema_patch.stop()


    def _facets(self, response):
        # Stage labels are a separate presentation contract. Here the literal
        # oracle checks only facet values/counts, including missing/empty lists.
        return {
            name: [(row["value"], row["count"]) for row in rows]
            for name, rows in response["facets"].items()
        }


    def test_tasks_without_runs_keep_filtered_pages_public_status_and_zero_count(self):
        ids = [fixture.create_query_task(
            f"norun-match-{n}", task_type="read-no-run", status="unknown",
            target_status="unknown", stage=None, runs=0,
            task_error="norun-result", created_second=n,
        )[0] for n in (1, 2, 3)]
        fixture.create_query_task(
            "norun-match-hidden", task_type="read-no-run", status="unknown",
            target_status="unknown", stage=None, runs=0,
            task_error="norun-result", hidden=True, created_second=4,
        )
        before = fixture.query_facts_snapshot()
        kwargs = dict(
            task_type="read-no-run", status="failed", target_status="failed",
            q="norun-match", result="norun-result", run_count="0", page_size=1,
            include_facets=True, include_batches=False,
        )
        response = query_service.list_operations(OperationQuery(page=2, **kwargs))
        self.assertEqual(3, response["total"])
        self.assertEqual([ids[1]], [row["id"] for row in response["items"]])
        row = response["items"][0]
        self.assertEqual("failed", row["status"])
        self.assertEqual("unknown", row["internal_status"])
        self.assertEqual("failed", row["target_status"])
        self.assertEqual("unknown", row["internal_target_status"])
        self.assertIsNone(row["last_run_id"])
        self.assertIsNone(row["result_summary"])
        self.assertEqual(0, row["run_count"])
        expected_facets = {
            "task_type": [("read-no-run", 3)], "status": [("failed", 3)],
            "target_status": [("failed", 3)], "stage": [], "run_count": [("0", 3)],
        }
        self.assertEqual(expected_facets, self._facets(response))
        beyond = query_service.list_operations(OperationQuery(page=4, **kwargs))
        self.assertEqual(3, beyond["total"])
        self.assertEqual([], beyond["items"])
        self.assertEqual(expected_facets, self._facets(beyond))
        self.assertEqual(before, fixture.query_facts_snapshot())

    def test_public_target_and_result_search_use_current_run_summary(self):
        partial_id, partial_runs = fixture.create_query_task(
            "summary-partial", task_type="read-public-target", status="attention_required",
            target_status="unknown", stage="complete",
            summary={"marker": "summary-probe", "requested_status": " PARTIAL_SUCCESS "},
        )
        failed_id, _ = fixture.create_query_task(
            "summary-failed", task_type="read-public-target", status="attention_required",
            target_status="unknown", stage="complete", summary={"marker": "summary-probe"},
        )
        before = fixture.query_facts_snapshot()
        common = dict(q="summary-probe", result="summary-probe", include_batches=False)
        partial = query_service.list_operations(OperationQuery(
            status="partial_success", target_status="partial_success", **common,
        ))
        self.assertEqual(1, partial["total"])
        self.assertEqual([partial_id], [row["id"] for row in partial["items"]])
        self.assertEqual(partial_runs[0], partial["items"][0]["last_run_id"])
        self.assertEqual("partial_success", partial["items"][0]["status"])
        self.assertEqual("partial_success", partial["items"][0]["target_status"])
        self.assertEqual({
            "task_type": [("read-public-target", 1)], "status": [("partial_success", 1)],
            "target_status": [("partial_success", 1)], "stage": [("complete", 1)],
            "run_count": [("1", 1)],
        }, self._facets(partial))
        failed = query_service.list_operations(OperationQuery(status="failed", target_status="failed", **common))
        self.assertEqual(1, failed["total"])
        self.assertEqual([failed_id], [row["id"] for row in failed["items"]])
        empty = query_service.list_operations(OperationQuery(result="marker-does-not-exist", include_batches=False))
        self.assertEqual(0, empty["total"])
        self.assertEqual([], empty["items"])
        self.assertEqual({name: [] for name in ("task_type", "status", "target_status", "stage", "run_count")},
                         self._facets(empty))
        self.assertEqual(before, fixture.query_facts_snapshot())

    def test_each_facet_excludes_only_its_dimension_under_simultaneous_filters(self):
        summary = {"marker": "facet-probe"}
        base_id, base_runs = fixture.create_query_task("facet-base", summary=summary)
        fixture.create_query_task("facet-type", task_type="read-facet-beta", summary=summary)
        fixture.create_query_task("facet-status", status="running", summary=summary)
        fixture.create_query_task("facet-target", target_status="failed", summary=summary)
        fixture.create_query_task("facet-stage", stage="other", summary=summary)
        fixture.create_query_task("facet-count", runs=2, summary=summary)
        fixture.create_query_task("facet-hidden", summary=summary, hidden=True)
        before = fixture.query_facts_snapshot()
        kwargs = dict(
            task_type="read-facet-alpha", status="waiting", target_status="success",
            stage="probe", q="facet-probe", result="facet-probe", include_batches=False,
        )
        response = query_service.list_operations(OperationQuery(run_count="1", **kwargs))
        self.assertEqual(1, response["total"])
        self.assertEqual([base_id], [row["id"] for row in response["items"]])
        self.assertEqual(base_runs[0], response["items"][0]["last_run_id"])
        self.assertEqual({
            "task_type": [("read-facet-alpha", 1), ("read-facet-beta", 1)],
            "status": [("running", 1), ("waiting", 1)],
            "target_status": [("failed", 1), ("success", 1)],
            "stage": [("other", 1), ("probe", 1)],
            "run_count": [("1", 1)],
        }, self._facets(response))
        multi = query_service.list_operations(OperationQuery(run_count="2", **kwargs))
        self.assertEqual(0, multi["total"])
        self.assertEqual([], multi["items"])
        self.assertEqual(before, fixture.query_facts_snapshot())

    def test_long_type_selection_filters_rows_total_and_other_facets(self):
        selected = [f"read-type-{index}" for index in range(21)]
        first, _ = fixture.create_query_task("first", task_type=selected[0], status="success", runs=0)
        last, _ = fixture.create_query_task("last", task_type=selected[-1], status="failed", runs=0)
        fixture.create_query_task("outside", task_type="read-outside", status="queued", runs=0)

        response = query_service.list_operations(OperationQuery(
            task_type=",".join(selected), include_batches=False,
        ))
        self.assertEqual(2, response["total"])
        self.assertCountEqual([first, last], [row["id"] for row in response["items"]])
        facets = self._facets(response)
        self.assertCountEqual([(selected[0], 1), (selected[-1], 1), ("read-outside", 1)], facets["task_type"])
        self.assertCountEqual([("success", 1), ("failed", 1)], facets["status"])

    def test_public_running_fast_path_uses_latest_run_and_no_run_fallback(self):
        excluded_id, excluded_runs = fixture.create_query_task(
            "running-newer-queued", status="running", runs=2, created_second=1,
        )
        active_id, _ = fixture.create_query_task(
            "running-older-active", status="running", runs=2, created_second=2,
        )
        no_run_id, _ = fixture.create_query_task(
            "running-no-run", status="running", runs=0, created_second=3,
        )
        fixture.set_active_winner_states(excluded_runs[1], active_id)
        before = fixture.query_facts_snapshot()
        expected = [(no_run_id, None, 0)]
        first = operation_task_store.list_tasks(
            status="running", public_status=True, include_facets=False,
            page=1, page_size=50,
        )
        self.assertEqual(1, first["total"])
        self.assertNotIn(excluded_id, [item["id"] for item in first["items"]])
        self.assertNotIn(active_id, [item["id"] for item in first["items"]])
        self.assertEqual(
            expected,
            [(item["id"], item["last_run_id"], item["run_count"])
             for item in first["items"]],
        )
        self.assertEqual(["running"], [item["status"] for item in first["items"]])
        for page, rows in ((1, expected[:1]), (2, expected[1:]), (3, [])):
            with self.subTest(page=page):
                result = operation_task_store.list_tasks(
                    status="running", public_status=True, include_facets=False,
                    page=page, page_size=1,
                )
                self.assertEqual(1, result["total"])
                self.assertEqual(
                    rows,
                    [(item["id"], item["last_run_id"], item["run_count"])
                     for item in result["items"]],
                )
        self.assertEqual(before, fixture.query_facts_snapshot())
