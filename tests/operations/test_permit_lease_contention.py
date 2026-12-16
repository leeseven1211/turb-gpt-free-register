"""许可核验与账号租约的真实行版本、锁和并发回归。"""
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from core.storage.operations import permits, recovery, store
from tests.operations.support_operation_store import OperationStoreFixture
from tests.bulk.bulk_adapter_managed_cases import ManagedAdapterTestsPart1
from tests.bulk.bulk_adapter_submission_cases import BulkAdapterStoreTestsPart1
from tests.storage_support import bulk_control_snapshots, bulk_lifecycle_facts
from tests.storage_support import permit_lease_observations as facts
from tests.storage_support import operations_gateway_facts as leases
from tests.storage_support.operations_status_facts import expire_run_heartbeat
from tests.storage_support.bulk_lifecycle_facts import initialize_execution_permits
from tests.storage_support.orm_rows import mapped_operations
from tests.support_pg import PostgresTestCase


class PermitVerificationTests(PostgresTestCase):
    def setUp(self):
        initialize_execution_permits()

    def test_two_unchanged_verifications_keep_all_fifty_row_versions(self):
        facts.seed_permits(50)
        original = facts.permit_versions()
        self.assertEqual(50, len(original))
        for _ in range(2):
            with mapped_operations() as observed:
                self.assertEqual({"alive": 50, "unverified": 0, "released": 0},
                                 permits.recover_execution_permits())
            after = facts.permit_versions()
            self.assertEqual(0, sum(original[key] != after[key] for key in original))
            self.assertNotIn("operation_execution_permits", observed["write"])

    def test_changes_share_one_update_and_a_heartbeat_still_renews(self):
        facts.seed_permits(5, remote=True)
        with mapped_operations() as observed:
            self.assertEqual(5, permits.recover_execution_permits()["unverified"])
        before = facts.permit_versions()
        self.assertEqual({"unverified"}, {row[1] for row in before.values()})
        self.assertEqual(1, observed["write"].count("operation_execution_permits"))
        self.assertTrue(permits.heartbeat("permit-1", "generation-1", thread_id=11))
        after = facts.permit_versions()["permit-1"]
        self.assertEqual("alive", after[1])
        self.assertGreater(after[2], before["permit-1"][2])
        self.assertEqual(11, after[3]["thread_id"])

    def test_changes_across_batches_update_every_permit_once(self):
        facts.seed_permits(257, remote=True)
        self.assertEqual(257, permits.recover_execution_permits()["unverified"])
        versions = facts.permit_versions()
        self.assertEqual(257, len(versions))
        self.assertEqual({"unverified"}, {row[1] for row in versions.values()})
        self.assertEqual(257, permits.recover_execution_permits()["unverified"])
        self.assertEqual(versions, facts.permit_versions())

    def test_stale_verification_cannot_overwrite_a_concurrent_heartbeat(self):
        facts.seed_permits(remote=True)

        def check(_):
            self.assertTrue(permits.heartbeat("permit-1", "generation-1"))
            return "unverified"

        with patch.object(permits, "owner_liveness", side_effect=check):
            permits.recover_execution_permits()
        self.assertEqual("alive", facts.permit_versions()["permit-1"][1])

    def test_stale_verification_cannot_overwrite_a_replaced_owner(self):
        facts.seed_permits(remote=True)

        def check(_):
            facts.replace_owner()
            return "unverified"

        with patch.object(permits, "owner_liveness", side_effect=check):
            permits.recover_execution_permits()
        self.assertEqual("alive", facts.permit_versions()["permit-1"][1])

    def test_scope_rows_are_written_together_with_the_claim(self):
        with mapped_operations() as observed:
            self.assertEqual([], facts.admit_scopes()["blocked_by"])
        self.assertEqual(1, observed["write"].count("operation_execution_permit_scopes"))
        self.assertCountEqual(["global", "type", "batch"], [row["scope_kind"] for row in permits.status_rows()[1]])


class LeaseContentionTests(OperationStoreFixture):
    batch = ManagedAdapterTestsPart1.batch
    context = BulkAdapterStoreTestsPart1.context

    def setUp(self):
        super().setUp()
        initialize_execution_permits()

    def running(self, name, *, account_id=None, family="openai_interactive"):
        email = f"{name}@invalid.example"
        account_id = account_id or self._seed_runtime_account(email)
        task = store.create_runtime_task(task_type="synthetic", account_id=account_id, email=email,
                                         resource_family=family)
        run = store.claim_run(task["run"]["id"], execution_id=name, worker_pid=123)
        return dict(account_id=account_id, resource_family=family, run_id=run["id"])

    def test_locked_unrelated_lease_never_blocks_another_account(self):
        a, b = self.running("locked"), self.running("other")
        self.assertTrue(store.acquire_account_lease(**a))
        for state in ("valid", "expired-with-permit", "expired"):
            with self.subTest(state=state):
                if state == "expired-with-permit":
                    leases.expire_account_lease(a["run_id"])
                    facts.seed_permits(run_id=a["run_id"])
                if state == "expired":
                    self.assertTrue(permits.release("permit-1", "generation-1"))
                with ThreadPoolExecutor(1) as pool, facts.hold_lease(a["run_id"]):
                    future = pool.submit(store.acquire_account_lease, **b)
                    token = future.result(timeout=3)
                self.assertTrue(token)
                self.assertTrue(store.release_account_lease(b["run_id"], token))
                self.assertEqual(1, leases.lease_count(a["run_id"]))

    def test_same_account_keeps_other_family_and_replaces_only_expired_unowned_key(self):
        a = self.running("one")
        b = self.running("two", account_id=a["account_id"], family="other")
        old = store.acquire_account_lease(**a)
        self.assertTrue(old)
        self.assertIsNone(store.acquire_account_lease(**a))
        leases.expire_account_lease(a["run_id"])
        self.assertTrue(store.acquire_account_lease(**b))
        self.assertEqual(1, leases.lease_count(a["run_id"]))
        facts.seed_permits(run_id=a["run_id"])
        self.assertIsNone(store.acquire_account_lease(**a))
        self.assertTrue(permits.release("permit-1", "generation-1"))
        with ThreadPoolExecutor(2) as pool:
            tokens = list(pool.map(lambda _: store.acquire_account_lease(**a), range(2)))
        self.assertEqual(1, sum(bool(token) for token in tokens))
        self.assertFalse(store.heartbeat_run(a["run_id"], old))
        self.assertFalse(store.release_account_lease(a["run_id"], old))
        self.assertTrue(store.heartbeat_run(a["run_id"], next(token for token in tokens if token)))

    def test_recovery_cleans_one_unlocked_unowned_lease_per_requested_slot(self):
        runs = [self.running(f"run-{n}") for n in range(5)]
        for run in runs:
            self.assertTrue(store.acquire_account_lease(**run))
        locked, occupied, first, second, live = [run["run_id"] for run in runs]
        for run_id in (locked, occupied, first, second):
            leases.expire_account_lease(run_id)
        facts.seed_permits(run_id=occupied)
        with ThreadPoolExecutor(1) as pool, facts.hold_lease(locked):
            pool.submit(recovery.recover_participating_executions, limit=1).result(timeout=3)
        self.assertEqual([1, 1, 0, 1, 1], [leases.lease_count(row["run_id"]) for row in runs])
        recovery.recover_participating_executions()
        self.assertEqual([0, 1, 0, 0, 1], [leases.lease_count(row["run_id"]) for row in runs])

    def test_orphan_failure_rolls_back_only_its_batch_and_restart_resumes(self):
        runs = [self.running(f"orphan-{n}") for n in range(6)]
        active, first, valid, second, third, fresh = [run["run_id"] for run in runs]
        for item in runs[:-1]:
            expire_run_heartbeat(item["run_id"])
        facts.seed_permits(run_id=active)
        self.assertTrue(store.acquire_account_lease(**runs[2]))
        with facts.fail_orphan_batch(third), self.assertRaisesRegex(RuntimeError, "模拟恢复事务失败"):
            recovery.recover_interrupted_runtime_runs()
        self.assertEqual([first, second], facts.interrupted_events())
        self.assertEqual("running", store.get_run(third)["status"])
        self.assertEqual(1, recovery.recover_interrupted_runtime_runs())
        self.assertEqual(0, recovery.recover_interrupted_runtime_runs())
        self.assertEqual([first, second, third], facts.interrupted_events())
        for run_id in (active, valid, fresh):
            self.assertEqual("running", store.get_run(run_id)["status"])

    def test_new_heartbeat_after_selection_skips_only_the_renewed_targets_notification(self):
        from core.bulk_operations import adapters
        from core.storage.operations import bulk

        bulk_lifecycle_facts.reset_bulk_readiness()
        bulk_lifecycle_facts.initialize_bulk_store()
        for index in range(2):
            self._seed_runtime_account(f"target-{index}@invalid.example")
        with patch("core.bulk_operations.catalog.capture_settings",
                   return_value={"config_revision": "12", "effective_settings": {}}), \
                patch("core.operations.task_gateway.notify_dispatch"):
            batch = self.batch("plan_check", count=2)
            self.assertEqual(2, bulk.process_batch(batch["id"], adapters.submit_chunk)["submitted"])
        renewed, orphan = bulk_control_snapshots.runs_batch_id(batch["id"])
        for row in (renewed, orphan):
            self.assertTrue(store.claim_run(row["id"], execution_id=f"worker-{row['id']}", worker_pid=123))
            expire_run_heartbeat(row["id"])
        before = bulk_control_snapshots.projection_outbox_all()
        with facts.renew_after_selection(renewed):
            self.assertEqual(1, recovery.recover_interrupted_runtime_runs())
        self.assertEqual("running", store.get_run(renewed["id"])["status"])
        self.assertEqual("interrupted", store.get_run(orphan["id"])["status"])
        added = bulk_control_snapshots.projection_outbox_all()[len(before):]
        self.assertEqual([orphan["data"]["bulk_target_round_id"]], [row["target_round_id"] for row in added])
