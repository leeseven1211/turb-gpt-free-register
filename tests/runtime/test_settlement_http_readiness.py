"""验证本地与分进程部署的就绪探针能解释结算门禁。"""
import json
import unittest
from contextlib import ExitStack, nullcontext
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask

from core.runtime import assembly, readiness
from core.runtime.context import RuntimeContext
from core.storage import postgres, runtime_config, runtime_workers
from tests.runtime.test_runtime_workers import Connection, db_row
from tests.storage_support.orm_runtime import statement_session
from webui.routes import health


def remote_worker_status(status):
    """用内存连接传递心跳的实际 JSON，再通过 Worker 读取入口投影。"""
    write = Connection({'generation': 4})
    generation = runtime_workers.WorkerGeneration('local', 'nonce-a', 4)
    with patch.object(runtime_workers.worker_entities, '_worker_write', statement_session):
        runtime_workers.heartbeat(generation, status, conn=write)
    payload = json.loads(json.dumps(write.calls[0][1][0]))
    read = Connection({'relation': 'runtime_workers', 'server_epoch': 100.},
                      db_row(status=payload, heartbeat_epoch=99.))
    web = assembly.InstalledRuntime(
        bootstrap=SimpleNamespace(instance_id='local', release='abc1234'),
        controller=SimpleNamespace(context=RuntimeContext('web')),
        observer=SimpleNamespace(status=lambda: {'alive': True, 'state': 'applied'}),
        owner=None, manager=None, heartbeat=None,
    )
    with patch.object(postgres, 'connect', return_value=nullcontext(read)), \
            patch.object(runtime_workers.worker_entities, 'orm_read_session', statement_session), \
            patch.object(runtime_config, 'current_revision', return_value=9):
        return web.status()


class SettlementHttpReadinessTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.register_blueprint(health.create_health_blueprint(None))
        self.client = app.test_client()
        patches = ExitStack()
        self.addCleanup(patches.close)
        patches.enter_context(patch.object(health, '_database_check', return_value={'ok': True}))
        self.context = RuntimeContext('combined')
        self.context.admission.unblock('startup')
        components = {key: {'started': True, 'alive': True} for key in readiness.REQUIRED_COMPONENTS}
        components['config_observer'].update(state='applied', applied_db_revision=9)
        self.counts = {'settlement_pending': 0, 'resource_pending': 0, 'permit_pending': 0,
                       'registered': 2, 'private_count': 'private-sentinel'}
        self.settlement = components['settlement']
        self.settlement.update(healthy=True, counts=self.counts, private_detail='private-sentinel')
        self.worker = assembly.InstalledRuntime(
            bootstrap=SimpleNamespace(mode='combined'), observer=None,
            controller=SimpleNamespace(context=self.context, execution_owner_valid=lambda: True),
            owner=SimpleNamespace(status=lambda: SimpleNamespace(identity=None)),
            manager=SimpleNamespace(status=lambda: {'state': 'running'}),
            heartbeat=SimpleNamespace(status=lambda: {'healthy': True}),
        )
        patches.enter_context(patch.object(self.worker, 'component_status', return_value=components))
        patches.enter_context(patch.object(assembly, '_active_counts', return_value=self.counts))

    def probe(self, remote):
        status = (remote_worker_status(self.worker.collect_worker_status())
                  if remote else self.worker.status())
        with patch.object(health.runtime, 'runtime_status', return_value=status):
            response = self.client.get('/readyz')
        self.assertNotIn('private-sentinel', response.get_data(as_text=True))
        return response.status_code, response.get_json()['checks']['runtime']

    def test_blocked_stage_is_visible_and_probe_recovers(self):
        stages = ('settlement_pending', 'resource_pending', 'permit_pending')
        for remote in (False, True):
            for stage in stages:
                with self.subTest(remote=remote, stage=stage):
                    self.counts[stage] = 2
                    self.context.admission.block('settlement')
                    try:
                        code, runtime = self.probe(remote)
                        self.assertEqual(code, 503)
                        self.assertEqual(runtime['error'], 'runtime_not_ready')
                        detail = runtime['settlement']
                        self.assertIs(detail['admission_blocked'], True)
                        self.assertEqual(detail['counts'], {key: self.counts[key] for key in stages})
                    finally:
                        self.counts[stage] = 0
                        self.context.admission.unblock('settlement')
                    self.assertEqual(self.probe(remote)[0], 200)

    def test_storage_error_is_explained(self):
        self.settlement.update(healthy=False, error_code='settlement_storage_unavailable')
        self.context.admission.block('settlement')
        for remote in (False, True):
            with self.subTest(remote=remote):
                code, runtime = self.probe(remote)
                self.assertEqual(code, 503)
                self.assertEqual(runtime['error'], 'runtime_not_ready')
                self.assertEqual(runtime['settlement']['error_code'], 'settlement_storage_unavailable')
                self.assertIs(runtime['settlement']['admission_blocked'], True)

    def test_independent_admission_block_does_not_blame_settlement(self):
        self.context.admission.block('draining')
        for remote in (False, True):
            with self.subTest(remote=remote):
                code, runtime = self.probe(remote)
                self.assertEqual(code, 503)
                self.assertEqual(runtime['error'], 'runtime_not_ready')
                self.assertIs(runtime['settlement']['admission_blocked'], False)
