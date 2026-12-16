"""注册事实投影范围、历史归属、增量确认和组内回滚。"""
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

    def fixture(self, *, historical=True, task=True, source_only=False):
        token = uuid.uuid4().hex
        batch = projection_records.create_projection_batch(dict(batch_uuid=token, source_system='registration_batches',
            source_id=token, batch_type='registration', title='synthetic', status='failed'))
        job = projection_records.create_source_job(dict(job_uuid=token, email=f'{token}@example.test',
            created_at=FIXED_TIME, updated_at=FIXED_TIME, status='failed', batch_id=token, data={}))
        attempt = projection_records.create_source_attempt(dict(attempt_uuid=token, root_job_id=None if source_only else job,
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

    def event(self, fixture, *, job=True, run=None, detail=None, message='synthetic event'):
        token = uuid.uuid4().hex
        projection_records.create_source_event(dict(event_uuid=token, attempt_id=fixture['attempt'],
            job_id=fixture['job'] if job else None, run_id=run, created_at=FIXED_TIME, checkpoint='created',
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
        with projection_fixture.observe_fact_projection() as first:
            self.assertEqual(1001, self.project(fixture['batch']))
        self.assertEqual((1, 2, 2), (first['source_reads'], first['reads'], first['writes']))
        self.assertEqual(expected, {row['source_id']: (row['task_id'], row['run_id']) for row in self.events()})
        with projection_fixture.observe_fact_projection() as replay:
            self.assertEqual(1001, self.project(fixture['batch']))
        self.assertEqual((1, 2, 0), (replay['source_reads'], replay['reads'], replay['writes']))
        self.assertEqual(source_before, self.source_facts())

    def test_second_chunk_failure_rolls_back_first_chunk(self):
        fixture = self.fixture(task=False)
        projection_fixture.create_mapping_chunk(fixture, uuid.uuid4().hex, FIXED_TIME)
        with projection_fixture.observe_fact_projection(fail_write=2):
            with self.assertRaisesRegex(RuntimeError, "注入注册事实分块写入失败"):
                self.project(fixture['batch'])
        self.assertEqual([], self.events())

    def test_batch_candidates_match_legacy_priority_across_batches_and_missing_jobs(self):
        root, other = self.fixture(source_only=True), self.fixture()
        run = projection_records.create_source_run(dict(
            run_uuid=uuid.uuid4().hex, attempt_id=other['attempt'], job_id=other['job'], run_no=1, status='failed'))
        unbatched = projection_records.create_source_job(dict(
            job_uuid=uuid.uuid4().hex, created_at=FIXED_TIME, updated_at=FIXED_TIME, status='failed', data={}))
        preferred = self.event(root, run=run)
        missing = self.event(dict(root, job=-1), run=run)
        no_batch = self.event(dict(root, job=unbatched), run=run)
        no_job = self.event(root, job=False)
        direct = self.event(dict(root, job=other['job']))
        run_only = self.event(root, job=False, run=run)
        both = self.event(other, run=run)
        before = self.source_facts()
        for fixture, expected in ((root, [preferred, missing, no_batch, no_job]), (other, [direct, run_only, both])):
            batch = fixture['batch']
            self.assertEqual(expected, projection_fixture.legacy_batch_facts(batch))
            self.assertEqual(len(expected), self.project(batch))
            inserted = sorted(self.events(), key=lambda row: row['id'])[-len(expected):]
            self.assertEqual(expected, [row['source_id'] for row in inserted])
        events = {row['source_id']: row for row in self.events()}
        self.assertEqual(root['old_run'], events[preferred]['run_id'])
        for key in (missing, no_batch, no_job):
            self.assertIsNone(events[key]['run_id'])
        for key in (direct, run_only, both):
            self.assertEqual(other['old_run'], events[key]['run_id'])
        self.assertEqual(before, self.source_facts())

    def test_only_requested_facts_are_read_and_ready_ids_can_be_acknowledged(self):
        linked, no_run, no_task = self.fixture(), self.fixture(historical=False), self.fixture(task=False)
        run = projection_records.create_source_run(dict(
            run_uuid=uuid.uuid4().hex, attempt_id=linked['attempt'], job_id=linked['job'], run_no=1, status='failed'))
        direct = self.event(linked)
        run_only = self.event(linked, run=run, job=False)
        unknown = self.event(linked, job=False)
        waiting = self.event(no_run)
        missing = self.event(no_task)
        self.event(linked)
        ids = {row['event_uuid']: row['id'] for row in self.source_facts()['registration_events']}
        requested = [ids[key] for key in (missing, waiting, unknown, run_only, direct, direct)] + [-1]
        with projection_fixture.observe_fact_projection() as empty:
            self.assertEqual(set(), projection_fixture.project_fact_ids([]))
        self.assertFalse(empty)
        with projection_fixture.observe_fact_projection() as first:
            done = projection_fixture.project_fact_ids(requested)
        self.assertEqual({ids[key] for key in (direct, run_only, unknown)} | {-1}, done)
        self.assertEqual((1, 1, 1), (first['source_reads'], first['reads'], first['writes']))
        rows = sorted(self.events(xmin=True), key=lambda row: row['id'])
        self.assertEqual([direct, run_only, unknown, waiting], [row['source_id'] for row in rows])
        self.assertEqual([linked['old_run'], linked['old_run'], None, None], [row['run_id'] for row in rows])
        with projection_fixture.observe_fact_projection() as replay:
            self.assertEqual(done, projection_fixture.project_fact_ids(requested))
        self.assertEqual(0, replay['writes'])
        self.assertEqual(rows, sorted(self.events(xmin=True), key=lambda row: row['id']))
        late_run = self.make_run(no_run)
        no_task['task'] = self.task(no_task)
        late_task_run = self.make_run(no_task)
        self.assertEqual({ids[waiting], ids[missing]}, projection_fixture.project_fact_ids([ids[missing], ids[waiting]]))
        after = sorted(self.events(xmin=True), key=lambda row: row['id'])
        self.assertEqual(rows[:3], after[:3])
        self.assertEqual(rows[3]['id'], after[3]['id'])
        self.assertEqual([late_run, late_task_run], [row['run_id'] for row in after[3:]])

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
        completed = projection_commands.complete_projection(claimed)
        self.assertEqual('queued', completed['status'])
        projection.run_projection_once(worker_id='projection-test-replay')
        result = {row['source_id']: row for row in self.events()}
        self.assertEqual(late['run'], result[related]['run_id'])
        self.assertIsNone(result[unknown]['run_id'])
        self.assertEqual(first[related]['id'], result[related]['id'])

    def test_fact_target_jobs_follow_source_run_and_root_without_moving_history(self):
        root, other = self.fixture(), self.fixture()
        run = projection_records.create_source_run(dict(
            run_uuid=uuid.uuid4().hex, attempt_id=other['attempt'], job_id=other['job'], run_no=1, status='failed'))
        child = projection_records.create_source_job(dict(
            job_uuid=uuid.uuid4().hex, created_at=FIXED_TIME, updated_at=FIXED_TIME, status='running',
            attempt_id=root['attempt'], root_job_id=root['job'], data={}))
        # 错误的跨 Attempt 关联不能把当前链导向无关任务。
        projection_records.create_source_job(dict(
            job_uuid=uuid.uuid4().hex, created_at=FIXED_TIME, updated_at=FIXED_TIME, status='running',
            attempt_id=other['attempt'], root_job_id=root['job'], data={}))
        direct, inherited = self.event(root), self.event(root, job=False)
        via_run = self.event(other, job=False, run=run)
        ids = {row['event_uuid']: row['id'] for row in self.source_facts()['registration_events']}
        self.assertEqual([child], projection_fixture.fact_jobs([ids[direct], ids[inherited]]))
        self.assertEqual([other['job']], projection_fixture.fact_jobs([ids[via_run]]))
        self.assertEqual([], projection_fixture.fact_jobs([-1]))
        self.assertEqual(set(ids.values()), projection_fixture.project_fact_ids(list(ids.values())))
        projected = {row['source_id']: row['run_id'] for row in self.events()}
        self.assertEqual({direct: root['old_run'], inherited: None, via_run: other['old_run']}, projected)

    def test_cleaned_fact_acknowledges_pending_without_deleting_projected_history(self):
        from tests.storage_support import registration_live_projection as replay

        fixture = self.fixture()
        token = self.event(fixture)
        self.assertEqual(1, self.project(fixture['batch']))
        history = self.events(xmin=True)
        pending = projection_fixture.delete_source_fact_with_pending(token)
        self.assertEqual([pending], [item['id'] for item in replay.pending_rows()])
        self.assertEqual(1, replay.replay_once())
        self.assertEqual([], replay.pending_rows())
        self.assertEqual(history, self.events(xmin=True))
        self.assertEqual(0, replay.replay_once())
