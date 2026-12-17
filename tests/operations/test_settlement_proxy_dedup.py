"""校验代理清理去重、冻结回执与原许可阻塞。"""
from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace

from core.accounts.operation_routes import own_account_route
from core.operations.settlement_contracts import seal_intent
from core.storage.operations import settlements, store
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture


class SettlementProxyDedupTests(RecoveryPostgresFixture):
    def setUp(self):
        super().setUp()
        self.origin = {**self._claim_dead(), "lease_requirement": "accountless"}
        self.obligations = []

    def _route(self, *, pooled=False):
        def register(kind, **values):
            self.obligations.append({"action_kind": kind, **values})

        context = SimpleNamespace(
            **self.origin, settlement_domain=self.domain,
            _execution=SimpleNamespace(**self.origin, settlement_ticket=self.origin),
            register_cleanup=lambda *args, **kwargs: None,
            add_settlement_obligation=register,
        )
        acquired = datetime(2026, 1, 1)
        lease = SimpleNamespace(
            lease_id="test-child", provider="synthetic", acquired_at=acquired,
            expires_at=acquired + timedelta(minutes=30),
            metadata={"pool_resource_id": "test-pool", "pool_anchor_id": "anchor"},
        ) if pooled else None
        route = SimpleNamespace(provider="synthetic", lease=lease, release=lambda **kwargs: True)
        return own_account_route(context, route, purpose="test", actor_scope="owner_process")

    def _submit(self, *, kind="terminal"):
        intent = seal_intent(
            kind=kind, origin=self.origin, obligations=self.obligations,
            payload={"status": "success"} if kind == "terminal" else {"reason": "test"},
        )
        receipt = settlements.submit_intent(intent, domain=self.domain)
        self.assertEqual(intent.request_digest, receipt["request_digest"])
        self.assertEqual(receipt, settlements.submit_intent(intent, domain=self.domain))
        self.assertTrue(settlements.cleanup_blocks_permit(
            self.origin["permit_id"], self.origin["execution_id"], domain=self.domain,
        ))
        return {
            row["resource_identity"]: row
            for row in settlements.pending_cleanup(domain=self.domain, limit=1000)
            if row["receipt_id"] == receipt["receipt_id"] and row["action_kind"] == "resource_release"
        }

    def test_exact_route_keeps_one_blocking_release_until_confirmed(self):
        route = self._route()
        jobs = self._submit()
        item, = self.obligations
        self.assertEqual([item["resource_identity"]], list(jobs))
        job = jobs[item["resource_identity"]]
        self.assertTrue(job["blocks_permit"])
        self.assertEqual(item["payload"], job["payload"])
        self.assertTrue(route.release())
        for _ in range(5):
            result = settlements.run_cleanup_once(
                domain=self.domain, permit_id=self.origin["permit_id"], execution_id=self.origin["execution_id"],
            )
            if result is None:
                break
            self.assertEqual("done", result["state"])
        self.assertFalse(settlements.cleanup_blocks_permit(
            self.origin["permit_id"], self.origin["execution_id"], domain=self.domain,
        ))

    def test_defer_preserves_complete_child_binding_and_distinct_resources(self):
        self._route(pooled=True)
        self._route()
        jobs = self._submit(kind="defer")
        self.assertEqual(2, len(jobs))
        for item in self.obligations:
            self.assertEqual(item["payload"], jobs[item["resource_identity"]]["payload"])

    def test_incomplete_or_ambiguous_obligations_keep_blocking_fallback(self):
        fallback_ids = []
        for change in ("missing", "nonblocking", "duplicate", "child", "external", "execution", "run", "id"):
            route = self._route(pooled=change == "child")
            fallback_ids.append(route.resource_uuid)
            item = self.obligations[-1]
            payload = item["payload"]
            if change == "missing":
                self.obligations.pop()
            elif change == "nonblocking":
                item["blocks_permit"] = False
            elif change == "duplicate":
                self.obligations.insert(-1, {**item, "blocks_permit": False})
            elif change == "child":
                payload["proxy_pool_child"]["lease_id"] = "wrong-child"
            elif change == "external":
                payload.pop("external_id")
            elif change == "execution":
                payload["execution_id"] = "wrong-execution"
            elif change == "run":
                payload["run_id"] += 1
            elif change == "id":
                payload["resource_id"] = float(route.resource_id)
        jobs = self._submit()
        for identity in fallback_ids:
            self.assertTrue(jobs[identity]["blocks_permit"])

    def test_other_resource_types_keep_fallback(self):
        execution = self.origin["execution_id"]
        resource = store.register_resource(
            self.origin["run_id"], resource_type="browser", external_id="test-browser",
            detail={"execution_id": execution},
        )
        identity = resource["resource_uuid"]
        self.obligations.append({
            "action_kind": "resource_release", "resource_identity": f"operation-resource:{identity}",
            "blocks_permit": True, "payload": {
                "resource_id": resource["id"], "resource_uuid": identity, "execution_id": execution,
                "run_id": self.origin["run_id"], "external_id": resource["external_id"],
            },
        })
        self.assertTrue(self._submit()[identity]["blocks_permit"])
