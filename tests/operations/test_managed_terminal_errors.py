"""业务阶段存在时也可集合结算，旧线路选择与错误证据逐项保持。"""
from tests.operations import test_managed_terminal_write as fixture
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support.managed_terminal_errors import compare_cases


def event(name, *, route=None, kind='stage.failed', stage='plan_check', at=None, **detail):
    if route is not None:
        detail['route_attempt_no'] = route
    result = {'name': name, 'type': kind, 'stage': stage, 'detail': detail}
    if at is not None:
        result['at'] = at
    return result


class ManagedTerminalErrorsTests(RecoveryPostgresFixture):
    prepare = fixture.ManagedTerminalWriteTests.prepare

    def compare(self, cases, *, queries=1):
        report = compare_cases(self.prepare(len(cases)), cases, self.domain)
        self.assertEqual(queries, report['queries'])
        for row in report['comparisons']:
            self.assertEqual(row['original'], row['candidate'])
            self.assertEqual(row['old_fields'], row['new_fields'])
        return report['comparisons']

    def test_eight_accounts_match_original_route_stage_scope_and_event_order(self):
        cases = [
            {'run': {'progress_steps': {'plan_check': {}, 'refresh_token': {}, 'queued': {}},
                     'progress_stage': 'complete'},
             'events': [event('own-failure', evidence='explicit'), event('ignored', stage='not-declared'),
                        event('other-stage', stage='refresh_token', evidence='inferred')]},
            {'run': {'selected_route_attempt_no': 2, 'route_attempt_no': 3,
                     'data': {'selected_route_attempt_no': 4, 'route_attempt_no': 5}},
             'events': [event('selected', route=2), event('other', route=5)]},
            {'events': [event('two', route=2), event('three', route=3),
                        event('max-from-unknown-stage', route=3, kind='custom', stage='not-declared'),
                        event('diagnostic-excluded', route=9, kind='diagnostic.observation')]},
            {'run': {'data': {'selected_route_attempt_no': 2}},
             'events': [event('selected', route=' +0002 '), event('zero', route='+0', job_level=True),
                        event('decimal', route='2.0'), event('negative', route='-2'),
                        event('nineteen', route='9999999999999999999'),
                        event('twenty', route='99999999999999999999')]},
            {'run': {'data': {'selected_route_attempt_no': 2},
                     'progress_steps': {'plan_check': {}, 'boolean': {}, 'string': {}, 'wrong': {}}},
             'events': [event('selected', route=2), event('boolean', stage='boolean', job_level=True),
                        event('string-excluded', stage='string', job_level='true'),
                        event('wrong-excluded', stage='wrong', route=1, job_level=True)]},
            {'run': {'data': {'selected_route_attempt_no': 2},
                     'progress_steps': {'empty': {}, 'spaces': {}, 'upper': {}, 'null': {}}},
             'events': [event('empty-fallback', stage='empty', scope='', route_scope='job'),
                        event('spaces-excluded', stage='spaces', scope='  ', route_scope='job'),
                        event('trimmed', stage='upper', scope=' JOB '),
                        event('null-fallback', stage='null', scope=None, route_scope='Task')]},
            {'run': {'progress_steps': {'plan_check': {}, 'refresh_token': {}}},
             'events': [event('old-failure', at=1), event('success-wins', kind='stage.success', at=2),
                        event('old-activity', kind='stage.started', at=3),
                        event('new-activity', kind='stage.progress', at=3),
                        event('other-failure', stage='refresh_token', at=4, evidence='explicit')]},
            {'run': {'data': {'failure_stage': 'data-stage', 'failure_event_id': 'data-event'},
                     'failure_stage': 'top-stage', 'failure_event_id': 'top-event'},
             'summary': {'failure_stage': 'summary-stage', 'child_tasks': [
                 {'task_id': 999, 'status': 'failed', 'failure_stage': 'child-stage', 'failure_event_id': 'child-event'}]},
             'events': [event('inferred', evidence='inferred'), event('unobserved', evidence='unobserved'),
                        event('explicit-child', evidence='explicit', raw_stage='plan', child_task_id=999,
                              failure_stage='nested-stage', failure_event_id='nested-event')]},
        ]
        rows = self.compare(cases)
        for index, expected in ((1, ['selected']), (2, ['three']),
                                (4, ['boolean', 'selected']),
                                (5, ['null-fallback', 'trimmed', 'empty-fallback']),
                                (6, ['other-failure', 'new-activity', 'success-wins'])):
            row = rows[index]
            self.assertEqual([row['event_ids'][name] for name in expected],
                             [item['id'] for item in row['candidate']['events']])
        self.assertEqual('top-stage', rows[7]['candidate']['saved_stage'])

    def test_without_selected_route_numeric_invalid_events_keep_original_null_semantics(self):
        rows = self.compare([{'events': [
            event('decimal', route='1.5', at=1), event('negative', route='-2', at=2),
            event('zero', route=0, at=3), event('long', route='99999999999999999999', at=4)]}])
        self.assertEqual([rows[0]['event_ids']['long']], [event['id'] for event in rows[0]['candidate']['events']])

    def test_no_business_stage_keeps_zero_queries_and_saved_child_context(self):
        rows = self.compare([{'run': {'progress_stage': 'complete', 'progress_steps': {'queued': {}, 'complete': {}},
                                     'data': {'failure_stage': 'saved-stage', 'failure_event_id': 'saved-event'}},
                              'summary': {'child_result': {'task_id': 123, 'status': 'failed', 'stage': 'child'}}}], queries=0)
        self.assertEqual([], rows[0]['candidate']['events'])
        self.assertEqual('saved-stage', rows[0]['candidate']['saved_stage'])

    def test_explicit_route_retains_python_positive_int_conversion_order(self):
        self.compare([
            {'run': {'selected_route_attempt_no': 0, 'route_attempt_no': -1,
                     'data': {'selected_route_attempt_no': ' +002 ', 'route_attempt_no': 3}},
             'events': [event('two', route=2), event('three', route=3)]},
            {'run': {'selected_route_attempt_no': True, 'data': {'selected_route_attempt_no': 2}},
             'events': [event('one', route=1), event('two', route=2)]},
            {'run': {'selected_route_attempt_no': 2.9, 'data': {'selected_route_attempt_no': 3}},
             'events': [event('two', route=2), event('three', route=3)]},
        ])
