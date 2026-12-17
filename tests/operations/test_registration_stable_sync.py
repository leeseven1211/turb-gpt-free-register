"""同批次注册投影不占用共享行，失去稳定映射仍按旧锁序处理。"""
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from core import db
from core.storage import db_legacy, registration
from core.storage.operations import projection, store
from tests.storage_support import local_registration_progress as local
from tests.storage_support import operations_account_facts, operations_projection_records as records
from tests.storage_support import registration_live_projection as live, registration_stable_sync as facts
from tests.storage_support.registration_progress_facts import progress_events
from tests.storage_support.registration_source_fence import pause_before_source_fence
from tests.support_pg import PostgresTestCase


class StableRegistrationSyncTests(PostgresTestCase):
    def setUp(self):
        operations_account_facts.initialize_records()
        registration.reset_ready()
        registration.init()
        store.reset_ready()
        store.init()
        self.jobs = facts.create_jobs(3)
        self.job = self.jobs[0]
        self.task = live.current(self.job)
        self.batch = self.task['batch_id']

    def test_busy_batch_and_queue_do_not_serialize_jobs(self):
        versions = [facts.prepare(job, status='running') for job in self.jobs]
        with ThreadPoolExecutor(3) as pool:
            with live.block_shared_row('queue', self.batch), live.block_shared_row('batch', self.batch):
                with facts.observe_sync() as observed:
                    writes = [pool.submit(projection.sync_registration_job, job) for job in self.jobs]
                    for write in writes:
                        write.result(timeout=20)
                self.assertEqual(dict(transactions=3, rollbacks=0, queues=[]), observed)
                for job in self.jobs:
                    current = live.current(job)
                    self.assertEqual(('running', 'running'), (current['status'], current['run_status']))
        expected = [dict(batch_id=self.batch, task_id=live.current(job)['id'], job_id=job, source_version=version)
                    for job, version in zip(self.jobs, versions)]
        self.assertEqual(expected, facts.requests())
        self.assertEqual(0, live.pending_count())

    def test_terminal_projection_and_replay_use_one_transaction_without_rollback(self):
        version = facts.prepare(self.job, status='success', completed_at='2026-12-10T12:00:00Z')
        with ThreadPoolExecutor(1) as pool:
            with live.block_shared_row('queue', self.batch), live.block_shared_row('batch', self.batch):
                with facts.observe_sync() as observed:
                    pool.submit(projection.sync_registration_job, self.job).result(timeout=20)
                    self.assertEqual(dict(transactions=1, rollbacks=0, queues=[]), observed)
                    pool.submit(projection.sync_registration_job, self.job).result(timeout=20)
                self.assertEqual(dict(transactions=2, rollbacks=0, queues=[]), observed)
        self.assertEqual('success', live.current(self.job)['run_status'])
        self.assertEqual([version, None], [row['source_version'] for row in facts.requests()])

    def test_registration_resume_in_original_batch_retains_batch_identity(self):
        db.update_job(self.job, status='failed')
        attempt_id = db.get_job(self.job)['attempt_id']
        registration.finish_run(registration.list_runs(attempt_id)[0]['id'], status='failed')
        child, created = db.create_retry_job(
            self.job, job_type='registration_resume', email_source='outlook',
            batch_id='stable-jobs', batch_size=3, batch_workers=3,
        )
        self.assertTrue(created)
        child_id = child['id']
        self.assertEqual(self.batch, live.current(child_id)['batch_id'])
        version = facts.prepare(child_id, status='running')
        with facts.observe_sync() as observed:
            projection.sync_registration_job(child_id)
        self.assertEqual(dict(transactions=1, rollbacks=0, queues=[]), observed)
        batch = records.projection_batch(self.batch)
        self.assertEqual(('registration', '注册批次'), (batch['batch_type'], batch['title']))
        self.assertEqual('running', live.current(child_id)['run_status'])
        self.assertEqual([version], [r['source_version'] for r in facts.requests() if r['job_id'] == child_id])

    def test_pending_and_changes_survive_aborted_refresh_together(self):
        with patch.object(db_legacy, '_sync_operation_job'):
            db.update_job_progress(self.job, 'email', 'success')
        version = facts.prepare(self.job, status='running')
        pending = live.pending_rows()
        with facts.fail_after_refresh(), self.assertRaisesRegex(RuntimeError, '模拟汇总请求写后中断'):
            projection.sync_registration_job(self.job)
        self.assertEqual(self.task, live.current(self.job))
        self.assertEqual([], progress_events(self.task['id']))
        self.assertEqual([], facts.requests())
        self.assertEqual(pending, live.pending_rows())
        projection.sync_registration_job(self.job)
        self.assertEqual(0, live.pending_count())
        self.assertEqual(1, len(progress_events(self.task['id'])))
        self.assertEqual([version], [row['source_version'] for row in facts.requests()])

    def test_source_change_during_projection_restarts_before_acknowledgement(self):
        facts.prepare(self.job, status='running')
        with ThreadPoolExecutor(1) as pool, pause_before_source_fence() as paused:
            synced = pool.submit(projection.sync_registration_job, self.job)
            try:
                self.assertTrue(paused.entered.wait(5))
                latest = facts.prepare(self.job, status='success')
            finally:
                paused.resume.set()
            synced.result(timeout=8)
        self.assertGreaterEqual(paused.calls, 2)
        self.assertEqual('success', live.current(self.job)['status'])
        self.assertEqual([latest], [row['source_version'] for row in facts.requests()])
        self.assertEqual([], live.pending_rows())

    def test_cross_batch_reassignment_locks_old_and_new_in_order(self):
        facts.prepare(self.job, batch_id='moved')
        projection.sync_registration_job(self.job)
        moved = live.current(self.job)['batch_id']
        self.assertNotEqual(self.batch, moved)
        facts.prepare(self.job, batch_id='stable-jobs')
        with facts.observe_sync() as observed:
            projection.sync_registration_job(self.job)
        self.assertEqual(sorted([self.batch, moved]), observed['queues'])
        self.assertEqual([], facts.requests())
        self.assertEqual(self.batch, live.current(self.job)['batch_id'])

    def test_handoff_and_native_run_keep_batch_fence_and_current_run_selection(self):
        current = records.projection_task(self.task['id'])
        local.mark_completion_handoff(current['last_run_id'])
        facts.prepare(self.job, status='running')
        with facts.observe_sync() as observed:
            projection.sync_registration_job(self.job)
        self.assertEqual([self.batch], observed['queues'])
        self.assertTrue(records.projection_run(current['last_run_id'])['data']['completion_handoff'])

        other = self.jobs[1]
        task = live.current(other)
        native = records.create_projection_run({
            'run_uuid': 'stable-native', 'task_id': task['id'], 'run_no': 10,
            'source_system': 'operation_runtime', 'source_id': 'native', 'status': 'running',
        })
        facts.prepare(other, status='success')
        with facts.observe_sync() as observed:
            projection.sync_registration_job(other)
        self.assertEqual([self.batch], observed['queues'])
        selected = records.projection_task(task['id'])
        self.assertEqual((native, 'running'), (selected['last_run_id'], selected['status']))
        self.assertEqual([], facts.requests())
        self.assertEqual(0, live.pending_count())

    def test_missing_queue_and_batch_metadata_repairs_keep_original_path(self):
        facts.remove_anchor(self.batch)
        with facts.observe_sync() as observed:
            projection.sync_registration_job(self.job)
        self.assertEqual([self.batch], observed['queues'])
        self.assertEqual([self.batch], facts.queued_batches())
        facts.prepare(self.job, batch_size=10)
        with facts.observe_sync() as observed:
            projection.sync_registration_job(self.job)
        self.assertEqual([self.batch], observed['queues'])
        self.assertEqual([], facts.requests())
        self.assertEqual(10, records.projection_batch(self.batch)['requested_count'])
