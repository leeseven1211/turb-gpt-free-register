"""任务诊断、手动验证码与原订单核验的 HTTP 边界契约。"""
from unittest import TestCase
from unittest.mock import patch

from webui.app import create_app


class JobAuxiliaryContractsTests(TestCase):
    def setUp(self):
        app = create_app(auth_code="job-auxiliary-contract")
        app.config.update(TESTING=True, PROPAGATE_EXCEPTIONS=False)
        self.client = app.test_client()
        self.headers = {"X-Auth-Code": "job-auxiliary-contract"}
        self.job = {"id": 17, "batch_id": "synthetic-batch", "debug_enabled": True}

    def get(self, path):
        return self.client.get(path, headers=self.headers)

    def post(self, path, data=None):
        return self.client.post(path, json=data, headers=self.headers)

    def assert_error(self, response, status, message):
        self.assertEqual(status, response.status_code)
        self.assertEqual({"ok": False, "error": message}, response.get_json())

    def test_missing_jobs_return_404_for_all_artifact_reads(self):
        with patch("core.db.get_job", return_value=None):
            for suffix in ("debug", "diagnostics", "diagnostics/screenshot", "debug/har", "debug/compare"):
                with self.subTest(suffix=suffix):
                    self.assert_error(self.get(f"/api/jobs/17/{suffix}"), 404, "任务不存在")

    def test_disabled_debug_and_uncaptured_diagnostics_remain_successful_reads(self):
        with patch("core.db.get_job", return_value={"id": 17}), patch(
            "config.registration_debug.REGISTRATION_FAILURE_DIAGNOSTICS_ENABLED", False,
        ), patch("core.registration.debug.read_events") as read_events:
            debug = self.get("/api/jobs/17/debug")
            diagnostics = self.get("/api/jobs/17/diagnostics")
        self.assertEqual(200, debug.status_code)
        self.assertEqual({"ok": True, "enabled": False, "job_id": 17, "events": []}, debug.get_json())
        self.assertEqual(200, diagnostics.status_code)
        payload = diagnostics.get_json()
        self.assertEqual({"ok", "enabled", "captured", "job_id", "event_contract"}, set(payload))
        self.assertEqual({"ok": True, "enabled": False, "captured": False, "job_id": 17},
                         {key: value for key, value in payload.items() if key != "event_contract"})
        self.assertEqual(["duration_ms", "state_after", "state_before", "wait_reason"],
                         payload["event_contract"]["stage_fields"])
        read_events.assert_not_called()

    def test_captured_reads_reject_noninteger_limit_before_artifact_access(self):
        job = {**self.job, "failure_diagnostics_state": "captured"}
        with patch("core.db.get_job", return_value=job), patch(
            "core.registration.debug.read_events",
        ) as read_events:
            for suffix in ("debug", "diagnostics"):
                with self.subTest(suffix=suffix):
                    self.assert_error(self.get(f"/api/jobs/17/{suffix}?limit=invalid"), 400, "limit 必须是整数")
        read_events.assert_not_called()

    def test_invalid_artifact_paths_preserve_conflict_status_and_message(self):
        job = {**self.job, "failure_diagnostics_state": "captured"}
        cases = (("debug", "read_events"), ("diagnostics", "read_page_state"),
                 ("diagnostics/screenshot", "screenshot_path"), ("debug/har", "build_har"))
        with patch("core.db.get_job", return_value=job):
            for suffix, reader in cases:
                with self.subTest(suffix=suffix), patch(
                    f"core.registration.debug.{reader}", side_effect=ValueError("合成产物路径无效"),
                ):
                    self.assert_error(self.get(f"/api/jobs/17/{suffix}"), 409, "合成产物路径无效")

    def test_missing_screenshot_returns_404(self):
        with patch("core.db.get_job", return_value=self.job), patch(
            "core.registration.debug.screenshot_path", return_value=None,
        ) as screenshot:
            response = self.get("/api/jobs/17/diagnostics/screenshot")
        self.assert_error(response, 404, "失败现场截图不存在")
        screenshot.assert_called_once_with(self.job)

    def test_har_and_compare_require_debug_capture(self):
        with patch("core.db.get_job", return_value={"id": 17}), patch(
            "core.registration.debug.build_har",
        ) as build_har, patch("core.db.list_jobs") as list_jobs:
            for suffix in ("har", "compare"):
                with self.subTest(suffix=suffix):
                    self.assert_error(self.get(f"/api/jobs/17/debug/{suffix}"), 409, "该任务未开启调试抓包")
        build_har.assert_not_called()
        list_jobs.assert_not_called()

    def test_compare_rejects_explicit_ineligible_baselines(self):
        baseline = {**self.job, "id": 18, "status": "success"}
        for change in ({"debug_enabled": False}, {"batch_id": "other"}, {"status": "failed"}):
            with self.subTest(change=change), patch(
                "core.db.get_job", side_effect=[self.job, {**baseline, **change}],
            ), patch("core.db.list_jobs") as list_jobs:
                response = self.get("/api/jobs/17/debug/compare?baseline_job_id=18")
            self.assert_error(response, 400, "对比任务必须是同批次的成功调试任务")
            list_jobs.assert_not_called()

    def test_compare_without_successful_capture_returns_conflict(self):
        rows = [self.job, {**self.job, "id": 18, "status": "failed"},
                {**self.job, "id": 19, "status": "success", "debug_enabled": False}]
        with patch("core.db.get_job", return_value=self.job), patch(
            "core.db.list_jobs", return_value=rows,
        ) as list_jobs, patch("core.registration.debug.compare_jobs") as compare:
            response = self.get("/api/jobs/17/debug/compare")
        self.assert_error(response, 409, "同批次没有可用于对比的成功调试任务")
        list_jobs.assert_called_once_with(limit=2000)
        compare.assert_not_called()

    def test_manual_otp_rejects_empty_identity_and_unknown_job(self):
        with patch("core.db.get_job", return_value=None) as get_job, patch(
            "core.email.manual_otp.submit_manual_otp",
        ) as submit:
            for data in ({}, {"email": "  ", "code": "123456"}, {"job_id": -1, "otp": "123456"}):
                with self.subTest(data=data):
                    self.assert_error(self.post("/api/manual-otp", data), 400, "email/job_id 缺失")
        get_job.assert_called_once_with(-1)
        submit.assert_not_called()

    def test_manual_otp_empty_code_preserves_service_validation_error(self):
        with patch("core.db.get_job") as get_job, patch(
            "core.email.manual_otp.submit_manual_otp", side_effect=ValueError("验证码为空"),
        ) as submit:
            response = self.post("/api/manual-otp", {"email": " otp@example.test "})
        self.assert_error(response, 400, "ValueError: 验证码为空")
        get_job.assert_not_called()
        submit.assert_called_once_with("otp@example.test", "")

    def test_remail_reconciliation_keeps_limit_and_error_contracts(self):
        items = [{"acquisition_id": "synthetic-order", "status": "request_unknown"}]
        for query, limit in (("", 100), ("?limit=7", 7), ("?limit=invalid", 100)):
            with self.subTest(query=query), patch(
                "core.storage.email.remail_orders.list_reconciliation", return_value=items,
            ) as listing:
                response = self.get(f"/api/remail/orders/reconciliation{query}")
            self.assertEqual(200, response.status_code)
            self.assertEqual({"ok": True, "items": items}, response.get_json())
            listing.assert_called_once_with(limit=limit)
        with patch("core.storage.email.remail_orders.list_reconciliation", side_effect=RuntimeError), self.assertLogs(
            "webui.app", level="ERROR",
        ):
            response = self.get("/api/remail/orders/reconciliation")
        self.assert_error(response, 503, "读取 Remail 核验清单失败：RuntimeError")

    def test_remail_verify_uses_stub_and_keeps_delivered_or_conflict_receipt(self):
        public = {"acquisition_id": "synthetic-order", "status": "request_unknown"}
        for error, status, private in ((None, 200, True), (RuntimeError("合成失败"), 409, False)):
            with self.subTest(status=status), patch(
                "core.email.remail.order_coordinator.RemailOrderCoordinator",
            ) as coordinator, patch(
                "core.storage.email.remail_orders.get_intent", return_value={"id": "synthetic"},
            ) as get_intent, patch(
                "core.storage.email.remail_orders.public_summary", return_value=public,
            ):
                coordinator.return_value.verify_original_order.side_effect = error
                response = self.post("/api/remail/orders/synthetic-order/verify")
            expected = {"ok": True, "status": "delivered", "order": public} if status == 200 else {
                "ok": False, "error": "原 Remail 订单仍待核验",
                "details": {"cause_code": "RuntimeError"}, "order": public,
            }
            self.assertEqual(status, response.status_code)
            self.assertEqual(expected, response.get_json())
            coordinator.return_value.verify_original_order.assert_called_once_with("synthetic-order")
            if private:
                get_intent.assert_called_once_with("synthetic-order", private=True)
            else:
                get_intent.assert_called_once_with("synthetic-order")
