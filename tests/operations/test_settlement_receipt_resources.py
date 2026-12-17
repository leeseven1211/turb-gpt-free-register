"""新终态事务精确确认已归还的资源义务，并保留回滚与历史边界。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import monotonic

from core.operations.settlement_contracts import seal_intent
from core.storage.operations import settlements, store
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import record_fixtures
from tests.storage_support.settlement_receipt_cleanup import (
    alter_job, hold_confirmed_resource, read_facts, reject_builtin_dependency_insert, replace_resource_detail,
)


class ConfirmedResourceReceiptTests(RecoveryPostgresFixture):
    def setUp(self):
        super().setUp()
        account = record_fixtures.seed_accounts([{"email": "confirmed-resource@example.test"}])[0]
        task = store.create_runtime_task(task_type="plan_check", account_id=account,
                                        email="confirmed-resource@example.test", resource_family="confirmed-resource")
        self.ticket = self._admit_account_task(task)["settlement_ticket"]
        self.resource = store.register_resource(
            self.ticket["run_id"], resource_type="proxy_lease", provider="synthetic",
            external_id="confirmed-resource", detail={"execution_id": self.ticket["execution_id"],
                                                        "actor_scope": "owner_process"},
        )
        self.payload = {"resource_id": self.resource["id"], "resource_uuid": self.resource["resource_uuid"],
                        "external_id": self.resource["external_id"], "run_id": self.ticket["run_id"],
                        "execution_id": self.ticket["execution_id"]}

    def submit(self, obligations):
        intent = seal_intent(kind="terminal", origin={**self.ticket, "lease_requirement": "not_acquired"},
                             payload={"status": "success"}, obligations=obligations)
        self.intent = intent
        return settlements.submit_intent(intent, domain=self.domain)

    def jobs(self):
        return read_facts(self.ticket)["jobs"]

    def test_confirmed_explicit_resource_is_inserted_done_on_first_receipt_write(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        ack = self.submit([{"action_kind": "resource_release",
                            "resource_identity": f"operation-resource:{self.resource['resource_uuid']}",
                            "blocks_permit": True, "payload": self.payload}])
        job = next(row for row in self.jobs() if row["action_kind"] == "resource_release")
        self.assertEqual("done", job["state"])
        self.assertEqual(1, job["attempts"])
        self.assertIsNone(job["claim_token"])
        self.assertIsNotNone(job["completed_at"])
        self.assertEqual(0, ack["blocking_count_hint"])
        self.assertNotIn("blocking_count_hint", ack["actual_result"])
        self.assertNotIn("blocking_count_hint", settlements.read_receipt(self.intent, domain=self.domain))

    def test_one_unconfirmed_resource_keeps_all_resource_jobs_pending(self):
        other = store.register_resource(
            self.ticket["run_id"], resource_type="proxy_lease", provider="synthetic",
            external_id="unconfirmed-resource", detail={"execution_id": self.ticket["execution_id"],
                                                         "actor_scope": "owner_process"},
        )
        self.assertTrue(store.release_resource(self.resource["id"]))
        other_payload = {"resource_id": other["id"], "resource_uuid": other["resource_uuid"],
                         "external_id": other["external_id"], "run_id": self.ticket["run_id"],
                         "execution_id": self.ticket["execution_id"]}
        self.submit([
            {"action_kind": "resource_release", "resource_identity": f"operation-resource:{self.resource['resource_uuid']}",
             "blocks_permit": True, "payload": self.payload},
            {"action_kind": "resource_release", "resource_identity": f"operation-resource:{other['resource_uuid']}",
             "blocks_permit": True, "payload": other_payload},
        ])
        jobs = [row for row in self.jobs() if row["action_kind"] == "resource_release"]
        self.assertEqual(2, len(jobs))
        self.assertTrue(all(row["state"] == "pending" and row["attempts"] == 0 for row in jobs))

    def test_mismatched_payload_keeps_confirmed_resource_job_pending(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        bad = {**self.payload, "external_id": "foreign-resource"}
        self.submit([{"action_kind": "resource_release",
                      "resource_identity": f"operation-resource:{self.resource['resource_uuid']}",
                      "blocks_permit": True, "payload": bad}])
        job = next(row for row in self.jobs() if row["action_kind"] == "resource_release")
        self.assertEqual("pending", job["state"])
        self.assertEqual(0, job["attempts"])

    def test_duplicate_key_keeps_first_payload_pending_and_never_borrows_later_proof(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        identity = f"operation-resource:{self.resource['resource_uuid']}"
        first = {**self.payload, "external_id": "foreign-first"}
        ack = self.submit([
            {"action_kind": "resource_release", "resource_identity": identity,
             "blocks_permit": True, "payload": first},
            {"action_kind": "resource_release", "resource_identity": identity,
             "blocks_permit": True, "payload": self.payload},
        ])
        job, = [row for row in self.jobs() if row["action_kind"] == "resource_release"]
        self.assertEqual(first, job["payload"])
        self.assertEqual(("pending", 0), (job["state"], job["attempts"]))
        self.assertEqual(1, ack["blocking_count_hint"])

    def test_mixed_nonresource_pending_and_resource_done_preserves_each_row_columns(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        ack = self.submit([
            {"action_kind": "run_log", "resource_identity": "explicit-log", "blocks_permit": False,
             "payload": {"log_file": "direct-resource.log"}},
            {"action_kind": "resource_release", "resource_identity": f"operation-resource:{self.resource['resource_uuid']}",
             "blocks_permit": True, "payload": self.payload},
        ])
        explicit = next(row for row in self.jobs() if row["resource_identity"] == "explicit-log")
        resource = next(row for row in self.jobs() if row["action_kind"] == "resource_release")
        self.assertEqual(("pending", 0, None), (explicit["state"], explicit["attempts"], explicit["completed_at"]))
        self.assertEqual(("done", 1), (resource["state"], resource["attempts"]))
        self.assertEqual(0, ack["blocking_count_hint"])

    def test_grizzly_completed_with_release_timestamp_is_confirmed(self):
        activation = store.register_resource(
            self.ticket["run_id"], resource_type="sms_activation", provider="grizzly", external_id="activation",
            detail={"execution_id": self.ticket["execution_id"]},
        )
        self.assertTrue(store.release_resource(self.resource["id"]))
        self.assertTrue(store.release_resource(activation["id"], state="completed"))
        payload = {"resource_id": activation["id"], "resource_uuid": activation["resource_uuid"],
                   "external_id": activation["external_id"], "run_id": self.ticket["run_id"],
                   "execution_id": self.ticket["execution_id"]}
        ack = self.submit([{"action_kind": "resource_release",
                            "resource_identity": f"operation-resource:{activation['resource_uuid']}",
                            "blocks_permit": True, "payload": payload}])
        job = next(row for row in self.jobs() if row["action_kind"] == "resource_release")
        self.assertEqual(("done", 1), (job["state"], job["attempts"]))
        self.assertEqual(0, ack["blocking_count_hint"])

    def test_incomplete_legacy_payload_remains_pending(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        payload = {key: value for key, value in self.payload.items() if key != "run_id"}
        ack = self.submit([{"action_kind": "resource_release",
                            "resource_identity": f"operation-resource:{self.resource['resource_uuid']}",
                            "blocks_permit": True, "payload": payload}])
        job = next(row for row in self.jobs() if row["action_kind"] == "resource_release")
        self.assertEqual(("pending", 0), (job["state"], job["attempts"]))
        self.assertEqual(1, ack["blocking_count_hint"])

    def test_replay_does_not_rewrite_existing_pending_resource_job_or_repeat_hint(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        self.submit([{"action_kind": "resource_release",
                      "resource_identity": f"operation-resource:{self.resource['resource_uuid']}",
                      "blocks_permit": True, "payload": self.payload}])
        alter_job(self.ticket, "resource_release", {"state": "pending", "attempts": 0, "completed_at": None})
        before = self.jobs()
        acknowledgement = settlements.submit_intent(self.intent, domain=self.domain)
        self.assertNotIn("blocking_count_hint", acknowledgement)
        self.assertEqual(before, self.jobs())

    def test_later_builtin_insert_failure_rolls_back_terminal_receipt_and_done_resource_job(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        with reject_builtin_dependency_insert(), self.assertRaises(Exception) as failure:
            self.submit([{"action_kind": "resource_release",
                          "resource_identity": f"operation-resource:{self.resource['resource_uuid']}",
                          "blocks_permit": True, "payload": self.payload}])
        self.assertEqual("P0001", getattr(failure.exception, "sqlstate", None))
        self.assertIsNone(settlements.read_receipt(self.intent, domain=self.domain))
        self.assertEqual("running", store.get_run(self.ticket["run_id"])["status"])
        self.assertEqual([], self.jobs())

    def test_confirmation_waits_for_exact_resource_row_and_publishes_only_after_its_commit(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        obligation = {"action_kind": "resource_release",
                      "resource_identity": f"operation-resource:{self.resource['resource_uuid']}",
                      "blocks_permit": True, "payload": self.payload}
        with ThreadPoolExecutor(1) as pool:
            with hold_confirmed_resource(self.resource["id"]) as blocked:
                future = pool.submit(self.submit, [obligation])
                until = monotonic() + 3
                while not blocked() and monotonic() < until:
                    Event().wait(.01)
                self.assertTrue(blocked())
                self.assertFalse(future.done())
            self.assertEqual(0, future.result(timeout=5)["blocking_count_hint"])
        self.assertEqual("done", next(row["state"] for row in self.jobs()
                                       if row["action_kind"] == "resource_release"))

    def test_malformed_legacy_resource_detail_commits_pending_instead_of_failing_terminal(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        replace_resource_detail(self.resource["id"], ["legacy-detail"])
        ack = self.submit([{"action_kind": "resource_release",
                            "resource_identity": f"operation-resource:{self.resource['resource_uuid']}",
                            "blocks_permit": True, "payload": self.payload}])
        self.assertEqual("success", ack["actual_result"]["status"])
        self.assertEqual(1, ack["blocking_count_hint"])
        self.assertEqual("pending", next(row["state"] for row in self.jobs()
                                          if row["action_kind"] == "resource_release"))

    def test_matching_child_with_foreign_origin_remains_pending(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        child = {key: self.ticket[key] for key in ("domain_id", "run_id", "task_id", "run_uuid", "execution_id")}
        child["domain_id"] = "foreign-domain"
        replace_resource_detail(self.resource["id"], {"execution_id": self.ticket["execution_id"],
                                                     "proxy_pool_child": child})
        ack = self.submit([{"action_kind": "resource_release",
                            "resource_identity": f"operation-resource:{self.resource['resource_uuid']}",
                            "blocks_permit": True, "payload": {**self.payload, "proxy_pool_child": child}}])
        self.assertEqual(1, ack["blocking_count_hint"])
        self.assertEqual("pending", next(row["state"] for row in self.jobs()
                                          if row["action_kind"] == "resource_release"))

    def test_numeric_resource_id_type_is_not_coerced_into_confirmed_identity(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        ack = self.submit([{"action_kind": "resource_release",
                            "resource_identity": f"operation-resource:{self.resource['resource_uuid']}",
                            "blocks_permit": True, "payload": {**self.payload, "resource_id": float(self.resource["id"])}}])
        self.assertEqual(1, ack["blocking_count_hint"])
