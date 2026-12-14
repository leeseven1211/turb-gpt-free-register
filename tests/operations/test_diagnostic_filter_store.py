"""任务列表结果搜索、详情诊断和既有索引迁移的 PostgreSQL 验证。"""
from core.teams import execution_common
from core.storage.operations import common, store
from tests.operations.test_task_center_queries import client
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_diagnostic_pages as fixture
from tools.migrations.migrate_operation_diagnostic_indexes import migrate


class DiagnosticFilterStoreTests(PostgresTestCase):
    def setUp(self):
        import os
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from core import account_task_store
        from core.operations import run_log

        self.enterContext(patch.dict(os.environ, {'OPERATION_TASK_DB_SCHEMA': self.schema}))
        self.assertEqual(self.schema, common._schema_name())
        temp = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, '_LOG_ROOT', temp))
        self.enterContext(patch.object(run_log, '_TASK_LOG_ROOT', temp / 'tasks'))
        self.enterContext(patch.object(account_task_store, '_SCHEMA', self.schema))
        self.enterContext(patch.object(account_task_store, '_READY_KEY', ''))
        store.reset_ready()
        store.init()
        # 同类用例共享 schema，索引定义须逐用例隔离。
        fixture.reset_diagnostic_indexes()

    def create_failure(self, *, diagnostic=True):
        task = store.create_runtime_task(task_type='twofa_setup', account_id=None, email='diag-filter@example.test', trigger='test')
        run_id = task['run']['id']
        store.claim_run(run_id, execution_id=f'filter-{run_id}', worker_pid=123)
        store.finish_run(run_id, status='failed', execution_id=f'filter-{run_id}', error='原始执行记录',
            diagnostic={'primary': {'reason_code': 'twofa_prior_activation_unconfirmed',
                'location': {'step_id': 'twofa', 'stage': 'set_twofa', 'operation': 'twofa_candidate_check'}}} if diagnostic else None)
        return task

    def test_list_ignores_retired_reason_filters_and_keeps_diagnostics_and_keyword_search(self):
        ready = self.create_failure()
        legacy = self.create_failure(diagnostic=False)
        source_changed = self.create_failure()
        fixture.change_run_source_message(source_changed["run"]["id"])
        http = client()
        result = http.get('/api/operations?reason_code=twofa_prior_activation_unconfirmed&include_diagnostic_facets=1&include_batches=0').get_json()
        self.assertEqual({ready['id'], legacy['id'], source_changed['id']}, {row['id'] for row in result['items']})
        self.assertNotIn('diagnostic_coverage', result)
        self.assertEqual({'task_type', 'status', 'target_status', 'stage', 'run_count'}, set(result['facets']))
        detail = http.get(f"/api/operations/{ready['id']}").get_json()['task']
        self.assertEqual(detail['diagnostic'], next(row for row in result['items'] if row['id'] == ready['id'])['diagnostic'])
        for query in ('failure_step=twofa', 'reason_category=account_state', 'diagnostic_state=stale'):
            selected = http.get('/api/operations?include_facets=0&include_batches=0&' + query).get_json()
            self.assertEqual(3, selected['total'])
        for query in ('result=历史激活未确认', 'q=历史激活未确认'):
            for facets in (0, 1):
                selected = http.get(f'/api/operations?include_facets={facets}&include_batches=0&' + query).get_json()
                self.assertEqual({ready['id'], source_changed['id']}, {row['id'] for row in selected['items']})
                self.assertNotIn('diagnostic_coverage', selected)
                if facets:
                    self.assertEqual({'task_type', 'status', 'target_status', 'stage', 'run_count'}, set(selected['facets']))
        store.retry_runtime_task(ready['id'])
        self.assertEqual([source_changed['id']], [row['id'] for row in store.list_tasks(
            result='历史激活未确认', include_facets=False)['items']])
        self.assertEqual(3, store.list_tasks(include_facets=False)['total'])
        self.assertNotEqual(legacy['id'], source_changed['id'])

    def test_explicit_concurrent_migration_is_idempotent_and_indexable(self):
        self.assertFalse(migrate()['ready'])
        self.assertTrue(migrate('apply')['ready'])
        self.assertTrue(migrate('verify')['ready'])
        self.assertTrue(migrate('apply')['ready'])
        self.create_failure()
        plan = fixture.diagnostic_reason_query_plan()
        self.assertIn('idx_operation_runs_diagnostic_reason', plan)

    def test_wrong_column_expression_is_rejected_in_real_catalog(self):
        fixture.create_mismatched_diagnostic_index()
        self.assertFalse(migrate('verify')['ready'])
        with self.assertRaisesRegex(RuntimeError, '诊断索引定义不匹配'):
            migrate('apply')

    def test_diagnostic_pages_are_bounded_and_keep_historical_big_ids(self):
        from unittest.mock import patch

        http = client()
        for number, kind in enumerate(('task_results', 'child_runs')):
            with self.subTest(kind=kind):
                task_id = 9007199254740993 + number * 100
                run_id = task_id + 1
                items = [{'task_id': task_id + 10, 'run_id': run_id + 10, 'ordinal': index,
                          'message': '历史记录'} for index in range(10030)]
                summary = ({'item_pages': {str(index // 100): items[index:index + 100]
                                          for index in range(0, len(items), 100)}}
                           if kind == 'task_results' else {'child_tasks': items})
                fixture.create_historical_page_runs(task_id, run_id, summary)
                path = f'/api/operations/{task_id}/runs/{run_id}/diagnostic-items?kind={kind}'
                with (patch.object(store, 'get_task', side_effect=AssertionError('不得读取全量详情')),
                      patch.object(store, 'get_run_progress', side_effect=AssertionError('不得读取进度事件'))):
                    for offset in (90, 115):
                        response = http.get(path + f'&offset={offset}&limit=25')
                        self.assertEqual(200, response.status_code, response.get_json())
                        page = response.get_json()
                        self.assertEqual(10030, page['total'])
                        self.assertEqual(list(range(offset, offset + 25)), [item['ordinal'] for item in page['items']])
                        self.assertEqual(offset + 25, page['next_offset'])
                        self.assertEqual(str(task_id + 10), page['items'][0]['task_id'])
                        self.assertEqual(str(run_id + 10), page['items'][0]['run_id'])
                        self.assertLess(len(response.data), 5000)
                self.assertEqual([], http.get(path + '&offset=20000').get_json()['items'])
                self.assertIsNone(http.get(path + '&offset=10025').get_json()['next_offset'])
                self.assertEqual(404, http.get(path.replace(f'/operations/{task_id}/', f'/operations/{task_id + 10}/')).status_code)
                self.assertEqual(404, http.get(path.replace(f'/runs/{run_id}/', f'/runs/{run_id + 10}/')).status_code)
                for invalid in ('&limit=101', '&limit=0', '&offset=-1', '&offset=x'):
                    self.assertEqual(400, http.get(path + invalid).status_code)

    def test_named_child_references_keep_saved_run_and_merge_one_child_result(self):

        task = self.create_failure(diagnostic=False)
        summary = {'child_tasks': {'a': {'task_id': 21, 'run_id': 31, 'status': 'running'}},
                   'refresh_at': {'task_id': 22, 'run_id': 32}, 'codex': {'task_id': 22, 'run_id': 999},
                   'child_result': {'task_id': 21, 'run_id': 31, 'error_code': 'saved_failure'}, 'child_status': 'failed'}
        fixture.replace_run_summary(task["run"]["id"], summary)
        page = client().get(f"/api/operations/{task['id']}/runs/{task['run']['id']}/diagnostic-items?kind=child_runs").get_json()
        self.assertEqual(2, page['total'])
        self.assertEqual([('21', '31'), ('22', '32')], [(item['task_id'], item['run_id']) for item in page['items']])
        self.assertEqual('failed', page['items'][0]['status'])


    def test_team_producer_detail_refs_read_exact_fixed_child_slots(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from core.teams import execution

        http = client()
        for slot, parent_type, child_type in (("identity", "team_probe", "team_probe"),
                                               ("invite", "team_join", "team_invite")):
            with self.subTest(slot=slot):
                parent_data = {"probe_id": 8} if slot == "identity" else {"team_id": 4, "invitation_id": 5, "intent_fence": 41}
                parent = store.create_runtime_task(task_type=parent_type, account_id=None,
                    email="team-page@example.test", trigger="test", source_system="team_management", data=parent_data)
                parent_id, parent_run = parent["id"], parent["run"]["id"]
                child_data = ({"probe_id": 8, "coordinator_task_id": parent_id, "coordinator_run_id": parent_run}
                              if slot == "identity" else {**parent_data, "parent_run_id": parent_run})
                child = store.create_runtime_task(task_type=child_type, account_id=None,
                    email="team-child-page@example.test", trigger="test", source_system="team_management",
                    parent_task_id=parent_id, data=child_data)
                child_id, child_run = child["id"], child["run"]["id"]
                parent_data.update({f"{slot}_task_id": child_id, f"{slot}_run_id": child_run})
                child_value = {"id": child_run, "task_id": child_id, "task_type": child_type,
                    "source_system": "team_management", "parent_task_id": parent_id, "status": "failed",
                    "result_summary": {"cause_code": "network_dns_failed",
                        "child_tasks": [{"task_id": 991, "run_id": 992, "status": "success"}]}, "data": child_data}
                ctx = SimpleNamespace(task_type=parent_type, task_id=parent_id, run_id=parent_run,
                                      run={"data": parent_data}, checkpoint=lambda: None)
                with patch.object(execution_common, "_operations", return_value=SimpleNamespace(get_run=lambda run_id: child_value)):
                    if slot == "identity":
                        result = execution._identity_coordinator(ctx)
                    else:
                        invitation = {"execution_fence": 41, "last_run_id": parent_run, "invite_only": True,
                                      "membership_state": "not_joined", "invitation_state": "none"}
                        team_store = SimpleNamespace(get_invitation=lambda *args: invitation,
                                                     update_invitation=lambda *args, **kwargs: None)
                        with patch.object(execution_common, "_store", return_value=team_store), patch.object(execution_common, "_team", return_value={"id": 4}):
                            result = execution._join(ctx)
                ref = result.as_dict()["diagnostic"]["aggregate"]["detail_ref"]
                self.assertEqual({"kind": "child_runs", "task_id": str(parent_id), "run_id": str(parent_run)}, ref)
                fixture.save_bound_team_child_results(parent_run, child_run,
                    summary=result.summary, parent_data=parent_data, child_summary=child_value["result_summary"])
                path = f"/api/operations/{parent_id}/runs/{parent_run}/diagnostic-items?kind=child_runs"
                page = http.get(path).get_json()
                self.assertEqual(1, page["total"])
                self.assertEqual((str(child_id), str(child_run), "failed"),
                    (page["items"][0]["task_id"], page["items"][0]["run_id"], page["items"][0]["status"]))
                conflict_key = "coordinator_run_id" if slot == "identity" else "intent_fence"
                fixture.replace_child_identity_data(child_run, {**child_data, conflict_key: 99999})
                self.assertEqual(0, http.get(path).get_json()["total"])
