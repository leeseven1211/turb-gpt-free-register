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


from tests.storage_support import proxy_transactions

class ProxyResourcePoolTestsCases1:
    def test_capacity_is_atomic_across_threads_and_profiles(self):
        barrier = threading.Barrier(8)
        def reserve(index):
            barrier.wait()
            return store.reserve_slot(str(index), "1024proxy", max_size=3, timeout=60)
        with ThreadPoolExecutor(max_workers=8) as executor:
            rows = list(executor.map(reserve, range(8)))
        self.assertEqual(sum(row is not None for row in rows), 3)
        self.assertEqual(store.counts(), {"fetching": 3})

    def test_exclusive_inventory_is_claimed_once_without_network(self):
        self.seed_ready()
        with patch("core.proxy.provider._direct_session", side_effect=AssertionError("领取不能访问网络")):
            with ThreadPoolExecutor(max_workers=5) as executor:
                leases = list(executor.map(lambda _: self.claim(), range(5)))
        claimed = [lease for lease in leases if lease]
        self.assertEqual(len(claimed), 1)
        row = proxy_record_facts.find_proxy_leases_by_lease_id(claimed[0].lease_id)
        self.assertEqual(row["purpose"], "registration")
        self.assertEqual(row["route_attempt_no"], 7)
        self.assertEqual(store.counts(), {"leased": 1})

    def test_shared_leases_are_independent_and_block_exclusive_claim(self):
        self.seed_ready()
        first, second = self.claim(shared=True), self.claim(shared=True)
        self.assertNotEqual(first.lease_id, second.lease_id)
        self.assertIsNone(self.claim())
        store.release(first, reason="completed")
        self.assertIsNone(self.claim())
        self.assertEqual(proxy_record_facts.find_proxy_leases_by_lease_id(second.lease_id)["state"], "shared_leased")
        store.release(second, reason="completed")
        self.assertIsNotNone(self.claim())

    def test_shared_reuse_limit_counts_same_exit_ip_across_resources_and_skips_exhausted_ip(self):
        _, same_ip_anchor = self.seed_ready(1, exit_ip="198.51.100.77")
        self.alias_ready_resource(same_ip_anchor)
        self.seed_ready(3, exit_ip="198.51.100.88")

        first = self.claim(shared=True, reuse_limit=2)
        second = self.claim(shared=True, reuse_limit=2)
        self.assertEqual("198.51.100.77", first.exit_ip)
        self.assertEqual("198.51.100.77", second.exit_ip)
        third = self.claim(shared=True, reuse_limit=2)
        self.assertIsNotNone(third)
        self.assertEqual("198.51.100.88", third.exit_ip)

    def test_released_shared_lease_keeps_count_until_expiry(self):
        self.seed_ready(exit_ip="198.51.100.77")
        first = self.claim(shared=True, reuse_limit=1)
        store.release(first, reason="completed")
        self.assertEqual(1, proxy_transactions.plan_usage("198.51.100.77"))
        self.assertIsNone(self.claim(shared=True, reuse_limit=1))

    def test_exhausted_resource_is_retired_and_does_not_fill_ready_inventory(self):
        """v2 耗尽代次直接退役，不能占据可用库存或复活旧出口。"""
        slot, anchor = self.seed_ready(exit_ip="198.51.100.77")
        first = self.claim(shared=True, reuse_limit=1)
        store.release(first, reason="completed")
        self.assertIsNone(self.claim(shared=True, reuse_limit=1))
        resource = proxy_record_facts.find_proxy_pool_resources_by_resource_id(slot["resource_id"])
        anchor_row = proxy_record_facts.find_proxy_leases_by_lease_id(anchor.lease_id)
        self.assertEqual("retired", resource["state"])
        self.assertEqual("recent", anchor_row["state"])
        self.assertEqual({"retired": 1}, store.counts())

    def test_expired_released_shared_lease_no_longer_counts(self):
        self.seed_ready(exit_ip="198.51.100.77")
        first = self.claim(shared=True, reuse_limit=1)
        store.release(first, reason="completed")
        row = proxy_record_facts.find_proxy_leases_by_lease_id(first.lease_id)
        proxy_record_facts.update_proxy_leases(row["id"], {
            "expires_at": store._stamp(-1),
        })
        self.assertEqual(0, proxy_transactions.plan_usage("198.51.100.77"))
        # 额度自然失效不直接复活已耗尽代次。
        self.assertEqual({"retired": 1}, store.counts())

    def test_released_strict_pool_child_counts_against_shared_limit(self):
        _, same_ip_anchor = self.seed_ready(1, exit_ip="198.51.100.77")
        self.alias_ready_resource(same_ip_anchor)
        strict = self.claim(purpose="plan-check")
        store.release(strict, reason="completed")
        with self.assertRaises(proxy_lease_store.ProxyReuseLimitError):
            self.claim(shared=True, reuse_limit=1)

    def test_shared_reuse_limit_is_atomic_across_threads(self):
        self.seed_ready(1, exit_ip="198.51.100.77")
        barrier = threading.Barrier(2)

        def claim_once(_):
            barrier.wait()
            try:
                return self.claim(shared=True, reuse_limit=1)
            except proxy_lease_store.ProxyReuseLimitError:
                return None

        with ThreadPoolExecutor(max_workers=2) as executor:
            leases = list(executor.map(claim_once, range(2)))
        self.assertEqual(1, sum(lease is not None for lease in leases))

    def test_shared_reuse_limit_must_be_bounded(self):
        self.seed_ready()
        with self.assertRaises(ValueError):
            self.claim(shared=True, reuse_limit=0)
        with self.assertRaises(ValueError):
            self.claim(shared=True, reuse_limit=101)

    def test_faulted_shared_resource_cannot_return_to_ready(self):
        self.seed_ready()
        first, second = self.claim(shared=True), self.claim(shared=True)
        store.release(first, reason="transport_failure", fault=True)
        store.release(second, reason="completed")
        self.assertIsNone(self.claim(shared=True))
        self.assertEqual(store.counts(), {"quarantine": 1})

    def test_registration_release_preserves_cooldown_and_recovers_without_rewriting_history(self):
        slot, anchor = self.seed_ready()
        lease = self.claim()
        store.release(lease, reason="completed", cooldown=1800)
        store.release(lease, reason="late_duplicate_release", cooldown=1800)
        row = proxy_record_facts.find_proxy_leases_by_lease_id(lease.lease_id)
        self.assertEqual(row["state"], "released")
        self.assertEqual(row["release_reason"], "completed")
        self.assertIsNone(self.claim())
        self.assertEqual(store.counts(), {"cooldown": 1})
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {"cooldown_until": store._stamp(-1)})
        store.maintenance(max_idle=300, min_ready=1, max_size=20)
        second = self.claim()
        self.assertIsNotNone(second)
        self.assertNotEqual(second.lease_id, lease.lease_id)
        self.assertNotEqual(second.lease_id, anchor.lease_id)
        self.assertEqual(proxy_record_facts.find_proxy_leases_by_lease_id(lease.lease_id), row)
        store.release(lease, reason="very_late_release")
        self.assertIsNone(self.claim())

    def test_fault_and_cooldown_are_retired_after_expiry(self):
        first, _ = self.seed_ready()
        lease = self.claim()
        store.release(lease, reason="transport_failure", fault=True)
        second, _ = self.seed_ready(2)
        store.release(self.claim(), reason="completed", cooldown=20)
        for slot in (first, second):
            proxy_record_facts.update_proxy_pool_resources(slot["id"], {"expires_at": store._stamp(-1)})
        retired = store.maintenance(max_idle=300, min_ready=0)
        self.assertEqual(len(retired), 2)
        self.assertEqual(store.counts(), {"expired": 2})

    def test_idle_shrink_respects_minimum_and_never_revokes_busy_lease(self):
        for number in range(1, 5):
            slot, _ = self.seed_ready(number)
            proxy_record_facts.update_proxy_pool_resources(slot["id"], {"last_used_at": store._stamp(-600)})
        self.claim()
        store.maintenance(max_idle=300, min_ready=1, max_size=2)
        self.assertEqual(store.counts(), {"ready": 1, "leased": 1, "retired": 2})

    def test_background_retirement_preserves_original_anchor_release_time(self):
        slot, anchor = self.seed_ready()
        store.release(self.claim(), reason="transport_failure", fault=True)
        before = proxy_record_facts.find_proxy_leases_by_lease_id(anchor.lease_id)
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {"expires_at": store._stamp(-1)})
        store.maintenance(max_idle=300, min_ready=0)
        after = proxy_record_facts.find_proxy_leases_by_lease_id(anchor.lease_id)
        self.assertEqual(after["released_at"], before["released_at"])
        self.assertEqual(store.counts(), {"expired": 1})

    def test_waiting_profile_can_reclaim_only_other_idle_inventory(self):
        self.seed_ready()
        self.assertIsNone(store.reserve_slot("other", "1024proxy", max_size=1, timeout=60))
        self.assertIsNotNone(store.reserve_slot("other", "1024proxy", max_size=1, timeout=60, reclaim_idle=True))
        self.assertEqual(store.counts(), {"retired": 1, "fetching": 1})

    def test_capacity_reduction_does_not_resurrect_cooldown(self):
        slot, _ = self.seed_ready()
        store.release(self.claim(), reason="completed", cooldown=1)
        self.seed_ready(2)
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {"cooldown_until": store._stamp(-1)})
        store.maintenance(max_idle=300, min_ready=1, max_size=1)
        self.assertEqual(store.counts(), {"ready": 1, "retired": 1})

    def test_near_expiry_is_rejected_but_old_check_time_does_not_expire_ready_inventory(self):
        """v2 入库时检测一次，领取准入继续保护剩余寿命。"""
        self.seed_ready(seconds=100)
        self.assertIsNone(self.claim())
        slot, _ = self.seed_ready(2)
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {"checked_at": store._stamp(-120)})
        lease = self.claim()
        self.assertIsNotNone(lease)
        self.assertEqual(slot["resource_id"], lease.metadata["pool_resource_id"])

    def test_failed_admission_check_releases_pending_anchor_and_fails_slot(self):
        """入库检测失败必须清理锚点，不能留下可领取的半成品。"""
        slot = store.reserve_slot("default", "1024proxy", max_size=20, timeout=60)
        state = pool_v2.ProducerState("default", "1024proxy", {
            "protocol": "http", "session_minutes": 30, "region": "US",
        }, "US")
        with patch.object(pool_v2, "_STOP", threading.Event()), \
             patch.object(proxy_pool, "_profile_is_current", return_value=True), \
             patch.object(proxy_lease_store, "reserve_pending", wraps=proxy_lease_store.reserve_pending) as reserve, \
             patch("core.proxy.provider._validate_proxy_with_retries", side_effect=TimeoutError("模拟出口检测超时")):
            pool_v2._validate_and_publish(state, slot, "192.0.2.1:80")
        resource = proxy_record_facts.find_proxy_pool_resources_by_resource_id(slot["resource_id"])
        anchor_row = proxy_record_facts.find_proxy_leases_by_lease_id(reserve.call_args.kwargs["lease_id"])
        self.assertEqual("failed", resource["state"])
        self.assertEqual("TimeoutError", resource["last_error_code"])
        self.assertIsNone(anchor_row)
        self.assertIsNone(self.claim())
