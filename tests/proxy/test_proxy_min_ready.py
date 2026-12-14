"""代理池 v2 的空闲库存、缺口补货与并发占槽。"""
from concurrent.futures import ThreadPoolExecutor
import threading
import uuid
from unittest.mock import patch

from core.proxy import pool as proxy_pool, pool_v2
from core.storage.proxy import pool as store
from tests.proxy.pool_fixtures import publish_anchor
from tests.support_pg import PostgresTestCase


from tests.storage_support import proxy_record_facts

from tests.storage_support import proxy_transactions

class ProxyMinReadyTests(PostgresTestCase):
    def setUp(self):
        self._number = 0
        self.enterContext(patch.multiple(
            "config.proxy",
            PROXY_POOL_SOURCE="1024proxy", PROXY_POOL_DEFAULT_COUNTRY="US",
            PROXY_1024_API_URL="https://example.test/api", PROXY_1024_PROTOCOL="http",
            PROXY_1024_SESSION_MINUTES=30, PROXY_POOL_MIN_READY=5,
            PROXY_POOL_MAX_SIZE=20, PROXY_POOL_BATCH_SIZE=2, PROXY_POOL_MIN_TTL=300,
            PROXY_POOL_MAX_IDLE=300, PROXY_POOL_PREFLIGHT_MODE="off",
        ))

    def seed_ready(self, *, profile="default", seconds=1800):
        self._number += 1
        return publish_anchor(profile, self._number, seconds=seconds)

    def patch_anchor(self, anchor, fields):
        row = proxy_record_facts.find_proxy_leases_by_lease_id(anchor.lease_id)
        proxy_record_facts.update_proxy_leases(row["id"], fields)

    def add_child(self, anchor, *, state="pool_leased", seconds=600):
        proxy_record_facts.create_proxy_leases({
            "lease_id": uuid.uuid4().hex, "provider": anchor.provider,
            "endpoint": anchor.endpoint, "proxy_url": anchor.proxy_url,
            "state": state, "acquired_at": store._stamp(), "expires_at": store._stamp(seconds),
            "pool_anchor_id": anchor.lease_id,
        })

    def available(self, profile="default"):
        return store.availability(profile, min_ttl=300)

    def reserve(self, *, profile="default", target=7, max_size=20, limit=10):
        return store.reserve_refill_slots(
            profile, "1024proxy", target=target, max_size=max_size,
            min_ttl=300, limit=limit, timeout=60, profile_scope=True,
        )

    def test_pending_supply_prevents_duplicate_refill_but_is_not_ready(self):
        self.seed_ready()
        for _ in range(2):
            store.reserve_slot("default", "1024proxy", max_size=20, timeout=60)

        self.assertEqual(self.available(), {"ready": 1, "fetching": 2})
        self.assertEqual(len(self.reserve(target=7)), 4)
        self.assertEqual(self.available(), {"ready": 1, "fetching": 6})
        self.assertEqual(self.reserve(target=7), [])

    def test_expired_slots_and_legacy_checking_inventory_do_not_block_refill(self):
        store.reserve_slot("default", "1024proxy", max_size=20, timeout=-1)
        store.reserve_slot("default", "1024proxy", max_size=20, timeout=60)
        for seconds in (120, 1800):
            slot, _ = self.seed_ready(seconds=seconds)
            proxy_record_facts.update_proxy_pool_resources(slot["id"], {"state": "checking"})

        self.assertEqual(self.available(), {"ready": 0, "fetching": 1})
        self.assertEqual(len(self.reserve(target=5)), 4)
        self.assertEqual(self.available(), {"ready": 0, "fetching": 5})

    def test_ready_requires_long_lived_owned_anchor_and_no_live_children(self):
        self.seed_ready()
        slot, _ = self.seed_ready()
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {"anchor_lease_id": "missing-anchor"})
        _, anchor = self.seed_ready()
        self.patch_anchor(anchor, {"state": "recent"})
        _, anchor = self.seed_ready()
        self.patch_anchor(anchor, {"expires_at": store._stamp(120)})
        self.seed_ready(seconds=120)
        slot, _ = self.seed_ready()
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {"checked_at": store._stamp(-120)})
        slot, _ = self.seed_ready()
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {"checked_at": None})
        _, anchor = self.seed_ready()
        self.add_child(anchor)
        slot, anchor = self.seed_ready()
        self.add_child(anchor, state="shared_leased")
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {"state": "shared"})

        self.assertEqual(self.available(), {"ready": 3, "fetching": 0})
        self.assertEqual(len(self.reserve(target=5)), 2)

    def test_finished_or_expired_children_do_not_hide_ready_inventory(self):
        for state, seconds in (("released", 600), ("pool_leased", -1), ("shared_leased", -1)):
            _, anchor = self.seed_ready()
            self.add_child(anchor, state=state, seconds=seconds)
        self.assertEqual(self.available(), {"ready": 3, "fetching": 0})

    def test_concurrent_refill_reserves_only_the_shared_deficit(self):
        self.seed_ready()
        barrier = threading.Barrier(8)

        def reserve(_):
            barrier.wait(timeout=5)
            return self.reserve(target=7, max_size=20, limit=2)

        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(reserve, range(8)))
        self.assertEqual(sum(len(rows) for rows in results), 6)
        self.assertEqual(self.available(), {"ready": 1, "fetching": 6})

    def test_concurrent_profiles_each_have_independent_capacity(self):
        proxy_transactions.initialize_records()
        barrier = threading.Barrier(8)

        def reserve(index):
            barrier.wait(timeout=5)
            return self.reserve(profile=str(index % 2), target=7, max_size=3, limit=2)

        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(reserve, range(8)))
        self.assertEqual(sum(len(rows) for rows in results), 6)
        for profile in ("0", "1"):
            self.assertEqual(store.counts(profile), {"fetching": 3})

    def test_idle_shrink_preserves_real_ready_minimum(self):
        usable, _ = self.seed_ready()
        expiring, _ = self.seed_ready(seconds=120)
        missing, _ = self.seed_ready()
        proxy_record_facts.update_proxy_pool_resources(missing["id"], {"anchor_lease_id": "missing-anchor"})
        unusable, anchor = self.seed_ready()
        self.patch_anchor(anchor, {"state": "recent"})
        for slot in (usable, expiring, missing, unusable):
            proxy_record_facts.update_proxy_pool_resources(slot["id"], {"last_used_at": store._stamp(-600)})

        store.maintenance(max_idle=300, min_ready=1, min_ttl=300,
                          max_size=20, warm_profiles={"default"})
        self.assertEqual(proxy_record_facts.snapshot_proxy_pool_resources(usable["id"])["state"], "ready")
        self.assertEqual(proxy_record_facts.snapshot_proxy_pool_resources(expiring["id"])["state"], "retired")
        self.assertEqual(self.available()["ready"], 1)

    def supply_endpoints(self, options, *, count, candidate_count, cancelled, source):
        endpoints = []
        for _ in range(count):
            self._number += 1
            endpoints.append(f"192.0.2.{self._number}:8080")
        return endpoints

    def validate_endpoint(self, url, *_args, **_kwargs):
        number = url.rsplit(".", 1)[-1].split(":")[0]
        return f"198.51.100.{number}", "US"

    def producer_state(self):
        self.enterContext(patch.object(proxy_pool, "_profiles", {}))
        self.enterContext(patch.object(pool_v2, "_STOP", threading.Event()))
        self.enterContext(patch("core.proxy.provider._validate_proxy_with_retries", side_effect=self.validate_endpoint))
        request = self.enterContext(patch("core.proxy.supply.request_candidate_endpoints", side_effect=self.supply_endpoints))
        options = proxy_pool._provider_options("1024proxy", region="US")
        profile = proxy_pool._profile("1024proxy", options)
        return profile, pool_v2.ProducerState(profile.key, profile.provider, options, "US"), request

    def produce_and_validate(self, state):
        if not pool_v2._produce_once(state, pool_v2._policy()):
            return False
        while not state.queue.empty():
            slot, pending = state.queue.get_nowait()
            pool_v2._validate_and_publish(state, slot, pending.endpoint,
                                          acquired_at=pending.acquired_at, expires_at=pending.expires_at)
            state.queue.task_done()
        return True

    def claim(self, profile, job_id):
        return store.claim(profile.key, min_ttl=300, correlation={"purpose": "registration", "job_id": str(job_id)})

    def test_background_keeps_five_idle_routes_and_refills_after_claim(self):
        profile, state, supply = self.producer_state()
        for _ in range(3):
            self.assertTrue(self.produce_and_validate(state))
        self.assertEqual(self.available(profile.key)["ready"], 5)
        self.assertFalse(self.produce_and_validate(state))
        self.assertEqual(supply.call_count, 3)

        self.assertIsNotNone(self.claim(profile, 101))
        self.assertEqual(self.available(profile.key)["ready"], 4)
        self.assertTrue(self.produce_and_validate(state))
        self.assertEqual(supply.call_count, 3)  # 消费供应商上批的剩余端点。
        self.assertEqual(store.counts(), {"ready": 5, "leased": 1})

    def test_background_covers_waiters_in_addition_to_five_idle_routes(self):
        profile, state, _ = self.producer_state()
        profile.waiting = 3
        for _ in range(4):
            self.assertTrue(self.produce_and_validate(state))
        self.assertEqual(self.available(profile.key)["ready"], 8)
        self.assertFalse(self.produce_and_validate(state))
        for job_id in range(3):
            self.assertIsNotNone(self.claim(profile, job_id))
            profile.waiting -= 1
        self.assertEqual(self.available(profile.key)["ready"], 5)
        self.assertFalse(self.produce_and_validate(state))

    def test_five_concurrent_consumers_complete_one_hundred_allocations(self):
        profile, state, _ = self.producer_state()
        for _ in range(3):
            self.assertTrue(self.produce_and_validate(state))
        self.assertEqual(self.available(profile.key)["ready"], 5)
        lease_ids = set()
        with ThreadPoolExecutor(max_workers=5) as executor:
            for round_no in range(20):
                barrier = threading.Barrier(5)

                def claim(job_id):
                    barrier.wait(timeout=5)
                    return self.claim(profile, job_id)

                with patch("core.proxy.provider._direct_session", side_effect=AssertionError("领取不能访问外网")):
                    leases = list(executor.map(claim, range(round_no * 5, round_no * 5 + 5)))
                self.assertTrue(all(lease is not None for lease in leases))
                self.assertEqual(self.available(profile.key)["ready"], 0)
                for lease in leases:
                    self.assertNotIn(lease.lease_id, lease_ids)
                    lease_ids.add(lease.lease_id)
                    store.release(lease, reason="completed", cooldown=1800)
                self.assertEqual(self.available(profile.key)["ready"], 0)
                self.assertEqual(store.counts().get("cooldown"), (round_no + 1) * 5)

                for _ in range(3):
                    self.assertTrue(self.produce_and_validate(state))
                self.assertEqual(self.available(profile.key), {"ready": 5, "fetching": 0})
                self.assertFalse(self.produce_and_validate(state))
        self.assertEqual(len(lease_ids), 100)
        self.assertEqual(store.counts(), {"ready": 5, "cooldown": 100, "failed": 10})
        failed = proxy_record_facts.list_proxy_pool_resources_failed()
        self.assertEqual({row["last_error_code"] for row in failed}, {"supply_unqueued"})

    def test_supplier_failure_does_not_block_claiming_existing_inventory(self):
        profile, state, supply = self.producer_state()
        slot, anchor = self.seed_ready(profile=profile.key)
        old_check = store._stamp(-120)
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {"checked_at": old_check})
        supply.side_effect = TimeoutError("模拟供应商故障")
        with self.assertRaises(TimeoutError):
            self.produce_and_validate(state)
        self.assertEqual(self.available(profile.key), {"ready": 1, "fetching": 0})
        with patch("core.proxy.provider._validate_proxy_with_retries") as check:
            claim = self.claim(profile, 15)
        check.assert_not_called()
        self.assertEqual(claim.exit_ip, anchor.exit_ip)
        self.assertEqual(proxy_record_facts.snapshot_proxy_pool_resources(slot["id"])["checked_at"], old_check)

    def test_warm_idle_routes_with_old_check_still_satisfy_the_minimum(self):
        profile, state, supply = self.producer_state()
        for _ in range(5):
            slot, _ = self.seed_ready(profile=profile.key)
            proxy_record_facts.update_proxy_pool_resources(slot["id"], {
                "checked_at": store._stamp(-120), "last_used_at": store._stamp(-600),
            })

        with patch("core.proxy.provider._validate_proxy_with_retries") as check:
            store.maintenance(max_idle=300, min_ready=5, min_ttl=300, warm_profiles={profile.key})
            self.assertFalse(self.produce_and_validate(state))
        check.assert_not_called()
        supply.assert_not_called()
        self.assertEqual(self.available(profile.key), {"ready": 5, "fetching": 0})
