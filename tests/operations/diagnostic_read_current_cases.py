"""已保存诊断的主题存储回归。"""
from core.storage.operations import store
from tests.storage_support import record_fixtures
from tests.storage_support import operations_diagnostic_snapshots as fixture


class DiagnosticCurrentCases:
    def test_current_run_public_reads_and_evidence_text_change(self):
        from core.operations import query_service
        from core.operations.contracts import OperationQuery
        from tests.operations.test_task_center_queries import client

        created = store.create_runtime_task(task_type='maintenance', account_id=None,
                                            email='diag@example.test', trigger='test')
        run_id = created['run']['id']
        task_id = created['id']
        store.claim_run(run_id, execution_id='audit-test', worker_pid=123)
        event = store.append_runtime_event(run_id, stage='storage', message='归档失败', state='failed')
        store.finish_run(run_id, status='failed', execution_id='audit-test', error='原始记录',
                         diagnostic={'primary': {'reason_code': 'internal.storage', 'evidence': {
                             'source': 'structured', 'refs': [{'kind': 'event', 'event_id': str(event['id'])}]}}})
        query = OperationQuery(include_facets=False, include_batches=False)
        http = client()
        for changed in (False, True):
            item, = query_service.list_operations(query)['items']
            detail = query_service.get_operation(task_id)
            progress = query_service.get_run_progress(task_id, run_id)
            self.assertEqual('ready', item['diagnostic_state'])
            filtered = store.list_tasks(result='internal.storage', include_facets=True)
            self.assertEqual([task_id], [r['id'] for r in filtered['items']])
            self.assertEqual(1, filtered['total'])
            self.assertEqual(item['diagnostic'], detail['runs'][0]['diagnostic'])
            self.assertEqual(item['diagnostic'], detail['diagnostic'])
            self.assertEqual(item['diagnostic'], progress['diagnostic'])
            response = http.get(f'/api/operations/{task_id}/runs/{run_id}/progress')
            self.assertEqual(200, response.status_code)
            self.assertEqual('ready', response.get_json()['progress']['diagnostic_state'])
            self.assertEqual(1, item['diagnostic_revision'])
            self.assertEqual('internal.storage', progress['failure']['reason_code'])
            if not changed:
                fixture.correct_event_message(event["id"])
        self.assertEqual('internal.storage', store.get_run(run_id)['diagnostic']['primary']['reason_code'])


    def test_compatibility_first_observation_and_unrefreshed_source(self):
        from core import account_task_store

        source_id = account_task_store.create_task(task_type='maintenance', account_id=None,
                                                  email='source@example.test', trigger='test')
        account_task_store.finish_task(source_id, status='failed', message='诊断样本', result_summary={})
        observation = {'primary': {'reason_code': 'internal.storage', 'evidence': {'source': 'structured', 'refs': []}}}
        store.sync_account_task(source_id, diagnostic=observation)
        store.sync_account_task(source_id)
        item, = store.list_tasks(result='internal.storage')['items']
        self.assertEqual('ready', item['diagnostic_state'])
        self.assertEqual(1, item['diagnostic_revision'])
        fixture.correct_legacy_error(source_id)
        saved, = store.list_tasks(result='internal.storage')['items']
        self.assertEqual('来源原文更正', saved['error_message'])
        self.assertEqual(('ready', 1), (saved['diagnostic_state'], saved['diagnostic_revision']))
        self.assertEqual('internal.storage', saved['diagnostic']['primary']['reason_code'])
        self.assertEqual(['ready'], [row['diagnostic_state'] for row in store.list_tasks()['items']])


    def test_current_active_run_excludes_historical_reason_from_keyword_search(self):
        created = store.create_runtime_task(task_type='maintenance', account_id=None,
                                            email='archive@example.test', trigger='test')
        run_id = created['run']['id']
        store.claim_run(run_id, execution_id='audit-archive', worker_pid=123)
        store.finish_run(run_id, status='failed', execution_id='audit-archive', error='原始记录',
                         diagnostic={'primary': {'reason_code': 'internal.storage',
                                                 'evidence': {'source': 'structured', 'refs': []}}})
        active = store.retry_runtime_task(created['id'])
        all_tasks = store.list_tasks()
        current, = all_tasks['items']
        self.assertEqual(active['id'], current['last_run_id'])
        self.assertEqual('legacy', current['diagnostic_state'])
        self.assertNotIn('reason_code', all_tasks['facets'])
        self.assertEqual(0, store.list_tasks(result='internal.storage')['total'])
        archived, selected = store.get_task(created['id'])['runs']
        self.assertEqual('internal.storage', archived['diagnostic']['primary']['reason_code'])
        self.assertIsNone(selected['diagnostic'])
        from tests.operations.test_task_center_queries import client

        http = client()
        history = http.get(f"/api/operations/{created['id']}/runs/{run_id}/progress").get_json()['progress']
        pending = http.get(f"/api/operations/{created['id']}/runs/{active['id']}/progress").get_json()['progress']
        self.assertEqual('ready', history['diagnostic_state'])
        self.assertEqual('internal.storage', history['failure']['reason_code'])
        self.assertEqual(('legacy', None), (pending['diagnostic_state'], pending['diagnostic']))


    def test_registration_source_cache_and_narrow_first_write(self):

        job_id = record_fixtures.create_registration_job( {
            'job_uuid': 'diagnostic-archive-test', 'status': 'failed', 'job_type': 'registration',
            'updated_at': '2026-10-08T12:02:00Z', 'error_message': '原始记录', 'created_at': '2026-10-08T12:00:00Z', 'completed_at': '2026-10-08T12:02:00Z',
        })
        store.sync_registration_job(job_id)
        observation = {'primary': {'reason_code': 'internal.storage', 'evidence': {'source': 'structured', 'refs': []}}}
        wrong_scope = {**observation, 'scope': {'task_id': '90000'}}
        self.assertEqual('scope_changed', store.refresh_registration_diagnostic(job_id, diagnostic=wrong_scope)['reason'])
        self.assertFalse(store.refresh_registration_diagnostic(job_id, diagnostic=observation,
                                                               expected_source_token='obsolete')['updated'])
        self.assertTrue(store.refresh_registration_diagnostic(job_id, diagnostic=observation)['updated'])
        def cached():
            return store.get_registration_progress([job_id])[job_id]['progress']
        self.assertEqual('ready', cached()['diagnostic_state'])
        self.assertEqual('ready', cached()['diagnostic_state'])
        fixture.correct_registration_error(job_id)
        saved = cached()
        self.assertEqual(('ready', 1), (saved['diagnostic_state'], saved['diagnostic_revision']))
        self.assertEqual('internal.storage', saved['failure']['reason_code'])
        self.assertFalse(store.refresh_registration_diagnostic(job_id, diagnostic=observation, expected_revision=1)['updated'])
