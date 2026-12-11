"""代理池 v2 候选发布、隔离和故障收口验证。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import threading
from unittest.mock import patch

from core.proxy import pool, pool_v2
from core.storage import postgres as postgres_store, records
from core.storage.proxy import leases, pool as store
from tests.proxy.pool_fixtures import plan_claim, pool_resource, publish_anchor
from tests.support_pg import PostgresTestCase


class ProxyCandidateStoreTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.multiple(
            "config.proxy", PROXY_POOL_SOURCE="1024proxy", PROXY_POOL_DEFAULT_COUNTRY="US",
            PROXY_1024_API_URL="https://supply.example.test/api", PROXY_1024_PROTOCOL="http",
            PROXY_1024_SESSION_MINUTES=30, PROXY_POOL_PREFLIGHT_MODE="off", PROXY_POOL_MIN_TTL=300,
        ))
        self.enterContext(patch.object(pool_v2, "_STOP", threading.Event()))
        self.exit_probe = self.enterContext(patch("core.proxy.provider._validate_proxy_with_retries"))

    def slot(self, profile="default"):
        slot = store.reserve_slot(profile, "1024proxy", max_size=20, timeout=60)
        self.assertIsNotNone(slot)
        return slot

    def validate(self, slot, endpoint, *, acquired_at=None, expires_at=None):
        options = pool._provider_options("1024proxy", region="US")
        state = pool_v2.ProducerState(slot["profile_key"], "1024proxy", options, "US")
        pool_v2._validate_and_publish(state, slot, endpoint, acquired_at=acquired_at, expires_at=expires_at)

    def exhaust(self, *, profile="default", number=1):
        slot, anchor = publish_anchor(profile, number)
        child = plan_claim(profile, limit=1)
        self.assertIsNotNone(child)
        store.release(child, reason="completed")
        self.assertEqual(pool_resource(slot)["state"], "retired")
        return slot, anchor, child

    def test_replacement_preserves_retired_ip_and_both_original_expiries(self):
        old_slot, anchor, finished = self.exhaust()
        self.exit_probe.return_value = ("203.0.113.9", "US")
        new_slot = self.slot()
        acquired = datetime.now() - timedelta(minutes=2)
        expires = acquired + timedelta(minutes=30)
        self.validate(new_slot, "192.0.2.9:8080", acquired_at=acquired, expires_at=expires)
        current = pool_resource(new_slot)
        old = records.get_row_by(store.LEASES, "lease_id", anchor.lease_id)
        new = records.get_row_by(store.LEASES, "lease_id", current["anchor_lease_id"])
        self.assertEqual("ready", current["state"])
        self.assertNotEqual(anchor.lease_id, new["lease_id"])
        self.assertEqual(current["expires_at"], expires.isoformat(timespec="microseconds"))
        self.assertEqual(datetime.fromisoformat(new["expires_at"]), expires)
        self.assertEqual(old["exit_ip"], "198.51.100.1")
        self.assertEqual(old["state"], "recent")
        self.assertEqual(datetime.fromisoformat(old["recent_until"]), anchor.expires_at)
        self.assertTrue(new["endpoint_owner"])
        self.assertFalse(current.get("reuse_exhausted"))
        store.release(finished, reason="late", fault=True)
        self.assertEqual(pool_resource(old_slot)["state"], "retired")
        self.assertEqual(current, pool_resource(new_slot))

    def test_repeated_candidates_on_isolated_ip_fail_without_leaking_slots_or_leases(self):
        old, anchor, _ = self.exhaust()
        self.exit_probe.return_value = (anchor.exit_ip, "US")
        for number in (2, 3, 4):
            candidate = self.slot()
            self.validate(candidate, f"192.0.2.{number}:8080")
            self.assertEqual(pool_resource(candidate)["state"], "failed")
            self.assertEqual(pool_resource(candidate)["last_error_code"], "DuplicateProxyLeaseError")
        self.assertEqual(store.counts(), {"retired": 1, "failed": 3})
        self.assertEqual(pool_resource(old)["exit_ip"], anchor.exit_ip)
        self.assertEqual([row["lease_id"] for row in leases.active_rows()], [anchor.lease_id])

    def test_country_mismatch_and_previous_ip_cannot_be_published(self):
        old, anchor, _ = self.exhaust()
        self.exit_probe.side_effect = [("203.0.113.9", "JP"), (anchor.exit_ip, "US"), ("203.0.113.9", "US")]
        wrong_region, isolated, valid = [self.slot() for _ in range(3)]
        for candidate, address in zip((wrong_region, isolated, valid), (2, 3, 4)):
            self.validate(candidate, f"192.0.2.{address}:8080")
        self.assertEqual(pool_resource(wrong_region)["last_error_code"], "proxy_exit_region_mismatch")
        self.assertEqual(pool_resource(isolated)["last_error_code"], "DuplicateProxyLeaseError")
        self.assertEqual(pool_resource(old)["state"], "retired")
        self.assertEqual(pool_resource(valid)["state"], "ready")
        self.assertEqual(pool_resource(valid)["exit_ip"], "203.0.113.9")

    def test_legacy_checking_is_retired_and_a_late_publish_cannot_restore_it(self):
        slot, anchor = publish_anchor("default", 1)
        records.patch_row(store.RESOURCES, slot["id"], {"state": "checking", "owner_token": slot["owner_token"]})
        store.maintenance(max_idle=300, min_ready=1, min_ttl=300)
        self.assertEqual(pool_resource(slot)["state"], "retired")
        self.assertIsNone(pool_resource(slot)["owner_token"])
        self.assertFalse(store.publish(slot, anchor))
        self.assertIsNone(plan_claim())

        replacement = self.slot()
        self.exit_probe.return_value = ("198.51.100.2", "US")
        self.validate(replacement, "192.0.2.2:8080")
        self.assertEqual(plan_claim().exit_ip, "198.51.100.2")

    def test_near_expiry_inventory_and_candidates_do_not_extend_their_ttl(self):
        slot, anchor = publish_anchor("default", 1, seconds=100)
        store.maintenance(max_idle=300, min_ready=1, min_ttl=300)
        self.assertEqual(pool_resource(slot)["state"], "retired")
        self.assertEqual(datetime.fromisoformat(pool_resource(slot)["expires_at"]), anchor.expires_at)

        candidate = self.slot()
        now = datetime.now()
        self.validate(candidate, "192.0.2.2:8080", acquired_at=now - timedelta(minutes=29),
                      expires_at=now + timedelta(seconds=100))
        self.assertEqual(pool_resource(candidate)["state"], "failed")
        self.assertEqual(pool_resource(candidate)["last_error_code"], "proxy_candidate_expired")
        self.exit_probe.assert_not_called()

    def test_failed_candidate_after_restart_keeps_terminal_state_and_rejects_late_result(self):
        existing, anchor = publish_anchor("default", 1)
        failed = self.slot()
        self.exit_probe.side_effect = TimeoutError("模拟检测超时")
        self.validate(failed, "192.0.2.2:8080")
        before = pool_resource(failed)
        self.assertEqual(before["state"], "failed")
        self.assertEqual(before["last_error_code"], "TimeoutError")

        records.reset_ready()
        records.init()
        self.assertEqual(pool_resource(failed), before)
        self.assertFalse(store.publish(failed, anchor))
        self.assertEqual(pool_resource(existing)["state"], "ready")
        self.assertEqual(1, len(leases.active_rows()))

    def test_quarantined_ip_stays_isolated_after_restart(self):
        old, anchor = publish_anchor("default", 1)
        lease = plan_claim()
        store.release(lease, reason="transport_failure", fault=True)
        store.maintenance(max_idle=300, min_ready=1, min_ttl=300)
        self.assertEqual(pool_resource(old)["state"], "retired")

        records.reset_ready()
        records.init()
        candidate = self.slot()
        self.exit_probe.return_value = (anchor.exit_ip, "US")
        self.validate(candidate, "192.0.2.2:8080")
        self.assertEqual(pool_resource(candidate)["last_error_code"], "DuplicateProxyLeaseError")
        self.assertIsNone(plan_claim())

    def test_concurrent_candidates_cannot_publish_the_same_new_ip(self):
        first, second = self.slot(), self.slot("other")
        barrier = threading.Barrier(2)

        def probe(_url, *_args, **_kwargs):
            barrier.wait(timeout=5)
            return "203.0.113.9", "US"

        self.exit_probe.side_effect = probe
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(self.validate, slot, f"192.0.2.{number}:8080")
                       for number, slot in enumerate((first, second), 2)]
            for future in futures:
                future.result(timeout=10)
        current = [pool_resource(slot) for slot in (first, second)]
        self.assertEqual(sorted(row["state"] for row in current), ["failed", "ready"])
        self.assertEqual(sum(row.get("exit_ip") == "203.0.113.9" for row in current), 1)
        self.assertEqual(len(leases.active_rows()), 1)

    def test_retired_endpoint_and_ip_remain_isolated_for_separate_candidates(self):
        _, anchor, _ = self.exhaust()
        endpoint_duplicate, exit_duplicate = self.slot(), self.slot()
        self.exit_probe.return_value = (anchor.exit_ip, "US")
        self.validate(endpoint_duplicate, anchor.endpoint)
        self.exit_probe.assert_not_called()
        self.validate(exit_duplicate, "192.0.2.2:8080")
        self.exit_probe.assert_called_once()
        for slot in (endpoint_duplicate, exit_duplicate):
            self.assertEqual(pool_resource(slot)["last_error_code"], "DuplicateProxyLeaseError")
        self.assertEqual(leases.active_rows()[0]["lease_id"], anchor.lease_id)
        self.assertEqual(len(leases.active_rows()), 1)

    def test_cross_profile_candidates_cannot_swap_active_exit_ips(self):
        old_a, _ = publish_anchor("default", 1)
        old_b, _ = publish_anchor("other", 2)
        barrier = threading.Barrier(2)

        def probe(url, *_args, **_kwargs):
            barrier.wait(timeout=5)
            return ("198.51.100.2" if url.endswith(".3:8080") else "198.51.100.1"), "US"

        self.exit_probe.side_effect = probe
        slots = self.slot(), self.slot("other")
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(self.validate, slot, f"192.0.2.{number}:8080")
                       for number, slot in enumerate(slots, 3)]
            for future in futures:
                future.result(timeout=10)
        self.assertEqual([pool_resource(row)["last_error_code"] for row in slots], ["DuplicateProxyLeaseError"] * 2)
        self.assertEqual([pool_resource(row)["exit_ip"] for row in (old_a, old_b)], ["198.51.100.1", "198.51.100.2"])
        self.assertEqual(store.counts(), {"ready": 2, "failed": 2})

    def test_plan_claim_rejects_candidate_with_exhausted_released_usage(self):
        now = datetime.now()
        records.init()
        for number in range(3):
            records.insert_row(store.LEASES, {
                "lease_id": f"old-shared-{number}", "provider": "1024proxy", "endpoint": "192.0.2.9:80",
                "state": "released", "purpose": "plan-check", "acquired_at": now.isoformat(),
                "expires_at": (now + timedelta(minutes=10)).isoformat(), "exit_ip": "203.0.113.9",
            })
        new = self.slot()
        self.exit_probe.return_value = ("203.0.113.9", "US")
        self.validate(new, "192.0.2.2:8080")
        self.assertEqual(pool_resource(new)["state"], "ready")
        with self.assertRaises(leases.ProxyReuseLimitError):
            plan_claim()
        self.assertEqual(pool_resource(new)["state"], "retired")
        self.assertTrue(pool_resource(new)["reuse_exhausted"])

    def test_failed_new_anchor_write_cleans_reservation_and_leaves_old_owner_unchanged(self):
        old, anchor = publish_anchor("default", 1)
        new = self.slot()
        self.exit_probe.return_value = ("203.0.113.9", "US")
        function = postgres_store.qualified("reject_test_anchor")
        table = postgres_store.qualified("proxy_leases")
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(f"CREATE FUNCTION {function}() RETURNS trigger LANGUAGE plpgsql AS $$ "
                        "BEGIN IF NEW.exit_ip = '203.0.113.9' THEN RAISE EXCEPTION '模拟新锚点写入失败'; "
                        "END IF; RETURN NEW; END $$")
            cur.execute(f"CREATE TRIGGER reject_test_anchor BEFORE UPDATE ON {table} "
                        f"FOR EACH ROW EXECUTE FUNCTION {function}()")
        self.validate(new, "192.0.2.2:8080")
        self.assertEqual(pool_resource(new)["state"], "failed")
        self.assertEqual(pool_resource(new)["last_error_code"], "RaiseException")
        owners = leases.active_rows()
        self.assertEqual([row["lease_id"] for row in owners], [anchor.lease_id])
        self.assertTrue(owners[0]["endpoint_owner"])
        self.assertEqual(owners[0]["state"], "leased")
        self.assertEqual(pool_resource(old)["anchor_lease_id"], anchor.lease_id)

        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(f"DROP TRIGGER reject_test_anchor ON {table}")
        retry = self.slot()
        self.validate(retry, "192.0.2.2:8080")
        self.assertEqual(pool_resource(retry)["state"], "ready")
        self.assertFalse(store.publish(new, anchor))
