"""代理与浏览器流量聚合、历史分页及筛选。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from core.storage.operations import store as operation_task_store
from core.browser import traffic as browser_traffic
from core.storage.proxy import lease_listing
from core.storage.proxy import leases as proxy_lease_store
from tests.proxy.traffic_backend_support import ProxyTrafficCase
from webui.app import create_app


from tests.storage_support import proxy_transactions

from tests.storage_support import ancillary_task_facts

class ProxyTrafficQueryTests(ProxyTrafficCase):
    def test_proxy_traffic_summary_uses_full_database_and_beijing_day_boundaries(self):
        today_start = self._beijing_today_start_utc()
        self._seed_traffic(
            summary_key="traffic-summary-today",
            started_at=today_start + timedelta(hours=1),
            total=5,
        )
        self._seed_traffic(
            summary_key="traffic-summary-old",
            started_at=today_start - timedelta(days=1, hours=1),
            total=7,
            purpose="live_check",
        )
        browser_traffic.persist_summary(
            summary_key="traffic-summary-other-available",
            summary={
                "source": "other_observer",
                "method": "summary",
                "availability": "available",
                "started_at": (today_start + timedelta(hours=2)).isoformat(),
                "upload_bytes": 0,
                "download_bytes": 3,
                "total_bytes": 3,
                "request_count": 1,
            },
            purpose="registration",
        )
        browser_traffic.record_unavailable(
            summary_key="traffic-summary-protocol",
            source="email_change",
            method="protocol",
            reason="protocol_no_browser_observation",
            purpose="email_change",
        )
        self._seed_lease(lease_id="lease-summary-today")
        old = today_start - timedelta(days=1, hours=1)
        proxy_lease_store.reserve_pending(
            lease_id="lease-summary-old",
            provider="1024proxy",
            endpoint="10.20.30.41:8080",
            proxy_url="http://private-user:private-password@10.20.30.41:8080",
            acquired_at=old.isoformat(),
            expires_at=(old + timedelta(minutes=30)).isoformat(),
            purpose="live_check",
        )
        app = create_app(auth_code="proxy-page-auth")
        response = app.test_client().get(
            "/api/proxy-traffic/summary",
            headers={"X-Auth-Code": "proxy-page-auth"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(
            {
                key: payload[key]
                for key in (
                    "total_bytes",
                    "today_bytes",
                    "today_browser_count",
                    "today_route_count",
                )
            },
            {
                "total_bytes": 15,
                "today_bytes": 8,
                "today_browser_count": 2,
                "today_route_count": 1,
            },
        )
        self.assertEqual(payload["purposes"], ["live_check", "registration"])
        self.assertEqual(payload["lease_states"], ["leased", "pending"])


    def test_proxy_traffic_pages_return_filtered_total_but_count_is_page_size(self):
        self._seed_lease(lease_id="lease-page-a")
        self._seed_lease(
            lease_id="lease-page-b",
            endpoint="10.20.30.41:8080",
            exit_ip="203.0.113.42",
        )
        response = create_app(auth_code="proxy-page-auth").test_client().get(
            "/api/proxy-traffic/current?limit=1&offset=0&purpose=registration&search=lease-page",
            headers={"X-Auth-Code": "proxy-page-auth"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["total"], 2)
        self.assertTrue(payload["has_more"])


    def test_paginated_routes_use_combined_page_and_total_reads(self):
        app = create_app(auth_code="proxy-page-auth")
        client = app.test_client()
        with patch.object(
            proxy_lease_store,
            "list_page_with_total",
            return_value=([{"id": 1, "lease_id": "lease-snapshot"}], 19),
        ) as lease_page, patch.object(
            proxy_lease_store,
            "count_leases",
            side_effect=AssertionError("分页接口不应再次打开独立总数查询"),
        ):
            response = client.get(
                "/api/proxy-traffic/current?limit=20",
                headers={"X-Auth-Code": "proxy-page-auth"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["total"], 19)
        lease_page.assert_called_once()

        with patch.object(
            browser_traffic,
            "list_summaries_with_total",
            return_value=([{"id": 2, "summary_key": "traffic-snapshot"}], 19),
        ) as traffic_page, patch.object(
            browser_traffic,
            "count_summaries",
            side_effect=AssertionError("分页接口不应再次打开独立总数查询"),
        ):
            response = client.get(
                "/api/proxy-traffic/traffic?limit=20",
                headers={"X-Auth-Code": "proxy-page-auth"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["total"], 19)
        traffic_page.assert_called_once()


    def test_lease_page_and_total_share_one_time_window_cutoff(self):
        self._seed_lease(lease_id="lease-one-cutoff")
        now = datetime.now()
        with patch.object(
            lease_listing,
            "_lease_window_cutoff",
            side_effect=[now - timedelta(days=1), now + timedelta(days=1)],
        ) as cutoff:
            response = create_app(auth_code="proxy-page-auth").test_client().get(
                "/api/proxy-traffic/current?window=24h",
                headers={"X-Auth-Code": "proxy-page-auth"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["count"], 1)
        self.assertEqual(response.get_json()["total"], 1)
        cutoff.assert_called_once_with("24h")


    def test_browser_traffic_page_hides_unavailable_rows_and_supports_window_filter(self):
        today_start = self._beijing_today_start_utc()
        self._seed_traffic(
            summary_key="traffic-page-today",
            started_at=today_start + timedelta(hours=1),
            total=5,
        )
        self._seed_traffic(
            summary_key="traffic-page-old",
            started_at=today_start - timedelta(days=2),
            total=7,
        )
        browser_traffic.record_unavailable(
            summary_key="traffic-page-unavailable",
            source="email_change",
            method="protocol",
            reason="protocol_no_browser_observation",
        )
        response = create_app(auth_code="proxy-page-auth").test_client().get(
            "/api/proxy-traffic/traffic?limit=1&offset=0&window=24h",
            headers={"X-Auth-Code": "proxy-page-auth"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["total"], 1)
        self.assertFalse(payload["has_more"])
        self.assertEqual(payload["items"][0]["summary_key"], "traffic-page-today")


    def test_browser_traffic_page_includes_task_types_in_one_batch_without_private_data(self):
        proxy_transactions.initialize_operation_records()
        plan_task = ancillary_task_facts.create_runtime_task(
            task_type="plan_check",
            account_id=None,
            email="plan-private@example.test",
        )
        live_task = ancillary_task_facts.create_runtime_task(
            task_type="live_check",
            account_id=None,
            email="live-private@example.test",
        )
        deleted_task = ancillary_task_facts.create_runtime_task(
            task_type="token_refresh",
            account_id=None,
            email="deleted-private@example.test",
            data={"deleted_by_user": True},
        )
        started_at = datetime.now(timezone.utc)
        self._seed_traffic(
            summary_key="traffic-task-plan-check",
            started_at=started_at,
            total=11,
            operation_task_id=plan_task["id"],
            operation_run_id=plan_task["run"]["id"],
        )
        self._seed_traffic(
            summary_key="traffic-task-live-check",
            started_at=started_at + timedelta(seconds=1),
            total=12,
            operation_task_id=live_task["id"],
            operation_run_id=live_task["run"]["id"],
        )
        self._seed_traffic(
            summary_key="traffic-task-deleted",
            started_at=started_at + timedelta(seconds=2),
            total=13,
            operation_task_id=deleted_task["id"],
            operation_run_id=deleted_task["run"]["id"],
        )
        self._seed_traffic(
            summary_key="traffic-task-unlinked",
            started_at=started_at + timedelta(seconds=3),
            total=14,
        )
        self._seed_traffic(
            summary_key="traffic-registration-job",
            started_at=started_at + timedelta(seconds=4),
            total=15,
            registration_job_id=1234,
        )

        with patch.object(
            operation_task_store,
            "get_task_types",
            wraps=operation_task_store.get_task_types,
        ) as get_task_types:
            response = create_app(auth_code="proxy-page-auth").test_client().get(
                "/api/proxy-traffic/traffic?limit=20",
                headers={"X-Auth-Code": "proxy-page-auth"},
            )

        self.assertEqual(response.status_code, 200)
        items = {item["summary_key"]: item for item in response.get_json()["items"]}
        self.assertEqual(items["traffic-task-plan-check"]["operation_task_type"], "plan_check")
        self.assertEqual(items["traffic-task-live-check"]["operation_task_type"], "live_check")
        self.assertIsNone(items["traffic-task-deleted"]["operation_task_type"])
        self.assertIsNone(items["traffic-task-unlinked"]["operation_task_type"])
        self.assertEqual(items["traffic-registration-job"]["operation_task_type"], "registration")
        get_task_types.assert_called_once_with([
            plan_task["id"], live_task["id"], deleted_task["id"],
        ])
        response_text = response.get_data(as_text=True)
        self.assertNotIn("plan-private@example.test", response_text)
        self.assertNotIn("live-private@example.test", response_text)
        self.assertNotIn("deleted-private@example.test", response_text)
