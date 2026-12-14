"""代理任务租约的交付、复用计数、回收和历史记录。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from core.storage.proxy import leases, pool as store
from tests.proxy.pool_fixtures import plan_claim, plan_usage, pool_resource, publish_anchor
from tests.support_pg import PostgresTestCase


from tests.storage_support import proxy_record_facts

from tests.storage_support import proxy_transactions

from tests.storage_support import proxy_sql_facts

class ProxyPoolDeliveryTests(PostgresTestCase):
    def test_third_claim_marks_exhausted_until_all_children_finish(self):
        slot, anchor = publish_anchor("default", 1)
        children = [plan_claim() for _ in range(3)]
        self.assertTrue(all(children))
        self.assertTrue(pool_resource(slot)["reuse_exhausted"])
        self.assertEqual(store.availability("default", min_ttl=300), {"ready": 0, "fetching": 0})
        for child in children[:-1]:
            store.release(child, reason="completed")
            self.assertEqual(pool_resource(slot)["state"], "shared")
        store.release(children[-1], reason="completed")
        self.assertEqual(pool_resource(slot)["state"], "retired")
        self.assertEqual(proxy_record_facts.find_proxy_leases_by_lease_id(anchor.lease_id)["state"], "recent")

    def test_unhanded_cancel_refunds_only_reserved_lease(self):
        slot, _ = publish_anchor("default", 1)
        reserved = plan_claim(limit=1)
        store.release(reserved, reason="allocation_cancelled")
        row = proxy_record_facts.find_proxy_leases_by_lease_id(reserved.lease_id)
        self.assertEqual("not_delivered", row["delivery_state"])
        delivered = plan_claim(limit=1)
        self.assertTrue(store.mark_delivered(delivered))
        self.assertTrue(store.mark_delivered(delivered))
        store.release(delivered, reason="allocation_cancelled")
        self.assertEqual("retired", pool_resource(slot)["state"])
        self.assertFalse(store.mark_delivered(reserved))
        self.assertEqual(1, plan_usage(delivered.exit_ip))

    def test_confirmation_committed_but_unhanded_allocation_can_refund(self):
        slot, _ = publish_anchor("default", 1)
        lease = plan_claim(limit=1)
        self.assertTrue(store.mark_delivered(lease))
        store.release(lease, reason="allocation_cancelled", before_delivery=True)
        row = proxy_record_facts.find_proxy_leases_by_lease_id(lease.lease_id)
        self.assertEqual("not_delivered", row["delivery_state"])
        self.assertEqual("ready", pool_resource(slot)["state"])
        self.assertEqual(0, plan_usage(lease.exit_ip))
        self.assertIsNotNone(plan_claim(limit=1))

    def test_legacy_delivery_and_short_ttl_refund_never_restore_bad_inventory(self):
        slot, _ = publish_anchor("default", 1)
        lease = plan_claim(limit=1)
        row = proxy_record_facts.find_proxy_leases_by_lease_id(lease.lease_id)
        proxy_transactions.remove_legacy_delivery_state(row["id"])
        store.release(lease, reason="allocation_cancelled")
        self.assertEqual("retired", pool_resource(slot)["state"])
        self.assertEqual(1, plan_usage(lease.exit_ip))

        second, _ = publish_anchor("default", 2)
        reserved = plan_claim(limit=1)
        proxy_record_facts.update_proxy_pool_resources(second["id"], {"expires_at": store._stamp(100)})
        store.release(reserved, reason="allocation_cancelled")
        self.assertEqual("retired", pool_resource(second)["state"])
        self.assertEqual(0, plan_usage(reserved.exit_ip))
        self.assertIsNone(store.claim("default", min_ttl=300, correlation={"purpose": "registration"}))

    def test_in_use_inventory_occupies_capacity_until_children_finish(self):
        slot, _ = publish_anchor("default", 1)
        children = [plan_claim() for _ in range(3)]

        def reserve(profile):
            return store.reserve_refill_slots(profile, "1024proxy", target=1, max_size=1,
                                             min_ttl=300, limit=1, timeout=60,
                                             reclaim_idle=True, profile_scope=True)

        self.assertEqual(reserve("default"), [])
        self.assertEqual(len(reserve("other")), 1)
        self.assertEqual(pool_resource(slot)["state"], "shared")
        for lease in children:
            store.release(lease, reason="completed")
        self.assertEqual(pool_resource(slot)["state"], "retired")
        self.assertEqual(len(reserve("default")), 1)

    def test_endpoint_index_upgrade_is_idempotent_and_preserves_old_ip(self):
        slot, anchor = publish_anchor("default", 1)
        child = plan_claim(limit=1)
        store.release(child, reason="completed")
        historical_expiry = pool_resource(slot)["expires_at"]
        proxy_sql_facts.install_legacy_endpoint_index()
        for _ in range(2):
            proxy_transactions.initialize_records(reset=True)
        old = proxy_record_facts.find_proxy_leases_by_lease_id(anchor.lease_id)
        self.assertEqual(old["exit_ip"], "198.51.100.1")
        self.assertEqual(old["state"], "recent")
        self.assertEqual(old["recent_until"], historical_expiry)
        self.assertTrue(old["endpoint_owner"])
        self.assertIn("endpoint_owner", proxy_sql_facts.endpoint_index_definition())

    def test_same_profile_refill_reserves_one_slot_for_concurrent_callers(self):
        slot, _ = publish_anchor("default", 1)
        child = plan_claim(limit=1)
        store.release(child, reason="completed")

        def reserve(_):
            return store.reserve_refill_slots("default", "1024proxy", target=1, max_size=1,
                                             min_ttl=300, limit=1, timeout=60, profile_scope=True)

        with ThreadPoolExecutor(max_workers=3) as executor:
            slots = list(executor.map(reserve, range(3)))
        self.assertEqual(1, sum(len(group) for group in slots))
        self.assertEqual({"retired": 1, "fetching": 1}, store.counts())
        self.assertEqual("retired", pool_resource(slot)["state"])

    def test_strict_plan_query_cannot_bypass_released_usage_of_same_exit(self):
        slot, anchor = publish_anchor("default", 1)
        now = datetime.now()
        proxy_record_facts.create_proxy_leases({
            "lease_id": "old-usage", "provider": "711proxy", "endpoint": "192.0.2.2:80",
            "state": "released", "purpose": "plan-check", "acquired_at": now.isoformat(),
            "expires_at": (now + timedelta(minutes=10)).isoformat(), "exit_ip": anchor.exit_ip,
        })
        with self.assertRaises(leases.ProxyReuseLimitError):
            plan_claim(limit=1, shared=False)
        self.assertEqual(plan_usage(anchor.exit_ip), 1)
        self.assertEqual(pool_resource(slot)["state"], "retired")

    def test_refund_does_not_publish_faulted_inventory(self):
        slot, anchor = publish_anchor("default", 1)
        first, cancelled = plan_claim(limit=2), plan_claim(limit=2)
        store.release(first, reason="transport_failure", fault=True)
        store.release(cancelled, reason="allocation_cancelled")
        self.assertEqual("quarantine", pool_resource(slot)["state"])
        self.assertFalse(pool_resource(slot)["reuse_exhausted"])
        self.assertEqual(plan_usage(anchor.exit_ip), 1)
        store.maintenance(max_idle=300, min_ready=1, min_ttl=300)
        self.assertEqual("retired", pool_resource(slot)["state"])
        self.assertIsNone(plan_claim())
