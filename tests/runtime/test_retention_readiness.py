"""保留清理的明确重试可用，真实故障仍须阻断本地和持久心跳就绪。"""
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from flask import Flask

from core.runtime import assembly, readiness
from core.runtime.context import RuntimeContext
from core.storage import postgres, runtime_workers
from tests.support_pg import PostgresTestCase
from tools.check_runtime import evaluate_worker
from webui.routes import health


RETRY = "scheduler_cycle_retry_pending"


def retry_status(**changes):
    return {"started": True, "alive": True, "state": "error",
            "stopping": False, "error_code": RETRY, **changes}


@pytest.mark.parametrize("state", ["error", "blocked", "running", "idle", "disabled"])
def test_live_retention_retry_is_available_without_erasing_diagnostics(state):
    status = retry_status(state=state)
    assert readiness.component_ready("task_retention", status)
    assert status["error_code"] == RETRY


@pytest.mark.parametrize("change", [
    {"started": False}, {"started": 1}, {"alive": False, "healthy": True}, {"alive": 1},
    {"stopping": True}, {"state": "stopping"}, {"state": "stopped"}, {"state": "failed"},
    {"state": "unknown"}, {"state": "new"}, {"state": "starting"}, {"state": None},
    {"error": "separate_failure"}, {"error_code": "scheduler_cycle_failed"},
    {"error_code": "scheduler_state_unavailable"}, {"error_code": "unexpected_failure"},
    {"error_code": "component_error"},
])
def test_retention_retry_does_not_hide_missing_lifecycle_or_real_errors(change):
    assert not readiness.component_ready("task_retention", retry_status(**change))


def test_retry_exception_is_not_shared_with_other_components():
    for name in readiness.REQUIRED_COMPONENTS:
        if name != "task_retention":
            assert not readiness.component_ready(name, retry_status()), name


def test_retry_with_missing_state_is_not_available():
    status = retry_status()
    status.pop("state")
    assert not readiness.component_ready("task_retention", status)


def test_blocked_periodic_state_survives_projection():
    projected = runtime_workers.normalize_status({"components": {
        "task_retention": retry_status(state="blocked"),
    }})
    assert projected["components"]["task_retention"]["state"] == "blocked"


@pytest.mark.parametrize("code", [RETRY, "scheduler_cycle_failed", "scheduler_state_unavailable"])
def test_scheduler_diagnostics_keep_their_stable_code(code):
    projected = runtime_workers.normalize_status({"components": {
        "task_retention": retry_status(error_code=code),
    }})
    assert projected["components"]["task_retention"]["error_code"] == code
    unknown = runtime_workers.normalize_status({"components": {
        "task_retention": retry_status(error_code="private-detail"),
    }})
    assert unknown["components"]["task_retention"]["error_code"] == "component_error"
    assert "private-detail" not in repr(unknown)


class RetentionReadinessPostgresTests(PostgresTestCase):
    def setUp(self):
        super().setUp()
        self.context = RuntimeContext("combined")
        self.context.admission.unblock("startup")
        self.components = {name: {"started": True, "alive": True}
                           for name in readiness.REQUIRED_COMPONENTS}
        self.components["config_observer"].update(state="applied", applied_db_revision=9,
                                                  local_snapshot_revision=3)
        self.components["settlement"].update(healthy=True)
        self.components["task_retention"] = retry_status()
        self.owner_valid = True
        self.worker = assembly.InstalledRuntime(
            bootstrap=SimpleNamespace(mode="combined"), observer=None,
            controller=SimpleNamespace(context=self.context,
                                       execution_owner_valid=lambda: self.owner_valid),
            owner=SimpleNamespace(status=lambda: SimpleNamespace(identity=None)),
            manager=SimpleNamespace(status=lambda: {"state": "running"}),
            heartbeat=SimpleNamespace(status=lambda: {"healthy": True}),
        )
        self.enterContext(patch.object(self.worker, "component_status", lambda: self.components))
        self.enterContext(patch.object(assembly, "_active_counts", return_value={}))
        self.enterContext(patch.object(health, "_database_check", return_value={"ok": True}))
        app = Flask(__name__)
        app.register_blueprint(health.create_health_blueprint(None))
        self.client = app.test_client()
        with postgres.connect() as conn:
            runtime_workers.ensure_tables(conn)
            self.generation = runtime_workers.begin_generation("retention-test", "nonce", {
                "host": "test-host", "pid": 42, "process_start": "test-start",
                "release": "test-release", "mode": "worker",
            }, conn=conn)

    def probe(self, remote):
        if remote:
            self.assertTrue(runtime_workers.heartbeat(self.generation, self.worker.collect_worker_status()))
            record = runtime_workers.read_worker("retention-test")
            expected = {"instance_id": "retention-test", "release": "test-release", "pid": 42}
            checked = evaluate_worker(record, expected, 9)
            status = readiness.remote_status(record, expected_release="test-release", required_db_revision=9)
            self.assertEqual(status["ready"], checked["ok"])
        else:
            status = self.worker.status()
        with patch.object(health.runtime, "runtime_status", return_value=status):
            response = self.client.get("/readyz")
        return response.status_code, status

    def test_live_retry_survives_real_heartbeat_and_both_http_modes(self):
        for state in ("error", "blocked", "running", "idle", "disabled"):
            self.components["task_retention"] = retry_status(state=state)
            for remote in (False, True):
                with self.subTest(state=state, remote=remote):
                    code, status = self.probe(remote)
                    self.assertEqual(200, code)
                    self.assertEqual(RETRY, status["components"]["task_retention"]["error_code"])

    def test_real_errors_dead_threads_and_stopping_still_return_503(self):
        for change in ({"error_code": "scheduler_cycle_failed"},
                       {"error_code": "scheduler_state_unavailable"},
                       {"error_code": "private-detail"}, {"alive": False}, {"stopping": True},
                       {"state": "unknown"}, {"state": None},
                       {"error": "separate_failure"}):
            self.components["task_retention"] = retry_status(**change)
            for remote in (False, True):
                with self.subTest(change=change, remote=remote):
                    self.assertEqual(503, self.probe(remote)[0])

    def test_other_component_admission_owner_and_stale_heartbeat_still_block(self):
        for failure in ("other_component", "draining", "owner"):
            if failure == "other_component":
                self.components["c2a_monitor"] = retry_status()
            elif failure == "draining":
                self.context.admission.block("draining")
            else:
                self.owner_valid = False
            for remote in (False, True):
                with self.subTest(failure=failure, remote=remote):
                    self.assertEqual(503, self.probe(remote)[0])
            self.components["c2a_monitor"] = {"started": True, "alive": True}
            self.context.admission.unblock("draining")
            self.owner_valid = True
        self.assertEqual(200, self.probe(True)[0])
        with postgres.connect() as conn:
            conn.execute(f"UPDATE {postgres.qualified('runtime_workers')} "
                         "SET heartbeat_at=clock_timestamp()-interval '30 seconds'")
        record = runtime_workers.read_worker("retention-test")
        self.assertFalse(record["fresh"])
        self.assertFalse(readiness.remote_status(
            record, expected_release="test-release", required_db_revision=9)["ready"])
        for release, revision in (("old-release", 9), ("test-release", 10)):
            self.assertTrue(runtime_workers.heartbeat(self.generation, self.worker.collect_worker_status()))
            record = runtime_workers.read_worker("retention-test")
            self.assertTrue(record["fresh"])
            self.assertTrue(record["ready"])
            self.assertFalse(readiness.remote_status(
                record, expected_release=release, required_db_revision=revision)["ready"])
