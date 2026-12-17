"""检查点推进只在同归属、同代、纯检查点变化时使用局部投影。"""
from core.storage import registration
from core.storage.operations import projection, store
from tests.storage_support import operations_account_facts, orm_registration, record_fixtures
from tests.storage_support import registration_pending_queue as queue, registration_stable_sync as stable
from tests.storage_support.checkpoint_projection_delta import observe_writes
from tests.support_pg import PostgresTestCase


class CheckpointProjectionDeltaTests(PostgresTestCase):
    def setUp(self):
        operations_account_facts.initialize_records()
        registration.reset_ready()
        registration.init()
        store.reset_ready()
        store.init()

    def running(self, *, prime=True):
        job, = stable.create_jobs(1)
        attempt = registration.get_attempt_by_job(job)
        run = registration.start_run(attempt['id'], job_id=job, execution_id='current', initial_status='running')
        stable.prepare(job, status='running', execution_id='current')
        projection.sync_registration_job(job)
        self.owner = dict(job_id=job, run_id=run['id'], execution_id='current')
        self.attempt = attempt['id']
        if prime:
            registration.advance_checkpoint(self.attempt, 'created', **self.owner)
        return job

    def pending_jobs(self):
        return [(r['source_id'], r['payload']) for r in queue.pending() if r['kind'] == 'job']

    def test_checkpoint_only_updates_once_without_requesting_batch_refresh(self):
        job = self.running()
        orm_registration.set_private(self.attempt)
        before = stable.requests()
        with observe_writes() as writes:
            advanced = registration.advance_checkpoint(self.attempt, 'auth_started', **self.owner)
        self.assertEqual(['lock', 'returning', 'owner'], writes)
        self.assertEqual(registration.get_attempt(self.attempt), advanced)
        self.assertNotIn('private_context', advanced)
        self.assertTrue(advanced['data']['has_password'])
        self.assertEqual([(job, {'metadata': True})], self.pending_jobs())
        with stable.observe_sync() as counter:
            projection.sync_registration_job(job)
        self.assertEqual(dict(transactions=1, rollbacks=0, queues=[]), counter)
        self.assertEqual(before, stable.requests())
        self.assertEqual([], self.pending_jobs())
        self.assertEqual(['fact', 'fact'], [row['kind'] for row in queue.pending()])
        self.assertEqual(advanced, registration.get_attempt(self.attempt))

    def test_duplicate_and_older_checkpoints_skip_owner_lookup_and_keep_history(self):
        self.running()
        registration.advance_checkpoint(self.attempt, 'auth_started', **self.owner)
        with observe_writes() as writes:
            registration.advance_checkpoint(self.attempt, 'auth_started', **self.owner)
            older = registration.advance_checkpoint(self.attempt, 'email_claimed', **self.owner)
        self.assertEqual(['lock', 'returning'] * 2, writes)
        self.assertEqual(registration.get_attempt(self.attempt), older)
        self.assertEqual('auth_started', older['checkpoint'])
        self.assertEqual(1, len(self.pending_jobs()))
        self.assertEqual(3, len(registration.events(self.attempt)))

    def test_state_changes_and_uncertainty_keep_full_sync(self):
        job = self.running()
        registration.advance_checkpoint(self.attempt, 'password_request_started',
                                        target_status='attention_required', **self.owner)
        with observe_writes() as writes:
            unknown = registration.mark_request_unknown(self.attempt, target='identity', **self.owner)
        self.assertEqual(['lock', 'returning', 'owner'], writes)
        self.assertEqual(registration.get_attempt(self.attempt), unknown)
        self.assertNotIn('private_context', unknown)
        registration.advance_checkpoint(self.attempt, 'password_confirmed',
                                        remote_identity_state='confirmed', **self.owner)
        registration.advance_checkpoint(self.attempt, 'failed', **self.owner)
        self.assertEqual([(job, {})] * 4, self.pending_jobs())

    def test_new_missing_or_mismatched_execution_keeps_full_sync(self):
        job = self.running(prime=False)
        registration.advance_checkpoint(self.attempt, 'email_claimed', **self.owner)
        registration.advance_checkpoint(self.attempt, 'auth_started', **dict(self.owner, execution_id=None))
        registration.advance_checkpoint(self.attempt, 'password_request_started', **dict(self.owner, run_id=None))
        stable.prepare(job, execution_id='replaced')
        registration.advance_checkpoint(self.attempt, 'password_confirmed', **self.owner)
        self.assertEqual([(job, {})] * 5, self.pending_jobs())

    def test_late_event_targets_newer_job_with_full_sync(self):
        job = self.running()
        child = record_fixtures.create_registration_job({
            'job_uuid': 'child', 'status': 'running', 'job_type': 'registration', 'root_job_id': job,
            'attempt_id': self.attempt, 'execution_id': 'current',
        })
        registration.advance_checkpoint(self.attempt, 'auth_started', **self.owner)
        self.assertEqual([(child, {})], self.pending_jobs())
