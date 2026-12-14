"""用真实隔离库存验证 v2 供给的容量与候选清理边界。"""
from __future__ import annotations

from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import threading
import uuid
from unittest.mock import patch

from core.proxy import pool, pool_v2
from core.proxy.provider import ProxyLease
from core.storage.proxy import leases, pool as store
from tests.support_pg import PostgresTestCase


from tests.storage_support import proxy_record_facts

from tests.storage_support import proxy_transactions

class ProxyV2StorageTests(PostgresTestCase):
    def setUp(self):
        proxy_transactions.initialize_records()
        settings = patch.multiple(
            "config.proxy", PROXY_POOL_SOURCE="711proxy",
            PROXY_711_API_URL="https://supply.example.test/api", PROXY_711_PROTOCOL="http",
            PROXY_711_SESSION_MINUTES=30, PROXY_POOL_DEFAULT_COUNTRY="US",
            PROXY_POOL_MAX_SIZE=2, PROXY_POOL_MIN_READY=1, PROXY_POOL_WORKERS=1,
        )
        settings.start()
        self.addCleanup(settings.stop)
        options = pool._provider_options("711proxy", region="US")
        self.profile = pool.Profile(pool._profile_key("711proxy", options), "711proxy", options, waiting=2)
        self.state = pool_v2.ProducerState(self.profile.key, "711proxy", options, "US")
        profiles = patch.object(pool, "_profiles", {self.profile.key: self.profile})
        profiles.start()
        self.addCleanup(profiles.stop)

    def _seed_claimed(self, number, *, shared=False):
        now = datetime.now()
        slot = store.reserve_slot(self.profile.key, "711proxy", max_size=2, timeout=60)
        endpoint = f"192.0.2.{number}:8080"
        lease = ProxyLease(
            uuid.uuid4().hex, "711proxy", f"http://{endpoint}", endpoint, now,
            expires_at=now + timedelta(minutes=30), exit_ip=f"198.51.100.{number}",
            region="US", metadata={"persistent_lease": True},
        )
        leases.reserve_pending(
            lease_id=lease.lease_id, provider=lease.provider, endpoint=endpoint, proxy_url=lease.proxy_url,
            acquired_at=now.isoformat(), expires_at=lease.expires_at.isoformat(), purpose="pool-reserve",
        )
        leases.activate(lease_id=lease.lease_id, exit_ip=lease.exit_ip, region="US",
                        expires_at=lease.expires_at.isoformat())
        self.assertTrue(store.publish(slot, lease))
        child = store.claim(self.profile.key, min_ttl=300, allow_reuse=shared,
                            correlation={"purpose": "plan-check" if shared else "registration"},
                            excluded_exit_ips=[f"198.51.100.{old}" for old in range(1, number)])
        self.assertIsNotNone(child)
        return child

    def test_full_leased_inventory_does_not_request_supplier(self):
        self._seed_claimed(1)
        self._seed_claimed(2)
        with patch.object(pool_v2, "_STOP", threading.Event()), patch(
            "core.proxy.supply.request_candidate_endpoints", return_value=["192.0.2.40:8080"],
        ) as request:
            pool_v2._produce_once(self.state, pool_v2._policy())
        request.assert_not_called()
        self.assertEqual({"leased": 2}, store.counts())

    def test_full_shared_inventory_does_not_request_supplier(self):
        self._seed_claimed(1, shared=True)
        self._seed_claimed(2, shared=True)
        self.assertEqual({"shared": 2}, store.counts())
        with patch.object(pool_v2, "_STOP", threading.Event()), patch(
            "core.proxy.supply.request_candidate_endpoints", return_value=["192.0.2.40:8080"],
        ) as request:
            pool_v2._produce_once(self.state, pool_v2._policy())
        request.assert_not_called()
        self.assertEqual({"shared": 2}, store.counts())

    def test_remaining_capacity_is_reserved_before_request_and_keeps_batch_leftovers(self):
        self._seed_claimed(1)
        observed = []

        def request(*_args, **_kwargs):
            observed.append(store.counts())
            return [f"192.0.2.{number}:8080" for number in (40, 41, 42)]

        with patch.object(pool_v2, "_STOP", threading.Event()), patch(
            "core.proxy.supply.request_candidate_endpoints", side_effect=request,
        ):
            pool_v2._produce_once(self.state, pool_v2._policy())
        self.assertEqual([{"leased": 1, "fetching": 1}], observed)
        self.assertEqual(1, self.state.queue.qsize())
        self.assertEqual(2, len(self.state.pending))
        slot, pending = self.state.queue.get_nowait()
        resource = proxy_record_facts.find_proxy_pool_resources_by_resource_id(slot["resource_id"])
        self.assertEqual("fetching", resource["state"])
        self.assertEqual(timedelta(minutes=30), pending.expires_at - pending.acquired_at)
        self.assertTrue(all(item.expires_at == pending.expires_at for item in self.state.pending))

    def test_supplier_failure_releases_real_reserved_slots(self):
        observed = []

        def fail(*_args, **_kwargs):
            observed.append(store.counts())
            raise RuntimeError("模拟供应商失败")

        with patch.object(pool_v2, "_STOP", threading.Event()), patch(
            "core.proxy.supply.request_candidate_endpoints", side_effect=fail,
        ), self.assertRaisesRegex(RuntimeError, "模拟供应商失败"):
            pool_v2._produce_once(self.state, pool_v2._policy())
        self.assertEqual([{"fetching": 2}], observed)
        self.assertEqual({"failed": 2}, store.counts())
        self.assertEqual(0, self.state.queue.qsize())

    def test_parallel_producers_do_not_each_request_a_full_pool(self):
        start = threading.Barrier(2)
        states = [pool_v2.ProducerState(self.profile.key, "711proxy", self.profile.options, "US")
                  for _ in range(2)]

        def produce(state):
            start.wait(timeout=3)
            return pool_v2._produce_once(state, pool_v2._policy())

        with patch.object(pool_v2, "_STOP", threading.Event()), patch(
            "core.proxy.supply.request_candidate_endpoints", return_value=["192.0.2.40:8080", "192.0.2.41:8080"],
        ) as request, ThreadPoolExecutor(max_workers=2) as executor:
            list(executor.map(produce, states))
        self.assertEqual(1, request.call_count)
        self.assertEqual({"fetching": 2}, store.counts())
        self.assertEqual(2, sum(state.queue.qsize() for state in states))

    def test_manual_wrong_country_does_not_block_next_candidate_in_single_slot(self):
        urls = ["http://user:fixture-password@192.0.2.70:8080",
                "http://user:fixture-password@192.0.2.71:8080"]
        options = {"urls": urls, "region": "US"}
        profile = pool._profile("proxy_pool", options)
        profile.waiting = 1
        state = pool_v2.ProducerState(profile.key, "proxy_pool", options, "US")
        with patch.multiple("config.proxy", PROXY_POOL_SOURCE="manual", PROXY_POOL=urls,
                            PROXY_POOL_MAX_SIZE=1), patch.object(pool_v2, "_STOP", threading.Event()), patch(
            "core.proxy.provider._validate_proxy_with_retries",
            side_effect=[("198.51.100.70", "JP"), ("198.51.100.71", "US")],
        ) as validate, patch.object(pool_v2, "_preflight_ok", return_value=(True, "ok")):
            policy = pool_v2._policy()
            for _ in range(2):
                self.assertTrue(pool_v2._produce_once(state, policy))
                slot, pending = state.queue.get_nowait()
                pool_v2._validate_and_publish(state, slot, pending.endpoint,
                    acquired_at=pending.acquired_at, expires_at=pending.expires_at)
                state.queue.task_done()
            child = store.claim(profile.key, min_ttl=300, correlation={"purpose": "registration"},
                                **pool._static_claim_scope(options))
        self.assertIsNotNone(child)
        self.assertEqual("US", child.region)
        self.assertEqual(urls[1], child.proxy_url)
        self.assertEqual(urls, [call.args[0] for call in validate.call_args_list])
        self.assertEqual({"failed": 1, "leased": 1}, store.counts())
