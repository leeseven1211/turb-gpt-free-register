"""注册批次进度、重试历史与可切换的批次目录。"""

from core.storage import admin_repository as repo
from tests.storage.admin_repository_support import AdminRepositoryFixture, _QueryCounter
from tests.storage_support import account_record_access, record_fixtures
from tests.support_pg import PostgresTestCase


class AdminJobQueryTests(AdminRepositoryFixture):
    def setUp(self):
        super().setUp()
        repo.clear_progress_batches_cache()

    def test_batch_reads_have_bounded_query_count_independent_of_batch_size(self):
        latest = repo.list_jobs(progress_detail=False)
        self.assertEqual({"ok", "total", "status_counts", "batch", "progress_batches"}, set(latest))
        self.assertEqual(45, latest["total"])
        self.assertEqual(["latest-batch", "older-batch"], [item["batch_id"] for item in latest["progress_batches"]])
        self.assertEqual(5, len(latest["batch"].rows))
        self.assertTrue(all(row["batch_id"] == "latest-batch" for row in latest["batch"].rows))

        # 在相同的目录缓存状态下比较小批次和大批次，防止重试与诊断信息退化为逐行查询。
        query_counts = []
        for batch_id, expected in (("latest-batch", 5), ("older-batch", 40)):
            with self.subTest(batch_id=batch_id):
                with _QueryCounter() as counter:
                    result = repo.list_jobs(progress_batch_id=batch_id, progress_detail=False)
                query_counts.append(counter.count)
                self.assertEqual(expected, len(result["batch"].rows))
        self.assertEqual(1, len(set(query_counts)), query_counts)
        self.assertLessEqual(max(query_counts), 9, query_counts)

    def test_selected_batch_keeps_global_active_count_and_summary_only_catalog(self):
        record_fixtures.create_registration_job(
            {"job_uuid": "active-other-batch", "status": "running", "batch_id": "other-batch"}
        )
        result = repo.list_jobs(progress_batch_id="older-batch")
        self.assertEqual(46, result["total"])
        self.assertEqual({"active": 1}, result["status_counts"])
        self.assertEqual(40, len(result["batch"].rows))
        self.assertTrue(all(row["batch_id"] == "older-batch" for row in result["batch"].rows))
        self.assertTrue(all("items" not in batch and "progress" not in batch for batch in result["progress_batches"]))
        older = next(batch for batch in result["progress_batches"] if batch["batch_id"] == "older-batch")
        self.assertEqual(40, older["total"])
        self.assertEqual("registration", older["kind"])

    def test_batch_summary_preserves_retry_step_states_without_large_payloads(self):
        account_id = record_fixtures.create_account(
            {
                "email": "skipped-codex-batch@example.test",
                "access_token": "tok-1",
                "extra_json": {"account_password": "pwd-1", "account_password_state": "confirmed"},
                "totp_secret": "",
                "plan_check_status": "success",
                "codex_status": "failed",
            }
        )
        job_id = record_fixtures.create_registration_job(
            {
                "job_uuid": "narrow-job",
                "email": "skipped-codex-batch@example.test",
                "account_id": account_id,
                "status": "partial_success",
                "batch_id": "narrow-batch",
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
        summary = repo.list_jobs(progress_batch_id="narrow-batch", progress_detail=False)
        item, = summary["batch"].rows
        self.assertEqual(job_id, item["id"])
        self.assertNotIn("route_attempts", item)
        self.assertNotIn("occurrences", item)
        self.assertNotIn("plan_check_result_json", item)
        self.assertNotIn("submit_email", item.get("progress_steps") or {})
        self.assertTrue(item["retryable"])
        self.assertEqual("twofa", item["retry_action"])
        self.assertEqual("重试 2FA", item["retry_label"])

        detailed = repo.list_jobs(progress_batch_id="narrow-batch")
        self.assertIn("submit_email", detailed["batch"].rows[0]["progress_steps"])

    def test_job_batch_summary_uses_latest_retry_even_when_older_slot_is_active(self):
        root_id = record_fixtures.create_registration_job(
            {"job_uuid": "active-slot-root", "batch_id": "active-slot", "status": "running"}
        )
        retry_id = record_fixtures.create_registration_job(
            {
                "job_uuid": "active-slot-retry",
                "batch_id": "legacy-retry",
                "status": "failed",
                "parent_job_id": root_id,
                "root_job_id": root_id,
                "retry_attempt": 1,
            }
        )
        result = repo.list_jobs(progress_batch_id="active-slot")
        batch = next(batch for batch in result["progress_batches"] if batch["batch_id"] == "active-slot")

        self.assertEqual(1, batch["total"])
        self.assertEqual(0, batch["status_counts"]["active"])
        self.assertEqual(1, batch["status_counts"]["failed"])
        self.assertEqual(retry_id, batch["latest_job_id"])
        self.assertTrue(batch["has_retries"])
        self.assertEqual([root_id, retry_id], [row["id"] for row in result["batch"].rows])
        summary = repo.list_jobs(progress_batch_id="active-slot", progress_detail=False)
        self.assertEqual([retry_id], [row["id"] for row in summary["batch"].rows])

    def test_job_batch_candidates_preserve_legacy_root_batch_rules_and_order(self):
        def add(key, batch, index, root=None, explicit_id=None):
            return record_fixtures.create_registration_job(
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
                    result = repo.list_jobs(progress_batch_id=selection)
                rows = result["batch"].rows
                self.assertEqual(expected, [row["id"] for row in rows])
                self.assertTrue(all(row["effective_batch_id"] == "candidate" for row in rows))
                # 只在已选批次的候选行上读取完整进度数据。
                query = next(sql for sql in counter.queries if "AS effective_batch_id" in sql)
                self.assertNotIn("WHERE COALESCE(root.batch_id, j.batch_id) =", query)

    def test_job_batch_catalog_limits_effective_batches_before_slot_counts(self):
        root_id = record_fixtures.create_registration_job(
            {"job_uuid": "catalog-root", "status": "failed", "batch_id": "catalog-retry"}
        )
        for index in range(31):
            record_fixtures.create_registration_job(
                {"job_uuid": f"catalog-{index}", "status": "success", "batch_id": f"catalog-{index}"}
            )
        retry_id = record_fixtures.create_registration_job({
            "job_uuid": "catalog-late-retry",
            "status": "running",
            "batch_id": "catalog-child-batch",
            "parent_job_id": root_id,
            "root_job_id": root_id,
            "retry_attempt": 1,
        })
        result = repo.list_jobs(progress_batch_id="catalog-0")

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
        self.assertEqual(["catalog-0"], [row["effective_batch_id"] for row in result["batch"].rows])

    def test_missing_batch_keeps_catalog_for_fallback(self):
        missing = repo.list_jobs(progress_batch_id="missing")
        self.assertEqual([], missing["batch"].rows)
        self.assertEqual("latest-batch", missing["progress_batches"][0]["batch_id"])


class EmptyJobBatchTests(PostgresTestCase):
    def test_empty_batch_and_catalog(self):
        account_record_access.initialize_record_schema()
        empty = repo.list_jobs()
        self.assertEqual([], empty["batch"].rows)
        self.assertEqual([], empty["progress_batches"])
        self.assertEqual(0, empty["total"])
        self.assertEqual({"active": 0}, empty["status_counts"])
