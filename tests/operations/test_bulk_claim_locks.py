"""真实 PostgreSQL 验证批量后台写入、控制命令和认领的锁兼容边界。"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from config.concurrency import policy_values
from core.bulk_operations import adapters
from core.operations import concurrency, concurrency_policy, run_log, task_gateway
from core.storage.operations import bulk, permits, store
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
from tests.storage_support import bulk_claim_locks as locks
from tests.storage_support import bulk_control_snapshots as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support.bulk_record_facts import seed_accounts
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture


class BulkClaimLockTests(PostgresTestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        self.enterContext(patch.object(task_gateway, "notify_dispatch"))
        self.enterContext(patch("core.bulk_operations.catalog.capture_settings",
                                return_value={"config_revision": "12", "effective_settings": {}}))
        lifecycle.reset_operation_readiness()
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()
        lifecycle.initialize_execution_permits()
        seed_accounts([{"id": i, "email": f"lock-{i}@example.test", "status": "success",
                        "access_token": "isolated-value"} for i in (1, 2, 3)])

    def submit(self, ids, *, limit=3):
        selection = bulk.create_selection(
            request_key=uuid4().hex, source={"kind": "ids", "ids": ids}, operation_key="plan_check",
            parameters={}, config_revision="12", config_snapshot={"config_snapshot_revision": 12},
        )
        freeze_account_selection(selection["id"])
        batch = bulk.create_batch(
            request_key=uuid4().hex, selection_id=selection["id"], selection_revision=1,
            operation_key="plan_check", parameters={}, config_revision="12", max_concurrency=3,
        )
        result = bulk.process_batch(batch["id"], adapters.submit_chunk, limit=limit)
        self.assertEqual(result["submitted"], min(len(ids), limit))
        return batch["id"], [run["id"] for run in facts.runs_batch_id(batch["id"])]

    @staticmethod
    def claim(run_id):
        return store.claim_run(run_id, execution_id=uuid4().hex, worker_pid=1)

    def test_materialization_allows_existing_run_to_start(self):
        batch_id, (run_id,) = self.submit([1, 2], limit=1)
        with ThreadPoolExecutor(1) as pool, locks.materializing_one(batch_id):
            claimed = pool.submit(self.claim, run_id).result(timeout=3)
            self.assertEqual(claimed["status"], "running")
        bulk.project_pending()
        counts = bulk.get_batch(batch_id)["counts"]
        self.assertEqual((counts["running"], counts["pending_submit"]), (1, 1))

    def test_projection_only_defers_its_own_target_and_preserves_concurrent_changes(self):
        batch_id, run_ids = self.submit([1, 2])
        first_target = next(row["target_round_id"] for row in facts.projection_outbox_all()
                            if row["consumer_kind"] == "bulk_target")
        run_ids.sort(key=lambda rid: store.get_run(rid)["data"]["bulk_target_round_id"] != first_target)
        locked, other = run_ids
        with ThreadPoolExecutor(1) as pool, locks.projecting_one(batch_id):
            claimed = pool.submit(self.claim, other).result(timeout=3)
            self.assertEqual(claimed["status"], "running")
            with self.assertRaisesRegex(permits.ClaimUnavailable, "^not_claimable$"):
                pool.submit(self.claim, locked).result(timeout=3)
            self.assertEqual(store.get_run(locked)["status"], "queued")
        self.assertEqual(self.claim(locked)["status"], "running")
        bulk.project_pending()
        self.assertEqual(bulk.get_batch(batch_id)["counts"]["running"], 2)

    def test_uncommitted_control_writes_fence_new_chains_and_commit_takes_effect(self):
        for account, action in enumerate(("pause", "cancel_not_started", "request_stop"), start=1):
            with self.subTest(action=action):
                batch_id, (run_id,) = self.submit([account])
                with ThreadPoolExecutor(1) as pool, locks.applying_control(batch_id, action):
                    with self.assertRaisesRegex(permits.ClaimUnavailable, "^not_claimable$"):
                        pool.submit(self.claim, run_id).result(timeout=3)
                if action == "pause":
                    with self.assertRaisesRegex(permits.ClaimUnavailable, "^batch_paused$"):
                        self.claim(run_id)
                else:
                    with self.assertRaises(bulk.BulkError) as denied:
                        self.claim(run_id)
                    self.assertEqual(denied.exception.code, "bulk_claim_cancelled")
                self.assertEqual(store.get_run(run_id)["status"], "queued")
                self.assertIsNone(facts.batch_target_rounds_batch_id(batch_id)[0]["chain_started_at"])

    def test_control_rollback_permits_retry_even_during_expand_cursor_write(self):
        batch_id, (run_id,) = self.submit([1])
        with ThreadPoolExecutor(1) as pool:
            with locks.applying_control(batch_id, "pause", rollback=True):
                with self.assertRaisesRegex(permits.ClaimUnavailable, "^not_claimable$"):
                    pool.submit(self.claim, run_id).result(timeout=3)
            self.assertFalse(bulk.get_batch(batch_id)["is_paused"])
            with locks.advancing_expand_cursor(batch_id):
                claimed = pool.submit(self.claim, run_id).result(timeout=3)
                self.assertEqual(claimed["status"], "running")

    def test_busy_target_keeps_no_permit_and_yields_fair_turn_to_another_batch(self):
        first_batch, (first,) = self.submit([1])
        _, (other,) = self.submit([2])
        policy = policy_values({})
        policy.update(GLOBAL_TASK_WORKERS=3, ACCOUNT_PLAN_CHECK_WORKERS=3)
        self.enterContext(patch.object(concurrency_policy, "_policy", return_value=(policy, 12, False)))
        fixture = install_native_settlement_fixture(self)
        with ThreadPoolExecutor(1) as pool, locks.projecting_one(first_batch):
            blocked = pool.submit(task_gateway.admit_operation_run, store.get_run(first)).result(timeout=3)
            self.assertEqual(blocked.blocked_by, ("not_claimable",))
            self.assertFalse(concurrency.has_active_execution(f"operation_run:{first}"))
            self.assertIsNone(store.get_run(first)["started_at"])
            admitted = pool.submit(task_gateway.admit_operation_run, store.get_run(other)).result(timeout=3)
        self.assertTrue(admitted.admitted)
        try:
            self.assertEqual(store.get_run(other)["status"], "running")
        finally:
            task_gateway.rollback_admission(admitted.context, reason="fixture_lock_probe_complete")
            fixture.wait_for_execution_released(admitted.context)

    def test_unrelated_lock_error_still_propagates(self):
        _, (run_id,) = self.submit([1])
        with locks.expect_unrelated_lock_failure():
            self.claim(run_id)
        self.assertEqual(store.get_run(run_id)["status"], "queued")
