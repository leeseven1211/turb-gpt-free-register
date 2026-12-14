"""Registration event projection scope, historical ownership and replay consistency."""
from __future__ import annotations
from tests.storage_support import internal_projection_commands as projection_commands

from copy import deepcopy
from datetime import datetime, timezone
import uuid


from core.storage import registration
from core.storage.operations import projection, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_account_facts as account_fixture
from tests.storage_support import operations_projection_records as projection_records
from tests.storage_support import operations_projection_events as projection_fixture

FIXED_TIME = datetime(2026, 10, 15, 12, tzinfo=timezone.utc)


class RegistrationProjectionBatchingTests(PostgresTestCase):
    def setUp(self):
        account_fixture.initialize_records()
        registration.reset_ready()
        registration.init()
        store.reset_ready()
        store.init()

    def task(self, fixture, *, task_type='registration'):
        token = uuid.uuid4().hex
        return projection_records.create_projection_task(dict(task_uuid=token, source_system='projection_test',
            source_id=token, batch_id=fixture['batch'], attempt_id=fixture['attempt'],
            task_type=task_type, target_type='synthetic', requested_action=task_type, status='failed'))

    def make_run(self, fixture, *, historical=True, task_id=None):
        token = uuid.uuid4().hex
        return projection_records.create_projection_run(dict(run_uuid=token, task_id=task_id or fixture['task'],
            run_no=1 if historical else 2,
            source_system='registration_jobs' if historical else 'projection_test_latest',
            source_id=str(fixture['job']) if historical else token, batch_id=fixture['batch'], status='failed'))

    def fixture(self, *, historical=True, task=True):
        token = uuid.uuid4().hex
        batch = projection_records.create_projection_batch(dict(batch_uuid=token, source_system='registration_batches',
            source_id=token, batch_type='registration', title='synthetic', status='failed'))
        job = projection_records.create_source_job(dict(job_uuid=token, email=f'{token}@example.test',
            created_at=FIXED_TIME, updated_at=FIXED_TIME, status='failed', batch_id=token, data={}))
        attempt = projection_records.create_source_attempt(dict(attempt_uuid=token, root_job_id=job,
            source_root_job_id=job, email_snapshot=f'{token}@example.test', checkpoint='created'))
        projection_records.bind_job_attempt(job, attempt)
        result = dict(batch=batch, job=job, attempt=attempt)
        if task:
            result['task'] = self.task(result)
            if historical:
                result['old_run'] = self.make_run(result)
            result['new_run'] = self.make_run(result, historical=False)
            projection_records.select_current_run(result["task"], result["new_run"])
        return result

    def event(self, fixture, *, job=True, detail=None, message='synthetic event'):
        token = uuid.uuid4().hex
        projection_records.create_source_event(dict(event_uuid=token, attempt_id=fixture['attempt'],
            job_id=fixture['job'] if job else None, created_at=FIXED_TIME, checkpoint='created',
            event_type='synthetic.checkpoint', message=message, detail=detail or {'ordinal': 1}))
        return token

    def events(self, *, xmin=False):
        return projection_records.projected_events(xmin=xmin)

    def source_facts(self):
        return projection_records.registration_source_snapshot()

    def project(self, batch):
        return projection_fixture.project_events(batch)

    def test_batch_scope_task_preference_and_historical_or_unknown_run_ownership(self):
        first, second = self.fixture(), self.fixture()
        preferred = self.task(first)
        self.task(first, task_type='plan_check')  # Newer non-registration task cannot win.
        old, unknown = self.event(first), self.event(first, job=False)
        unrelated = self.event(second)
        source = self.source_facts()
        self.assertEqual(2, self.project(first['batch']))
        result = {row['source_id']: row for row in self.events()}
        self.assertEqual({old, unknown}, set(result))
        self.assertEqual(preferred, result[old]['task_id'])
        self.assertEqual(first['old_run'], result[old]['run_id'])
        self.assertNotEqual(first['new_run'], result[old]['run_id'])
        self.assertIsNone(result[unknown]['run_id'])
        before = deepcopy(result)
        self.assertEqual(1, self.project(second['batch']))
        result = {row['source_id']: row for row in self.events()}
        self.assertEqual({old, unknown, unrelated}, set(result))
        self.assertEqual(before, {key: result[key] for key in before})
        self.assertEqual(source, self.source_facts())

    def test_missing_task_is_skipped_then_late_task_and_run_are_projected_on_replay(self):
        fixture = self.fixture(task=False)
        token = self.event(fixture)
        source = self.source_facts()
        self.assertEqual(0, self.project(fixture['batch']))
        self.assertEqual([], self.events())
        fixture['task'] = self.task(fixture, task_type='plan_check')
        self.assertEqual(1, self.project(fixture['batch']))
        self.assertIsNone(self.events()[0]['run_id'])
        historical = self.make_run(fixture)
        self.assertEqual(1, self.project(fixture['batch']))
        self.assertEqual((token, historical), (self.events()[0]['source_id'], self.events()[0]['run_id']))
        self.assertEqual(source, self.source_facts())

    def test_more_than_one_mapping_chunk_keeps_every_task_and_run(self):
        fixture = self.fixture(task=False)
        prefix = uuid.uuid4().hex
        expected = projection_fixture.create_mapping_chunk(fixture, prefix, FIXED_TIME)
        source_before = self.source_facts()
        self.assertEqual(1001, self.project(fixture['batch']))
        self.assertEqual(expected, {row['source_id']: (row['task_id'], row['run_id']) for row in self.events()})
        self.assertEqual(source_before, self.source_facts())

    def test_unchanged_replay_keeps_xmin_and_count_while_changed_source_updates(self):
        fixture = self.fixture()
        token = self.event(fixture)
        source = self.source_facts()
        self.assertEqual(1, self.project(fixture['batch']))
        original = self.events(xmin=True)
        self.assertEqual(1, self.project(fixture['batch']))
        self.assertEqual(original, self.events(xmin=True))
        self.assertEqual(source, self.source_facts())
        projection_records.correct_source_event(token)
        self.assertEqual(1, self.project(fixture['batch']))
        changed = self.events(xmin=True)[0]
        self.assertEqual('corrected message', changed['message'])
        self.assertEqual(2, changed['detail']['ordinal'])
        self.assertNotEqual(original[0]['xmin'], changed['xmin'])
        self.assertEqual(original[0]['id'], changed['id'])
        self.assertEqual(original[0]['event_uuid'], changed['event_uuid'])

    def test_legacy_duplicate_source_order_keeps_last_write_and_processed_count(self):
        fixture = self.fixture()
        self.event(fixture)
        source = self.source_facts()

        self.assertEqual(2, projection_fixture.project_duplicate_events(fixture['batch']))
        self.assertEqual(1, len(self.events()))
        self.assertEqual('last source version', self.events()[0]['message'])
        self.assertEqual(source, self.source_facts())

    def test_late_run_enqueued_during_mapping_is_repaired_by_dirty_queue_replay(self):
        fixture = self.fixture(historical=False)
        related = self.event(fixture)
        unknown = self.event(fixture, job=False)
        projection.enqueue_batch_projection(fixture['batch'])
        claimed = projection.claim_projection(worker_id='projection-test')
        self.assertEqual(fixture['batch'], claimed['batch_id'])
        late = {}

        def add_late_run():
            late['run'] = self.make_run(fixture)
            projection.enqueue_batch_projection(fixture['batch'], reason='late-run')

        self.assertEqual(2, projection_fixture.project_with_late_run(fixture['batch'], add_late_run))
        self.assertTrue(late)
        first = {row['source_id']: row for row in self.events()}
        self.assertIsNone(first[related]['run_id'])
        self.assertIsNone(first[unknown]['run_id'])
        completed = projection_commands.complete_projection(fixture['batch'], claimed['id'])
        self.assertEqual('queued', completed['status'])
        projection.run_projection_once(worker_id='projection-test-replay')
        result = {row['source_id']: row for row in self.events()}
        self.assertEqual(late['run'], result[related]['run_id'])
        self.assertIsNone(result[unknown]['run_id'])
        self.assertEqual(first[related]['id'], result[related]['id'])
