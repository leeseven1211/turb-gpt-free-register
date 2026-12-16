"""升级旧事实、迟到映射及新旧消费者竞争的持久投影回归。"""
from concurrent.futures import ThreadPoolExecutor

from tests.storage_support import projection_replay_fencing as facts
from tests.support_pg import PostgresTestCase


class ProjectionReplayFencingTests(PostgresTestCase):
    def setUp(self):
        facts.initialize()

    def test_first_v3_batch_reconciles_legacy_facts_before_setting_marker(self):
        item = facts.fixture()
        self.assertEqual([], facts.pending())
        facts.upgrade_from_v2()
        self.assertEqual('succeeded', facts.consume_batch(item)['status'])
        self.assertEqual(item.run, facts.projected(item)['run_id'])
        self.assertTrue(facts.marker(item))
        self.assertEqual([], facts.pending())
        before = facts.projected(item)
        with facts.forbid_full_reconcile():
            self.assertEqual('succeeded', facts.consume_batch(item)['status'])
        self.assertEqual(before, facts.projected(item))

    def test_unmapped_legacy_facts_keep_pending_until_task_and_run_arrive(self):
        missing_task, missing_run = facts.fixture(task=False), facts.fixture(run=False)
        facts.upgrade_from_v2()
        for item in (missing_task, missing_run):
            self.assertEqual('succeeded', facts.consume_batch(item)['status'])
        self.assertIsNone(facts.projected(missing_task))
        before = facts.projected(missing_run)
        self.assertIsNone(before['run_id'])
        self.assertEqual({missing_task.fact, missing_run.fact},
                         {row['source_id'] for row in facts.pending() if row['kind'] == 'fact'})
        missing_task.add_task()
        for item in (missing_task, missing_run):
            item.add_run()
        facts.make_available()
        self.assertEqual(2, facts.replay_once())
        self.assertEqual([], facts.pending())
        for item in (missing_task, missing_run):
            self.assertEqual(item.run, facts.projected(item)['run_id'])
        self.assertEqual(before['id'], facts.projected(missing_run)['id'])
        self.assertEqual(0, facts.replay_once())

    def test_expired_fact_consumer_rolls_back_after_replacement_settles(self):
        item = facts.fixture(run=False)
        race = facts.ExpiredConsumer(item)
        with ThreadPoolExecutor(1) as pool, race.observing():
            stale = pool.submit(race.old_consumer)
            try:
                self.assertTrue(race.waiting.wait(8))
                item.add_run()
                replacement, done = race.replacement()
                self.assertGreater(replacement[0]['generation'], race.old[0]['generation'])
                self.assertEqual({race.pending_id}, done)
                before = facts.projected(item)
                self.assertEqual(item.run, before['run_id'])
            finally:
                race.resume.set()
            self.assertEqual(set(), stale.result(timeout=8))
        self.assertEqual(before, facts.projected(item))
        self.assertEqual([], facts.pending())

    def test_full_and_incremental_fact_writers_serialize_before_reading_mapping(self):
        item = facts.fixture(run=False)
        race = facts.FactLockRace(item)
        with ThreadPoolExecutor(2) as pool, race.observing():
            full = pool.submit(race.full)
            incremental = None
            try:
                self.assertTrue(race.waiting.wait(8))
                item.add_run()
                incremental = pool.submit(race.incremental)
                self.assertTrue(race.blocked_by_fact_owner(), '增量必须等全量释放来源事实锁后重读映射')
            finally:
                race.resume.set()
            self.assertEqual(1, full.result(timeout=8))
            self.assertEqual({item.fact}, incremental.result(timeout=8))
        self.assertEqual(item.run, facts.projected(item)['run_id'])
        facts.make_available()
        facts.replay_once()
        self.assertEqual([], facts.pending())
