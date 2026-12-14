"""代理与浏览器流量测试的隔离库存和记录夹具。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from core.browser import traffic as browser_traffic
from core.proxy import provider as proxy_provider
from core.storage.proxy import leases as proxy_lease_store
from tests.support_pg import PostgresTestCase


class ProxyTrafficCase(PostgresTestCase):
    def setUp(self):
        proxy_provider._ACTIVE_ENDPOINTS.clear()
        proxy_provider._RECENT_ENDPOINTS.clear()
        proxy_provider._PENDING_ENDPOINTS.clear()


    def tearDown(self):
        proxy_provider._ACTIVE_ENDPOINTS.clear()
        proxy_provider._RECENT_ENDPOINTS.clear()
        proxy_provider._PENDING_ENDPOINTS.clear()


    def _seed_lease(
        self,
        *,
        lease_id="lease-page-1",
        state="leased",
        endpoint="10.20.30.40:8080",
        exit_ip="203.0.113.41",
    ):
        # 租约字段保存无时区的北京时间，测试机的本地时区可能是 UTC。
        now = datetime.now(ZoneInfo("Asia/Shanghai")).replace(tzinfo=None)
        proxy_lease_store.reserve_pending(
            lease_id=lease_id,
            provider="1024proxy",
            endpoint=endpoint,
            proxy_url=f"http://private-user:private-password@{endpoint}",
            acquired_at=now.isoformat(timespec="seconds"),
            expires_at=(now + timedelta(minutes=30)).isoformat(timespec="seconds"),
            batch_id="batch-page-1",
            job_id=lease_id,
            account_id=41,
            purpose="registration",
            operation_task_id=501,
            operation_run_id=601,
            registration_job_id=701,
            route_attempt_no=2,
        )
        proxy_lease_store.activate(
            lease_id=lease_id,
            exit_ip=exit_ip,
            region="US",
            expires_at=(now + timedelta(minutes=30)).isoformat(timespec="seconds"),
        )
        if state != "leased":
            proxy_lease_store.release(lease_id=lease_id, recent_until=None, reason="test-history")


    @staticmethod
    def _beijing_today_start_utc() -> datetime:
        beijing = ZoneInfo("Asia/Shanghai")
        now = datetime.now(timezone.utc).astimezone(beijing)
        return now.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)


    def _seed_traffic(
        self,
        *,
        summary_key: str,
        started_at: datetime,
        total: int,
        purpose: str = "registration",
        operation_task_id: int | None = None,
        operation_run_id: int | None = None,
        registration_job_id: int | None = None,
        account_id: int | None = None,
    ):
        browser_traffic.persist_summary(
            summary_key=summary_key,
            summary={
                "source": "roxy_cdp",
                "method": "cdp",
                "availability": "available",
                "started_at": started_at.isoformat(),
                "ended_at": (started_at + timedelta(seconds=1)).isoformat(),
                "upload_bytes": 0,
                "download_bytes": total,
                "total_bytes": total,
                "request_count": 1,
            },
            purpose=purpose,
            operation_task_id=operation_task_id,
            operation_run_id=operation_run_id,
            registration_job_id=registration_job_id,
            account_id=account_id,
        )
