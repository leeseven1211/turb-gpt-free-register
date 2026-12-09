"""日志接口的归属、主步骤筛选、下载及错误边界。"""
import json
import logging
from pathlib import Path
import tempfile
from unittest.mock import patch

from flask import Flask
from core import operation_task_store
from core.operations import run_log
from core.storage.operations import legacy_task_store
from tests.support_pg import PostgresTestCase
from webui.routes.operations import create_operations_blueprint
from webui.runtime import WebUIContext


class RunLogApiTests(PostgresTestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        root = Path(directory)
        self.enterContext(patch.object(run_log, '_LOG_ROOT', root))
        self.enterContext(patch.object(run_log, '_TASK_LOG_ROOT', root / 'tasks'))
        self.enterContext(patch.object(legacy_task_store, '_SCHEMA', self.schema))
        legacy_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()
        app = Flask(__name__)
        app.register_blueprint(create_operations_blueprint(WebUIContext(app, logging.getLogger(__name__))))
        self.http = app.test_client()
        self.task = operation_task_store.create_runtime_task(task_type='token_refresh', account_id=800,
            email='fixture@example.test', trigger='test')
        self.task_id, self.run_id = self.task['id'], self.task['run']['id']
        self.base = f'/api/operations/{self.task_id}/runs/{self.run_id}/logs'
        self.addCleanup(run_log.clear_current_context)

    def test_main_step_filter_uses_run_projection_and_download_has_complete_rows(self):
        operation_task_store.append_runtime_event(self.run_id, stage='email_otp', state='failed', message='旧的匹配线索')
        operation_task_store.append_runtime_event(self.run_id, stage='network', state='success', message='其他阶段')
        page = self.http.get(self.base, query_string={'stage': 'authenticate', 'q': '匹配'}).get_json()
        self.assertEqual(['旧的匹配线索'], [row['message'] for row in page['items']])
        self.assertEqual('authenticate', page['items'][0]['main_step_id'])
        response = self.http.get(self.base + '/download?format=jsonl&stage=authenticate&q=匹配')
        self.assertEqual(200, response.status_code)
        self.assertIn('attachment', response.headers['Content-Disposition'])
        rows = [json.loads(line) for line in response.get_data(as_text=True).splitlines()]
        self.assertEqual(['旧的匹配线索'], [row['message'] for row in rows])
        self.assertEqual(self.run_id, rows[0]['run_id'])

    def test_download_rejects_wrong_run_missing_file_and_invalid_queries(self):
        self.assertEqual(404, self.http.get(self.base.replace(f'/runs/{self.run_id}', '/runs/999999') + '/download').status_code)
        run = operation_task_store.get_run(self.run_id)
        path = run_log.resolve_path(run['log_file'])
        if path.exists():
            path.unlink()
        self.assertEqual(404, self.http.get(self.base + '/download').status_code)
        for suffix in ('?cursor=0&before=0', '?cursor=invalid', '?limit=0', '?limit=2001'):
            with self.subTest(suffix=suffix):
                self.assertEqual(422, self.http.get(self.base + suffix).status_code)
        self.assertEqual(422, self.http.get(self.base + '/download?format=csv').status_code)

    def test_log_download_keeps_application_authentication(self):
        from webui import auth
        app = self.http.application
        app.secret_key = 'isolated-log-download-test'
        auth.register_auth_routes(app)
        self.enterContext(patch.object(auth, '_AUTH_CODE', 'isolated-fixture-code'))
        self.assertEqual(401, self.http.get(self.base + '/download').status_code)
        self.assertEqual(200, self.http.get(self.base + '/download', headers={'X-Auth-Code': 'isolated-fixture-code'}).status_code)

    def test_incomplete_download_fails_before_stream_headers_are_sent(self):
        run = operation_task_store.get_run(self.run_id)
        path = run_log.resolve_path(run['log_file'])
        with path.open('ab') as handle:
            handle.write(b'{"message":"unfinished')
        response = self.http.get(self.base + '/download')
        self.assertEqual(422, response.status_code)
        self.assertFalse(response.headers.get('Content-Disposition'))
        self.assertIn('末行尚未写完', response.get_json()['error'])

    def test_outer_valid_main_step_keeps_dispatch_logs_in_its_explicit_branch(self):
        task = operation_task_store.create_runtime_task(task_type='account_completion', account_id=801,
            email='branch-fixture@example.test', trigger='test')
        run_id = task['run']['id']
        run = operation_task_store.get_run(run_id)
        run_log.append(run['log_file'], task_id=task['id'], run_id=run_id, level='INFO',
            stage='dispatch', main_step_id='codex_dispatch', message='明确的 Codex 分派日志',
            fields={'logger': 'branch-fixture', 'thread': 'test'})
        base = f"/api/operations/{task['id']}/runs/{run_id}/logs"
        for suffix in ('', '/download?format=jsonl'):
            with self.subTest(suffix=suffix):
                response = self.http.get(base + suffix + ('&' if suffix else '?') + 'stage=codex_dispatch&q=明确的')
                self.assertEqual(200, response.status_code)
                rows = ([json.loads(line) for line in response.get_data(as_text=True).splitlines()]
                        if suffix else response.get_json()['items'])
                self.assertEqual(['明确的 Codex 分派日志'], [row['message'] for row in rows])
                self.assertEqual('codex_dispatch', rows[0]['main_step_id'])
        wrongly_mapped = self.http.get(base + '?stage=refresh_dispatch&q=明确的').get_json()['items']
        self.assertEqual([], wrongly_mapped)
        run_log.append(run['log_file'], task_id=task['id'], run_id=run_id, level='INFO',
            stage='dispatch', main_step_id='not_a_known_step', message='无效步骤沿用原始阶段映射', fields={'logger': 'fixture'})
        fallback = self.http.get(base + '?stage=refresh_dispatch&q=无效步骤').get_json()['items']
        self.assertEqual(['无效步骤沿用原始阶段映射'], [row['message'] for row in fallback])
        self.assertEqual('refresh_dispatch', fallback[0]['main_step_id'])
