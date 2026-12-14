"""任务读取的facets主题回归。"""
from core import operation_task_store
from tests.storage_support import operations_read_datasets as read_facts
from tests.storage_support import operations_read_probes as probe


class OperationReadFacetsCases:
    def test_unfiltered_facets_scan_the_task_relation_once(self):
        # Identify the actual facet query by its result columns, so this checks
        # the PostgreSQL plan used by list_tasks regardless of SQL formatting.
        with probe.trace_facet_plans() as plans:
            for public in (False, True):
                with self.subTest(public_status=public):
                    operation_task_store.list_tasks(public_status=public, page=2, page_size=3)
                    self.assertEqual(1, len(plans))
                    scans = 0
                    while plans:
                        node = plans.pop()
                        scans += node.get("Relation Name") == "operation_tasks"
                        plans.extend(node.get("Plans", ()))
                    self.assertEqual(1, scans)


    def test_each_business_filter_shares_facet_scan_with_ordered_parameters(self):
        filters = dict(task_type="type-a,type-b", status="failed", source="native_operations",
                       batch_id=17, q="search", task_id="#23", target="target", target_status="ready",
                       batch="batch", run_count="4+", stage="STAGE", created_from="2026-09-01",
                       created_to="2026-10-01", result="result")
        facets = ("task_type", "status", "target_status", "stage", "run_count")
        with probe.trace_facet_contracts() as queries:
            for name, value in filters.items():
                with self.subTest(filter=name):
                    queries.clear()
                    operation_task_store.list_tasks(**{name: value})
                    self.assertEqual(1, len(queries))
                    contract = queries[0]
                    self.assertEqual(1, contract["current_run_materializations"])
                    self.assertEqual(1, contract["candidate_materializations"])
                    self.assertEqual(1, contract["lateral_joins"])
                    self.assertTrue(contract["has_group_lateral"])
                    self.assertEqual(set(facets), contract["matches_columns"])
                    self.assertEqual(set(facets), contract["count_columns"])
                    self.assertEqual(set(facets), contract["value_rows"])
            queries.clear()
            operation_task_store.list_tasks(public_status=True, **filters)
            self.assertEqual(1, len(queries))
            contract = queries.pop()
            params = contract["params"]
            expected_groups = (("task_type", ["type-a", "type-b"]), ("status", "failed"),
                               ("target_status", "ready"), ("run_count", 4), ("stage", "stage"))
            shared_params = [
                "native_operations", 17, 17, *["%search%"] * 10, "%23%", *["%target%"] * 4,
                *["%batch%"] * 3, "2026-09-01", "2026-10-01", *["%result%"] * 3,
            ]
            expected_facet_params = [
                value for facet in facets for name, value in expected_groups if name != facet
            ] + shared_params
            self.assertEqual(len(facets), contract["matches_count"])
            self.assertEqual(set(facets), contract["value_rows"])
            self.assertEqual(expected_facet_params, params[-len(expected_facet_params):])
            operation_task_store.list_tasks(include_facets=False, **filters)
            self.assertEqual([], queries)


    def test_public_facets_follow_latest_run_instead_of_older_active_source(self):
        read_facts.seed_latest_facet_sources()

        response = operation_task_store.list_tasks(public_status=True, task_type="imported", status="failed")
        self.assertEqual(1, response["total"])
        self.assertEqual([(1, 12)], [(row["id"], row["last_run_id"]) for row in response["items"]])
        self.assertEqual([{"value": "failed", "count": 1}, {"value": "partial_success", "count": 1}],
                         response["facets"]["status"])
        self.assertEqual([{"value": "2", "count": 1}], response["facets"]["run_count"])
        self.assertEqual([{"value": "ready", "count": 1}], response["facets"]["target_status"])

        all_rows = operation_task_store.list_tasks(public_status=True, page_size=1, page=2)
        self.assertEqual(3, all_rows["total"])
        self.assertEqual([2], [row["id"] for row in all_rows["items"]])
        self.assertEqual([{"value": value, "count": 1} for value in ("0", "1", "2")],
                         all_rows["facets"]["run_count"])
        self.assertEqual([{"value": "partial_success", "count": 1}, {"value": "ready", "count": 1}],
                         all_rows["facets"]["target_status"])


    def test_unselected_legacy_run_with_invalid_timestamp_does_not_break_the_list(self):
        read_facts.seed_invalid_historical_timestamp()

        for filters in ({}, {"status": "running"}, {"status": "running", "include_facets": False}):
            with self.subTest(filters=filters):
                response = operation_task_store.list_tasks(public_status=True, **filters)
                self.assertEqual([2], [row["last_run_id"] for row in response["items"]])


    def test_operation_facet_cache_scope_hits_and_invalidates_on_state_change(self):
        from core.storage.operations import store as _operation_store

        task = operation_task_store.create_runtime_task(
            task_type="plan_check", account_id=None, email="facet-cache-1@example.test", trigger="cache-test",
        )
        with probe.count_facet_queries() as facet_queries, _operation_store.operation_facet_cache_scope():
            first = operation_task_store.list_tasks(public_status=True, page_size=20)
            second = operation_task_store.list_tasks(public_status=True, page_size=20)
            self.assertEqual(len(facet_queries), 1)
            self.assertEqual(first["facets"], second["facets"])

            operation_task_store.finish_run(task["run"]["id"], status="success")
            third = operation_task_store.list_tasks(public_status=True, page_size=20)
            self.assertEqual(len(facet_queries), 2)
            self.assertEqual([{"value": "success", "count": 1}], third["facets"]["status"])
