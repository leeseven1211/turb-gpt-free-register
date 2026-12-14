"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from datetime import datetime, timedelta
from types import SimpleNamespace
import time
from tests.storage_support import bulk_record_facts
from tests.storage_support import settlement_proxy_expiry_facts as facts
from core.accounts import operation_results
from core.storage import postgres, records
from core.storage.operations import common, permits, settlements
from core.storage.proxy import pool


class ProxyExpirySettlementPostgresTestsPart2:
    def _resource_job(self, case):
        with facts.scope_5():
            observed_5 = facts._resource_job_facts_5(case)
            jobs = [dict(row) for row in observed_5]
        self.assertEqual(1, len(jobs))
        return jobs[0]

    def _make_due(self, case):
        with facts.scope_7():
            facts._make_due_facts_7(case)

    def _run_resource(self, case):
        self._make_due(case)
        expected_id = self._resource_job(case)["id"]
        result = settlements.run_cleanup_once(
            domain=self.domain, permit_id=case.origin["permit_id"],
            execution_id=case.origin["execution_id"],
        )
        if result is not None:
            self.assertEqual(expected_id, result["cleanup_id"])
        return result

    def _assert_blocked(self, case):
        self.assertNotEqual("released", self._operation_resource(case)["state"])
        self.assertIsNone(self._permit(case)["released_at"])
        self.assertTrue(settlements.cleanup_blocks_permit(
            case.origin["permit_id"], case.origin["execution_id"], domain=self.domain,
        ))
        self.assertFalse(permits.release(
            case.origin["permit_id"], case.origin["execution_id"],
            schema=self.schema, database_url=self.domain.database_url,
        ))

    def _close_receipt(self, case):
        with self._owner_state("exited"):
            for _ in range(8):
                self._make_due(case)
                outcome = settlements.run_cleanup_once(
                    domain=self.domain, permit_id=case.origin["permit_id"],
                    execution_id=case.origin["execution_id"],
                )
                if outcome is None:
                    break
                if outcome.get("blocked"):
                    settlements.retry_cleanup(domain=self.domain, identity=outcome["identity"])
                    continue
                self.assertIn(outcome["state"], {"done", "superseded"})
            self.assertFalse(settlements.cleanup_blocks_permit(
                case.origin["permit_id"], case.origin["execution_id"], domain=self.domain,
            ))
            self.assertTrue(permits.release(
                case.origin["permit_id"], case.origin["execution_id"],
                schema=self.schema, database_url=self.domain.database_url,
            ))

    def _close_originals(self):
        """Normal owner cleanup remains available even while RED is expected.

        Restore intentionally corrupted input, then use the existing live
        cleanup handle to return its own child and confirm the real ledger.
        Never write a cleanup job's done flag or invent a callback handoff.
        """
        for case in reversed(self.cases):
            with postgres.connect() as conn, conn.cursor() as cur:
                cur.execute(
                    f"""UPDATE {common._table('operation_resources')}
                    SET detail=detail || %s::jsonb WHERE id=%s""",
                    (settlements._json({"execution_id": case.origin["execution_id"],
                                        "proxy_pool_child": case.binding}), case.resource["id"]),
                )
                cur.execute(
                    f"""UPDATE {common._table('operation_settlement_cleanup')}
                    SET payload=%s::jsonb WHERE permit_id=%s AND execution_id=%s
                    AND action_kind='resource_release'""",
                    (settlements._json(self._payload(case)),
                     case.origin["permit_id"], case.origin["execution_id"]),
                )
            route = SimpleNamespace(
                lease=case.child, provider=case.child.provider,
                release=lambda reason=None, fault=False, child=case.child:
                    pool.release(child, reason=reason or "fixture_owner_close", fault=fault),
            )
            cleanup = operation_results.AccountRouteCleanup(
                route, run_id=case.run["id"], domain=self.domain,
            )
            cleanup.resource_id = case.resource["id"]
            self.assertTrue(cleanup.release())
            if case.disposition is not None:
                with self._owner_state("exited"):
                    self.assertIsNotNone(settlements.confirm_disposition_resources(
                        case.origin, domain=self.domain,
                    ))
                    self.assertTrue(permits.release(
                        case.origin["permit_id"], case.origin["execution_id"],
                        schema=self.schema, database_url=self.domain.database_url,
                    ))
            else:
                if case.receipt is None:
                    self._terminal(case)
                self._close_receipt(case)

    def test_terminal_released_or_recent_child_confirms_without_changing_proxy_rows(self):
        for child_state in ("released", "recent"):
            with self.subTest(child_state=child_state):
                case = self._case()
                pool.release(case.child, reason="original_business_finished")
                if child_state == "recent":
                    row = records.get_row_by(records.PROXY_LEASES, "lease_id", case.child.lease_id)
                    bulk_record_facts.update_proxy_lease( row["id"], {
                        "state": "recent", "exit_ip": None, "endpoint_owner": False,
                        "recent_until": (datetime.now() + timedelta(minutes=2)).isoformat(),
                    })
                self._terminal(case)
                proxy_before = self._proxy_snapshot()
                business_before = self._business_snapshot(case)
                with self._owner_state("exited"), self._passive_only():
                    result = self._run_resource(case)
                    self.assertEqual("done", result["state"])
                    self.assertEqual("released", self._operation_resource(case)["state"])
                    self.assertEqual(proxy_before, self._proxy_snapshot())
                    self.assertEqual(business_before, self._business_snapshot(case))
                    self._close_receipt(case)
                self.assertIsNotNone(self._permit(case)["released_at"])

    def test_short_natural_child_expiry_preserves_live_g2_on_a_new_anchor(self):
        # Every child inherits its anchor's expiry.  A still-live G2 after
        # G1's natural expiry therefore requires its own real new anchor.
        case = self._case(ttl_seconds=3.5, min_ttl=0)
        successor = self._case()
        expires = datetime.fromisoformat(case.binding["expires_at"])
        self.assertNotEqual(case.anchor.lease_id, successor.anchor.lease_id)
        self.assertGreater(datetime.fromisoformat(successor.binding["expires_at"]), expires)
        self.assertLess(datetime.now(), expires, "short fixture expired before its negative assertion")
        self._terminal(case)
        proxy_before = self._proxy_snapshot()
        successor_before = (self._business_snapshot(successor), self._operation_resource(successor),
                            self._permit(successor))
        business_before = self._business_snapshot(case)
        with self._owner_state("exited"), self._passive_only():
            self.assertEqual("pending", self._run_resource(case)["state"])
            self._assert_blocked(case)
            deadline = time.monotonic() + 8
            while datetime.now() < expires and time.monotonic() < deadline:
                time.sleep(.02)
            self.assertGreaterEqual(datetime.now(), expires)
            self.assertEqual("done", self._run_resource(case)["state"])
            self.assertEqual(proxy_before, self._proxy_snapshot())
            self.assertEqual(successor_before, (
                self._business_snapshot(successor), self._operation_resource(successor),
                self._permit(successor),
            ))
            self.assertEqual(business_before, self._business_snapshot(case))
            self._close_receipt(case)
        self.assertIsNotNone(self._permit(case)["released_at"])

    def test_released_g1_preserves_live_g2_sharing_the_same_anchor(self):
        case = self._case()
        successor = self._case(shared_pool=(case.slot, case.anchor))
        self.assertNotEqual(case.child.lease_id, successor.child.lease_id)
        self.assertEqual(case.anchor.lease_id, successor.anchor.lease_id)
        pool.release(case.child, reason="original_business_finished")
        self._terminal(case)
        proxy_before = self._proxy_snapshot()
        successor_before = (
            self._business_snapshot(successor), self._operation_resource(successor),
            self._permit(successor),
        )
        business_before = self._business_snapshot(case)
        with self._owner_state("exited"), self._passive_only():
            self.assertEqual("done", self._run_resource(case)["state"])
            self.assertEqual(proxy_before, self._proxy_snapshot())
            self.assertEqual(successor_before, (
                self._business_snapshot(successor), self._operation_resource(successor),
                self._permit(successor),
            ))
            self.assertEqual(business_before, self._business_snapshot(case))
            self._close_receipt(case)

    def test_payload_identity_mismatches_never_confirm_original_resource(self):
        mutations = (
            ("payload", "resource_id", 2147483647),
            ("payload", "resource_uuid", "replacement-resource"),
            ("payload", "external_id", "replacement-external"),
            ("payload", "execution_id", "replacement-execution"),
            ("binding", "version", 2),
            ("binding", "domain_id", "replacement-domain"),
            ("binding", "task_id", 2147483647),
            ("binding", "run_id", 2147483647),
            ("binding", "run_uuid", "replacement-run"),
            ("binding", "execution_id", "replacement-execution"),
            ("binding", "lease_id", "replacement-child"),
            ("binding", "provider", "replacement-provider"),
            ("binding", "pool_resource_id", "replacement-pool-resource"),
            ("binding", "pool_anchor_id", "replacement-anchor"),
            ("binding", "acquired_at", "2001-01-01T00:00:00"),
            ("binding", "expires_at", "2001-01-01T00:00:00"),
        )
        for scope, field, replacement in mutations:
            with self.subTest(scope=scope, field=field):
                case = self._case()
                pool.release(case.child, reason="original_business_finished")
                payload = self._payload(case)
                target = payload if scope == "payload" else payload["proxy_pool_child"]
                target[field] = replacement
                self._terminal(case, payload=payload)
                proxy_before = self._proxy_snapshot()
                business_before = self._business_snapshot(case)
                with self._owner_state("exited"), self._passive_only():
                    result = self._run_resource(case)
                    expected = ("pending" if scope == "payload" and field in {"resource_id", "resource_uuid"}
                                else "reconciliation_required")
                    self.assertEqual(expected, result["state"])
                    self._assert_blocked(case)
                self.assertEqual(proxy_before, self._proxy_snapshot())
                self.assertEqual(business_before, self._business_snapshot(case))
