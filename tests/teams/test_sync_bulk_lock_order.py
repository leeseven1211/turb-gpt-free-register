"""Team 批量同步的锁序与投影空轮回归。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, local
from unittest.mock import patch

from core.storage.operations import store as operations
from core.storage.teams import repository
from core.teams import execution, service
from tests.storage_support import other_records, team_read_seed, team_sync_projection_facts as facts
from tests.support_pg import PostgresTestCase


class TeamSyncBulkLockOrderTests(PostgresTestCase):
    def setUp(self):
        operations.reset_ready()
        operations.init()
        repository.init()
        accounts = other_records.seed_accounts([
            {"email": f"sync-order-{index}@example.test"} for index in (2, 10)
        ])
        for team_id, manager in zip((2, 10), accounts):
            team_read_seed.create_workspace({
                "id": team_id, "workspace_id": f"sync-{team_id}", "manager_account_id": manager,
            })

    def test_opposite_requests_lock_numerically_and_keep_receipt_order(self):
        ready, locked = Barrier(2), Barrier(2)
        starts = []
        thread = local()
        original = repository.get_team

        def synchronize(team_id, **options):
            if options.get("for_update") and not getattr(thread, "started", False):
                thread.started = True
                starts.append(int(team_id))
                ready.wait(timeout=10)
                result = original(team_id, **options)
                # 首锁不同时，让两事务同时持有各自的行，稳定复现反序互锁。
                if starts[0] != starts[1]:
                    locked.wait(timeout=10)
                return result
            return original(team_id, **options)

        left = {"team_ids": ["10", "99", "2", "10"]}
        right = {"team_ids": ["2", "10"]}
        with patch.object(repository, "get_team", new=synchronize), ThreadPoolExecutor(2) as pool:
            first = pool.submit(service.sync_bulk, left, "bulk-sync-left-0001")
            second = pool.submit(service.sync_bulk, right, "bulk-sync-right-0002")
            a, b = first.result(timeout=20), second.result(timeout=20)

        self.assertEqual([2, 2], starts)
        self.assertEqual(["10", "99", "2"], [item["team_id"] for item in a["items"]])
        self.assertEqual(["2", "10"], [item["team_id"] for item in b["items"]])
        self.assertEqual([10, 2], facts.batch_team_order(a["batch_id"]))
        self.assertEqual([2, 10], facts.batch_team_order(b["batch_id"]))
        self.assertEqual("team_not_found", a["items"][1]["reason_code"])
        self.assertEqual((4, 3, 1, 1),
                         (a["requested_count"], a["unique_count"], a["duplicate_count"], a["skipped_count"]))
        self.assertEqual([0, 2], sorted([a["reused_count"], b["reused_count"]]))
        self.assertEqual([item["run_id"] for item in b["items"]],
                         [a["items"][2]["run_id"], a["items"][0]["run_id"]])
        self.assertEqual(a, service.sync_bulk(left, "bulk-sync-left-0001"))

    def test_reused_running_batch_is_not_rewritten_on_idle_reconciliation(self):
        source = service.sync_bulk({"team_ids": ["2"]}, "bulk-sync-source-0001")
        reused = service.sync_bulk({"team_ids": ["2"]}, "bulk-sync-reused-0001")
        self.assertEqual(1, reused["reused_count"])
        run_id = source["items"][0]["run_id"]
        batch_ids = [int(source["batch_id"]), int(reused["batch_id"])]
        facts.set_run_status(run_id, "running")
        self.assertEqual(batch_ids, facts.settle_and_observe_batch_locks(batch_ids))
        before = facts.batch_state(reused["batch_id"])
        self.assertEqual(("running", 1), (before["status"], before["running_count"]))
        self.assertEqual([], facts.settle_and_observe_batch_locks(batch_ids))
        facts.set_run_status(run_id, "waiting")
        execution.reconcile_execution_projections()
        self.assertEqual(before, facts.batch_state(reused["batch_id"]))
        facts.set_run_status(run_id, "queued")
        execution.reconcile_execution_projections()
        requeued = facts.batch_state(reused["batch_id"])
        self.assertEqual(("queued", 1, 0), (requeued["status"], requeued["queued_count"], requeued["running_count"]))

    def test_stable_first_hundred_do_not_hide_changed_counts_or_terminal_batch(self):
        running = service.sync_bulk({"team_ids": ["2"]}, "sync-stable-running")
        item = running["items"][0]
        facts.set_run_status(item["run_id"], "running")
        execution.reconcile_execution_projections()
        facts.seed_stable_running_batches(item, 100)
        mixed = service.sync_bulk({"team_ids": ["2", "10"]}, "sync-mixed-reused")
        reused = service.sync_bulk({"team_ids": ["10", "99"]}, "sync-later-reused")
        self.assertEqual(1, reused["reused_count"])
        self.assertEqual("running", facts.batch_state(mixed["batch_id"])["status"])
        facts.set_run_status(mixed["items"][1]["run_id"], "success")
        execution.reconcile_execution_projections()
        current = facts.batch_state(mixed["batch_id"])
        self.assertEqual(("running", 1, 0, 1), (
            current["status"], current["running_count"], current["queued_count"], current["success_count"],
        ))
        terminal = facts.batch_state(reused["batch_id"])
        self.assertEqual(("partial_success", 1, 1),
                         (terminal["status"], terminal["success_count"], terminal["skipped_count"]))
        self.assertIsNotNone(terminal["completed_at"])
