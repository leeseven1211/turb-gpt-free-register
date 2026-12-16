"""注册事实详情中 JSON 布尔值和数值的更正不能相互抵消。"""

from tests.storage_support import operations_projection_events as events
from tests.storage_support import projection_event_writer_facts as facts
from tests.storage_support import projection_replay_fencing as sources
from tests.support_pg import PostgresTestCase


class ProjectionEventWriterJsonTypeTests(PostgresTestCase):
    def setUp(self):
        sources.initialize()

    def test_equal_integer_and_float_skip_writes_on_every_replay(self):
        item = sources.fixture()
        facts.change_detail(item, {'steps': [{'value': 1}]})
        events.project_fact_ids([item.fact])
        original = facts.snapshot()
        facts.change_detail(item, {'steps': [{'value': 1.0}]})
        with events.observe_fact_projection() as replay:
            for _ in range(2):
                self.assertEqual({item.fact}, events.project_fact_ids([item.fact]))
        self.assertEqual(original, facts.snapshot())
        self.assertEqual(0, replay['writes'])

    def test_json_boolean_and_number_correction_updates_only_target_event(self):
        item = sources.fixture()
        neighbor = facts.add_neighbor(item)
        facts.change_detail(item, {'steps': [{'value': 0}]})
        ids = [item.fact, neighbor]
        events.project_fact_ids(ids)
        before = facts.snapshot()
        self.assertIs(type(before[item.token]['detail']['steps'][0]['value']), int)
        facts.change_detail(item, {'steps': [{'value': False}]})
        with events.observe_fact_projection() as correction:
            events.project_fact_ids(ids)
        changed = facts.snapshot()
        self.assertIs(changed[item.token]['detail']['steps'][0]['value'], False)
        self.assertEqual(1, correction['writes'])
        self.assertNotEqual(before[item.token]['xmin'], changed[item.token]['xmin'])
        self.assertEqual(before['unchanged-neighbor'], changed['unchanged-neighbor'])
        with events.observe_fact_projection() as replay:
            events.project_fact_ids(ids)
        self.assertEqual(0, replay['writes'])
        self.assertEqual(changed, facts.snapshot())
