"""注册事实迁移须实际经过 ORM，且保持结果、查询次数和外层事务。"""
from core.storage import registration
from tests.support_pg import PostgresTestCase
from tests.storage_support import orm_registration as support


class RegistrationOrmTests(PostgresTestCase):
    def setUp(self):
        support.initialize()

    def test_attempt_read_is_mapped_and_hides_private_context(self):
        attempt = registration.create_attempt('synthetic@invalid.example')
        support.set_private(attempt['id'])
        with support.mapped_operations() as observed, support.query_count() as queries:
            loaded = registration.get_attempt(attempt['id'])
        self.assertIn('registration_attempts', observed['select'])
        self.assertEqual(queries.count, 1)
        self.assertTrue(loaded['data']['has_password'])
        self.assertNotIn('private_context', loaded)
        self.assertNotIn('synthetic-private', str(loaded))

    def test_run_and_event_crud_are_mapped_and_keep_active_run(self):
        attempt = registration.create_attempt('run@invalid.example')
        with support.mapped_operations() as observed:
            run = registration.start_run(attempt['id'])
            repeated = registration.start_run(attempt['id'])
            registration.advance_checkpoint(attempt['id'], 'email_claimed', run_id=run['id'])
            registration.finish_run(run['id'], status='failed', error_code='synthetic')
            self.assertEqual(registration.get_run(run['id'])['status'], 'failed')
            self.assertEqual(len(registration.events(attempt['id'])), 1)
        self.assertEqual(run['id'], repeated['id'])
        self.assertIn('registration_runs', observed['write'])
        self.assertIn('registration_events', observed['write'])
        self.assertIn('registration_attempts', observed['write'])

    def test_shared_transaction_rolls_back_orm_and_legacy_link(self):
        support.rollback_attempt_link(self, support.create_job())

    def test_run_reads_and_writes_keep_fixed_statement_count(self):
        attempt = registration.create_attempt('count@invalid.example')
        with support.query_count() as queries:
            run = registration.start_run(attempt['id'], historical=True)
        self.assertEqual(queries.count, 4)
        with support.query_count() as queries:
            registration.get_run(run['id'])
            registration.list_runs(attempt['id'])
            registration.events(attempt['id'])
        self.assertEqual(queries.count, 3)
        support.assert_legacy_attempt_mapping(self)

    def test_retry_candidates_exclude_children_and_exhausted_attempts(self):
        from core.storage.registration import dispatch_reads
        allowed = support.seed_retry_candidates()
        with support.mapped_operations() as observed, support.query_count() as queries:
            candidates = dispatch_reads.auto_retry_candidates(3, scan_limit=20)
        self.assertEqual([row['id'] for row in candidates], [allowed])
        self.assertEqual(candidates[0]['retry_attempt'], 1)
        self.assertEqual(queries.count, 1)
        self.assertIn('registration_jobs', observed['select'])

    def test_active_sources_keep_missing_legacy_type_and_exclude_codex(self):
        with support.mapped_operations() as observed:
            account_ids, emails = support.active_registration_sources()
        self.assertEqual(account_ids, {101})
        self.assertEqual(emails, {'legacy@invalid.example'})
        self.assertIn('registration_jobs', observed['select'])
