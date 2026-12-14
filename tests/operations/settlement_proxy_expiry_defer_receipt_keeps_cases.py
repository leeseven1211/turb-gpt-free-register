"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import contextmanager
import uuid
from unittest.mock import patch
from tests.storage_support import settlement_proxy_expiry_facts as facts
from core.storage.operations import permits, settlements
from core.storage.proxy import pool
from tests.storage_support import settlement_proxy_expiry_defer_receipt_keeps_cases_isolated_facts as isolated_facts
from tests.storage_support import proxy_expiry_probes as probes


class ProxyExpirySettlementPostgresTestsPart3:
    def test_defer_receipt_keeps_proxy_reconciliation_pending(self):
        case = self._case()
        pool.release(case.child, reason="original_business_finished")
        self._terminal(case, kind="defer")
        proxy_before = self._proxy_snapshot()
        business_before = self._business_snapshot(case)
        with self._owner_state("exited"), self._passive_only():
            self.assertEqual("reconciliation_required", self._run_resource(case)["state"])
            self._assert_blocked(case)
        self.assertEqual(proxy_before, self._proxy_snapshot())
        self.assertEqual(business_before, self._business_snapshot(case))

    def test_real_child_missing_or_changed_identity_cannot_authorize_resource_cas(self):
        from core.storage.operations import proxy_resources

        case = self._case()
        pool.release(case.child, reason="original_business_finished")
        original_resource = self._operation_resource(case)
        original_proxy = self._proxy_snapshot()
        # SAVEPOINT rollback restores each injected bad input exactly.
        # No changed timestamp is used as a successful expiry fixture.
        changes = (
            ("missing", None, None),
            ("expires_missing", "expires_at", None),
            ("expires_invalid", "expires_at", "invalid-fixture-timestamp"),
            ("expires_changed", "expires_at", "2001-01-01T00:00:00"),
            ("acquired_changed", "acquired_at", "2001-01-01T00:00:00"),
            ("provider_changed", "provider", "different-provider"),
            ("task_changed", "operation_task_id", 2147483647),
            ("run_changed", "operation_run_id", 2147483647),
            ("resource_changed", "data.pool_resource_id", "different-pool-resource"),
            ("anchor_changed", "data.pool_anchor_id", "different-anchor"),
        )
        with self._owner_state("exited"), self._passive_only():
            with probes.child_mutations(case, self.domain) as probe:
                for label, field, replacement in changes:
                    with self.subTest(change=label), probe.mutation(label, replacement):
                        self.assertFalse(probe.reconcile(original_resource))
                        self.assertEqual(original_resource, probe.operation_resource())
        self.assertEqual(original_proxy, self._proxy_snapshot())
        self.assertIsNone(self._permit(case)["released_at"])

    def test_lost_cleanup_claim_cannot_write_resource_or_complete_another_claim(self):
        case = self._case()
        pool.release(case.child, reason="original_business_finished")
        self._terminal(case)
        resource_before = self._operation_resource(case)
        proxy_before = self._proxy_snapshot()
        business_before = self._business_snapshot(case)
        original_execute = settlements._execute_cleanup
        stolen_token = uuid.uuid4().hex
        captured = {}

        def invalidate_claim(job, **kwargs):
            if job["action_kind"] != "resource_release":
                return original_execute(job, **kwargs)
            with facts.scope_7():
                observed_13 = facts.invalidate_claim_facts_13(job, stolen_token)
                self.assertEqual(1, observed_13)
            captured["job"] = dict(job)
            return original_execute(job, **kwargs)

        try:
            with self._owner_state("exited"), self._passive_only():
                with patch("core.storage.operations.settlement_cleanup_worker._execute_cleanup", side_effect=invalidate_claim):
                    outcome = self._run_resource(case)
                self.assertIn(outcome["state"], {"pending", "claim_lost"})
                self.assertIn("job", captured)
                job_after = self._resource_job(case)
                self.assertEqual("claimed", job_after["state"])
                self.assertEqual(stolen_token, job_after["claim_token"])
                self.assertIsNone(job_after["completed_at"])
                self.assertEqual(resource_before, self._operation_resource(case))
                self._assert_blocked(case)
                self.assertEqual(proxy_before, self._proxy_snapshot())
                self.assertEqual(business_before, self._business_snapshot(case))
        finally:
            # Undo only the deliberate claim corruption.  This is not an
            # elapsed 30-second timeout test and never forges job completion.
            with isolated_facts.transaction_2():
                isolated_facts.read_or_mutate_3(case, stolen_token)
        with self._owner_state("exited"), self._passive_only():
            self.assertEqual("done", self._run_resource(case)["state"])
            self._close_receipt(case)

    def test_alive_unverified_external_and_legacy_owners_cannot_confirm_resource(self):
        for gate in ("alive", "unverified", "external", "legacy"):
            with self.subTest(gate=gate):
                case = self._case()
                pool.release(case.child, reason="original_business_finished")
                payload = self._payload(case)
                if gate == "external":
                    case.binding["actor_scope"] = "external"
                    payload["proxy_pool_child"]["actor_scope"] = "external"
                    detail = {"execution_id": case.origin["execution_id"],
                              "proxy_pool_child": case.binding}
                elif gate == "legacy":
                    payload.pop("proxy_pool_child")
                    detail = {"execution_id": case.origin["execution_id"]}
                else:
                    detail = {"execution_id": case.origin["execution_id"],
                              "proxy_pool_child": case.binding}
                with isolated_facts.transaction_4():
                    isolated_facts.read_or_mutate_7(case, detail)
                self._terminal(case, payload=payload)
                proxy_before = self._proxy_snapshot()
                business_before = self._business_snapshot(case)
                with self._owner_state(gate if gate in {"alive", "unverified"} else "exited"), self._passive_only():
                    result = self._run_resource(case)
                    if gate in {"alive", "unverified"}:
                        self.assertIsNone(result)
                    else:
                        self.assertEqual("pending", result["state"])
                    self._assert_blocked(case)
                self.assertEqual(proxy_before, self._proxy_snapshot())
                self.assertEqual(business_before, self._business_snapshot(case))

    def test_orphan_disposition_appends_resource_proof_without_rewriting_result(self):
        case = self._case()
        # Begin after an independently recorded interrupted result.  This
        # does not shorten or claim to exercise the 900-second detector.
        self._orphan_disposition(case)
        business_before = self._business_snapshot(case)
        with self._owner_state("exited"), self._passive_only():
            self.assertIsNone(settlements.confirm_disposition_resources(case.origin, domain=self.domain))
            self._assert_blocked(case)
        pool.release(case.child, reason="original_business_finished")
        proxy_before = self._proxy_snapshot()
        with self._owner_state("exited"), self._passive_only():
            confirmation = settlements.confirm_disposition_resources(case.origin, domain=self.domain)
            self.assertIsNotNone(confirmation)
            self.assertEqual(
                confirmation,
                settlements.confirm_disposition_resources(case.origin, domain=self.domain),
            )
            self.assertEqual("released", self._operation_resource(case)["state"])
            self.assertEqual(business_before, self._business_snapshot(case))
            self.assertEqual(proxy_before, self._proxy_snapshot())
            self.assertTrue(permits.release(
                case.origin["permit_id"], case.origin["execution_id"],
                schema=self.schema, database_url=self.domain.database_url,
            ))

    @contextmanager
    def _mismatched_permit_owner(self, case, field):
        changed = dict(self.owner)
        changed[field] = {
            "host_id": "different-fixture-host",
            "pid": 1073741822,
            "process_start": "different-fixture-start",
        }[field]
        with isolated_facts.transaction_1():
            isolated_facts.read_or_mutate_1(case, changed, self.schema)
        try:
            yield
        finally:
            with isolated_facts.transaction_3():
                isolated_facts.read_or_mutate_5(case, self.owner, self.schema)
