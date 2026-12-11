"""摘要成本、详情目标和历史阶段证据用例。"""

from unittest.mock import patch
from core.storage import admin_repository
from core import db
from webui.app import create_app


class JobProgressSummaryCases:
    def test_jobs_batch_summary_preserves_cards_without_building_snapshots(self):
        from tests.storage.test_admin_repository import _QueryCounter

        app = create_app(auth_code="test-auth")
        client = app.test_client()
        headers = {"X-Auth-Code": "test-auth"}
        failed = db.create_job("icloud_hide", batch_id="summary", batch_index=1)
        active = db.create_job("icloud_hide", batch_id="summary", batch_index=2)
        db.update_job_progress(failed["id"], "email_otp", "failed", "邮箱验证码超时")
        db.update_job(failed["id"], status="failed", error="邮箱验证码超时")
        db.update_job(active["id"], status="running")
        db.update_job_progress(active["id"], "email_otp", "running")
        self._project_job_progress(failed["id"])
        default_url = "/api/jobs?view=batch&progress_batch_id=summary"
        full = client.get(default_url, headers=headers).get_json()
        with _QueryCounter() as counter, patch(
            "webui.routes.jobs.operation_task_store.get_registration_progress", side_effect=AssertionError("不应读取事件"),
        ) as get_progress, patch(
            "core.operations.progress.build_progress_snapshot", side_effect=AssertionError("不应构建步骤"),
        ) as build_snapshot:
            response = client.get(f"{default_url}&progress_detail=0", headers=headers)

        self.assertEqual(200, response.status_code)
        get_progress.assert_not_called()
        build_snapshot.assert_not_called()
        self.assertFalse(any("operation_events" in query for query in counter.queries))
        result = response.get_json()
        self.assertEqual(full["status_counts"], result["status_counts"])
        full_batch, batch = full["progress_batch"], result["progress_batch"]
        self.assertEqual(2, batch["total"])
        self.assertEqual(full_batch["status_counts"], batch["status_counts"])
        self.assertEqual(full_batch["failure_stage_counts"], batch["failure_stage_counts"])
        self.assertEqual([failed["id"], active["id"]], [item["id"] for item in batch["items"]])
        for detailed, summary in zip(full_batch["items"], batch["items"]):
            for key in ("id", "status", "display_status", "retryable", "retry_action", "error_info", "operation_run_id"):
                self.assertEqual(detailed.get(key), summary.get(key))
            for key in ("attempts", "progress_steps", "route_attempts"):
                self.assertNotIn(key, summary)
            self.assertNotIn("main_steps", summary["progress"])
        current = batch["items"][1]["progress"]["current"]
        self.assertEqual("验证邮箱验证码", current["label"])
        self.assertEqual(full_batch["items"][1]["progress"]["current"]["label"], current["label"])

    def test_jobs_batch_summary_with_retries_matches_detail_and_caches_batches(self):
        from core.storage import admin_repository
        from tests.storage.test_admin_repository import _QueryCounter

        admin_repository.clear_progress_batches_cache()
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        headers = {"X-Auth-Code": "test-auth"}

        root_failed = db.create_job("icloud_hide", batch_id="retry-summary", batch_index=1, batch_size=2)
        db.update_job_progress(root_failed["id"], "email_otp", "failed", "邮箱验证码超时")
        db.update_job(root_failed["id"], status="failed", error="邮箱验证码超时")
        retry_one, _created = db.create_retry_job(
            root_failed["id"], job_type="registration", email_source="icloud_hide",
            batch_id="retry-summary", batch_index=1, batch_size=2, batch_workers=1,
        )
        db.update_job_progress(retry_one["id"], "email_otp", "failed", "第二次仍超时")
        db.update_job(retry_one["id"], status="failed", error="第二次仍超时")
        retry_two, _created = db.create_retry_job(
            retry_one["id"], job_type="registration", email_source="icloud_hide",
            batch_id="retry-summary", batch_index=1, batch_size=2, batch_workers=1,
        )
        db.update_job_progress(retry_two["id"], "email_otp", "failed", "第三次仍超时")
        db.update_job(retry_two["id"], status="failed", error="第三次仍超时")

        slot_two = db.create_job("icloud_hide", batch_id="retry-summary", batch_index=2, batch_size=2)
        db.update_job_progress(slot_two["id"], "complete", "success")
        db.update_job(slot_two["id"], status="success")

        self._project_job_progress(retry_two["id"])
        self._project_job_progress(slot_two["id"])

        repo_summary = admin_repository.list_jobs(
            admin_repository.PageRequest(page=1, page_size=20),
            progress_batch_id="retry-summary",
            view="batch",
            public_status=True,
            progress_detail=False,
        )
        self.assertEqual(2, len(repo_summary["progress_rows"]))
        admin_repository.clear_progress_batches_cache()

        url = "/api/jobs?view=batch&progress_batch_id=retry-summary"
        full = client.get(url, headers=headers).get_json()
        admin_repository.clear_progress_batches_cache()
        with _QueryCounter() as first_counter:
            summary_first = client.get(f"{url}&progress_detail=0", headers=headers).get_json()
        with _QueryCounter() as second_counter:
            summary_second = client.get(f"{url}&progress_detail=0", headers=headers).get_json()

        self.assertEqual(2, len(summary_first["progress_batch"]["items"]))
        self.assertEqual(full["status_counts"], summary_first["status_counts"])
        full_batch, batch = full["progress_batch"], summary_first["progress_batch"]
        self.assertEqual(2, batch["total"])
        self.assertEqual(full_batch["created_at"], batch["created_at"])
        self.assertEqual(full_batch["status_counts"], batch["status_counts"])
        self.assertEqual(full_batch["failure_stage_counts"], batch["failure_stage_counts"])
        for detailed, compact in zip(full_batch["items"], batch["items"]):
            for key in ("id", "status", "display_status", "retry_count", "batch_index", "batch_size", "retryable", "retry_action"):
                self.assertEqual(detailed.get(key), compact.get(key))
            for extra_key in ("slot_min_created_at", "slot_retry_count", "slot_batch_index"):
                self.assertNotIn(extra_key, compact)

        self.assertTrue(any("LIMIT 30" in query for query in first_counter.queries))
        self.assertFalse(any("LIMIT 30" in query for query in second_counter.queries))
        strip_lag = lambda items: [{k: v for k, v in item.items() if k != "projection_lag_ms"} for item in items]
        self.assertEqual(strip_lag(full["progress_batches"]), strip_lag(summary_second["progress_batches"]))

        # 水位变化后缓存应自动失效并刷新批次统计。
        db.update_job(retry_two["id"], status="running")
        with _QueryCounter() as third_counter:
            refreshed = client.get(f"{url}&progress_detail=0", headers=headers).get_json()
        self.assertTrue(any("LIMIT 30" in query for query in third_counter.queries))
        self.assertEqual(1, refreshed["progress_batches"][0]["status_counts"]["running"])

    def test_job_progress_detail_targets_requested_attempt_and_keeps_legacy_evidence(self):
        from core.storage.operations import store as operation

        app = create_app(auth_code="test-auth")
        client = app.test_client()
        headers = {"X-Auth-Code": "test-auth"}
        with patch.object(db, "_sync_operation_job"):
            root = db.create_job("icloud_hide", batch_id="detail")
            db.update_job_progress(root["id"], "email_otp", "failed", "邮箱验证码超时")
            db.update_job(root["id"], status="failed", error="邮箱验证码超时")
        # 历史子尝试的存储批次可以和实际展示的根批次不同。
        retry, _created = db.create_retry_job(
            root["id"], job_type="registration_resume", email_source="icloud_hide",
            email="pending@example.com", batch_id="legacy-child", batch_index=1, batch_size=1, batch_workers=1,
        )
        db.update_job(retry["id"], status="request_unknown")
        self._project_job_progress(retry["id"])
        default = client.get("/api/jobs?view=batch&progress_batch_id=detail", headers=headers).get_json()
        with patch("webui.routes.jobs.operation_task_store.get_registration_progress",
                   wraps=operation.get_registration_progress) as get_progress:
            legacy = client.get(f"/api/jobs/{root['id']}/progress", headers=headers)
        get_progress.assert_called_once_with([root["id"]])
        self.assertEqual(200, legacy.status_code)
        previous = legacy.get_json()["job"]
        self.assertEqual(root["id"], previous["id"])
        self.assertEqual("detail", previous["batch_id"])
        self.assertEqual([root["id"], retry["id"]], [item["id"] for item in previous["attempts"]])
        self.assertEqual("authenticate", previous["progress"]["failure"]["step_id"])
        self.assertEqual("failed", previous["progress_steps"]["email_otp"]["state"])

        response = client.get(f"/api/jobs/{retry['id']}/progress", headers=headers)
        self.assertEqual(200, response.status_code)
        current = response.get_json()["job"]
        self.assertEqual(retry["id"], current["id"])
        self.assertEqual(default["progress_batch"]["items"][0]["status"], current["status"])
        self.assertGreater(current["operation_run_id"], 0)
        self.assertIn("main_steps", current["progress"])
        self.assertEqual(404, client.get("/api/jobs/999999999/progress", headers=headers).status_code)
