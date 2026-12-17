"""用真实隔离 PostgreSQL 验证集合核验与原逐票据安全语义。"""
from core.operations.settlement_contracts import seal_intent
from core.storage.operations import settlements, store
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import record_fixtures
from tests.storage_support.settlement_account_batch import measure_batch, probe_invalid_job


class AccountBatchProofTests(RecoveryPostgresFixture):
    def setUp(self):
        super().setUp()
        accounts = record_fixtures.seed_accounts([
            {"email": f"scope-batch-{index}@example.test"} for index in range(2)
        ])
        self.checks = []
        for account in accounts:
            task = store.create_runtime_task(
                task_type="plan_check", account_id=account, resource_family="batch-scope",
                email="scope-batch@example.test", trigger="test",
            )
            ticket = self._admit_account_task(task)["settlement_ticket"]
            self.checks.append({"ticket": ticket, "account_id": account, "resource_family": "batch-scope"})
        self.ticket = self.checks[1]["ticket"]
        resource = store.register_resource(
            self.ticket["run_id"], resource_type="proxy_lease", provider="synthetic",
            external_id="scope-batch-route", detail={
                "execution_id": self.ticket["execution_id"], "actor_scope": "owner_process",
            },
        )
        self.resource_id = resource["id"]
        payload = {"resource_id": resource["id"], "resource_uuid": resource["resource_uuid"],
                   "external_id": resource["external_id"], "execution_id": self.ticket["execution_id"],
                   "run_id": self.ticket["run_id"]}
        self.intent = seal_intent(
            kind="terminal", origin={**self.ticket, "lease_requirement": "not_acquired"},
            payload={"status": "success"}, obligations=[{
                "action_kind": "resource_release", "resource_identity": f"operation-resource:{resource['resource_uuid']}",
                "blocks_permit": True, "payload": payload,
            }],
        )
        self.checks[1]["route_proof"] = {
            "transition_id": self.intent.transition_id, "request_digest": self.intent.request_digest,
            "routes": [{"provider": "synthetic", "payload": payload}],
        }

    def check_batch(self, checks=None):
        return settlements.account_tails_isolated(self.checks if checks is None else checks, domain=self.domain)

    def test_mixed_plain_and_owned_routes_keep_order_before_and_after_receipt(self):
        self.assertEqual((True, True), self.check_batch())
        checks = [self.checks[1], self.checks[0], self.checks[1]]
        self.assertEqual((True, True, True), self.check_batch(checks))
        self.assertTrue(store.release_resource(self.resource_id))
        settlements.submit_intent(self.intent, domain=self.domain)
        self.assertEqual((True, True), self.check_batch())
        self.assertEqual((True, False), probe_invalid_job(self.checks, self.domain, self.ticket))
        self.assertEqual((True, True), self.check_batch())

    def test_missing_proof_or_foreign_resource_never_borrows_other_rows_evidence(self):
        missing = {key: value for key, value in self.checks[1].items() if key != "route_proof"}
        bad_account = {**self.checks[0], "account_id": self.checks[1]["account_id"]}
        bad_ticket = {**self.checks[0], "ticket": {**self.checks[0]["ticket"], "run_uuid": "foreign"}}
        self.assertEqual((True, False, False, False, True), self.check_batch([
            self.checks[1], missing, bad_account, bad_ticket, self.checks[0],
        ]))
        store.register_resource(self.ticket["run_id"], resource_type="browser", external_id="unregistered-browser")
        self.assertEqual((True, False), self.check_batch())

    def test_forty_checks_use_same_number_of_statements_as_one_and_restore_timeouts(self):
        one = measure_batch(self.checks[:1], self.domain)
        many = measure_batch(self.checks * 20, self.domain)
        self.assertEqual((True,), one["result"])
        self.assertEqual((True,) * 40, many["result"])
        self.assertEqual(one["statements"], many["statements"])
        self.assertLessEqual(many["statements"], 8)
        self.assertTrue(one["settings_restored"])
        self.assertTrue(many["settings_restored"])

    def test_invalid_entries_are_false_and_expired_batch_preserves_outer_transaction(self):
        invalid = [None, {}, {**self.checks[0], "account_id": True}, {**self.checks[0], "resource_family": " "},
                   {**self.checks[0], "account_id": 2**63},
                   {**self.checks[0], "ticket": {**self.checks[0]["ticket"], "run_id": 2**63}}]
        measured = measure_batch(invalid, self.domain)
        self.assertEqual((False,) * len(invalid), measured["result"])
        self.assertEqual(0, measured["statements"])
        self.assertTrue(measured["settings_restored"])
        expired = measure_batch(self.checks, self.domain, expire=True)
        self.assertEqual("expired", expired["result"])
        self.assertTrue(expired["settings_restored"])
        self.assertEqual((), self.check_batch([]))
