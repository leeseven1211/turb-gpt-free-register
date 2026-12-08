"""独立代理池的跨线程容量、领取和恢复边界。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import threading
import uuid
from unittest.mock import patch

from tests.support_pg import PostgresTestCase
from core.proxy import pool as proxy_pool, pool_v2
from core.storage.proxy import pool as store, leases as proxy_lease_store
from core.storage import records as record_store
from core.proxy.provider import ProxyLease


class ProxyResourcePoolTests(PostgresTestCase):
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
        row = record_store.get_row_by(record_store.PROXY_LEASES, "lease_id", claimed[0].lease_id)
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
        self.assertEqual(record_store.get_row_by(record_store.PROXY_LEASES, "lease_id", second.lease_id)["state"], "shared_leased")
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
        with record_store.transaction() as conn:
            self.assertEqual(1, proxy_lease_store.plan_check_exit_ip_count(conn, "198.51.100.77"))
        self.assertIsNone(self.claim(shared=True, reuse_limit=1))

    def test_exhausted_resource_is_retired_and_does_not_fill_ready_inventory(self):
        """v2 耗尽代次直接退役，不能占据可用库存或复活旧出口。"""
        slot, anchor = self.seed_ready(exit_ip="198.51.100.77")
        first = self.claim(shared=True, reuse_limit=1)
        store.release(first, reason="completed")
        self.assertIsNone(self.claim(shared=True, reuse_limit=1))
        resource = record_store.get_row_by(store.RESOURCES, "resource_id", slot["resource_id"])
        anchor_row = record_store.get_row_by(store.LEASES, "lease_id", anchor.lease_id)
        self.assertEqual("retired", resource["state"])
        self.assertEqual("recent", anchor_row["state"])
        self.assertEqual({"retired": 1}, store.counts())

    def test_expired_released_shared_lease_no_longer_counts(self):
        self.seed_ready(exit_ip="198.51.100.77")
        first = self.claim(shared=True, reuse_limit=1)
        store.release(first, reason="completed")
        row = record_store.get_row_by(store.LEASES, "lease_id", first.lease_id)
        record_store.patch_row(store.LEASES, row["id"], {
            "expires_at": store._stamp(-1),
        })
        with record_store.transaction() as conn:
            self.assertEqual(0, proxy_lease_store.plan_check_exit_ip_count(conn, "198.51.100.77"))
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
        row = record_store.get_row_by(record_store.PROXY_LEASES, "lease_id", lease.lease_id)
        self.assertEqual(row["state"], "released")
        self.assertEqual(row["release_reason"], "completed")
        self.assertIsNone(self.claim())
        self.assertEqual(store.counts(), {"cooldown": 1})
        record_store.patch_row(store.RESOURCES, slot["id"], {"cooldown_until": store._stamp(-1)})
        store.maintenance(max_idle=300, min_ready=1, max_size=20)
        second = self.claim()
        self.assertIsNotNone(second)
        self.assertNotEqual(second.lease_id, lease.lease_id)
        self.assertNotEqual(second.lease_id, anchor.lease_id)
        self.assertEqual(record_store.get_row_by(record_store.PROXY_LEASES, "lease_id", lease.lease_id), row)
        store.release(lease, reason="very_late_release")
        self.assertIsNone(self.claim())

    def test_fault_and_cooldown_are_retired_after_expiry(self):
        first, _ = self.seed_ready()
        lease = self.claim()
        store.release(lease, reason="transport_failure", fault=True)
        second, _ = self.seed_ready(2)
        store.release(self.claim(), reason="completed", cooldown=20)
        for slot in (first, second):
            record_store.patch_row(store.RESOURCES, slot["id"], {"expires_at": store._stamp(-1)})
        retired = store.maintenance(max_idle=300, min_ready=0)
        self.assertEqual(len(retired), 2)
        self.assertEqual(store.counts(), {"expired": 2})

    def test_idle_shrink_respects_minimum_and_never_revokes_busy_lease(self):
        for number in range(1, 5):
            slot, _ = self.seed_ready(number)
            record_store.patch_row(store.RESOURCES, slot["id"], {"last_used_at": store._stamp(-600)})
        self.claim()
        store.maintenance(max_idle=300, min_ready=1, max_size=2)
        self.assertEqual(store.counts(), {"ready": 1, "leased": 1, "retired": 2})

    def test_background_retirement_preserves_original_anchor_release_time(self):
        slot, anchor = self.seed_ready()
        store.release(self.claim(), reason="transport_failure", fault=True)
        before = record_store.get_row_by(record_store.PROXY_LEASES, "lease_id", anchor.lease_id)
        record_store.patch_row(store.RESOURCES, slot["id"], {"expires_at": store._stamp(-1)})
        store.maintenance(max_idle=300, min_ready=0)
        after = record_store.get_row_by(record_store.PROXY_LEASES, "lease_id", anchor.lease_id)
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
        record_store.patch_row(store.RESOURCES, slot["id"], {"cooldown_until": store._stamp(-1)})
        store.maintenance(max_idle=300, min_ready=1, max_size=1)
        self.assertEqual(store.counts(), {"ready": 1, "retired": 1})

    def test_near_expiry_is_rejected_but_old_check_time_does_not_expire_ready_inventory(self):
        """v2 入库时检测一次，领取准入继续保护剩余寿命。"""
        self.seed_ready(seconds=100)
        self.assertIsNone(self.claim())
        slot, _ = self.seed_ready(2)
        record_store.patch_row(store.RESOURCES, slot["id"], {"checked_at": store._stamp(-120)})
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
        resource = record_store.get_row_by(store.RESOURCES, "resource_id", slot["resource_id"])
        anchor_row = record_store.get_row_by(store.LEASES, "lease_id", reserve.call_args.kwargs["lease_id"])
        self.assertEqual("failed", resource["state"])
        self.assertEqual("TimeoutError", resource["last_error_code"])
        self.assertIsNone(anchor_row)
        self.assertIsNone(self.claim())

    def test_stale_anchor_claim_closes_anchor_and_old_terminal_repair_keeps_child(self):
        slot, anchor = self.seed_ready(seconds=1800)
        anchor_row = record_store.get_row_by(store.LEASES, "lease_id", anchor.lease_id)
        record_store.patch_row(store.LEASES, anchor_row["id"], {"expires_at": store._stamp(120)})
        self.assertIsNone(self.claim())
        resource = record_store.get_row_by(store.RESOURCES, "resource_id", slot["resource_id"])
        anchor_row = record_store.get_row_by(store.LEASES, "lease_id", anchor.lease_id)
        self.assertEqual("expired", resource["state"])
        self.assertEqual("recent", anchor_row["state"])
        self.assertEqual(resource["expires_at"], anchor_row["recent_until"])

        second_slot, second_anchor = self.seed_ready(2)
        child = self.claim(shared=True)
        record_store.patch_row(store.RESOURCES, second_slot["id"], {
            "state": "retired", "updated_at": store._stamp(-8 * 24 * 60 * 60),
        })
        store.maintenance(max_idle=300, min_ready=0, max_size=20)
        repaired_anchor = record_store.get_row_by(store.LEASES, "lease_id", second_anchor.lease_id)
        preserved_child = record_store.get_row_by(store.LEASES, "lease_id", child.lease_id)
        preserved_resource = record_store.get_row_by(store.RESOURCES, "resource_id", second_slot["resource_id"])
        self.assertEqual("recent", repaired_anchor["state"])
        self.assertEqual("shared_leased", preserved_child["state"])
        self.assertEqual("retired", preserved_resource["state"])
        released_at = repaired_anchor["released_at"]
        store.maintenance(max_idle=300, min_ready=0, max_size=20)
        repaired_again = record_store.get_row_by(store.LEASES, "lease_id", second_anchor.lease_id)
        self.assertEqual(released_at, repaired_again["released_at"])

    def test_old_terminal_without_live_anchor_is_boundedly_purged(self):
        slot, anchor = self.seed_ready()
        old = store._stamp(-8 * 24 * 60 * 60)
        record_store.patch_row(store.RESOURCES, slot["id"], {
            "state": "retired", "updated_at": old, "expires_at": old,
        })
        store.maintenance(max_idle=300, min_ready=0, max_size=20)
        self.assertIsNone(record_store.get_row_by(store.RESOURCES, "resource_id", slot["resource_id"]))
        self.assertIsNone(record_store.get_row_by(store.LEASES, "lease_id", anchor.lease_id))

    def test_interrupted_fetch_is_recovered_and_late_publish_rejected(self):
        slot = store.reserve_slot("default", "1024proxy", max_size=1, timeout=-1)
        store.maintenance(max_idle=300, min_ready=0)
        late = ProxyLease("late", "1024proxy", "http://192.0.2.1:80", "192.0.2.1:80", datetime.now(),
                          expires_at=datetime.now() + timedelta(minutes=30))
        self.assertFalse(store.publish(slot, late))
        self.assertIsNotNone(store.reserve_slot("default", "1024proxy", max_size=1, timeout=60))

    def test_public_inventory_does_not_expose_credentials_or_owner(self):
        slot, lease = self.seed_ready()
        next_probe = store._stamp(60)
        record_store.patch_row(store.RESOURCES, slot["id"], {
            "next_probe_at": next_probe, "probe_attempts": 2, "private_note": "内部事实",
        })
        items = store.public_items()
        self.assertEqual(slot["resource_id"], items[0]["resource_id"])
        self.assertEqual("ready", items[0]["state"])
        self.assertIsNotNone(items[0]["checked_at"])
        self.assertEqual(lease.expires_at.isoformat(timespec="microseconds"), items[0]["expires_at"])
        # 旧复检字段属于历史私有数据，不再伪装成 v2 的活动调度信息。
        self.assertNotIn("next_probe_at", items[0])
        self.assertNotIn("probe_attempts", items[0])
        self.assertNotIn("private_note", items[0])
        self.assertNotIn("proxy_url", items[0])
        self.assertNotIn("owner_token", items[0])
        self.assertNotIn(lease.endpoint, str(items))

    def test_task_timeout_does_not_execute_provider_in_task_thread(self):
        with patch.object(proxy_pool, "start"), patch.object(proxy_pool.store, "claim", return_value=None), \
             patch("core.proxy.provider.fetch_1024_proxy", side_effect=AssertionError("不应提取")):
            with self.assertRaises(proxy_pool.ProxyPoolTimeout):
                proxy_pool.acquire(api_url="https://example.test/api", purpose="registration", timeout=0.01)

    def test_waiter_receives_database_inventory_published_after_old_deadline(self):
        clock = [0.0]
        progress = []
        profile_key = None

        def publish_after_wait(_seconds):
            self.assertEqual(store.counts(), {})
            clock[0] = 65.0
            self.seed_ready(profile=profile_key)

        with patch("config.proxy.PROXY_POOL_WAIT_TIMEOUT", 0), \
             patch.object(proxy_pool, "start"), patch.object(proxy_pool, "_profiles", {}), \
             patch.object(proxy_pool.time, "monotonic", side_effect=lambda: clock[0]), \
             patch.object(proxy_pool._stop, "wait", side_effect=publish_after_wait), \
             patch("core.proxy.provider._direct_session", side_effect=AssertionError("领取不能访问网络")):
            profile_key = proxy_pool._profile("1024proxy", proxy_pool._provider_options(
                api_url="https://example.test/api",
            )).key
            lease = proxy_pool.acquire(
                api_url="https://example.test/api", purpose="plan-check",
                allow_reuse=True, account_id=101, progress_callback=progress.append,
            )
            self.assertEqual(proxy_pool._profiles[profile_key].waiting, 0)

        self.assertEqual(clock[0], 65.0)
        self.assertEqual(lease.exit_ip, "198.51.100.1")
        row = record_store.get_row_by(store.LEASES, "lease_id", lease.lease_id)
        self.assertEqual(row["state"], "shared_leased")
        self.assertEqual(row["account_id"], 101)
        store.release(lease, reason="completed")
        self.assertEqual(store.counts(), {"ready": 1})

    def test_non_query_cannot_request_shared_lease(self):
        with self.assertRaises(ValueError):
            self.claim(shared=True, purpose="registration")

    def test_recovery_never_reallocates_unrecognized_exclusive_owner(self):
        slot, _ = self.seed_ready()
        record_store.patch_row(store.RESOURCES, slot["id"], {"state": "leased"})
        store.maintenance(max_idle=300, min_ready=0)
        self.assertEqual(store.counts(), {"leased": 1})
        self.assertIsNone(self.claim())

    def test_v2_refill_delivers_first_candidate_immediately_and_stops_at_minimum(self):
        """首条检测完成即可领取，已准备到目标后不再申请供应商。"""
        options = proxy_pool._provider_options(region="US", api_url="https://example.test/api")
        key = proxy_pool._profile_key("1024proxy", options)
        profile = proxy_pool.Profile(key, "1024proxy", options)
        state = pool_v2.ProducerState(key, "1024proxy", options, "US")
        policy = dict(pool_v2._policy(), min_ready=2, max_size=3)
        with patch.object(proxy_pool, "_profiles", {key: profile}), \
             patch.object(proxy_pool, "_profile_is_current", return_value=True), \
             patch.object(pool_v2, "_STOP", threading.Event()), \
             patch.object(pool_v2, "_policy", return_value=policy), \
             patch("core.proxy.supply.request_candidate_endpoints", return_value=["192.0.2.1:80", "192.0.2.2:80"]) as fetch, \
             patch("core.proxy.provider._validate_proxy_with_retries", side_effect=[("198.51.100.1", "US"), ("198.51.100.2", "US")]), \
             patch.object(pool_v2, "_preflight_ok", return_value=(True, "chatgpt_preflight_ok")):
            self.assertTrue(pool_v2._produce_once(state, policy))
            self.assertEqual(store.counts(), {"fetching": 2})
            for number in (1, 2):
                slot, pending = state.queue.get_nowait()
                pool_v2._validate_and_publish(state, slot, pending.endpoint,
                    acquired_at=pending.acquired_at, expires_at=pending.expires_at)
                self.assertEqual(store.counts().get("ready"), number)
                if number == 1:
                    first = store.claim(key, min_ttl=300, correlation={"purpose": "registration"})
                    self.assertIsNotNone(first)
                    self.assertEqual(first.exit_ip, "198.51.100.1")
                    store.release(first, reason="completed")
            self.assertFalse(pool_v2._produce_once(state, policy))
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual(fetch.call_args.kwargs["count"], policy["batch_size"])
            self.assertEqual(store.counts(), {"ready": 2})

    def test_v2_supplier_failure_releases_slots_and_backs_off_without_task_retry(self):
        """供应异常清理本轮预留，并在后台退避，不消费业务任务重跑。"""
        options = proxy_pool._provider_options(region="US", api_url="https://example.test/api")
        key = proxy_pool._profile_key("1024proxy", options)
        profile = proxy_pool.Profile(key, "1024proxy", options)
        state = pool_v2.ProducerState(key, "1024proxy", options, "US")
        policy = dict(pool_v2._policy(), min_ready=2, max_size=2)
        stop = threading.Event()
        with patch.object(proxy_pool, "_profiles", {key: profile}), \
             patch.object(proxy_pool, "_profile_is_current", return_value=True), \
             patch.object(pool_v2, "_STOP", stop), \
             patch.object(pool_v2, "_policy", return_value=policy), \
             patch.object(state.cancelled, "wait", side_effect=lambda _seconds: stop.set()) as wait, \
             patch("core.proxy.supply.request_candidate_endpoints", side_effect=TimeoutError("模拟供应失败")) as fetch:
            pool_v2._producer_loop(state)
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(state.failures, 1)
        self.assertGreater(state.retry_after, 0)
        self.assertGreater(wait.call_args.args[0], 0)
        self.assertEqual(store.counts(), {"failed": 2})
        self.assertTrue(state.queue.empty())

    def test_supply_uses_fixed_session_duration_and_private_background_reservation(self):
        from contextlib import nullcontext
        from types import SimpleNamespace
        from unittest.mock import Mock
        from urllib.parse import parse_qs, urlparse
        from core.proxy import supply as proxy_supply
        response = SimpleNamespace(text="192.0.2.1:80\n192.0.2.2:80", raise_for_status=lambda: None)
        session = Mock()
        session.get.return_value = response
        with patch("core.proxy.provider._direct_session", return_value=nullcontext(session)), \
             patch("core.proxy.provider._validate_proxy_with_retries", side_effect=[("198.51.100.1", "US"), ("198.51.100.2", "US")]), \
             patch("core.proxy.provider._LAST_ACQUIRE_AT", 0):
            leases = list(proxy_supply.fetch_candidates({"api_url": "https://example.test/api?time=7",
                "protocol": "http", "region": "US", "session_minutes": 30}, count=2))
        self.assertEqual(len(leases), 2)
        args = session.get.call_args
        query = parse_qs(urlparse(args.args[0]).query)
        self.assertEqual(query["time"], ["30"])
        self.assertEqual(query["num"], ["2"])
        self.assertFalse(args.kwargs["allow_redirects"])
        for lease in leases:
            row = record_store.get_row_by(record_store.PROXY_LEASES, "lease_id", lease.lease_id)
            self.assertEqual(row["purpose"], "pool-reserve")
            self.assertIsNone(row["registration_job_id"])

    def test_supply_requests_larger_window_and_validates_only_new_candidates(self):
        from contextlib import nullcontext
        from types import SimpleNamespace
        from unittest.mock import Mock
        from urllib.parse import parse_qs, urlparse
        from core.proxy import supply as proxy_supply

        now = datetime.now()
        for number in (1, 2):
            proxy_lease_store.reserve_pending(
                lease_id=f"occupied-{number}", provider="1024proxy",
                endpoint=f"192.0.2.{number}:80", proxy_url=f"http://192.0.2.{number}:80",
                acquired_at=now.isoformat(),
                expires_at=(now + timedelta(minutes=30)).isoformat(),
                purpose="pool-reserve",
            )
        response = SimpleNamespace(
            text="192.0.2.1:80\n192.0.2.2:80\n192.0.2.3:80\n192.0.2.4:80",
            raise_for_status=lambda: None,
        )
        session = Mock()
        session.get.return_value = response
        validate = Mock(side_effect=[("198.51.100.3", "US"), ("198.51.100.4", "US")])
        with patch("core.proxy.provider._direct_session", return_value=nullcontext(session)), \
             patch("core.proxy.provider._validate_proxy_with_retries", validate), \
             patch("core.proxy.provider._LAST_ACQUIRE_AT", 0):
            leases = list(proxy_supply.fetch_candidates(
                {"api_url": "https://example.test/api?time=7", "protocol": "http",
                 "region": "US", "session_minutes": 30},
                count=2, candidate_count=4,
            ))

        self.assertEqual([lease.endpoint for lease in leases], ["192.0.2.3:80", "192.0.2.4:80"])
        self.assertEqual(validate.call_count, 2)
        self.assertEqual(
            [call.args[0] for call in validate.call_args_list],
            ["http://192.0.2.3:80", "http://192.0.2.4:80"],
        )
        query = parse_qs(urlparse(session.get.call_args.args[0]).query)
        self.assertEqual(query["time"], ["30"])
        self.assertEqual(query["num"], ["4"])

    def test_supply_reports_duplicate_candidate_window(self):
        from contextlib import nullcontext
        from types import SimpleNamespace
        from unittest.mock import Mock
        from core.proxy import supply as proxy_supply

        now = datetime.now()
        for number in (1, 2):
            proxy_lease_store.reserve_pending(
                lease_id=f"occupied-only-{number}", provider="1024proxy",
                endpoint=f"192.0.2.{number}:80", proxy_url=f"http://192.0.2.{number}:80",
                acquired_at=now.isoformat(),
                expires_at=(now + timedelta(minutes=30)).isoformat(),
                purpose="pool-reserve",
            )
        response = SimpleNamespace(
            text="192.0.2.1:80\n192.0.2.2:80", raise_for_status=lambda: None,
        )
        session = Mock()
        session.get.return_value = response
        with patch("core.proxy.provider._direct_session", return_value=nullcontext(session)), \
             patch("core.proxy.provider._validate_proxy_with_retries", side_effect=AssertionError("重复候选不应验证")), \
             patch("core.proxy.provider._LAST_ACQUIRE_AT", 0):
            with self.assertRaises(proxy_supply.ProxySupplyDuplicateCandidatesError) as raised:
                list(proxy_supply.fetch_candidates(
                    {"api_url": "https://example.test/api", "protocol": "http",
                     "region": "US", "session_minutes": 30}, count=2,
                ))
        self.assertEqual(raised.exception.code, "supply_candidates_duplicate")
