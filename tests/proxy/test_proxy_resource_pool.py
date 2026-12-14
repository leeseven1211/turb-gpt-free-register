"""独立代理池的跨线程容量、领取和恢复边界。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import threading
import uuid
from unittest.mock import patch

from tests.support_pg import PostgresTestCase
from core.proxy import pool as proxy_pool, pool_v2
from core.storage.proxy import pool as store, leases as proxy_lease_store
from core.proxy.provider import ProxyLease


from tests.storage_support import proxy_record_facts

from tests.proxy.proxy_resource_pool_proxyresourcepooltests_cases1 import ProxyResourcePoolTestsCases1
from tests.proxy.proxy_resource_pool_proxyresourcepooltests_cases2 import ProxyResourcePoolTestsCases2
from tests.proxy.proxy_resource_pool_proxyresourcepooltests_cases3 import ProxyResourcePoolTestsCases3

class ProxyResourcePoolTests(ProxyResourcePoolTestsCases1, ProxyResourcePoolTestsCases2, ProxyResourcePoolTestsCases3, PostgresTestCase):
    def setUp(self):
        self._pool_config = patch.multiple(
            "config.proxy",
            PROXY_POOL_SOURCE="1024proxy",
            PROXY_POOL_DEFAULT_COUNTRY="US",
            PROXY_1024_API_URL="https://example.test/api",
            PROXY_1024_PROTOCOL="http",
            PROXY_1024_SESSION_MINUTES=30,
        )
        self._pool_config.start()
        self.addCleanup(self._pool_config.stop)

    def seed_ready(self, number=1, *, seconds=1800, profile="default", endpoint=None,
                   exit_ip=None):
        slot = store.reserve_slot(profile, "1024proxy", max_size=20, timeout=60)
        now = datetime.now()
        endpoint = endpoint or f"192.0.2.{number}:8080"
        exit_ip = exit_ip or f"198.51.100.{number}"
        lease = ProxyLease(uuid.uuid4().hex, "1024proxy", f"http://{endpoint}", endpoint, now,
                           expires_at=now + timedelta(seconds=seconds), exit_ip=exit_ip,
                           region="US", metadata={"persistent_lease": True})
        proxy_lease_store.reserve_pending(lease_id=lease.lease_id, provider=lease.provider,
                                         endpoint=lease.endpoint, proxy_url=lease.proxy_url,
                                         acquired_at=now.isoformat(), expires_at=lease.expires_at.isoformat(),
                                         purpose="pool-reserve")
        proxy_lease_store.activate(lease_id=lease.lease_id, exit_ip=lease.exit_ip, region=lease.region,
                                   expires_at=lease.expires_at.isoformat())
        self.assertTrue(store.publish(slot, lease))
        return slot, lease

    def alias_ready_resource(self, anchor, *, profile="default"):
        slot = store.reserve_slot(profile, "1024proxy", max_size=20, timeout=60)
        self.assertTrue(store.publish(slot, anchor))
        return slot

    def claim(self, *, shared=False, purpose=None, reuse_limit=3):
        return store.claim("default", min_ttl=300, allow_reuse=shared,
                           reuse_limit=reuse_limit,
                           correlation={"purpose": purpose or ("plan-check" if shared else "registration"),
                                        "job_id": "101", "registration_job_id": 101, "route_attempt_no": 7})
