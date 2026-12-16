"""注册同步在写投影后发现来源变化时，整笔回滚并重新读取。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch

from core import db
from core.storage import db_legacy, registration
from core.storage.operations import projection, store
from tests.storage_support import operations_account_facts, record_fixtures
from tests.storage_support import registration_live_projection as facts
from tests.storage_support.registration_source_fence import (
    change_source_reason, pause_before_source_fence, update_source_then_lock_task,
)
from tests.storage_support import operations_projection_records as projection_records
from tests.storage_support.registration_progress_facts import progress_events
from tests.support_pg import PostgresTestCase


class RegistrationSourceFenceTests(PostgresTestCase):
    def setUp(self):
        operations_account_facts.initialize_records()
        registration.reset_ready()
        registration.init()
        store.reset_ready()
        store.init()
        self.job_id = record_fixtures.create_registration_job({
            'job_uuid': 'source-fence', 'email': 'fence@example.test', 'status': 'running',
            'job_type': 'registration', 'batch_id': 'source-fence', 'progress_stage': 'network',
            'created_at': '2026-12-01T12:00:00Z',
        })
        projection.sync_registration_job(self.job_id)
        self.task_id = facts.current(self.job_id)['id']

    def _race(self, invoke, change):
        with ThreadPoolExecutor(1) as pool, pause_before_source_fence() as paused:
            future = pool.submit(invoke)
            try:
                self.assertTrue(paused.entered.wait(10))
                change()
            finally:
                paused.resume.set()
            future.result(timeout=15)
        self.assertGreaterEqual(paused.calls, 2)

    def test_full_projection_discards_source_changed_after_task_write(self):
        self._race(lambda: projection.sync_registration_job(self.job_id), lambda: record_fixtures.update_registration_job(
            self.job_id, {'status': 'success', 'progress_stage': 'complete',
                          'completed_at': '2026-12-01T12:01:00Z'},
        ))
        current = facts.current(self.job_id)
        self.assertEqual(('success', 'success', 'complete'),
                         (current['status'], current['run_status'], current['current_stage']))

    def test_local_projection_replays_both_transitions_after_source_changes(self):
        with patch.object(db_legacy, '_sync_operation_job'):
            db.update_job_progress(self.job_id, 'email')

        def append():
            with patch.object(db_legacy, '_sync_operation_job'):
                db.update_job_progress(self.job_id, 'page')

        self._race(lambda: projection.sync_registration_job(self.job_id), append)
        current = facts.current(self.job_id)
        self.assertEqual(('page', 'page'), (current['current_stage'], current['progress_stage']))
        self.assertEqual(['email', 'page'], [row['stage'] for row in progress_events(self.task_id)])

    def test_source_lock_never_waits_while_holding_task(self):
        source_locked = Event()
        with ThreadPoolExecutor(2) as pool, pause_before_source_fence() as paused:
            projected = pool.submit(projection.sync_registration_job, self.job_id)
            try:
                self.assertTrue(paused.entered.wait(10))
                writer = pool.submit(update_source_then_lock_task, self.job_id, self.task_id, source_locked)
                if not source_locked.wait(6):
                    paused.resume.set()
                    writer.result(timeout=10)
                    self.fail('源写者未能在投影围栏前取得来源行')
            finally:
                paused.resume.set()
            writer.result(timeout=10)
            projected.result(timeout=15)
        current = facts.current(self.job_id)
        self.assertEqual(('email', 'email'), (current['current_stage'], current['progress_stage']))

    def test_full_projection_reloads_cause_changed_without_job_write(self):
        job = record_fixtures.snapshot_registration_job(self.job_id)
        source_run = projection_records.create_source_run({
            'run_uuid': 'reason-fence', 'attempt_id': job['attempt_id'], 'job_id': self.job_id,
            'run_no': 1, 'action_type': 'registration', 'status': 'failed', 'result_summary': {},
        })
        record_fixtures.update_registration_job(self.job_id, {'status': 'failed'})
        self._race(lambda: projection.sync_registration_job(self.job_id), lambda: change_source_reason(source_run))
        task = projection_records.projection_task(self.task_id)
        run = projection_records.projection_run(task['last_run_id'])
        self.assertEqual('user_register_result_unknown', run['result_summary']['cause_code'])
