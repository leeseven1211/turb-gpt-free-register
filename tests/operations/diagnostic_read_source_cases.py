"""已保存诊断的主题存储回归。"""
from core.storage.operations import store
from tests.storage_support import record_fixtures
from tests.storage_support import operations_diagnostic_snapshots as fixture


class DiagnosticSourceCases:
    def test_optional_registration_run_cause_does_not_change_saved_snapshot_without_sync(self):

        job_id = record_fixtures.create_registration_job( {
            'job_uuid': 'optional-history', 'status': 'failed', 'job_type': 'registration',
            'created_at': '2026-10-08T12:00:00Z', 'updated_at': '2026-10-08T12:02:00Z',
            'completed_at': '2026-10-08T12:02:00Z', 'error_message': '归档样本',
        })
        store.sync_registration_job(job_id)
        fixture.hide_registration_runs()
        self.addCleanup(fixture.restore_registration_runs)
        fixture.create_legacy_run_cause(job_id)
        result = store.refresh_registration_diagnostic(job_id, diagnostic={})
        self.assertTrue(result['updated'])
        self.assertEqual('ready', store.list_tasks(include_facets=False)['items'][0]['diagnostic_state'])
        fixture.change_legacy_run_cause(job_id)
        self.assertEqual('ready', store.list_tasks(include_facets=False)['items'][0]['diagnostic_state'])


    def test_registration_identity_change_keeps_table_log_batch_filter_and_cache_snapshot(self):
        import logging
        from flask import Flask
        from webui.routes.jobs import create_jobs_blueprint
        from webui.runtime import WebUIContext

        app = Flask(__name__)
        app.register_blueprint(create_jobs_blueprint(WebUIContext(app, logging.getLogger(__name__))))
        client = app.test_client()
        observation = {'primary': {'reason_code': 'internal.storage', 'evidence': {'source': 'structured', 'refs': []}}}
        for field, new_value in (('execution_id', 'new-execution'), ('attempt_id', None), ('job_uuid', 'reassigned-job')):
            job_id = record_fixtures.create_registration_job( {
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
            fixture.change_registration_identity(job_id, field, new_value)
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
