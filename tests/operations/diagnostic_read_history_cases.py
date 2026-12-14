"""已保存诊断的主题存储回归。"""
from core.storage.operations import store
from tests.storage_support import record_fixtures
from tests.storage_support import operations_diagnostic_snapshots as fixture


class DiagnosticHistoryCases:
    def test_public_gets_read_saved_snapshot_without_source_or_evidence_queries(self):
        from core.operations import query_service
        from core.operations.contracts import OperationQuery
        from core.storage import admin_repository

        created = store.create_runtime_task(task_type='maintenance', account_id=None,
            email='snapshot@example.test', trigger='test')
        run_id, task_id = created['run']['id'], created['id']
        store.claim_run(run_id, execution_id='snapshot', worker_pid=123)
        store.finish_run(run_id, status='failed', execution_id='snapshot', error='保存失败',
            diagnostic={'primary': {'reason_code': 'internal.storage'}})
        job_id = record_fixtures.create_registration_job( {
            'job_uuid': 'snapshot-registration', 'status': 'failed', 'job_type': 'registration',
            'created_at': '2026-10-08T12:00:00Z', 'completed_at': '2026-10-08T12:02:00Z',
            'error_message': '保存失败',
        })
        store.sync_registration_job(job_id)
        store.refresh_registration_diagnostic(job_id, diagnostic={'primary': {'reason_code': 'internal.storage'}})
        before = fixture.saved_diagnostic_rows()
        with fixture.saved_snapshot_queries_only():
            for facets in (False, True):
                result = query_service.list_operations(OperationQuery(include_facets=facets, include_batches=False,
                    result='internal.storage'))
                self.assertEqual(2, result['total'])
            self.assertEqual('ready', query_service.get_operation(task_id, include_events=False)['diagnostic_state'])
            self.assertEqual('internal.storage', query_service.get_run_progress(task_id, run_id)['failure']['reason_code'])
            for _ in range(2):
                self.assertEqual('ready', store.get_registration_progress([job_id])[job_id]['progress']['diagnostic_state'])
            self.assertEqual('ready', admin_repository.registration_log_bindings([job_id])[job_id]['diagnostic_state'])
        after = fixture.saved_diagnostic_rows()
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
        fixture.mark_historical_run_running(old_id)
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
        from core.storage import registration
        from webui.routes.jobs import create_jobs_blueprint
        from webui.runtime import WebUIContext

        registration.init()
        root = record_fixtures.create_registration_job( {'job_uuid': 'batch-old-active', 'status': 'running',
            'job_type': 'registration', 'batch_id': 'latest-batch', 'batch_index': 1, 'batch_size': 1,
            'created_at': '2026-10-08T12:00:00Z'})
        job_id = record_fixtures.create_registration_job( {'job_uuid': 'batch-latest', 'status': 'failed',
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
