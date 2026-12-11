# -*- coding: utf-8 -*-
from unittest.mock import patch

from core.storage import records as record_store
from core.storage.task_query_context import readonly_task_query
from tests.support_pg import PostgresTestCase
from tests.webui.dashboard_api_fixture import DashboardApiFixture


class DashboardAggregatesApiTests(DashboardApiFixture, PostgresTestCase):
    @patch("webui.routes.dashboard.registration_analytics.registration_daily_analytics")
    def test_registration_daily_route_passes_date_range_and_is_read_only(self, aggregate):
        aggregate.return_value = {
            "ok": True,
            "timezone": "Asia/Shanghai",
            "date_from": "2026-11-20",
            "date_to": "2026-11-26",
            "updated_at": "2026-11-26T12:00:00+08:00",
            "rows": [],
            "summary": {"total": 0, "accounts_total": 0, "unpromoted_count": 0, "query": {}},
        }
        aggregate.side_effect = lambda **kwargs: (
            self.assertTrue(readonly_task_query()),
            aggregate.return_value,
        )[1]
        response = self.client.get(
            "/api/dashboard/registration-daily",
            query_string={"date_from": "2026-11-20", "date_to": "2026-11-26"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["timezone"], "Asia/Shanghai")
        aggregate.assert_called_once_with(date_from="2026-11-20", date_to="2026-11-26", recent_data_days=None)

    def test_registration_daily_route_accepts_recent_data_days_and_rejects_mixed_modes(self):
        record_store.init()
        response = self.client.get(
            "/api/dashboard/registration-daily", query_string={"recent_data_days": "3"}, headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["recent_data_days"], 3)
        response = self.client.get(
            "/api/dashboard/registration-daily",
            query_string={"recent_data_days": "3", "date_from": "2026-11-26"}, headers=self.headers,
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "date_mode_conflict")

    def test_registration_daily_route_rejects_unsupported_recent_data_days(self):
        response = self.client.get(
            "/api/dashboard/registration-daily", query_string={"recent_data_days": "4"}, headers=self.headers,
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "recent_data_days_invalid")

    def test_registration_daily_route_returns_stable_chinese_error(self):
        response = self.client.get(
            "/api/dashboard/registration-daily",
            query_string={"date_from": "2026-11-27", "date_to": "2026-11-26"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 400)
        payload = response.get_json()
        self.assertEqual(payload["error_code"], "date_range_reversed")
        self.assertTrue(payload["message"])

    @patch(
        "webui.routes.dashboard.registration_analytics.registration_daily_analytics",
        side_effect=RuntimeError("数据库暂时不可用"),
    )
    def test_registration_daily_route_returns_controlled_storage_error(self, _aggregate):
        response = self.client.get("/api/dashboard/registration-daily", headers=self.headers)
        self.assertEqual(response.status_code, 503)
        payload = response.get_json()
        self.assertEqual(payload["error_code"], "registration_daily_unavailable")
        self.assertTrue(payload["message"])

    @patch("core.proxy.pool.pool_source", return_value="1024proxy")
    @patch("core.proxy.provider.active_proxy_leases", return_value=[{"provider": "1024proxy", "endpoint": "1.2.*.*:80"}])
    @patch("webui.app.admin_repository.dashboard_aggregates", return_value={
        "accounts": {"total": 3, "active": 2, "archived": 1, "codex_ready": 1,
                     "plans": {"free": 1, "free_trial_eligible": 1}},
        "jobs": {"total": 2, "counts": {"success": 1, "partial_success": 1},
                 "today_counts": {"success": 1, "partial_success": 1}},
        "email_status_rows": [
            {"source": "outlook", "status": "available", "count": 4},
            {"source": "outlook", "status": "used", "count": 1},
            {"source": "generic_api", "status": "available", "count": 2},
            {"source": "cloudflare_domain", "status": "available", "count": 2},
            {"source": "cloudflare_domain", "status": "used", "count": 1},
            {"source": "icloud_hide", "status": "available", "count": 3},
            {"source": "icloud_hide", "status": "used", "count": 1},
        ],
        "codex": {"total": 2, "exported": 1, "pending": 1},
    })
    def test_dashboard_returns_aggregates_without_account_secrets(self, *_mocks):
        for spec, count in ((record_store.OUTLOOK_POOL, 4), (record_store.GENERIC_API_POOL, 2),
                            (record_store.DOMAIN_POOL, 2), (record_store.ICLOUD_HIDE_POOL, 3)):
            for index in range(count):
                email = f'{spec.name}-{index}@example.test'
                row = self._local_hme(email) if spec == record_store.ICLOUD_HIDE_POOL else {'email': email, 'status': 'available'}
                record_store.insert_row(spec, row)
        for source in ("1024proxy", "711proxy", "manual"):
            with self.subTest(source=source):
                # 切换来源后旧租约仍可存续，总览平台必须使用当前池来源。
                _mocks[-1].return_value = source
                response = self.client.get("/api/dashboard", headers=self.headers)
                self.assertEqual(response.status_code, 200)
                payload = response.get_json()
                self.assertEqual(payload["accounts"]["total"], 3)
                self.assertEqual(payload["accounts"]["active"], 2)
                self.assertEqual(payload["accounts"]["plans"], {"free": 1, "free_trial_eligible": 1})
                self.assertEqual(payload["email"]["local_available"], 11)
                self.assertEqual(payload["jobs"]["today_counts"], {"success": 1, "partial_success": 1, "failed": 0})
                self.assertEqual(payload["proxy"]["active_leases"], 1)
                self.assertEqual(payload["proxy"]["platform"], source)
                self.assertNotIn("access_token", str(payload))
                self.assertNotIn("api_key", str(payload).lower())

    @patch("webui.routes.dashboard.admin_repository.dashboard_aggregates", return_value={
        "accounts": {"total": 0, "active": 0, "archived": 0, "codex_ready": 0, "plans": {}},
        "jobs": {"total": 0, "counts": {}, "today_counts": {}},
        "email_status_rows": [
            {"source": "outlook", "status": "disabled", "count": 2},
            {"source": "icloud_hide", "status": "available", "count": 1},
        ],
        "codex": {},
    })
    @patch("core.proxy.provider.active_proxy_leases", return_value=[])
    @patch("core.proxy.pool.pool_source", return_value="manual")
    def test_dashboard_email_sources_include_visibility_and_forward_butler_dependency(
        self, *_mocks
    ):
        record_store.insert_row(record_store.ICLOUD_HIDE_POOL, self._local_hme('local@icloud.com'))
        record_store.insert_row(record_store.OUTLOOK_POOL, {'email': 'disabled@example.test', 'status': 'disabled'})
        with patch("config.email.USE_EMAIL_SERVICE", True), patch("config.email.EMAIL_SOURCE", "icloud_hide"), patch(
            "config.email.ICLOUD_HME_INBOX_MODE", "forward_butler"
        ):
            response = self.client.get("/api/dashboard", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        sources = {item["source"]: item for item in response.get_json()["email"]["sources"]}

        self.assertTrue(sources["icloud_hide"]["enabled"])
        self.assertTrue(sources["icloud_hide"]["default_visible"])
        self.assertTrue(sources["outlook"]["history_available"])
        self.assertTrue(sources["outlook"]["default_visible"])
        self.assertFalse(sources["email_butler"]["enabled"])
        self.assertFalse(sources["email_butler"]["dependency"])
        self.assertFalse(sources["email_butler"]["default_visible"])
        self.assertNotIn("gptmail", sources)

    @patch("webui.routes.dashboard.admin_repository.dashboard_aggregates", return_value={
        "accounts": {"total": 0, "active": 0, "archived": 0, "codex_ready": 0, "plans": {}},
        "jobs": {"total": 0, "counts": {}, "today_counts": {}},
        "email_status_rows": [
            {"source": "outlook", "status": "available", "count": 2},
        ],
        "codex": {},
    })
    @patch("core.proxy.provider.active_proxy_leases", return_value=[])
    @patch("core.proxy.pool.pool_source", return_value="manual")
    def test_dashboard_manual_mode_with_explicit_empty_source_has_no_enabled_source(
        self, *_mocks
    ):
        with patch("config.email.EMAIL_SOURCE", ""), patch(
            "config.email.USE_EMAIL_SERVICE", False
        ):
            response = self.client.get("/api/dashboard", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()["email"]
        self.assertEqual(payload["enabled_count"], 0)
        self.assertTrue(all(not item["enabled"] for item in payload["sources"]))
        self.assertTrue(all(not item["default_visible"] for item in payload["sources"]))
