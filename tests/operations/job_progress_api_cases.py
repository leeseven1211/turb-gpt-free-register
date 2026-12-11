"""注册列表、批次选择和写入口的 HTTP 契约用例。"""

from unittest.mock import patch
from core import db
from webui.app import _compact_job_for_list, _latest_progress_batch, create_app


class JobProgressApiCases:
    def test_jobs_api_returns_latest_batch_progress(self):
        rows = [
            {
                "id": 2,
                "status": "running",
                "batch_id": "new-batch",
                "batch_index": 2,
                "batch_size": 2,
                "batch_workers": 2,
                "email": "second@example.com",
                "progress_stage": "browser",
                "progress_steps": {"browser": {"state": "running"}},
                "created_at": "2026-08-10T12:00:00",
                "started_at": "2026-08-10T12:00:01",
            },
            {
                "id": 1,
                "status": "success",
                "batch_id": "new-batch",
                "batch_index": 1,
                "batch_size": 2,
                "batch_workers": 2,
                "email": "first@example.com",
                "progress_stage": "codex",
                "progress_steps": {"codex": {"state": "success"}},
                "created_at": "2026-08-10T12:00:00",
                "started_at": "2026-08-10T12:00:01",
                "completed_at": "2026-08-10T12:01:00",
            },
        ]
        batch = _latest_progress_batch(rows)
        self.assertEqual([item["id"] for item in batch["items"]], [1, 2])
        self.assertEqual(batch["status_counts"]["success"], 1)
        self.assertEqual(batch["status_counts"]["running"], 1)
        self.assertEqual([stage["key"] for stage in batch["stages"]], [key for key, _ in db.JOB_PROGRESS_STAGES])

        app = create_app(auth_code="test-auth")
        client = app.test_client()
        repository_payload = {
            "ok": True,
            "items": rows,
            "total": len(rows),
            "page": 1,
            "page_size": 20,
            "revision": "2:test",
            "facets": {},
            "status_counts": {"success": 1, "running": 1, "active": 1},
            "progress_rows": rows,
        }
        with patch("webui.app.admin_repository.list_jobs", return_value=repository_payload), patch(
            "webui.routes.jobs.operation_task_store.list_batches",
            return_value=[{
                "source_system": "registration_batches",
                "source_id": "new-batch",
                "projection_status": "queued",
                "projection_delayed": True,
                "projection_lag_ms": 1200,
                "projection_queue_error": None,
                "projection_queue_next_retry_at": None,
            }],
        ):
            response = client.get(
                "/api/jobs?paged=1&page=1&page_size=20",
                headers={"X-Auth-Code": "test-auth"},
            )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["progress_batch"]["batch_id"], "new-batch")
        self.assertEqual(len(payload["progress_batch"]["items"]), 2)
        self.assertTrue(payload["progress_batch"]["projection_delayed"])
        self.assertEqual(1200, payload["progress_batch"]["projection_lag_ms"])

    def test_jobs_api_passes_selected_progress_batch_to_repository(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        repository_payload = {
            "ok": True,
            "items": [],
            "total": 0,
            "page": 1,
            "page_size": 20,
            "revision": "0:test",
            "facets": {},
            "status_counts": {"active": 0},
            "progress_rows": [],
            "progress_batches": [],
        }
        with patch("webui.app.admin_repository.list_jobs", return_value=repository_payload) as list_jobs:
            response = client.get(
                "/api/jobs?paged=1&page=1&page_size=20&progress_batch_id=older-batch",
                headers={"X-Auth-Code": "test-auth"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list_jobs.call_args.kwargs["progress_batch_id"], "older-batch")

    def test_jobs_batch_view_keeps_latest_terminal_slot_without_loading_hidden_steps(self):
        app = create_app(auth_code="test-auth")
        rows = [
            {"id": 11, "status": "failed", "batch_id": "chosen", "batch_index": 1},
            {"id": 12, "root_job_id": 11, "retry_attempt": 1, "status": "running", "batch_id": "chosen",
             "progress_steps": {"email_otp": {"state": "running", "transitions": [{"state": "running"}]}}},
            {"id": 13, "root_job_id": 11, "retry_attempt": 2, "status": "failed", "batch_id": "chosen"},
            {"id": 14, "status": "success", "batch_id": "chosen", "batch_index": 2},
        ]
        loaded = []

        def load_progress(job_ids):
            loaded.extend(job_ids)
            return {
                job_id: {"operation_task_id": 100 + job_id, "operation_run_id": 200 + job_id, "progress": {
                    "main_steps": [{"id": "register", "children": [{"id": "email_otp", "duration_ms": 1700}]}],
                    "failure": {"step_id": "email_otp", "label": "邮箱验证"},
                    "routes": [{"route_attempt_no": 1, "steps": [{"id": "register"}], "status": "failed"}],
                }} for job_id in loaded
            }

        payload = {"items": [], "progress_rows": rows, "progress_batches": [], "status_counts": {"active": 7}}
        with patch("webui.routes.jobs.admin_repository.list_jobs", return_value=payload), patch(
            "webui.routes.jobs.operation_task_store.get_registration_progress", side_effect=load_progress,
        ), patch("webui.routes.jobs.operation_task_store.list_batches", return_value=[]):
            response = app.test_client().get("/api/jobs?view=batch", headers={"X-Auth-Code": "test-auth"})

        self.assertEqual(200, response.status_code)
        self.assertEqual([], loaded)
        result = response.get_json()
        self.assertEqual([], result["items"])
        slot = result["progress_batch"]["items"][0]
        self.assertEqual(13, slot["id"])
        self.assertEqual([11, 12, 13], [attempt["id"] for attempt in slot["attempts"]])
        self.assertEqual((13, 'insufficient_evidence'), (slot['progress']['run_id'], slot['progress']['source']))
        self.assertEqual('registration_failure_diagnostics_missing', slot['progress']['failure']['error_info']['code'])
        self.assertNotIn("progress_steps", slot)
        self.assertEqual(7, result["status_counts"]["active"])

    def test_jobs_batch_fallback_keeps_legacy_steps_and_complete_main_children(self):
        batch = _latest_progress_batch([{
            "id": 11, "status": "failed", "batch_id": "legacy",
            "progress_steps": {"email_otp": {"state": "failed", "detail": "邮箱验证码超时"}},
        }], summarize_routes=True)

        slot = batch["items"][0]
        self.assertEqual("邮箱验证码超时", slot["progress_steps"]["email_otp"]["detail"])
        auth = next(step for step in slot["progress"]["main_steps"] if step["id"] == "authenticate")
        otp = next(step for step in auth["children"] if step["id"] == "email_otp")
        self.assertEqual("failed", otp["state"])
        compatible = _compact_job_for_list({
            "id": 12, "status": "failed", "progress": {"main_steps": [{"id": "authenticate"}]},
            "progress_steps": {"email_otp": {"state": "failed"}},
        })
        self.assertEqual("failed", compatible["progress_steps"]["email_otp"]["state"])

    def test_jobs_table_view_has_log_binding_without_building_progress(self):
        app = create_app(auth_code="test-auth")
        job = db.create_job("icloud_hide")
        from core.storage.operations import store as operation
        from tests.storage.test_admin_repository import _QueryCounter

        operation.sync_registration_job(job["id"])
        with _QueryCounter() as counter, patch(
            "core.operations.progress.build_progress_snapshot", side_effect=AssertionError("不应构建步骤"),
        ):
            response = app.test_client().get("/api/jobs?view=table", headers={"X-Auth-Code": "test-auth"})

        self.assertEqual(200, response.status_code)
        result = response.get_json()
        item = result["items"][0]
        self.assertEqual(job["id"], item["id"])
        self.assertGreater(item["operation_task_id"], 0)
        self.assertGreater(item["operation_run_id"], 0)
        self.assertNotIn("progress", item)
        self.assertNotIn("progress_steps", item)
        self.assertNotIn("progress_batch", result)
        self.assertNotIn("progress_batches", result)
        self.assertFalse(any("operation_events" in query or "operation_batches" in query for query in counter.queries))

    def test_jobs_batch_view_preserves_real_stage_evidence_and_duration(self):
        app = create_app(auth_code="test-auth")
        job = db.create_job("icloud_hide", batch_id="chosen")
        db.update_job(job["id"], status="running")
        with patch.object(db, "_registration_now", return_value="2026-10-19T08:00:01"):
            db.update_job_progress(job["id"], "email_otp", "running", "等待邮箱验证码")
        with patch.object(db, "_registration_now", return_value="2026-10-19T08:00:04"):
            db.update_job_progress(job["id"], "email_otp", "failed", "邮箱验证码超时")
        db.update_job(job["id"], status="failed", error="邮箱验证码超时")
        self._project_job_progress(job["id"])
        db.create_job("icloud_hide", batch_id="other")

        response = app.test_client().get(
            "/api/jobs?view=batch&progress_batch_id=chosen", headers={"X-Auth-Code": "test-auth"},
        )

        self.assertEqual(200, response.status_code)
        result = response.get_json()
        self.assertEqual("chosen", result["progress_batch"]["batch_id"])
        self.assertEqual([job["id"]], [item["id"] for item in result["progress_batch"]["items"]])
        progress = result["progress_batch"]["items"][0]["progress"]
        auth = next(step for step in progress["main_steps"] if step["id"] == "authenticate")
        otp = next(step for step in auth["children"] if step["id"] == "email_otp")
        self.assertEqual("failed", otp["state"])
        self.assertEqual(3000, otp["duration_ms"])
        self.assertEqual("2026-10-19T08:00:01", otp["started_at"])
        self.assertTrue(otp["attempts"])
        self.assertEqual("authenticate", progress["failure"]["step_id"])

    def test_jobs_api_passes_per_batch_debug_flag_to_service(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        fake_jobs = [{"id": 88, "batch_id": "debug-batch", "debug_enabled": True}]
        with patch("config.email.USE_EMAIL_SERVICE", False), patch(
            "config.register.REGISTER_EMAIL", "manual@example.com"
        ), patch(
            "config.roxybrowser.REGISTRATION_DRIVER", "roxy"
        ), patch(
            "webui.routes.jobs.svc.submit_registration", return_value=fake_jobs
        ) as submit:
            response = client.post(
                "/api/jobs",
                json={"count": 1, "workers": 4, "debug_enabled": True},
                headers={"X-Auth-Code": "test-auth"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["debug_enabled"])
        submit.assert_called_once_with(count=1, workers=4, debug_enabled=True)

    def test_bulk_retry_keeps_each_task_in_its_source_batch(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()

        def fake_retry(job_id, workers=None, **kwargs):
            return {
                "ok": True,
                "created": True,
                "job": {"id": job_id + 100, "batch_id": f"source-batch-{job_id}"},
            }

        with patch("webui.app.svc.retry_job", side_effect=fake_retry) as retry_job:
            response = client.post(
                "/api/jobs/retry-bulk",
                json={"job_ids": [11, 12], "workers": 3},
                headers={"X-Auth-Code": "test-auth"},
            )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["started_count"], 2)
        self.assertEqual(payload["batch_id"], "")
        self.assertEqual(payload["affected_batch_ids"], ["source-batch-11", "source-batch-12"])
        calls = retry_job.call_args_list
        self.assertTrue(all("batch_id" not in call.kwargs for call in calls))
