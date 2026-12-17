"""同一数据库快照只承认本次执行的完整账号代理释放责任。"""
from core.operations.settlement_contracts import seal_intent
from core.storage.operations import settlements, store
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import record_fixtures


class RouteProofTests(RecoveryPostgresFixture):
    def setUp(self):
        super().setUp()
        self.account = record_fixtures.seed_accounts([{"email": "route-proof@example.test"}])[0]
        task = store.create_runtime_task(
            task_type="plan_check", account_id=self.account, resource_family="route-test",
            email="route-proof@example.test", trigger="test",
        )
        self.ticket = self._admit_account_task(task)["settlement_ticket"]
        self.routes = []

    def route(self, child=None, *, actor_scope="owner_process"):
        execution = self.ticket["execution_id"]
        run_id = self.ticket["run_id"]
        binding = {} if child is None else {"proxy_pool_child": child}
        resource = store.register_resource(
            run_id, resource_type="proxy_lease", provider="synthetic",
            external_id=f"account-route:{run_id}:{len(self.routes)}",
            detail={"execution_id": execution, "actor_scope": actor_scope, **binding},
        )
        payload = {"resource_id": resource["id"], "resource_uuid": resource["resource_uuid"],
                   "external_id": resource["external_id"], "execution_id": execution, "run_id": run_id, **binding}
        self.routes.append({"provider": "synthetic", "payload": payload})
        return resource["id"]

    def freeze(self):
        obligations = [
            {"action_kind": "resource_release", "resource_identity": f"operation-resource:{item['payload']['resource_uuid']}",
             "blocks_permit": True, "payload": item["payload"]} for item in self.routes
        ]
        self.intent = seal_intent(
            kind="terminal", origin={**self.ticket, "lease_requirement": "not_acquired"},
            payload={"status": "success"}, obligations=obligations,
        )
        return {"transition_id": self.intent.transition_id, "request_digest": self.intent.request_digest,
                "routes": tuple(self.routes)}

    def isolated(self, **kwargs):
        return settlements.account_tail_isolated(
            self.ticket, domain=self.domain, account_id=self.account, resource_family="route-test", **kwargs,
        )

    def test_only_exact_routes_continue_before_and_after_terminal_commit(self):
        first = self.route()
        second = self.route()
        proof = self.freeze()
        self.assertFalse(self.isolated())
        self.assertTrue(self.isolated(route_proof=proof))
        self.assertFalse(self.isolated(route_proof={**proof, "routes": self.routes[1:]}))
        self.assertFalse(self.isolated(route_proof={**proof, "routes": self.routes * 2}))
        self.assertTrue(store.release_resource(first))
        self.assertTrue(self.isolated(route_proof=proof))
        settlements.submit_intent(self.intent, domain=self.domain)
        self.assertTrue(self.isolated(route_proof=proof))
        self.assertFalse(self.isolated(route_proof={**proof, "request_digest": "changed"}))
        self.assertTrue(store.release_resource(second))
        self.assertFalse(self.isolated())
        self.assertTrue(self.isolated(route_proof=proof))
        self.assertTrue(settlements.cleanup_blocks_permit(
            self.ticket["permit_id"], self.ticket["execution_id"], domain=self.domain,
        ))

    def test_external_resource_or_unregistered_browser_still_blocks(self):
        self.route(actor_scope="external")
        self.assertFalse(self.isolated(route_proof=self.freeze()))
        self.routes.clear()
        self.route()
        proof = self.freeze()
        self.assertTrue(self.isolated(route_proof=proof))
        store.register_resource(self.ticket["run_id"], resource_type="browser", external_id="new")
        self.assertFalse(self.isolated(route_proof=proof))

    def test_borrowed_transaction_observes_claim_and_rejects_failed_or_ambiguous_jobs(self):
        from tests.storage_support.settlement_route_proof import probe_release_job

        self.assertTrue(store.release_resource(self.route()))
        proof = self.freeze()
        settlements.submit_intent(self.intent, domain=self.domain)
        claimed = {"state": "claimed", "attempts": 1, "claim_token": "claim", "minutes": 1}
        for state, valid in (
            ({}, True), (claimed, True),
            ({"state": "done", "attempts": 1, "completed": True}, True),
            ({**claimed, "minutes": -1}, False), ({**claimed, "attempts": 2}, False),
            ({"state": "reconciliation_required"}, False), ({"attempts": 1}, False),
            ({"last_error_code": "unavailable"}, False), ({"state": "done"}, False),
            ({"changed_payload": True}, False), ({"blocks_permit": False}, False),
            ({"completed": True}, False), ({**claimed, "completed": True}, False),
            ({"state": "done", "attempts": 2, "completed": True}, False),
        ):
            with self.subTest(state=state):
                self.assertEqual(valid, probe_release_job(self.ticket, self.domain, self.account, proof, state))
        self.assertTrue(self.isolated(route_proof=proof))

    def test_shared_child_must_match_exact_original_delivery(self):
        from tests.storage_support import proxy_record_facts as proxy

        child = {
            **{key: self.ticket[key] for key in ("run_id", "task_id", "run_uuid", "domain_id", "execution_id")},
            "version": 1, "actor_scope": "owner_process", "provider": "synthetic",
            "lease_id": "first", "pool_resource_id": "pool", "pool_anchor_id": "anchor",
            "acquired_at": "2026-01-01T00:00:00", "expires_at": "2026-01-01T01:00:00.123456",
        }
        resource_id = self.route(child)
        proof = self.freeze()
        self.assertFalse(self.isolated(route_proof=proof))
        row = {
            "account_id": self.account, "operation_task_id": child["task_id"], "operation_run_id": child["run_id"],
            "provider": child["provider"], "pool_resource_id": "pool", "pool_anchor_id": "anchor",
            "state": "shared_leased", "endpoint": "synthetic", "delivery_state": "delivered",
            "acquired_at": child["acquired_at"] + ".000000", "expires_at": child["expires_at"],
        }
        proxy.create_proxy_leases({**row, "lease_id": "second"})
        self.assertFalse(self.isolated(route_proof=proof))
        lease = proxy.create_proxy_leases({**row, "lease_id": "first"})
        self.assertTrue(self.isolated(route_proof=proof))
        settlements.submit_intent(self.intent, domain=self.domain)
        self.assertTrue(self.isolated(route_proof=proof))
        for field, wrong in (
            ("provider", "other"), ("pool_anchor_id", "changed"), ("pool_resource_id", "other"),
            ("delivery_state", "reserved"), ("acquired_at", "2026-01-01T00:00:00.000001"),
            ("expires_at", "2026-01-01T01:00:00.123457"), ("operation_run_id", child["run_id"] + 1),
            ("operation_task_id", child["task_id"] + 1), ("account_id", self.account + 1),
        ):
            with self.subTest(field=field):
                self.assertTrue(proxy.update_proxy_leases(lease, {field: wrong}))
                self.assertFalse(self.isolated(route_proof=proof))
                self.assertTrue(proxy.update_proxy_leases(lease, {field: row[field]}))
                self.assertTrue(self.isolated(route_proof=proof))
        self.assertTrue(store.release_resource(resource_id))
        self.assertFalse(self.isolated(route_proof=proof))
        self.assertTrue(proxy.update_proxy_leases(lease, {"state": "released"}))
        self.assertTrue(self.isolated(route_proof=proof))
