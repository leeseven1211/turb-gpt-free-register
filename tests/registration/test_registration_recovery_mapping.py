"""超时收口保留时间优先级、状态范围、限额及原生错误契约。"""

from psycopg.errors import InvalidDatetimeFormat

from core.storage import registration
from tests.storage_support import record_fixtures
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

    def test_startup_source_fence_keeps_excluded_run_and_recovers_other_run(self):
        excluded = self._run('excluded')
        recoverable = self._run('recoverable')
        self.assertEqual(1, registration.recover_interrupted_runs(excluded_source_ids=[excluded['id']]))
        self.assertEqual('running', recovery_run_facts(excluded['id'])['status'])
        self.assertEqual('interrupted', recovery_run_facts(recoverable['id'])['status'])
