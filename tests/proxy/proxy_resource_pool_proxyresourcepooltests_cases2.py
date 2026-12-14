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


class ProxyResourcePoolTestsCases2:
    def test_stale_anchor_claim_closes_anchor_and_old_terminal_repair_keeps_child(self):
        slot, anchor = self.seed_ready(seconds=1800)
        anchor_row = proxy_record_facts.find_proxy_leases_by_lease_id(anchor.lease_id)
        proxy_record_facts.update_proxy_leases(anchor_row["id"], {"expires_at": store._stamp(120)})
        self.assertIsNone(self.claim())
        resource = proxy_record_facts.find_proxy_pool_resources_by_resource_id(slot["resource_id"])
        anchor_row = proxy_record_facts.find_proxy_leases_by_lease_id(anchor.lease_id)
        self.assertEqual("expired", resource["state"])
        self.assertEqual("recent", anchor_row["state"])
        self.assertEqual(resource["expires_at"], anchor_row["recent_until"])

        second_slot, second_anchor = self.seed_ready(2)
        child = self.claim(shared=True)
        proxy_record_facts.update_proxy_pool_resources(second_slot["id"], {
            "state": "retired", "updated_at": store._stamp(-8 * 24 * 60 * 60),
        })
        store.maintenance(max_idle=300, min_ready=0, max_size=20)
        repaired_anchor = proxy_record_facts.find_proxy_leases_by_lease_id(second_anchor.lease_id)
        preserved_child = proxy_record_facts.find_proxy_leases_by_lease_id(child.lease_id)
        preserved_resource = proxy_record_facts.find_proxy_pool_resources_by_resource_id(second_slot["resource_id"])
        self.assertEqual("recent", repaired_anchor["state"])
        self.assertEqual("shared_leased", preserved_child["state"])
        self.assertEqual("retired", preserved_resource["state"])
        released_at = repaired_anchor["released_at"]
        store.maintenance(max_idle=300, min_ready=0, max_size=20)
        repaired_again = proxy_record_facts.find_proxy_leases_by_lease_id(second_anchor.lease_id)
        self.assertEqual(released_at, repaired_again["released_at"])

    def test_old_terminal_without_live_anchor_is_boundedly_purged(self):
        slot, anchor = self.seed_ready()
        old = store._stamp(-8 * 24 * 60 * 60)
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {
            "state": "retired", "updated_at": old, "expires_at": old,
        })
        store.maintenance(max_idle=300, min_ready=0, max_size=20)
        self.assertIsNone(proxy_record_facts.find_proxy_pool_resources_by_resource_id(slot["resource_id"]))
        self.assertIsNone(proxy_record_facts.find_proxy_leases_by_lease_id(anchor.lease_id))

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
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {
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
        row = proxy_record_facts.find_proxy_leases_by_lease_id(lease.lease_id)
        self.assertEqual(row["state"], "shared_leased")
        self.assertEqual(row["account_id"], 101)
        store.release(lease, reason="completed")
        self.assertEqual(store.counts(), {"ready": 1})

    def test_non_query_cannot_request_shared_lease(self):
        with self.assertRaises(ValueError):
            self.claim(shared=True, purpose="registration")

    def test_recovery_never_reallocates_unrecognized_exclusive_owner(self):
        slot, _ = self.seed_ready()
        proxy_record_facts.update_proxy_pool_resources(slot["id"], {"state": "leased"})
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
            row = proxy_record_facts.find_proxy_leases_by_lease_id(lease.lease_id)
            self.assertEqual(row["purpose"], "pool-reserve")
            self.assertIsNone(row["registration_job_id"])
