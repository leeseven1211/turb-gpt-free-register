"""公开任务只展示当前版本的诊断，原始记录保留用于审计。"""

from copy import deepcopy

from core.operations.progress import build_progress_snapshot
from core.operations.query_service import public_operation_record


def test_detailed_terminal_card_uses_bound_operation_identity_and_keeps_unmapped_fallback():
    from core.operations.diagnostics import normalize_diagnostic
    from webui.route_helpers import _compact_job_for_list

    legacy = {'id': 19, 'job_type': 'registration', 'status': 'failed', 'error_message': '归档失败',
              'progress_steps': {'email_otp': {'state':'failed', 'started_at':'2026-10-19T08:00:01',
                                               'completed_at':'2026-10-19T08:00:04', 'duration_ms':3000}}}
    fallback = _compact_job_for_list(legacy)['progress']
    assert (fallback['task_id'], fallback['run_id']) == (0, 19)
    diagnostic = normalize_diagnostic(
        context={'task_type': 'registration', 'task_id': 150, 'run_id': 301, 'status': 'failed'},
        observation={'primary': {'reason_code': 'internal.storage'}}, evidence=[], legacy={},
    )
    mapped = {**legacy, 'operation_task_id': 150, 'operation_run_id': 301, 'diagnostic': diagnostic,
              'diagnostic_state': 'ready', 'diagnostic_revision': 1}
    progress = _compact_job_for_list(mapped, public_status=True)['progress']
    assert (progress['task_id'], progress['run_id']) == (150, 301)
    assert (str(progress['task_id']), str(progress['run_id'])) == (
        progress['diagnostic']['scope']['task_id'], progress['diagnostic']['scope']['run_id'])
    assert progress['failure']['reason_code'] == 'internal.storage'
    auth = next(step for step in progress['main_steps'] if step['id'] == 'authenticate')
    otp = next(child for child in auth['children'] if child['id'] == 'email_otp')
    assert otp['duration_ms'] == 3000


def test_stale_record_preserves_raw_message_without_reasserting_old_cause():
    run = {
        'id': 3, 'task_id': 1, 'task_type': 'maintenance', 'status': 'failed',
        'diagnostic_state': 'stale', 'diagnostic_revision': 2,
        'diagnostic': {'primary': {'reason_code': 'internal.storage'}},
        'error_message': '原始记录已经更正', 'failure_stage': 'storage', 'failure_event_id': 7,
        'error_info': {'code': 'internal.storage'}, 'progress_stage': 'complete',
    }
    original = deepcopy(run)
    item = public_operation_record(run)
    progress = build_progress_snapshot(1, 3, 'maintenance', run, [])
    assert item['diagnostic_state'] == progress['diagnostic_state'] == 'stale'
    assert item['diagnostic_revision'] == progress['diagnostic_revision'] == 2
    assert item['diagnostic'] is progress['diagnostic'] is None
    assert item['error_info'] is item['failure_stage'] is item['failure_event_id'] is None
    assert progress['failure']['message'] == item['error_message'] == original['error_message']
    assert all(progress['failure'].get(key) is None for key in ('step_id', 'stage', 'event_id', 'reason_code', 'error_info'))
    assert run == original


def test_compatibility_sync_passes_optional_observation_to_owned_transaction(monkeypatch):
    from unittest.mock import Mock
    from core.storage.operations import projection, store

    sync = Mock()
    monkeypatch.setattr(projection, "sync_account_task", sync)
    observation = {"primary": {"reason_code": "internal.storage"}}
    store.sync_account_task(7, diagnostic=observation)
    sync.assert_called_once_with(7, diagnostic=observation)


from core.storage.operations import common, store
from tests.support_pg import PostgresTestCase


class DiagnosticReadStoreTests(PostgresTestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        from core import account_task_store
        from core.operations import run_log

        import os
        self.enterContext(patch.dict(os.environ, {'OPERATION_TASK_DB_SCHEMA': self.schema}))
        self.assertEqual(self.schema, common._schema_name())
        temp = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", temp))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", temp / "tasks"))
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        store.reset_ready()
        store.init()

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
        for state in ('ready', 'stale'):
            item, = query_service.list_operations(query)['items']
            detail = query_service.get_operation(task_id)
            progress = query_service.get_run_progress(task_id, run_id)
            self.assertEqual(state, item['diagnostic_state'])
            filtered = store.list_tasks(reason_code='internal.storage', include_facets=True)
            self.assertEqual([task_id] if state == 'ready' else [], [r['id'] for r in filtered['items']])
            self.assertEqual(1 if state == 'ready' else 0, filtered['total'])
            self.assertEqual(item['diagnostic'], detail['runs'][0]['diagnostic'])
            self.assertEqual(item['diagnostic'], detail['diagnostic'])
            self.assertEqual(item['diagnostic'], progress['diagnostic'])
            response = http.get(f'/api/operations/{task_id}/runs/{run_id}/progress')
            self.assertEqual(200, response.status_code)
            self.assertEqual(state, response.get_json()['progress']['diagnostic_state'])
            self.assertEqual(1, item['diagnostic_revision'])
            if state == 'ready':
                self.assertEqual('internal.storage', progress['failure']['reason_code'])
                with common._connect() as conn:
                    conn.execute(f"UPDATE {common._table('operation_events')} SET message='正文已更正' WHERE id=%s",
                                 (event['id'],))
            else:
                self.assertIsNone(item['diagnostic'])
                self.assertIsNone(item['error_info'])
                self.assertIsNone(progress['failure']['reason_code'])
        self.assertEqual('internal.storage', store.get_run(run_id)['diagnostic']['primary']['reason_code'])

    def test_compatibility_first_observation_and_unrefreshed_source(self):
        from core import account_task_store

        source_id = account_task_store.create_task(task_type='maintenance', account_id=None,
                                                  email='source@example.test', trigger='test')
        account_task_store.finish_task(source_id, status='failed', message='诊断样本', result_summary={})
        observation = {'primary': {'reason_code': 'internal.storage', 'evidence': {'source': 'structured', 'refs': []}}}
        store.sync_account_task(source_id, diagnostic=observation)
        store.sync_account_task(source_id)
        item, = store.list_tasks(reason_code='internal.storage')['items']
        self.assertEqual('ready', item['diagnostic_state'])
        self.assertEqual(1, item['diagnostic_revision'])
        with common._connect() as conn:
            conn.execute(f"UPDATE {common._table('account_action_tasks')} SET error='来源原文更正' WHERE id=%s", (source_id,))
        stale, = store.list_tasks(diagnostic_state='stale')['items']
        self.assertEqual('来源原文更正', stale['error_message'])
        self.assertIsNone(stale['diagnostic'])

    def test_current_active_run_excludes_historical_reason_from_filters_and_facets(self):
        created = store.create_runtime_task(task_type='maintenance', account_id=None,
                                            email='archive@example.test', trigger='test')
        run_id = created['run']['id']
        store.claim_run(run_id, execution_id='audit-archive', worker_pid=123)
        store.finish_run(run_id, status='failed', execution_id='audit-archive', error='原始记录',
                         diagnostic={'primary': {'reason_code': 'internal.storage',
                                                 'evidence': {'source': 'structured', 'refs': []}}})
        active = store.retry_runtime_task(created['id'])
        all_tasks = store.list_tasks(include_diagnostic_facets=True)
        current, = all_tasks['items']
        self.assertEqual(active['id'], current['last_run_id'])
        self.assertEqual('legacy', current['diagnostic_state'])
        self.assertEqual([], all_tasks['facets']['reason_code'])
        self.assertEqual(0, store.list_tasks(reason_code='internal.storage')['total'])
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
        from core.storage import records

        job_id = records.insert_row(records.JOBS, {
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
        with common._connect() as conn:
            conn.execute(f"UPDATE {common._table('registration_jobs')} "
                         "SET data=jsonb_set(data,'{error_message}',to_jsonb(%s::text)) WHERE id=%s", ('新原文', job_id))
        stale = cached()
        self.assertEqual(('stale', None), (stale['diagnostic_state'], stale['diagnostic']))
        self.assertEqual('新原文', stale['failure']['message'])
        self.assertFalse(store.refresh_registration_diagnostic(job_id, diagnostic=observation, expected_revision=1)['updated'])

    def test_optional_registration_run_cause_invalidates_without_operation_sync(self):
        from core.storage import records

        job_id = records.insert_row(records.JOBS, {
            'job_uuid': 'optional-history', 'status': 'failed', 'job_type': 'registration',
            'created_at': '2026-10-08T12:00:00Z', 'updated_at': '2026-10-08T12:02:00Z',
            'completed_at': '2026-10-08T12:02:00Z', 'error_message': '归档样本',
        })
        store.sync_registration_job(job_id)
        with common._connect() as conn:
            # 旧库可没有独立来源表。本测试仅创建本 schema 中被查询的三个字段。
            conn.execute(f"ALTER TABLE IF EXISTS {common._table('registration_runs')} RENAME TO saved_registration_runs")
        with common._connect() as conn:
            conn.execute(f"CREATE TABLE {common._table('registration_runs')} (job_id bigint PRIMARY KEY, status text, result_summary jsonb)")
            conn.execute(f"INSERT INTO {common._table('registration_runs')} VALUES (%s,'request_unknown',"
                         "jsonb_build_object('cause_code','email_otp_no_mail'))", (job_id,))
        result = store.refresh_registration_diagnostic(job_id, diagnostic={})
        self.assertTrue(result['updated'])
        self.assertEqual('ready', store.list_tasks(include_facets=False)['items'][0]['diagnostic_state'])
        with common._connect() as conn:
            conn.execute(f"UPDATE {common._table('registration_runs')} SET "
                         "result_summary=jsonb_build_object('cause_code','email_resource_expired') WHERE job_id=%s", (job_id,))
        self.assertEqual('stale', store.list_tasks(include_facets=False)['items'][0]['diagnostic_state'])

    def test_registration_identity_change_invalidates_table_log_batch_filter_and_cache(self):
        import logging
        from flask import Flask
        from core.storage import records
        from webui.routes.jobs import create_jobs_blueprint
        from webui.runtime import WebUIContext

        app = Flask(__name__)
        app.register_blueprint(create_jobs_blueprint(WebUIContext(app, logging.getLogger(__name__))))
        client = app.test_client()
        observation = {'primary': {'reason_code': 'internal.storage', 'evidence': {'source': 'structured', 'refs': []}}}
        for field, new_value in (('execution_id', 'new-execution'), ('attempt_id', None), ('job_uuid', 'reassigned-job')):
            job_id = records.insert_row(records.JOBS, {
                'job_uuid': f'diag-{field}', 'status': 'failed', 'job_type': 'registration',
                'batch_id': f'batch-{field}', 'created_at': '2026-10-08T12:00:00Z',
                'updated_at':'2026-10-08T12:02:00Z', 'completed_at':'2026-10-08T12:02:00Z',
                'error_message':'network timeout',
            })
            store.sync_registration_job(job_id)
            self.assertTrue(store.refresh_registration_diagnostic(job_id, diagnostic=observation)['updated'])
            stored = store.get_registration_progress([job_id])[job_id]
            self.assertEqual('ready', stored['progress']['diagnostic_state'])
            self.assertEqual('internal.storage', client.get(f'/api/jobs/{job_id}/log').get_json()['job']['error_info']['code'])
            with common._connect() as conn:
                conn.execute(f"UPDATE {common._table('registration_jobs')} SET {field}=%s WHERE id=%s", (new_value,job_id))
            self.assertEqual('stale', store.get_registration_progress([job_id])[job_id]['progress']['diagnostic_state'])
            self.assertEqual(0, store.list_tasks(reason_code='internal.storage')['total'])
            run, = store.get_task(stored['operation_task_id'], include_events=False)['runs']
            self.assertEqual('stale', run['diagnostic_state'])
            for row in (client.get(f'/api/jobs?view=table&id={job_id}').get_json()['items'][0],
                        client.get(f'/api/jobs/{job_id}/log').get_json()['job'],
                        client.get(f'/api/jobs?view=batch&progress_batch_id=batch-{field}').get_json()['progress_batch']['items'][0],
                        client.get(f'/api/jobs?view=batch&progress_detail=0&progress_batch_id=batch-{field}').get_json()['progress_batch']['items'][0]):
                self.assertEqual('stale', row['diagnostic_state'])
                self.assertIsNone(row.get('error_info'))
                self.assertIsNone((row.get('progress', {}).get('failure') or {}).get('stage'))
