"""Sub2ApiMonitorCollectionTests：continuation 场景，沿用原测试类收集与夹具。"""
from concurrent.futures import ThreadPoolExecutor
from core.storage import sub2api
from tests.storage_support import record_fixtures
from tests.storage_support import integration_record_reads
from tests.storage_support import sub2api_monitor_state
from tests.storage_support.sub2api_cancel_sweep_race import CancelSweepRace
from tests.storage_support import integration_private_facts


class Sub2ApiMonitorCollectionsContinuationCases:
    def test_deactivated_sync_owner_is_not_admitted(self):
        from core.storage import sub2api_monitor

        account_id = self.ids[0]
        record_fixtures.update_account( account_id, {"codex_status": "deactivated"})
        credential = integration_record_reads.find_codex_credential_by_filename( self.names[0])
        sub2api.queue(self.names[0], backend="frozen-backend",
            generation=sub2api.credential_generation(credential["content"]), credential_id=credential["id"],
            account_id=account_id, email=self.remote[0]["email"], remote_account_ids=[99], trigger="sub2api_monitor")
        result = sub2api_monitor.enqueue_due_many("frozen-backend", include_retries=True)
        self.assertEqual(result["queued"], 0)
        row = sub2api.list_jobs(backend="frozen-backend")[0]
        self.assertEqual(row["error_code"], "account_deactivated")
        self.assertIsNone(row["run_id"])


    def test_busy_account_lock_does_not_wait_while_holding_sync_job(self):
        from core.storage import sub2api_monitor

        credential = integration_record_reads.find_codex_credential_by_filename( self.names[0])
        sub2api.queue(self.names[0], backend="frozen-backend",
            generation=sub2api.credential_generation(credential["content"]), credential_id=credential["id"],
            account_id=self.ids[0], email=self.remote[0]["email"], remote_account_ids=[99], trigger="sub2api_monitor")
        with ThreadPoolExecutor(max_workers=1) as executor:
            with sub2api_monitor_state.hold_account(self.ids[0]):
                future = executor.submit(sub2api_monitor.enqueue_due_many, "frozen-backend", include_retries=True)
                result = future.result(timeout=3)
                self.assertEqual(result["queued"], 0)
        row = sub2api.list_jobs(backend="frozen-backend")[0]
        self.assertEqual(row["status"], "pending")
        self.assertIsNone(row["run_id"])
        self.assertEqual(sub2api_monitor.enqueue_due_many("frozen-backend", include_retries=True)["queued"], 1)


    def test_collection_queue_never_revives_superseded_target_for_new_generation(self):

        credential = integration_record_reads.find_codex_credential_by_filename( self.names[0])
        old = sub2api.queue(self.names[0], backend="frozen-backend",
            generation="old-generation", credential_id=credential["id"],
            account_id=self.ids[0], email=self.remote[0]["email"],
            remote_account_ids=[99], trigger="sub2api_monitor")[0]
        sub2api_monitor_state.mark_job_superseded(old["id"])
        for generation in ("old-generation", "new-generation"):
            with self.subTest(generation=generation):
                sub2api_monitor_state.queue_sync_intents('frozen-backend', [{'account_id': self.ids[0], 'email': self.remote[0]['email'], 'filename': self.names[0], 'credential_id': credential['id'], 'generation': generation, 'remote_account_ids': [99]}])
                row = sub2api.list_jobs(backend="frozen-backend")[0]
                self.assertEqual(
                    ("superseded", "superseded", "old-generation", False, "sub2api_target_replaced"),
                    (row["status"], row["stage"], row["generation"],
                     row["dispatch_requested"], row["error_code"]),
                )


    def test_collection_save_applies_stored_replacements_to_stale_snapshot(self):

        sub2api.save_repair("frozen-backend", self.ids[0], remote_account_ids=[7, 9])
        sub2api.save_repair("frozen-backend", self.ids[0], superseded_targets={"7": 8})
        sub2api_monitor_state.save_repair_states('frozen-backend', {self.ids[0]: {'stage': 'sync_wait', 'remote_account_ids': [7, 9], 'superseded_targets': {'9': 10}}, self.ids[1]: {'stage': 'sync_wait', 'remote_account_ids': [11, 12, 11], 'superseded_targets': {'11': 12}}})
        first = sub2api.get_repair("frozen-backend", self.ids[0])
        self.assertEqual([8, 10], first["remote_account_ids"])
        self.assertEqual({"7": 8, "9": 10}, first["superseded_targets"])
        second = sub2api.get_repair("frozen-backend", self.ids[1])
        self.assertEqual([12], second["remote_account_ids"])
        self.assertEqual({"11": 12}, second["superseded_targets"])


    def test_collection_save_flattens_replacement_chain_without_losing_prior_mapping(self):

        sub2api.save_repair("frozen-backend", self.ids[0],
                           remote_account_ids=[7, 8, 10], superseded_targets={"7": 8})
        sub2api_monitor_state.save_repair_states('frozen-backend', {self.ids[0]: {'remote_account_ids': [7, 8, 10], 'superseded_targets': {'8': 9}}})
        state = sub2api.get_repair("frozen-backend", self.ids[0])
        self.assertEqual([9, 10], state["remote_account_ids"])
        self.assertEqual({"7": 9, "8": 9}, state["superseded_targets"])


    def test_concurrent_collection_flushes_recover_jobs_without_cross_account_deadlock(self):
        rows = self.concurrent_collection_flushes()
        self.assertEqual(2, sum(row["status"] == "queued" for row in rows))
        self.assertEqual(2, sum(row["status"] == "pending" for row in rows))


    def test_concurrent_collection_flushes_cancel_jobs_without_cross_account_deadlock(self):
        rows = self.concurrent_collection_flushes(cancelled_run=True)
        self.assertEqual(2, sum(row["status"] == "cancelled" for row in rows))
        self.assertEqual(2, sum(row["status"] == "queued" for row in rows))


    def test_concurrent_collection_flushes_block_old_backend_without_cross_account_deadlock(self):
        rows = self.concurrent_collection_flushes(backend="previous-backend", status="pending")
        self.assertTrue(all(row["status"] == "blocked_backend" for row in rows), rows)


    def test_job_unlocked_after_cancel_sweep_never_revives_cancelled_run(self):
        from core.storage import sub2api_monitor

        for index, (status, run_status) in enumerate(
            (job_status, terminal)
            for job_status in ("queued", "pending", "blocked_backend")
            for terminal in ("cancelled", "stopped", "terminated")
        ):
            with self.subTest(status=status, run_status=run_status):
                credential = integration_record_reads.find_codex_credential_by_filename( self.names[index])
                old = sub2api.queue(self.names[index], backend="frozen-backend",
                    generation=sub2api.credential_generation(credential["content"]), credential_id=credential["id"],
                    account_id=self.ids[index], email=self.remote[index]["email"],
                    remote_account_ids=[90 + index], trigger="sub2api_monitor")[0]
                task = integration_private_facts.operations_store_create_runtime_task(task_type="sub2api_sync",
                    account_id=self.ids[index], email=self.remote[index]["email"])
                race = CancelSweepRace(old["id"], task, status, run_status)
                with ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(race.hold_job)
                    self.assertTrue(race.locked.wait(timeout=5))
                    try:
                        result = race.enqueue_after_cancel()
                    finally:
                        race.release.set()
                    future.result(timeout=5)
                self.assertEqual(0, result["queued"], result)
                row = next(row for row in sub2api.list_jobs(backend="frozen-backend") if row["id"] == old["id"])
                self.assertEqual((status, task["run"]["id"]), (row["status"], row["run_id"]))
                # 未复活的 Job 留待下一轮取消扫描收口。
                sub2api_monitor.enqueue_due_many("frozen-backend", include_retries=True)
                row = next(row for row in sub2api.list_jobs(backend="frozen-backend") if row["id"] == old["id"])
                self.assertEqual("cancelled", row["status"])
