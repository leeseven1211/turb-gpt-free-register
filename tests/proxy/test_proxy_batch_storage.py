"""隔离库验证库存维护、同出口竞争和批量预留的真实读写次数。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from core.storage.proxy import leases, pool
from tests.proxy.pool_fixtures import publish_anchor
from tests.storage_support import proxy_record_facts as facts
from tests.storage_support.proxy_sql_facts import capture_pool_queries
from tests.storage_support.proxy_transactions import initialize_records
from tests.support_pg import PostgresTestCase


class ProxyBatchStorageTests(PostgresTestCase):
    def setUp(self):
        initialize_records()

    def test_same_exit_rejected_before_conflicting_update(self):
        expires = pool._stamp(1800)
        for index in (1, 2):
            endpoint = f"192.0.2.{index}:80"
            leases.reserve_pending(
                lease_id=str(index), provider="1024proxy", endpoint=endpoint, proxy_url=f"http://{endpoint}",
                acquired_at=pool._stamp(), expires_at=expires,
            )
        started = Barrier(2)

        def activate(identity):
            started.wait(5)
            try:
                leases.activate(lease_id=identity, exit_ip="198.51.100.1", region="US", expires_at=expires)
                return True
            except leases.DuplicateProxyLeaseError as exc:
                self.assertIsNone(exc.__cause__, "相同出口应在锁内识别，无需先触发唯一约束错误")
                return False

        with capture_pool_queries() as queries, ThreadPoolExecutor(max_workers=2) as executor:
            winners = list(executor.map(activate, ("1", "2")))
        self.assertEqual(1, sum(winners))
        self.assertEqual(1, queries["租约更新"])
        loser = str(winners.index(False) + 1)
        self.assertEqual("pending", facts.find_proxy_leases_by_lease_id(loser)["state"])
        with capture_pool_queries() as queries:
            leases.abort(loser)
        self.assertEqual({"租约删除": 1}, dict(queries))

    def test_refill_counts_once_and_preserves_independent_ownership(self):
        with capture_pool_queries() as queries:
            slots = pool.reserve_refill_slots("profile", "1024proxy", target=12, max_size=8, min_ttl=30,
                                              limit=20, timeout=90, profile_scope=True)
        self.assertEqual(8, len(slots))
        self.assertEqual(8, len({row["owner_token"] for row in slots}))
        self.assertEqual(2, queries["库存"])
        self.assertEqual(1, queries["预留"])
        for slot in slots:
            stored = facts.snapshot_proxy_pool_resources(slot["id"])
            self.assertEqual(slot, {key: stored[key] for key in slot})
        pool.fail_slot(dict(slots[0], owner_token=slots[1]["owner_token"]), "other")
        self.assertEqual({"fetching": 8}, pool.counts())
        pool.fail_slot(slots[0], "own")
        self.assertEqual({"fetching": 7, "failed": 1}, pool.counts())

    def test_maintenance_reads_children_once_and_respects_each_expiry(self):
        for index in range(1, 7):
            slot, anchor = publish_anchor("test", index)
            facts.update_proxy_pool_resources(slot["id"], {"state": "shared"})
            facts.create_proxy_leases({
                "lease_id": f"child-{index}", "provider": anchor.provider, "endpoint": anchor.endpoint,
                "state": "shared_leased", "acquired_at": pool._stamp(), "pool_anchor_id": anchor.lease_id,
                "expires_at": pool._stamp(600 if index < 5 else -1),
            })
        # 无锚点的旧共享记录不能排除所有可用行。
        facts.create_proxy_leases({
            "lease_id": "outside", "provider": "1024proxy", "endpoint": "192.0.2.8:80",
            "state": "shared_leased", "acquired_at": pool._stamp(), "expires_at": pool._stamp(600),
        })
        with capture_pool_queries() as queries:
            pool.maintenance(max_idle=300, min_ready=0, min_ttl=30)
        self.assertEqual(2, queries["租约读取"], "一条锚点锁读，另一条查询所有活动子租约")
        self.assertEqual({"shared": 4, "ready": 2}, pool.counts())
        self.assertEqual({"ready": 2, "fetching": 0}, pool.availability("test", min_ttl=30))

    def test_maintenance_without_due_rows_does_not_lock_anchors(self):
        slot, _ = publish_anchor("test", 1)
        facts.update_proxy_pool_resources(slot["id"], {"state": "cooldown", "cooldown_until": pool._stamp(600)})
        with capture_pool_queries() as queries:
            pool.maintenance(max_idle=300, min_ready=0, min_ttl=30)
        self.assertEqual(0, queries["租约读取"])
        self.assertEqual({"cooldown": 1}, pool.counts())
