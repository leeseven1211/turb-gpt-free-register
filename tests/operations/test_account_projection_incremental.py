"""旧账号事件和会话回写的增量兼容投影。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from core import account_task_store, db, operation_task_store
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support import account_projection_observations as observations
from tests.storage_support import operations_registration_facts as registrations
from tests.storage_support import record_fixtures


class AccountProjectionIncrementalTests(OperationStoreFixture):
    def _create_account_task(self):
        task_id = account_task_store.create_task(
            task_type="plan_check", account_id=None, email="legacy@example.test", trigger="test",
        )
        account_task_store.start_task(task_id)
        return task_id

    def test_append_and_resync_keep_prior_event_versions_and_latest_running_stage(self):
        task_id = self._create_account_task()
        ref = account_task_store.append_event(
            task_id, stage="plan_check", state="running", message="开始检查", return_event_ref=True,
        )
        before = observations.projected_account_events()
        self.assertEqual(ref["event_uuid"], before[-1]["event_uuid"])
        with observations.count_projection_statements() as counts:
            account_task_store.append_event(task_id, stage="plan_check", state="success", message="已完成")
        after = observations.projected_account_events()
        self.assertEqual(before, after[:-1])
        self.assertEqual(1, counts["event_writes"])
        self.assertLessEqual(counts["run_reads"], 2)
        with observations.count_projection_statements() as counts:
            operation_task_store.sync_account_task(task_id)
        self.assertEqual(0, counts["event_writes"])
        self.assertEqual(after, observations.projected_account_events())
        task = operation_task_store.get_task(after[0]["task_id"])
        self.assertIsNone(task["batch_id"])
        self.assertEqual("plan_check", task["current_stage"])
        self.assertEqual("success", task["runs"][0]["progress_steps"]["plan_check"])

    def test_reconcile_writes_only_corrected_source_with_one_run_lookup(self):
        for _ in range(2):
            task_id = self._create_account_task()
            account_task_store.append_event(task_id, stage="plan_check", state="running", message="开始")
            account_task_store.append_event(task_id, stage="plan_check", state="failed", message="失败")
        before = observations.projected_account_events()
        observations.correct_account_event(before[2]["source_id"], "已更正")
        with observations.count_projection_statements() as counts:
            result = operation_task_store.reconcile_all()
        self.assertEqual(8, result["account_action_events"])
        self.assertLessEqual(counts["run_reads"], 1)
        self.assertEqual(1, counts["event_writes"])
        after = observations.projected_account_events()
        self.assertEqual(before[:2] + before[3:], after[:2] + after[3:])
        self.assertEqual(before[2]["event_uuid"], after[2]["event_uuid"])
        self.assertEqual("已更正", after[2]["message"])
        self.assertEqual("stage.running", after[2]["event_type"])
        task = operation_task_store.get_task(after[2]["task_id"])
        self.assertEqual("failed", task["runs"][0]["progress_steps"]["plan_check"])

    def test_session_projects_missing_history_once_and_keeps_each_chain_visible(self):
        account_id, first = self._seed_pending_registration()
        retry = record_fixtures.create_registration_job({
            "job_uuid": "retry-pending", "root_job_id": first, "parent_job_id": first, "retry_attempt": 1,
            "job_type": "registration", "status": "success", "account_id": account_id,
            "email": "pending@example.com", "created_at": "2026-08-25T10:04:00",
        })
        by_email = record_fixtures.create_registration_job({
            "job_uuid": "email-pending", "job_type": "registration", "status": "partial_success",
            "email": "PENDING@example.com", "created_at": "2026-08-25T10:05:00",
        })
        self.assertTrue(db.update_account_session("pending@example.com", "first-session"))
        for job_id in (first, retry, by_email):
            self.assertIsNotNone(registrations.registration_run_id(job_id))
        for root in (first, by_email):
            task = operation_task_store.get_task(registrations.registration_chain_task_id(root))
            self.assertEqual(account_id, task["account_id"])
            self.assertEqual("account_available", task["target_status"])
        with observations.count_projection_statements() as counts:
            self.assertTrue(db.update_account_session("pending@example.com", "next-session"))
        self.assertEqual(0, counts["run_writes"])
        self.assertEqual(0, counts["event_writes"])

    def test_session_rechecks_only_current_source_for_existing_pending_chain(self):
        account_id, first = self._seed_pending_registration()
        operation_task_store.sync_registration_job(first)
        retry = record_fixtures.create_registration_job({
            "job_uuid": "retry-pending", "root_job_id": first, "parent_job_id": first, "retry_attempt": 1,
            "job_type": "registration", "status": "success", "account_id": account_id,
            "email": "pending@example.com", "created_at": "2026-08-25T10:04:00",
        })
        operation_task_store.sync_registration_job(retry)
        task_id = registrations.registration_chain_task_id(first)
        self.assertEqual("email_verification_pending", operation_task_store.get_task(task_id)["target_status"])
        with observations.count_projection_statements() as counts:
            self.assertTrue(db.update_account_session("pending@example.com", "session"))
        self.assertEqual(1, counts["run_writes"])
        task = operation_task_store.get_task(task_id)
        self.assertEqual(registrations.registration_run_id(retry), task["last_run_id"])
        self.assertEqual("account_available", task["target_status"])
        self.assertEqual("codex_retry", task["next_actions"][0]["action"])
        self.assertEqual(retry, task["next_actions"][0]["source_job_id"])

    def test_session_matches_account_id_even_when_source_email_has_changed(self):
        account_id, first = self._seed_pending_registration()
        record_fixtures.update_registration_job(first, {"email": "former@example.test"})
        self.assertTrue(db.update_account_session("pending@example.com", "session"))
        task_id = registrations.registration_chain_task_id(first)
        task = operation_task_store.get_task(task_id)
        self.assertEqual(account_id, task["account_id"])
        self.assertEqual("account_available", task["target_status"])
        with observations.count_projection_statements() as counts:
            self.assertTrue(db.update_account_session("pending@example.com", "next-session"))
        self.assertEqual(0, counts["run_writes"])
        self.assertEqual(0, counts["run_reads"])

    def test_pending_account_survives_projection_failure_and_replays_from_saved_state(self):
        from core.storage import registration

        registration.init()
        account_id, first = self._seed_pending_registration()
        with observations.interrupt_projection():
            self.assertTrue(db.update_account_session("pending@example.com", "fresh-session"))
        self.assertIsNone(registrations.registration_run_id(first))
        self.assertEqual([("account", account_id, {})], observations.pending_sources())
        observations.replay_account(account_id)
        task = operation_task_store.get_task(registrations.registration_chain_task_id(first))
        self.assertEqual("account_available", task["target_status"])
        self.assertEqual([], observations.pending_sources())
        self.assertTrue(db.update_account_session("pending@example.com", "next-session"))
        self.assertEqual([], observations.pending_sources())

    def test_pending_legacy_task_retains_each_unacknowledged_source_commit(self):
        from core.storage import registration

        registration.init()
        with observations.interrupt_projection():
            task_id = self._create_account_task()
            account_task_store.append_event(task_id, stage="plan_check", state="failed", message="检查失败")
            account_task_store.finish_task(task_id, status="failed", message="任务失败")
        self.assertEqual([("legacy_task", task_id, {})] * 4, observations.pending_sources())
        self.assertFalse(observations.projected_account_events())
        operation_task_store.sync_account_task(task_id)
        self.assertEqual(
            ["run.queued", "run.running", "stage.failed", "run.failed"],
            [row["event_type"] for row in observations.projected_account_events()],
        )
        self._create_account_task()
        self.assertEqual([("legacy_task", task_id, {})] * 4, observations.pending_sources())

    def test_pending_interruption_survives_failed_sync_after_recovery(self):
        from core.storage import registration

        registration.init()
        task_id = self._create_account_task()
        self.assertEqual([], observations.pending_sources())
        with observations.interrupt_projection():
            self.assertEqual(1, account_task_store.recover_interrupted())
        self.assertEqual([("legacy_task", task_id, {})], observations.pending_sources())
        operation_task_store.sync_account_task(task_id)
        self.assertEqual("run.interrupted", observations.projected_account_events()[-1]["event_type"])

    def test_legacy_sync_reloads_source_after_waiting_for_batch_queue(self):
        from tests.storage_support.operations_account_facts import seed_legacy_batch

        batch = seed_legacy_batch(action_type='plan_check', trigger='test')
        task_id = account_task_store.create_task(
            task_type='plan_check', account_id=None, email='batch-fence@example.test', trigger='test', batch_id=batch,
        )
        account_task_store.start_task(task_id)
        with ThreadPoolExecutor(1) as pool, observations.pause_account_projection() as paused:
            future = pool.submit(operation_task_store.sync_account_task, task_id)
            try:
                self.assertTrue(paused.entered.wait(10))
                observations.change_legacy_source(task_id)
                operation_task_store.sync_account_task(task_id)
            finally:
                paused.resume.set()
            future.result(timeout=15)
        current = observations.legacy_projection(task_id)
        self.assertEqual(('success', 'success'), (current['status'], current['run_status']))

    def test_unbatched_sync_retries_source_changed_after_target_write(self):
        task_id = self._create_account_task()
        with ThreadPoolExecutor(1) as pool, observations.pause_account_projection(after_write=True) as paused:
            future = pool.submit(operation_task_store.sync_account_task, task_id)
            try:
                self.assertTrue(paused.entered.wait(10))
                observations.change_legacy_source(task_id)
            finally:
                paused.resume.set()
            future.result(timeout=15)
        self.assertGreaterEqual(paused.calls, 2)
        current = observations.legacy_projection(task_id)
        self.assertEqual(('success', 'success'), (current['status'], current['run_status']))

    def test_sync_retries_account_changed_after_target_write(self):
        account_id = self._seed_runtime_account('account-fence@example.test')
        task_id = account_task_store.create_task(
            task_type='plan_check', account_id=account_id, email='account-fence@example.test', trigger='test',
        )
        with ThreadPoolExecutor(1) as pool, observations.pause_account_projection(after_write=True) as paused:
            future = pool.submit(operation_task_store.sync_account_task, task_id)
            try:
                self.assertTrue(paused.entered.wait(10))
                observations.deactivate_account(account_id)
            finally:
                paused.resume.set()
            future.result(timeout=15)
        self.assertGreaterEqual(paused.calls, 2)
        self.assertEqual('account_deactivated', observations.legacy_projection(task_id)['target_status'])

    def test_source_fence_never_waits_while_holding_target(self):
        for account_source in (False, True):
            with self.subTest(account_source=account_source):
                account_id = self._seed_runtime_account(f'reverse-{account_source}@example.test')
                task_id = account_task_store.create_task(
                    task_type='plan_check', account_id=account_id, email='reverse@example.test', trigger='test',
                )
                projected_id = observations.legacy_projection(task_id)['id']
                source_locked = Event()
                with ThreadPoolExecutor(2) as pool, observations.pause_account_projection(after_write=True) as paused:
                    synced = pool.submit(operation_task_store.sync_account_task, task_id)
                    try:
                        self.assertTrue(paused.entered.wait(10))
                        writer = pool.submit(
                            observations.update_source_then_lock_target, task_id, projected_id, source_locked,
                            account_id=account_id if account_source else None,
                        )
                        self.assertTrue(source_locked.wait(5))
                    finally:
                        paused.resume.set()
                    writer.result(timeout=10)
                    synced.result(timeout=15)
                current = observations.legacy_projection(task_id)
                self.assertEqual('account_deactivated' if account_source else 'success',
                                 current['target_status'] if account_source else current['status'])

    def test_new_legacy_event_wakes_failed_queue_but_replay_preserves_backoff(self):
        from tests.storage_support.operations_account_facts import seed_legacy_batch

        batch = seed_legacy_batch(action_type='plan_check', trigger='test')
        task_id = account_task_store.create_task(
            task_type='plan_check', account_id=None, email='queue-version@example.test', trigger='test', batch_id=batch,
        )
        failed = observations.legacy_queue(task_id, fail=True)
        self.assertIsNotNone(failed['source_version'])
        operation_task_store.sync_account_task(task_id)
        unchanged = observations.legacy_queue(task_id)
        self.assertEqual((failed['source_version'], 'failed', False),
                         (unchanged['source_version'], unchanged['status'], unchanged['due']))
        account_task_store.append_event(task_id, stage='plan_check', message='新来源事件')
        queued = observations.legacy_queue(task_id)
        self.assertEqual(('queued', True, 3), (queued['status'], queued['due'], queued['consecutive_failures']))
        self.assertGreater(queued['source_version'], failed['source_version'])

    def test_session_no_change_confirmation_retries_current_account_version(self):
        account_id, job_id = self._seed_pending_registration()
        self.assertTrue(db.update_account_session('pending@example.com', 'first-synthetic-session'))
        with observations.change_account_before_session_confirm(account_id) as changed:
            self.assertTrue(db.update_account_session('pending@example.com', 'second-synthetic-session'))
        self.assertGreaterEqual(changed.calls, 2)
        task = operation_task_store.get_task(registrations.registration_chain_task_id(job_id))
        self.assertEqual('deactivated', task['target_status'])
        self.assertEqual([], observations.pending_sources())
