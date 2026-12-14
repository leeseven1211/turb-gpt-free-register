"""公开任务直接读取已保存诊断，证据核验由写入和显式维护负责。"""

from copy import deepcopy
from unittest.mock import Mock, sentinel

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


def test_compatibility_sync_resolves_current_account_projection(monkeypatch):
    from core.storage.operations import projection, store

    initial = Mock(return_value=sentinel.initial_result)
    monkeypatch.setattr(projection, 'sync_account_task', initial)
    assert store.sync_account_task(17) is sentinel.initial_result
    initial.assert_called_once_with(17, diagnostic=None)

    current = Mock(return_value=sentinel.current_result)
    diagnostic = {'primary': {'reason_code': 'internal.storage'}}
    monkeypatch.setattr(projection, 'sync_account_task', current)
    assert store.sync_account_task(19, diagnostic=diagnostic) is sentinel.current_result
    current.assert_called_once_with(19, diagnostic=diagnostic)
    assert current.call_args.kwargs['diagnostic'] is diagnostic
    initial.assert_called_once()


def test_saved_progress_diagnostic_skips_legacy_failure_inference(monkeypatch):
    from core.operations import progress
    from core.operations.diagnostics import normalize_diagnostic

    diagnostic = normalize_diagnostic(
        context={'task_type': 'maintenance', 'task_id': 1, 'run_id': 3, 'status': 'failed'},
        observation={'primary': {'reason_code': 'internal.storage'}}, evidence=[], legacy={},
    )
    def forbidden(*args, **kwargs):
        raise AssertionError('已保存诊断不得重新推导失败原因')
    monkeypatch.setattr(progress, '_failure', forbidden)
    snapshot = build_progress_snapshot(1, 3, 'maintenance', {
        'id': 3, 'status': 'failed', 'diagnostic_state': 'ready',
        'diagnostic_revision': 1, 'diagnostic': diagnostic,
    }, [])
    assert snapshot['failure']['reason_code'] == 'internal.storage'


def test_registration_slot_displays_latest_attempt_over_older_active():
    from webui.route_helpers import _current_slot_attempt

    attempts = [{'id': 1, 'retry_attempt': 0, 'status': 'running'},
                {'id': 2, 'retry_attempt': 1, 'status': 'failed'}]
    assert _current_slot_attempt(attempts)['id'] == 2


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
                with common._connect() as conn:
                    conn.execute(f"UPDATE {common._table('operation_events')} SET message='正文已更正' WHERE id=%s",
                                 (event['id'],))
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
        with common._connect() as conn:
            conn.execute(f"UPDATE {common._table('account_action_tasks')} SET error='来源原文更正' WHERE id=%s", (source_id,))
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
        saved = cached()
        self.assertEqual(('ready', 1), (saved['diagnostic_state'], saved['diagnostic_revision']))
        self.assertEqual('internal.storage', saved['failure']['reason_code'])
        self.assertFalse(store.refresh_registration_diagnostic(job_id, diagnostic=observation, expected_revision=1)['updated'])

    def test_optional_registration_run_cause_does_not_change_saved_snapshot_without_sync(self):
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

        def restore_registration_runs():
            # 类级 schema 只在用例间清空数据，临时兼容表必须恢复原结构。
            with common._connect() as conn:
                conn.execute(f"DROP TABLE IF EXISTS {common._table('registration_runs')}")
                conn.execute(f"ALTER TABLE IF EXISTS {common._table('saved_registration_runs')} RENAME TO registration_runs")

        self.addCleanup(restore_registration_runs)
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
        self.assertEqual('ready', store.list_tasks(include_facets=False)['items'][0]['diagnostic_state'])

    def test_registration_identity_change_keeps_table_log_batch_filter_and_cache_snapshot(self):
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
            self.assertEqual('ready', store.get_registration_progress([job_id])[job_id]['progress']['diagnostic_state'])
            self.assertIn(stored['operation_task_id'], [row['id'] for row in store.list_tasks(result='internal.storage')['items']])
            run, = store.get_task(stored['operation_task_id'], include_events=False)['runs']
            self.assertEqual('ready', run['diagnostic_state'])
            for row in (client.get(f'/api/jobs?view=table&id={job_id}').get_json()['items'][0],
                        client.get(f'/api/jobs/{job_id}/log').get_json()['job'],
                        client.get(f'/api/jobs?view=batch&progress_batch_id=batch-{field}').get_json()['progress_batch']['items'][0],
                        client.get(f'/api/jobs?view=batch&progress_detail=0&progress_batch_id=batch-{field}').get_json()['progress_batch']['items'][0]):
                self.assertEqual('ready', row['diagnostic_state'])
                self.assertEqual('internal.storage', row['diagnostic']['primary']['reason_code'])

    def test_public_gets_read_saved_snapshot_without_source_or_evidence_queries(self):
        from unittest.mock import patch
        from psycopg import Cursor
        from core.operations import query_service
        from core.operations.contracts import OperationQuery
        from core.storage import admin_repository, records

        created = store.create_runtime_task(task_type='maintenance', account_id=None,
            email='snapshot@example.test', trigger='test')
        run_id, task_id = created['run']['id'], created['id']
        store.claim_run(run_id, execution_id='snapshot', worker_pid=123)
        store.finish_run(run_id, status='failed', execution_id='snapshot', error='保存失败',
            diagnostic={'primary': {'reason_code': 'internal.storage'}})
        job_id = records.insert_row(records.JOBS, {
            'job_uuid': 'snapshot-registration', 'status': 'failed', 'job_type': 'registration',
            'created_at': '2026-10-08T12:00:00Z', 'completed_at': '2026-10-08T12:02:00Z',
            'error_message': '保存失败',
        })
        store.sync_registration_job(job_id)
        store.refresh_registration_diagnostic(job_id, diagnostic={'primary': {'reason_code': 'internal.storage'}})
        with common._connect() as conn:
            before = conn.execute(f"SELECT id,diagnostic,diagnostic_revision,diagnostic_updated_at "
                                  f"FROM {common._table('operation_runs')} ORDER BY id").fetchall()
        execute = Cursor.execute
        def saved_reads_only(cursor, query, *args, **kwargs):
            text = str(query)
            for forbidden in ('diagnostic_registration_source', 'evidence_tokens', 'AS source_token'):
                if forbidden in text:
                    raise AssertionError(f'普通读取不得核验诊断来源或证据: {forbidden}')
            return execute(cursor, query, *args, **kwargs)
        with patch.object(Cursor, 'execute', saved_reads_only):
            for facets in (False, True):
                result = query_service.list_operations(OperationQuery(include_facets=facets, include_batches=False,
                    result='internal.storage'))
                self.assertEqual(2, result['total'])
            self.assertEqual('ready', query_service.get_operation(task_id, include_events=False)['diagnostic_state'])
            self.assertEqual('internal.storage', query_service.get_run_progress(task_id, run_id)['failure']['reason_code'])
            for _ in range(2):
                self.assertEqual('ready', store.get_registration_progress([job_id])[job_id]['progress']['diagnostic_state'])
            self.assertEqual('ready', admin_repository.registration_log_bindings([job_id])[job_id]['diagnostic_state'])
        with common._connect() as conn:
            after = conn.execute(f"SELECT id,diagnostic,diagnostic_revision,diagnostic_updated_at "
                                 f"FROM {common._table('operation_runs')} ORDER BY id").fetchall()
        self.assertEqual(before, after)

    def test_public_default_latest_run_keeps_action_active_selection_and_explicit_history(self):
        from core.operations import query_service

        created = store.create_runtime_task(task_type='maintenance', account_id=None,
            email='latest@example.test', trigger='test')
        old_id, task_id = created['run']['id'], created['id']
        store.claim_run(old_id, execution_id='old', worker_pid=123)
        store.finish_run(old_id, status='failed', execution_id='old', error='历史失败',
            diagnostic={'primary': {'reason_code': 'internal.storage'}})
        latest = store.retry_runtime_task(task_id)
        store.claim_run(latest['id'], execution_id='latest', worker_pid=123)
        store.finish_run(latest['id'], status='success', execution_id='latest', diagnostic={})
        with common._connect() as conn:
            conn.execute(f"UPDATE {common._table('operation_runs')} SET status='running' WHERE id=%s", (old_id,))
        for facets in (False, True):
            page = store.list_tasks(include_facets=facets, public_status=True)
            item, = page['items']
            self.assertEqual((latest['id'], 'success'), (item['last_run_id'], item['status']))
            self.assertEqual(0, store.list_tasks(result='internal.storage', include_facets=facets, public_status=True)['total'])
        detail = query_service.get_operation(task_id, include_events=False)
        self.assertEqual(latest['id'], detail['last_run_id'])
        self.assertIsNone(detail['diagnostic']['primary'])
        self.assertEqual(old_id, store.get_task(task_id, include_events=False)['last_run_id'])
        self.assertEqual(old_id, store.get_action_tasks_many([task_id])[task_id]['last_run_id'])
        history = query_service.get_run_progress(task_id, old_id)
        self.assertEqual('internal.storage', history['diagnostic']['primary']['reason_code'])

    def test_registration_batch_binds_latest_attempt_over_older_active(self):
        import logging
        from flask import Flask
        from core.storage import records, registration
        from webui.routes.jobs import create_jobs_blueprint
        from webui.runtime import WebUIContext

        registration.init()
        root = records.insert_row(records.JOBS, {'job_uuid': 'batch-old-active', 'status': 'running',
            'job_type': 'registration', 'batch_id': 'latest-batch', 'batch_index': 1, 'batch_size': 1,
            'created_at': '2026-10-08T12:00:00Z'})
        job_id = records.insert_row(records.JOBS, {'job_uuid': 'batch-latest', 'status': 'failed',
            'job_type': 'registration', 'batch_id': 'latest-batch', 'root_job_id': root, 'parent_job_id': root,
            'retry_attempt': 1, 'created_at': '2026-10-08T12:01:00Z', 'error_message': '保存失败'})
        store.sync_registration_job(root)
        store.sync_registration_job(job_id)
        store.refresh_registration_diagnostic(job_id, diagnostic={'primary': {'reason_code': 'internal.storage'}})
        app = Flask(__name__)
        app.register_blueprint(create_jobs_blueprint(WebUIContext(app, logging.getLogger(__name__))))
        for detail in (0, 1):
            response = app.test_client().get(f'/api/jobs?view=batch&progress_batch_id=latest-batch&progress_detail={detail}')
            self.assertEqual(200, response.status_code)
            card, = response.get_json()['progress_batch']['items']
            self.assertEqual(str(job_id), str(card['id']))
            self.assertEqual('internal.storage', card['diagnostic']['primary']['reason_code'])
            directory, = response.get_json()['progress_batches']
            self.assertEqual((0, 1), (directory['status_counts']['active'], directory['status_counts']['failed']))
