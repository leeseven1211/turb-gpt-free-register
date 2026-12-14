"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import ExitStack
from types import SimpleNamespace
import uuid
from unittest.mock import patch
from tests.storage_support import settlement_proxy_expiry_facts as facts
from core.operations import settlement
from core.operations.settlement_contracts import OperationSettlementFenced
from core.storage.operations import settlements
from core.storage.proxy import pool
from tests.storage_support import proxy_expiry_role as roles


class ProxyExpirySettlementPostgresTestsPart5:
    def test_real_role_denied_resource_update_preserves_original_then_recovers(self):
        with facts.scope_7():
            observed_11 = facts.real_role_denied_resource_update_preserves_original_then_recovers_facts_11()
            if not observed_11[0]:
                self.skipTest("exclusive disposable PostgreSQL CREATEROLE required")
        role = "proxy_expiry_denied_" + uuid.uuid4().hex[:12]
        roles.create_restricted_role(role)
        self.addCleanup(self._drop_role, role)
        case = self._case()
        pool.release(case.child, reason="original_business_finished")
        self._terminal(case)
        resource_before = self._operation_resource(case)
        proxy_before = self._proxy_snapshot()
        business_before = self._business_snapshot(case)
        sqlstates = []


        with self._owner_state("exited"), self._passive_only():
            with roles.denied_resource_writes(role, sqlstates):
                result = self._run_resource(case)
            self.assertEqual("reconciliation_required", result["state"])
            self.assertIn("42501", sqlstates)
            self.assertEqual("settlement_storage_permission_denied", result["error_code"])
            self.assertTrue(result["blocked"])
            self.assertEqual(resource_before, self._operation_resource(case))
            self._assert_blocked(case)
            blocked_job = self._resource_job(case)
            self.assertEqual("reconciliation_required", blocked_job["state"])
            self.assertIsNone(blocked_job["completed_at"])
            for field in ("receipt_id", "run_uuid", "execution_id", "permit_id",
                          "action_kind", "resource_identity"):
                with self.subTest(field=field), self.assertRaises(OperationSettlementFenced):
                    settlements.retry_cleanup(
                        domain=self.domain, identity={**result["identity"], field: "foreign"})
            for _ in range(3):
                outcome = settlements.run_cleanup_once(
                    domain=self.domain, permit_id=case.origin["permit_id"],
                    execution_id=case.origin["execution_id"],
                )
                # A different due tail may progress in the top-level
                # result. The original blocked resource remains diagnosed
                # under its exact ID, without starving that other action.
                candidates = [outcome, *(outcome.get("diagnostics") or [])]
                matching = [row for row in candidates
                            if row.get("cleanup_id") == blocked_job["id"]]
                self.assertEqual(1, len(matching))
                blocked = matching[0]
                self.assertTrue(blocked["blocked"])
                self.assertEqual("reconciliation_required", blocked["state"])
                self.assertEqual(result["identity"], blocked["identity"])
                self.assertEqual("settlement_storage_permission_denied", blocked["error_code"])
                self.assertEqual(resource_before, self._operation_resource(case))
                self._assert_blocked(case)
            self.assertEqual(blocked_job["attempts"], self._resource_job(case)["attempts"])
            # A fresh consumer has no process-local registry evidence, but
            # reads the original persisted blocker without executing it.
            with ExitStack() as state:
                for name, value in (
                    ("_REGISTRY", {}), ("_EXPECTED", set()), ("_REGISTRY_ERROR", ""),
                    ("_CARRIER_ERROR", ""), ("_DOMAINS", {self.domain.domain_id: self.domain}),
                    ("_SCAN_BLOCKED", {}), ("_SCAN_DIAGNOSTICS", {}),
                    ("_SCAN_NEXT", {}), ("_SCAN_FAILURES", {}), ("_SCAN_ERROR", ""),
                    ("_SCAN_INFLIGHT", 0), ("_STOP", False), ("_STOP_WITH_PENDING", False),
                    ("_DEADLINE", None), ("_STARTED", True), ("_ADMISSION", None),
                    ("_THREAD", SimpleNamespace(is_alive=lambda: True)),
                ):
                    state.enter_context(patch.object(settlement, name, value))
                settlement._scan_domains()
                self.assertFalse(settlement.runtime_status()["healthy"])
                self.assertEqual(1, settlement.active_counts()["unverified_scan_pending"])
            self.assertEqual(blocked_job["attempts"], self._resource_job(case)["attempts"])
            settlements.retry_cleanup(domain=self.domain, identity=result["identity"])
            self.assertEqual("done", settlements.run_cleanup_once(
                domain=self.domain, permit_id=case.origin["permit_id"],
                execution_id=case.origin["execution_id"],
            )["state"])
            self.assertEqual(business_before, self._business_snapshot(case))
            self.assertEqual(proxy_before, self._proxy_snapshot())
            self._close_receipt(case)

    _drop_role = staticmethod(roles.drop_restricted_role)
