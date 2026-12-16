"""超时收口保留时间优先级、状态范围、限额及原生错误契约。"""

from unittest.mock import patch

from psycopg.errors import InvalidDatetimeFormat

from core import operation_task_store
from core.storage import registration
from tests.storage_support import record_fixtures
from tests.storage_support.orm_domain_scenarios import admit_single
from tests.storage_support.password_recovery_locks import locked_attempt, locked_registration_run
from tests.storage_support.registration_recovery_mapping_facts import age_run, recovery_run_facts
from tests.support_pg import PostgresTestCase


class RegistrationRecoveryMappingTests(PostgresTestCase):
    def setUp(self):
        registration.reset_ready()
        registration.init()

    def _run(self, name, *, status='running', recent=False):
        attempt = registration.create_attempt(f'{name}@example.test')
        run = registration.start_run(attempt['id'], execution_id=name, initial_status=status)
        age_run(run['id'], recent_heartbeat=recent)
        return run

    def _job(self, name, *, status='running', **timestamps):
        return record_fixtures.create_registration_job({
            'job_uuid': name, 'email': f'{name}@example.test', 'status': status,
            'job_type': 'registration', 'created_at': '2000-01-01T00:00:00+00:00', **timestamps,
        })

    def test_stale_running_run_falls_back_to_started_time_and_keeps_recent_heartbeat(self):
        stale = self._run('stale')
        recent = self._run('recent', recent=True)
        queued = self._run('queued', status='queued')
        self.assertEqual(1, registration.recover_stale_runs(stale_seconds=180))
        actual = recovery_run_facts(stale['id'])
        self.assertEqual('interrupted', actual['status'])
        self.assertEqual('worker_interrupted', actual['error_code'])
        self.assertIsNotNone(actual['completed_at'])
        self.assertIsNone(actual['heartbeat_at'])
        self.assertEqual('running', recovery_run_facts(recent['id'])['status'])
        self.assertEqual('queued', recovery_run_facts(queued['id'])['status'])

    def test_stuck_jobs_keep_json_time_priority_order_limit_and_status_scope(self):
        old = '2000-01-01T00:00:00+00:00'
        current = registration._now().isoformat()
        first = self._job('stuck-first', progress_updated_at=old, started_at=current)
        recent = self._job('stuck-recent', progress_updated_at=current, started_at=old)
        fallback = self._job('stuck-fallback', started_at=old)
        pending = self._job('stuck-pending', status='pending', progress_updated_at=old)
        self.assertEqual(1, registration.close_stuck_running_jobs(stale_seconds=900, limit=1))
        self.assertEqual('failed', record_fixtures.snapshot_registration_job(first)['status'])
        self.assertEqual('running', record_fixtures.snapshot_registration_job(fallback)['status'])
        self.assertEqual(1, registration.close_stuck_running_jobs(stale_seconds=900, limit=10))
        self.assertEqual('failed', record_fixtures.snapshot_registration_job(fallback)['status'])
        self.assertEqual('running', record_fixtures.snapshot_registration_job(recent)['status'])
        self.assertEqual('pending', record_fixtures.snapshot_registration_job(pending)['status'])

    def test_bad_historical_timestamp_keeps_database_error_class(self):
        self._job('stuck-invalid', progress_updated_at='not-a-timestamp')
        with self.assertRaises(InvalidDatetimeFormat):
            registration.close_stuck_running_jobs()

    def _before_close(self, action):
        # 终态时间在读取候选后取得。让另一条连接先提交变更，避免依赖线程调度。
        now = registration._now
        actions = [action]

        def advance():
            if actions:
                actions.pop()()
            return now()

        self.enterContext(patch.object(registration, '_now', advance))
        self.addCleanup(self.assertFalse, actions)

    def test_new_progress_between_scan_and_close_keeps_job_running(self):
        job = self._job('refreshed', started_at='2000-01-01T00:00:00+00:00')
        current = registration._now().isoformat()
        self._before_close(lambda: record_fixtures.update_registration_job(job, {'progress_updated_at': current}))
        self.assertEqual(0, registration.close_stuck_running_jobs())
        saved = record_fixtures.snapshot_registration_job(job)
        self.assertEqual('running', saved['status'])
        self.assertEqual(current, saved['progress_updated_at'])
        self.assertNotIn('completed_at', saved)

    def test_version_change_keeps_replaced_execution_and_same_second_progress(self):
        old = '2000-01-01T00:00:00+00:00'
        replaced = self._job('replaced', progress_updated_at=old, execution_id='old')
        changed = self._job('changed', progress_updated_at=old)
        stopped = self._job('stopping', progress_updated_at=old)

        def advance():
            record_fixtures.update_registration_job(replaced, {'execution_id': 'new'})
            record_fixtures.update_registration_job(changed, {'progress_stage': 'email', 'progress_updated_at': old})
            record_fixtures.update_registration_job(stopped, {'status': 'stopping'})

        self._before_close(advance)
        self.assertEqual(0, registration.close_stuck_running_jobs())
        self.assertEqual('running', record_fixtures.snapshot_registration_job(replaced)['status'])
        self.assertEqual('running', record_fixtures.snapshot_registration_job(changed)['status'])
        self.assertEqual('stopping', record_fixtures.snapshot_registration_job(stopped)['status'])

    def test_permit_granted_after_scan_protects_job_key_and_execution_id(self):
        old = '2000-01-01T00:00:00+00:00'
        by_key = self._job('by-key', started_at=old)
        by_execution = self._job('by-execution', started_at=old, execution_id='active')

        def grant():
            result = admit_single(f'registration_job:{by_key}', 'active')
            self.assertTrue(result.get('permit_id'))

        self._before_close(grant)
        self.assertEqual(0, registration.close_stuck_running_jobs())
        self.assertEqual('running', record_fixtures.snapshot_registration_job(by_key)['status'])
        self.assertEqual('running', record_fixtures.snapshot_registration_job(by_execution)['status'])

    def _linked_job(self, name, *, run_status='running', job_status='running'):
        job = self._job(name, status=job_status, execution_id=name, started_at='2000-01-01T00:00:00+00:00')
        attempt = registration.create_attempt(f'{name}@example.test')
        run = registration.start_run(attempt['id'], job_id=job, execution_id=name, initial_status=run_status)
        return job, run['id']

    def test_run_heartbeat_after_scan_keeps_job_running(self):
        job, run = self._linked_job('heartbeat')
        age_run(run)
        self._before_close(lambda: age_run(run, recent_heartbeat=True))
        self.assertEqual(0, registration.close_stuck_running_jobs())
        self.assertEqual('running', record_fixtures.snapshot_registration_job(job)['status'])

    def test_checkpoint_after_scan_keeps_stale_run_and_job_running(self):
        job, run = self._linked_job('checkpoint')
        age_run(run)
        attempt = registration.get_run(run)['attempt_id']
        self._before_close(lambda: registration.advance_checkpoint(
            attempt, 'auth_started', job_id=job, run_id=run, execution_id='checkpoint',
        ))
        self.assertEqual(0, registration.close_stuck_running_jobs())
        self.assertEqual('running', record_fixtures.snapshot_registration_job(job)['status'])

    def test_skip_busy_attempt_and_run_without_blocking_other_jobs(self):
        first, first_run = self._linked_job('busy-attempt')
        second, second_run = self._linked_job('busy-run')
        third, third_run = self._linked_job('not-busy')
        for run in (first_run, second_run, third_run):
            age_run(run)
        attempt = registration.get_run(first_run)['attempt_id']
        with locked_attempt(attempt), locked_registration_run(second_run):
            self.assertEqual(1, registration.close_stuck_running_jobs())
        self.assertEqual('running', record_fixtures.snapshot_registration_job(first)['status'])
        self.assertEqual('running', record_fixtures.snapshot_registration_job(second)['status'])
        self.assertEqual('failed', record_fixtures.snapshot_registration_job(third)['status'])
        self.assertEqual(2, registration.close_stuck_running_jobs())

    def test_run_completed_after_scan_keeps_existing_result(self):
        job, run = self._linked_job('completed')
        age_run(run)
        self._before_close(lambda: registration.finish_run(run, status='success'))
        self.assertEqual(0, registration.close_stuck_running_jobs())
        self.assertEqual('running', record_fixtures.snapshot_registration_job(job)['status'])
        self.assertEqual('success', recovery_run_facts(run)['status'])

    def test_each_recovery_projects_one_complete_terminal_record(self):
        stuck, run = self._linked_job('stale')
        age_run(run)
        interrupted, _ = self._linked_job('interrupted', run_status='interrupted', job_status='queued')
        projected = []
        sync = operation_task_store.sync_registration_job

        def observe(job_id):
            row = record_fixtures.snapshot_registration_job(job_id)
            projected.append((job_id, row['status'], row.get('error'), row.get('error_message'), row.get('completed_at')))
            return sync(job_id)

        with patch.object(operation_task_store, 'sync_registration_job', observe):
            self.assertEqual(1, registration.close_stuck_running_jobs())
            self.assertEqual(1, registration.close_jobs_for_interrupted_runs())
        self.assertEqual([stuck, interrupted], [item[0] for item in projected])
        for (_, status, error, message, completed), cause in zip(projected, ('worker_stuck', 'worker_interrupted')):
            self.assertEqual('failed', status)
            self.assertTrue(error.startswith(cause))
            self.assertEqual(error, message)
            self.assertTrue(completed)

    def test_startup_source_fence_keeps_excluded_run_and_recovers_other_run(self):
        excluded = self._run('excluded')
        recoverable = self._run('recoverable')
        self.assertEqual(1, registration.recover_interrupted_runs(excluded_source_ids=[excluded['id']]))
        self.assertEqual('running', recovery_run_facts(excluded['id'])['status'])
        self.assertEqual('interrupted', recovery_run_facts(recoverable['id'])['status'])
