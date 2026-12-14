"""隔离 PostgreSQL 中的已验收代理库存夹具。"""
from datetime import datetime, timedelta
import uuid

from core.proxy.provider import ProxyLease
from core.storage.proxy import leases, pool as store


from tests.storage_support import proxy_record_facts

from tests.storage_support import proxy_transactions

def publish_anchor(profile, number, *, provider="1024proxy", region="US", seconds=1800):
    slot = store.reserve_slot(profile, provider, max_size=30, timeout=60)
    assert slot is not None
    now = datetime.now()
    endpoint = f"192.0.2.{number}:8080"
    anchor = ProxyLease(
        uuid.uuid4().hex, provider, f"http://{endpoint}", endpoint, now,
        expires_at=now + timedelta(seconds=seconds),
        exit_ip=f"198.51.100.{number}", region=region,
        metadata={"persistent_lease": True},
    )
    leases.reserve_pending(
        lease_id=anchor.lease_id, provider=provider, endpoint=endpoint,
        proxy_url=anchor.proxy_url, acquired_at=now.isoformat(),
        expires_at=anchor.expires_at.isoformat(), purpose="pool-reserve",
    )
    leases.activate(lease_id=anchor.lease_id, exit_ip=anchor.exit_ip, region=region,
                    expires_at=anchor.expires_at.isoformat())
    assert store.publish(slot, anchor)
    return slot, anchor


def pool_resource(slot):
    return proxy_record_facts.find_proxy_pool_resources_by_resource_id(slot["resource_id"])


def plan_claim(profile="default", *, limit=3, shared=True):
    return store.claim(profile, min_ttl=300, correlation={"purpose": "plan-check"},
                       allow_reuse=shared, reuse_limit=limit)


def plan_usage(exit_ip):
    return proxy_transactions.plan_usage(exit_ip)
