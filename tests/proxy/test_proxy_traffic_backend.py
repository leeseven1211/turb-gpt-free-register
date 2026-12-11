"""代理池锚点、租约历史与流量接口的后端边界。"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from unittest.mock import patch

from core.browser import traffic as browser_traffic
from core.proxy import provider as proxy_provider
from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage.proxy import leases as proxy_lease_store
from tests.proxy.traffic_backend_support import ProxyTrafficCase
from webui.app import create_app


class ProxyTrafficBackendTests(ProxyTrafficCase):
    def test_proxy_lease_migration_adds_nullable_correlation_columns_idempotently(self):
        record_store.init()
        record_store.init()

        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT column_name, is_nullable
                  FROM information_schema.columns
                 WHERE table_schema = %s
                   AND table_name = 'proxy_leases'
                   AND column_name = ANY(%s)
                """,
                (
                    self.schema,
                    [
                        "account_id",
                        "purpose",
                        "operation_task_id",
                        "operation_run_id",
                        "registration_job_id",
                        "route_attempt_no",
                    ],
                ),
            )
            columns = {row[0]: row[1] for row in cur.fetchall()}

        self.assertEqual(
            columns,
            {
                "account_id": "YES",
                "purpose": "YES",
                "operation_task_id": "YES",
                "operation_run_id": "YES",
                "registration_job_id": "YES",
                "route_attempt_no": "YES",
            },
        )


    def test_persistent_page_query_survives_process_memory_absence_and_masks_proxy_secrets(self):
        self._seed_lease()

        with patch.dict(proxy_provider._ACTIVE_ENDPOINTS, {}, clear=True):
            rows = proxy_lease_store.list_page(view="current")

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["exit_ip"], "203.0.113.41")
        self.assertEqual(rows[0]["account_id"], 41)
        self.assertEqual(rows[0]["operation_task_id"], 501)
        self.assertEqual(rows[0]["registration_job_id"], 701)
        self.assertEqual(rows[0]["route_attempt_no"], 2)
        self.assertNotIn("proxy_url", rows[0])
        self.assertNotIn("username", rows[0])
        self.assertNotIn("password", rows[0])

        app = create_app(auth_code="proxy-page-auth")
        response = app.test_client().get(
            "/api/proxy-traffic/current",
            headers={"X-Auth-Code": "proxy-page-auth"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["items"][0]["exit_ip"], "203.0.113.41")
        encoded = json.dumps(payload, ensure_ascii=False)
        self.assertNotIn("private-user", encoded)
        self.assertNotIn("private-password", encoded)
        self.assertNotIn("proxy_url", encoded)


    def test_proxy_traffic_api_is_authenticated_and_history_is_separate_from_current(self):
        self._seed_lease(lease_id="lease-history-1", state="released")
        app = create_app(auth_code="proxy-page-auth")
        client = app.test_client()

        unauthorized = client.get("/api/proxy-traffic/current")
        self.assertEqual(unauthorized.status_code, 401)

        current = client.get(
            "/api/proxy-traffic/current",
            headers={"X-Auth-Code": "proxy-page-auth"},
        )
        history = client.get(
            "/api/proxy-traffic/history",
            headers={"X-Auth-Code": "proxy-page-auth"},
        )
        self.assertEqual(current.status_code, 200)
        self.assertEqual(history.status_code, 200)
        self.assertEqual(current.get_json()["items"], [])
        self.assertEqual(len(history.get_json()["items"]), 1)
        self.assertEqual(history.get_json()["items"][0]["exit_ip"], "203.0.113.41")


    def test_proxy_pool_snapshot_route_is_authenticated_and_read_only(self):
        app = create_app(auth_code="proxy-page-auth")
        client = app.test_client()
        self.assertEqual(client.get("/api/proxy-pool").status_code, 401)
        snapshot = {
            "policy": {"min_ready": 2, "max_size": 20},
            "counts": {"ready": 2, "leased": 1, "quarantine": 3},
            "items": [{"resource_id": "pool-1", "state": "ready", "endpoint": "***:8080", "exit_ip": "203.0.113.0/24"}],
        }
        with patch("core.proxy.pool.snapshot", return_value=snapshot):
            response = client.get("/api/proxy-pool", headers={"X-Auth-Code": "proxy-page-auth"})
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["counts"]["ready"], 2)
        self.assertNotIn("proxy_url", json.dumps(payload, ensure_ascii=False))


    def test_proxy_traffic_aggregate_route_is_authenticated_and_returns_ui_arrays(self):
        self._seed_lease(lease_id="lease-aggregate-current")
        self._seed_lease(
            lease_id="lease-aggregate-history",
            state="released",
            endpoint="10.20.30.41:8080",
            exit_ip="203.0.113.42",
        )
        browser_traffic.persist_summary(
            summary_key="traffic-aggregate-1",
            summary=browser_traffic.summarize_cdp_events(
                [{"kind": "http_request", "request_bytes": 2, "response_bytes": 3}],
            ),
            proxy_lease_id="lease-aggregate-current",
        )

        app = create_app(auth_code="proxy-page-auth")
        client = app.test_client()
        self.assertEqual(client.get("/api/proxy-traffic").status_code, 401)

        response = client.get(
            "/api/proxy-traffic",
            headers={"X-Auth-Code": "proxy-page-auth"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIsInstance(payload["current_leases"], list)
        self.assertIsInstance(payload["lease_history"], list)
        self.assertIsInstance(payload["browser_traffic"], list)
        self.assertEqual(payload["current_leases"][0]["exit_ip"], "203.0.113.41")
        self.assertEqual(payload["browser_traffic"][0]["total_bytes"], 5)
        encoded = json.dumps(payload, ensure_ascii=False)
        self.assertNotIn("proxy_url", encoded)
        self.assertNotIn("private-user", encoded)
        self.assertNotIn("private-password", encoded)


    def test_pool_anchor_is_hidden_from_task_lease_counts_but_child_is_counted(self):
        from core.storage.proxy import pool as proxy_pool_store

        now = datetime.now()
        anchor = proxy_provider.ProxyLease(
            "pool-anchor-counts", "1024proxy", "http://10.20.30.60:8080", "10.20.30.60:8080",
            now, expires_at=now + timedelta(minutes=30), exit_ip="203.0.113.60", region="US",
        )
        slot = proxy_pool_store.reserve_slot("default", "1024proxy", max_size=20, timeout=60)
        self.assertIsNotNone(slot)
        proxy_lease_store.reserve_pending(
            lease_id=anchor.lease_id, provider=anchor.provider, endpoint=anchor.endpoint,
            proxy_url=anchor.proxy_url, acquired_at=now.isoformat(),
            expires_at=anchor.expires_at.isoformat(), purpose="pool-reserve",
        )
        proxy_lease_store.activate(
            lease_id=anchor.lease_id, exit_ip=anchor.exit_ip, region=anchor.region,
            expires_at=anchor.expires_at.isoformat(),
        )
        self.assertTrue(proxy_pool_store.publish(slot, anchor))

        # 租约历史使用本地无时区时间；测试范围按本次连接的本地日期计算。
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        self.assertEqual(proxy_lease_store.count_leases(view="current"), 0)
        self.assertEqual(proxy_lease_store.list_page(view="current"), [])
        self.assertEqual(
            proxy_lease_store.count_leases(
                acquired_since=today_start,
                acquired_before=today_start + timedelta(days=1),
            ),
            0,
        )
        self.assertNotIn("pool-reserve", proxy_lease_store.distinct_filter_values()["purpose"])

        child = proxy_pool_store.claim(
            "default", min_ttl=300,
            correlation={"purpose": "registration", "registration_job_id": 801},
        )
        self.assertIsNotNone(child)
        self.assertEqual(proxy_lease_store.count_leases(view="current"), 1)
        self.assertEqual(len(proxy_lease_store.list_page(view="current")), 1)
        self.assertEqual(
            proxy_lease_store.count_leases(
                acquired_since=today_start,
                acquired_before=today_start + timedelta(days=1),
            ),
            1,
        )

        proxy_pool_store.release(child, reason="completed")
        self.assertEqual(proxy_lease_store.count_leases(view="current"), 0)
        self.assertEqual(proxy_lease_store.count_leases(view="history"), 1)
        self.assertEqual(len(proxy_lease_store.list_page(view="history")), 1)
        self.assertEqual(
            proxy_lease_store.count_leases(
                acquired_since=today_start,
                acquired_before=today_start + timedelta(days=1),
            ),
            1,
        )


    def test_summary_metrics_and_filter_values_cache_invalidate_on_writes(self):
        import psycopg
        today_start = self._beijing_today_start_utc()
        self._seed_traffic(summary_key="cache-t-1", started_at=today_start + timedelta(hours=1), total=11)
        self._seed_lease(lease_id="cache-l-1")

        queries = 0
        execute = psycopg.Cursor.execute

        def trace(cursor, statement, params=None, **kwargs):
            nonlocal queries
            text = str(statement)
            if 'SUM("total_bytes")' in text or "SELECT DISTINCT" in text:
                queries += 1
            return execute(cursor, statement, params, **kwargs)

        with patch.object(psycopg.Cursor, "execute", trace):
            m1 = browser_traffic.summary_metrics()
            f1 = proxy_lease_store.distinct_filter_values()
            self.assertEqual(queries, 3)

            m2 = browser_traffic.summary_metrics()
            f2 = proxy_lease_store.distinct_filter_values()
            self.assertEqual(queries, 3)
            self.assertEqual(m1, m2)
            self.assertEqual(f1, f2)

            self._seed_traffic(summary_key="cache-t-2", started_at=today_start + timedelta(hours=2), total=9)
            self._seed_lease(lease_id="cache-l-2", endpoint="10.20.30.42:8080", exit_ip="203.0.113.42")
            m3 = browser_traffic.summary_metrics()
            f3 = proxy_lease_store.distinct_filter_values()
            self.assertEqual(queries, 6)
            self.assertEqual(m3["total_bytes"], 20)
            self.assertEqual(m3["today_route_count"], 2)
            self.assertIn("leased", f3["state"])
