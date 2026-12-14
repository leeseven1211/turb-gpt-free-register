"""注册任务页、批次进度与批次目录的管理读取。"""

import json

from core.storage import admin_repository as repo
from core.storage import records as rs
from tests.storage.admin_repository_support import AdminRepositoryFixture, _QueryCounter
from tests.storage_support import admin_job_queries_row_facts1


class AdminJobQueryTests(AdminRepositoryFixture):
    def test_job_page_has_constant_query_count(self):
        query_counts = []
        for page_size in (1, 20, 45):
            with self.subTest(page_size=page_size), _QueryCounter() as counter:
                result = repo.list_jobs(repo.PageRequest(page=1, page_size=page_size, filters={}))
                self.assertEqual(result["total"], 45)
                self.assertEqual(len(result["items"]), page_size)
                self.assertEqual(result["progress_rows"][-1]["batch_id"], "latest-batch")
                self.assertEqual(
                    [batch["batch_id"] for batch in result["progress_batches"][:2]],
                    ["latest-batch", "older-batch"],
                )
            query_counts.append(counter.count)
        # 列表、分面与批次共五次，重试的批量证据查询至多四次。
        self.assertEqual(len(set(query_counts)), 1, query_counts)
        self.assertLessEqual(max(query_counts), 9, query_counts)

    def test_job_progress_can_select_an_older_batch(self):
        result = repo.list_jobs(
            repo.PageRequest(page=1, page_size=20, filters={}),
            progress_batch_id="older-batch",
        )

        self.assertEqual(len(result["progress_rows"]), 40)
        self.assertTrue(all(row["batch_id"] == "older-batch" for row in result["progress_rows"]))
        older = next(batch for batch in result["progress_batches"] if batch["batch_id"] == "older-batch")
        self.assertEqual(older["total"], 40)
        self.assertEqual(older["kind"], "registration")

    def test_job_batch_view_skips_table_and_facets_but_counts_global_active_jobs(self):
        admin_job_queries_row_facts1.job_batch_view_skips_table_and_facets_but_counts_global_active_jobs_insert_row_1(
            {"job_uuid": "active-other-batch", "status": "running", "batch_id": "other-batch"}
        )
        with _QueryCounter() as counter:
            result = repo.list_jobs(
                repo.PageRequest(filters={"status": "success"}),
                progress_batch_id="older-batch",
                view="batch",
            )

        self.assertEqual([], result["items"])
        self.assertEqual({}, result["facets"])
        self.assertEqual(1, result["status_counts"]["active"])
        self.assertEqual(40, len(result["progress_rows"]))
        self.assertTrue(all(row["batch_id"] == "older-batch" for row in result["progress_rows"]))
        self.assertFalse(any("AS facet" in query or "OFFSET" in query for query in counter.queries))
        self.assertTrue(all("items" not in batch and "progress" not in batch for batch in result["progress_batches"]))

    def test_job_table_view_skips_batch_queries(self):
        with _QueryCounter() as counter:
            result = repo.list_jobs(repo.PageRequest(page_size=7), view="table")

        self.assertEqual(45, result["total"])
        self.assertEqual(7, len(result["items"]))
        self.assertEqual([], result["progress_rows"])
        self.assertEqual([], result["progress_batches"])
        self.assertFalse(any("effective_batch_id" in query for query in counter.queries))
        self.assertFalse(any("SELECT j.*" in query for query in counter.queries))

    def test_job_table_view_projects_narrow_data_without_losing_retry_step_states(self):
        account_id = admin_job_queries_row_facts1.job_table_view_projects_narrow_data_without_losing_retry_step_states_insert_row_2(
            {
                "email": "skipped-codex-table@example.test",
                "access_token": "tok-1",
                "extra_json": json.dumps({"account_password": "pwd-1", "account_password_state": "confirmed"}),
                "totp_secret": "",
                "plan_check_status": "success",
                "codex_status": "failed",
            }
        )
        job_id = admin_job_queries_row_facts1.job_table_view_projects_narrow_data_without_losing_retry_step_states_insert_row_3(
            {
                "job_uuid": "narrow-table-job",
                "email": "skipped-codex-table@example.test",
                "account_id": account_id,
                "status": "partial_success",
                "batch_id": "narrow-table-batch",
                "data": {
                    "config_snapshot": {
                        "password_enabled": True,
                        "plan_check_enabled": True,
                        "twofa_enabled": True,
                        "codex_enabled": False,
                    },
                    "progress_steps": {
                        "submit_email": {"state": "success", "detail": "x" * 4096},
                        "codex": {"state": "skipped"},
                        "twofa": {"state": "failed", "detail": "2FA 失败"},
                    },
                    "route_attempts": [{"attempt": 1, "detail": "y" * 2048}],
                    "occurrences": [{"id": 1}],
                    "plan_check_result_json": {"huge": "z" * 2048},
                },
            }
        )
        table_result = repo.list_jobs(
            repo.PageRequest(filters={"id": str(job_id)}),
            view="table",
            public_status=True,
        )
        item = table_result["items"][0]
        self.assertNotIn("route_attempts", item)
        self.assertNotIn("occurrences", item)
        self.assertNotIn("plan_check_result_json", item)
        self.assertNotIn("submit_email", item.get("progress_steps") or {})
        self.assertTrue(item["retryable"])
        self.assertEqual("twofa", item["retry_action"])
        self.assertEqual("重试 2FA", item["retry_label"])

        legacy_result = repo.list_jobs(repo.PageRequest(filters={"id": str(job_id)}))
        self.assertIn("submit_email", legacy_result["items"][0]["progress_steps"])

    def test_job_table_aggregates_status_and_email_source_from_same_candidates(self):
        for index, (status, source) in enumerate(
            (
                ("success", "OUTLOOK"),
                ("request_unknown", "outlook"),
                ("request_unknown", "icloud_hide"),
                ("success", ""),
            )
        ):
            admin_job_queries_row_facts1.job_table_aggregates_status_and_email_source_from_same_candidates_insert_row_4(
                {
                    "job_uuid": f"facet-sample-{index}",
                    "status": status,
                    "email": f"facet-sample-{index}@example.test",
                    "email_source": source,
                    "requested_status": "partial_success" if index == 2 else "",
                }
            )
        request = repo.PageRequest(filters={"email": "facet-sample", "status": "failed"})
        with _QueryCounter() as counter:
            result = repo.list_jobs(request, view="table", public_status=True)

        self.assertEqual(1, result["total"])
        self.assertEqual({"success": 2, "failed": 1, "partial_success": 1, "active": 0}, result["status_counts"])
        self.assertEqual(
            [{"value": "outlook", "count": 2}, {"value": "icloud_hide", "count": 1}],
            result["facets"]["email_source"],
        )
        facet_queries = [query for query in counter.queries if "AS facet" in query]
        self.assertEqual(1, len(facet_queries))
        self.assertEqual(1, facet_queries[0].count('."registration_jobs" j'))

    def test_job_batch_summary_uses_latest_retry_even_when_older_slot_is_active(self):
        root_id = admin_job_queries_row_facts1.job_batch_summary_uses_latest_retry_even_when_older_slot_is_active_insert_row_5(
            {"job_uuid": "active-slot-root", "batch_id": "active-slot", "status": "running"}
        )
        retry_id = admin_job_queries_row_facts1.job_batch_summary_uses_latest_retry_even_when_older_slot_is_active_insert_row_6(
            {
                "job_uuid": "active-slot-retry",
                "batch_id": "legacy-retry",
                "status": "failed",
                "parent_job_id": root_id,
                "root_job_id": root_id,
                "retry_attempt": 1,
            }
        )
        result = repo.list_jobs(repo.PageRequest(), progress_batch_id="active-slot", view="batch")
        batch = next(batch for batch in result["progress_batches"] if batch["batch_id"] == "active-slot")

        self.assertEqual(1, batch["total"])
        self.assertEqual(0, batch["status_counts"]["active"])
        self.assertEqual(1, batch["status_counts"]["failed"])
        self.assertEqual(retry_id, batch["latest_job_id"])
        self.assertTrue(batch["has_retries"])

    def test_job_batch_candidates_preserve_legacy_root_batch_rules_and_order(self):
        def add(key, batch, index, root=None, explicit_id=None):
            return admin_job_queries_row_facts1.job_batch_candidates_preserve_legacy_root_batch_rules_and_order_insert_row_7(
                {
                    "id": explicit_id,
                    "job_uuid": key,
                    "status": "success",
                    "batch_id": batch,
                    "batch_index": index,
                    "root_job_id": root,
                }
            )

        root_id = add("candidate-root", "candidate", 3)
        retry_id = add("candidate-retry", "other", 3, root=root_id)
        null_root_id = add("null-batch-root", None, 4)
        null_root_child = add("null-root-child", "candidate", 2, root=null_root_id)
        blank_root_id = add("blank-batch-root", "", 4)
        add("empty-root-child", "candidate", 0, root=blank_root_id)
        foreign_root_id = add("foreign-batch-root", "other", 4)
        add("foreign-root-child", "candidate", 0, root=foreign_root_id)
        missing_root_child = add("missing-root-child", "candidate", None, root=20000)
        implicit_root_id = add("implicit-root-child", "candidate", 2)
        self_root_id = add("self-root-child", "candidate", 5, root=30000, explicit_id=30000)
        latest_child = add("latest-child-uses-root-batch", "other", 1, root=root_id, explicit_id=30001)

        expected = [
            missing_root_child,
            latest_child,
            null_root_child,
            implicit_root_id,
            root_id,
            retry_id,
            self_root_id,
        ]
        for selection in ("candidate", ""):
            with self.subTest(selection=selection):
                with _QueryCounter() as counter:
                    result = repo.list_jobs(repo.PageRequest(), progress_batch_id=selection, view="batch")
                rows = result["progress_rows"]
                self.assertEqual(expected, [row["id"] for row in rows])
                self.assertTrue(all(row["effective_batch_id"] == "candidate" for row in rows))
                # 只在已选批次的候选行上读取完整进度数据。
                query = next(sql for sql in counter.queries if "AS effective_batch_id" in sql)
                self.assertNotIn("WHERE COALESCE(root.batch_id, j.batch_id) =", query)

    def test_job_batch_catalog_limits_effective_batches_before_slot_counts(self):
        root_id = (
            admin_job_queries_row_facts1.job_batch_catalog_limits_effective_batches_before_slot_counts_insert_row_8(
                {"job_uuid": "catalog-root", "status": "failed", "batch_id": "catalog-retry"}
            )
        )
        for index in range(31):
            admin_job_queries_row_facts1.job_batch_catalog_limits_effective_batches_before_slot_counts_insert_row_10(
                {"job_uuid": f"catalog-{index}", "status": "success", "batch_id": f"catalog-{index}"}
            )
        retry_id = (
            admin_job_queries_row_facts1.job_batch_catalog_limits_effective_batches_before_slot_counts_insert_row_9(
                {
                    "job_uuid": "catalog-late-retry",
                    "status": "running",
                    "batch_id": "catalog-child-batch",
                    "parent_job_id": root_id,
                    "root_job_id": root_id,
                    "retry_attempt": 1,
                }
            )
        )
        result = repo.list_jobs(repo.PageRequest(), progress_batch_id="catalog-0", view="batch", public_status=True)

        catalog = result["progress_batches"]
        self.assertEqual(
            ["catalog-retry", *(f"catalog-{index}" for index in range(30, 1, -1))],
            [item["batch_id"] for item in catalog],
        )
        self.assertEqual(retry_id, catalog[0]["latest_job_id"])
        self.assertTrue(catalog[0]["has_retries"])
        self.assertEqual(1, catalog[0]["total"])
        self.assertEqual(1, catalog[0]["status_counts"]["running"])
        self.assertEqual(0, catalog[0]["status_counts"]["failed"])
        self.assertEqual(["catalog-0"], [row["effective_batch_id"] for row in result["progress_rows"]])

    def test_job_batch_view_returns_empty_for_missing_or_empty_batch(self):
        missing = repo.list_jobs(repo.PageRequest(), progress_batch_id="missing", view="batch")
        self.assertEqual([], missing["progress_rows"])
        admin_job_queries_row_facts1.remove_all_batch_jobs(
            [
                row["id"]
                for row in admin_job_queries_row_facts1.job_batch_view_returns_empty_for_missing_or_empty_batch_list_rows_11()
            ]
        )
        empty = repo.list_jobs(repo.PageRequest(), view="batch")
        self.assertEqual([], empty["progress_rows"])
        self.assertEqual([], empty["progress_batches"])

    def test_jobs_poll_skips_facets_without_changing_rows(self):
        request = repo.PageRequest(1, 10, {})
        before = repo.list_jobs(request, view="table")
        with _QueryCounter() as counter:
            after = repo.list_jobs(request, view="table", include_facets=False)
        self.assertEqual([row["id"] for row in before["items"]], [row["id"] for row in after["items"]])
        self.assertEqual(before["revision"], after["revision"])
        self.assertNotIn("facets", after)
        self.assertNotIn("status_counts", after)
        self.assertFalse(any("SELECT 'status' AS facet" in query for query in counter.queries))
