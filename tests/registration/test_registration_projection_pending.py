"""待办与事实原子写入、跨连接认领和旧代次隔离。"""

from unittest.mock import patch

from core.storage import registration
from tests.storage_support import registration_pending_queue as queue
from tests.support_pg import PostgresTestCase


class RegistrationProjectionPendingTests(PostgresTestCase):
    def setUp(self):
        registration.reset_ready()
        registration.init()

    def assert_v3(self):
        versions, indexes = queue.schema_state()
        self.assertEqual({2, 3}, versions)
        self.assertTrue({'registration_events_job_id_idx', 'registration_events_run_id_idx',
                         'registration_projection_pending_due_idx'} <= indexes)

    def test_v2_upgrades_without_replaying_legacy_updates(self):
        self.assert_v3()
        queue.as_v2()
        registration.reset_ready()
        with patch.object(registration, '_migrate_legacy_checkpoints', side_effect=AssertionError('重复迁移')):
            registration.init()
        self.assert_v3()

    def test_ack_keeps_newer_job_versions_and_other_sources(self):
        self.assert_v3()
        ids, jobs = queue.enqueue_sources()
        self.assertEqual([ids[2], ids[2]+3], [item['id'] for item in jobs])
        self.assertEqual([{}, {'metadata': True}], [item['payload'] for item in jobs])
        rows = queue.pending()
        self.assertEqual(['job', 'job', 'account', 'legacy_task', 'job'], [row['kind'] for row in rows])
        self.assertEqual({}, rows[2]['payload'])
        for item in rows:
            self.assertEqual(5, (item['available_at'] - item['created_at']).total_seconds())

    def test_stale_claim_skips_locks_fences_old_settle_and_retries(self):
        self.assert_v3()
        first, second = queue.enqueue_facts(2)
        with queue.hold(first):
            batch = queue.claim(limit=1)
            self.assertEqual([second], [row['id'] for row in batch])
        old = queue.claim()
        self.assertEqual([first], [row['id'] for row in old])
        self.assertEqual([], queue.claim())
        queue.expire(first)
        replacement = queue.claim()
        self.assertGreater(replacement[0]['generation'], old[0]['generation'])
        queue.settle(old, {first})
        self.assertEqual([first, second], [row['id'] for row in queue.pending()])
        queue.settle(replacement + batch, {first})
        failed, = queue.pending()
        self.assertEqual(second, failed['id'])
        self.assertIsNone(failed['leased_until'])
        self.assertGreater(failed['available_at'], failed['created_at'])
        self.assertEqual([], queue.claim())

    def test_only_new_owned_facts_are_queued(self):
        linked = registration.create_attempt('linked@example.test', root_job_id=72)
        separate = registration.create_attempt('separate@example.test')
        for _ in range(2):
            registration.advance_checkpoint(linked['id'], 'created', event_uuid='root')
        registration.advance_checkpoint(separate['id'], 'created', event_uuid='standalone')
        registration.advance_checkpoint(separate['id'], 'created', job_id=71, event_uuid='direct')
        self.assert_v3()
        rows = queue.claim()
        expected = {registration.events(linked['id'])[0]['id'], registration.events(separate['id'])[1]['id']}
        self.assertEqual(expected, {row['source_id'] for row in rows})
        self.assertTrue(all(row['kind'] == 'fact' and not row['payload'] for row in rows))

    def test_ordered_steps_survive_rollover_without_secrets_or_history(self):
        steps = [
            {'stage': 'email', 'transition': {
                'transition_id': str(i), 'event_time_known': False, 'detail': 'otp: 123456',
                'token': 'secret', 'transitions': [{'unused': 1}],
            }}
            for i in range(150)
        ]
        full, single = queue.append_job_steps(steps)
        stored = full['payload']['transitions']
        self.assertEqual([str(i) for i in range(150)], [item['transition']['transition_id'] for item in stored])
        self.assertEqual(single['payload'], stored[0])
        self.assertEqual({'transition_id', 'event_time_known', 'detail'}, set(stored[0]['transition']))
        self.assertNotIn('123456', stored[0]['transition']['detail'])

    def test_failed_enqueue_rolls_back_event_and_checkpoint(self):
        from psycopg.errors import CheckViolation

        attempt = registration.create_attempt('rollback@example.test', root_job_id=12)
        with queue.fail_next_enqueue(), self.assertRaises(CheckViolation):
            registration.advance_checkpoint(attempt['id'], 'auth_started', job_id=12)
        self.assertEqual([], registration.events(attempt['id']))
        self.assertEqual('created', registration.get_attempt(attempt['id'])['checkpoint'])

    def test_ownership_fails_closed_on_lock_expiry_and_replacement(self):
        from psycopg.errors import LockNotAvailable

        first, second = queue.enqueue_facts(2)
        original = queue.claim()
        self.assertTrue(queue.owns(original))
        with queue.hold(first), self.assertRaises(LockNotAvailable):
            queue.owns(original)
        queue.expire(first)
        self.assertFalse(queue.owns(original))
        replacement = queue.claim()
        self.assertFalse(queue.owns(original))
        self.assertTrue(queue.owns(replacement))
        queue.settle(replacement, {first})
        self.assertFalse(queue.owns(replacement))

    def test_status_omits_payloads_and_counts_only_live_leases(self):
        queue.enqueue_facts(2)
        first, second = queue.claim()
        queue.settle([first], set())
        self.assertEqual({
            'total': 2, 'oldest_created_at': first['created_at'].isoformat(),
            'claimed': 1, 'retrying': 1,
        }, queue.status())

    def test_same_uuid_target_change_queues_latest_owned_job_without_another_event(self):
        from tests.storage_support import record_fixtures

        source = {'status': 'running', 'job_type': 'registration', 'email': 'root@example.test'}
        root = record_fixtures.create_registration_job(dict(source, job_uuid='root'))
        attempt = registration.create_attempt(source['email'], root_job_id=root)
        first_run = registration.start_run(attempt['id'], job_id=root, initial_status='failed')
        child = record_fixtures.create_registration_job(dict(source, job_uuid='child', root_job_id=root))
        registration.start_run(attempt['id'], job_id=child)
        registration.advance_checkpoint(attempt['id'], 'created', event_uuid='same', run_id=first_run['id'])
        for _ in range(2):
            registration.advance_checkpoint(attempt['id'], 'created', event_uuid='same', run_id=first_run['id'],
                                            target_status='request_unknown')
        self.assertEqual(1, len(registration.events(attempt['id'])))
        rows = queue.pending()
        self.assertEqual([('fact', registration.events(attempt['id'])[0]['id']), ('job', child)],
                         [(row['kind'], row['source_id']) for row in rows])
        self.assertTrue(all(row['payload'] == {} for row in rows))
