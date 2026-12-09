"""Fresh-process Web action registration; no database, network or worker starts."""
from __future__ import annotations

from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
RUNTIME_TYPES = {
    "account_setup_retry", "password_setup", "password_change", "password_reset_required", "twofa_setup",
    "twofa_change", "account_completion", "registration_resume",
}
NATIVE_TYPES = {
    "live_check", "token_refresh", "plan_check", "deactivation_mail", "extract_link",
    "email_change", "account_inspection", "account_inspection_batch", "codex_retry",
    "codex_token_refresh", "sentinel_maintenance_check", "sub2api_scan",
    "sub2api_sync", "sub2api_manual_upload", "c2a_session_reimport", "c2a_scan",
    "sales_sync",
}


def probe():
    """Run in a new interpreter so earlier tests cannot prefill the registries."""
    from types import SimpleNamespace
    import socket
    import threading

    def forbidden(*_args, **_kwargs):
        raise AssertionError("Web registration attempted execution or external I/O")

    with ExitStack() as stack:
        directory = Path(tempfile.mkdtemp(prefix="turb-web-actions-"))
        stack.callback(directory.rmdir)
        stack.enter_context(patch.object(threading.Thread, "start", forbidden))
        stack.enter_context(patch.object(socket.socket, "connect", forbidden))
        stack.enter_context(patch.object(socket, "create_connection", forbidden))
        from core.storage import postgres
        stack.enter_context(patch.object(postgres, "connect", forbidden))
        stack.enter_context(patch.object(postgres, "connect_dedicated", forbidden))
        from core.operations import task_gateway
        from contracts.operation_definitions import OPERATION_DEFINITIONS, OPERATION_TYPES, READ_COMPATIBILITY_OPERATION_TYPES

        action_types = [task_type for definition in OPERATION_DEFINITIONS
                        for task_type in (*definition.dispatch_types, *definition.action_only_types)]
        assert len(action_types) == len(set(action_types)), "操作类型有重复声明"
        assert READ_COMPATIBILITY_OPERATION_TYPES == {"account_inspection_item", "bulk_terminate"}
        # A Web import must not incidentally install any execution handler.
        with patch.object(task_gateway, "register_operation_handler", forbidden), \
                patch.object(task_gateway, "register_dispatch_handler", forbidden):
            from core.runtime.assembly import install
            from core.runtime.bootstrap import RuntimeBootstrap
            # Match web.py: application imports precede runtime installation.
            from webui.app import create_app
            runtime = install(RuntimeBootstrap("web", "action-fixture", Path(directory), "a" * 40))
            runtime.controller.start()
            assert set(task_gateway._OPERATION_ACTIONS) == set(action_types)
            assert callable(task_gateway.operation_action(
                "sub2api_scan", "cancel", source_system="native_operations",
            )), "fresh Web cannot cancel an existing Sub2API scan"
            app = create_app(auth_code="test-web-actions")

        from core.teams.execution import TASK_TYPES as TEAM_TYPES
        assert set(action_types) == RUNTIME_TYPES | NATIVE_TYPES | set(TEAM_TYPES)
        assert not runtime.controller.context.executes
        assert runtime.owner is None
        assert not task_gateway.registered_dispatch_types()
        assert not task_gateway.registered_operation_types()
        from core.operations.bulk_mutation_worker import registered_bulk_mutation_operations
        assert not registered_bulk_mutation_operations(), "Web installed executable bulk callbacks"
        for task_type in sorted(RUNTIME_TYPES | NATIVE_TYPES):
            source = "webui_runtime" if task_type in RUNTIME_TYPES else "native_operations"
            for action in ("retry", "cancel", "terminate"):
                assert callable(task_gateway.operation_action(task_type, action, source_system=source)), \
                    f"missing Web action: {task_type}/{action}"
                assert task_gateway.operation_action(task_type, action, source_system="legacy_fixture") is None
        for task_type in READ_COMPATIBILITY_OPERATION_TYPES:
            assert task_gateway.operation_action(task_type, "retry") is None

        from core.accounts import operation_handlers
        from core.accounts.liveness import service as live
        from core.accounts.plans import service as plans
        from core.accounts.inspection import service as inspection
        from core.integrations.sub2api import jobs
        from core.operations import action_service
        from core.maintenance import sentinel
        expected = {
            ("password_setup", "retry"): action_service.retry_runtime_task,
            ("account_completion", "cancel"): action_service.cancel_runtime_task,
            ("live_check", "retry"): live._retry_live_check_operation,
            ("token_refresh", "retry"): live._retry_token_refresh_operation,
            ("plan_check", "retry"): plans._retry_plan_operation,
            ("account_inspection", "cancel"): inspection._cancel_item,
            ("account_inspection_batch", "retry"): inspection._retry_parent,
            ("sentinel_maintenance_check", "retry"): sentinel._retry_check,
            ("sentinel_maintenance_check", "cancel"): sentinel._cancel_check,
            ("sub2api_sync", "retry"): jobs._retry,
        }
        for (kind, action), handler in expected.items():
            assert task_gateway.operation_action(kind, action) is handler, (kind, action)

        # Existing task receipts are read at the storage boundary. No submit
        # entrypoint runs first; this is the reported restart regression.
        from core import operation_task_store
        from core.bulk_operations import execution as bulk_execution
        from core.bulk_operations import service as bulk_service
        writes = []
        durable = SimpleNamespace(
            retry_runtime_task=lambda task_id, **kwargs: writes.append(("retry", task_id)) or {"id": 102},
            request_run_cancel=lambda run_id, **kwargs: writes.append(("cancel", run_id)) or {"id": run_id, "status": "cancelled"},
            terminate_run=lambda run_id, **kwargs: writes.append(("terminate", run_id)) or {"id": run_id, "status": "stopped"},
        )
        stack.enter_context(patch.object(task_gateway, "_operation", return_value=durable))
        stack.enter_context(patch.object(task_gateway, "operation_is_deactivated", return_value=False))
        stack.enter_context(patch.object(bulk_service, "retry_managed_task", return_value=None))
        stack.enter_context(patch.object(bulk_execution, "retry_managed", return_value=None))
        sync_job = {"id": 17, "filename": "sync-fixture.json", "remote_account_id": 41, "backend": "test"}
        stack.enter_context(patch.object(jobs.store, "list_jobs", return_value=[sync_job]))
        queue_sync = stack.enter_context(patch.object(jobs, "queue_sync", return_value={"accepted": True}))
        client = app.test_client()
        for kind in ("sub2api_scan", "sub2api_sync", "sub2api_manual_upload",
                     "c2a_session_reimport", "c2a_scan", "codex_token_refresh"):
            for action, status in (("retry", "failed"), ("cancel", "queued"), ("terminate", "running")):
                task = {"id": 101, "task_type": kind, "source_system": "native_operations",
                        "status": status, "runs": [{"id": 101, "status": status}]}
                if kind == "sub2api_sync":
                    task["data"] = {"sync_job_id": 17}
                with patch.object(operation_task_store, "get_task", return_value=task):
                    response = client.post(f"/api/operations/101/{action}", headers={"X-Auth-Code": "test-web-actions"})
                assert response.status_code == (202 if action == "retry" else 200), \
                    (kind, action, response.status_code, response.get_json())
                assert response.get_json()["ok"] is True
        assert len(writes) == 17, writes
        queue_sync.assert_called_once_with("sync-fixture.json", remote_account_ids=[41], trigger="manual",
                                           expected_backend="test", preferred_job_id=17)
        assert not task_gateway.registered_dispatch_types()
        assert not task_gateway.registered_operation_types()

        # Codex retains its account-state and local-cancellation bookkeeping.
        from core.codex import operation_service as codex
        task = {"id": 201, "runs": [{"id": 202, "status": "queued"}], "_expected_run_status": "queued"}
        with patch.object(codex, "retry_task", return_value={"accepted": True}) as retry, \
                patch.object(codex, "request_cancel", return_value={"ok": True}) as cancel, \
                patch.object(codex, "terminate", return_value={"ok": True}) as terminate:
            for action in ("retry", "cancel", "terminate"):
                task_gateway.operation_action("codex_retry", action)(task)
            retry.assert_called_once_with(201, trigger="manual_retry")
            cancel.assert_called_once_with(run_id=202, expected_status="queued")
            terminate.assert_called_once_with(run_id=202)

        # Worker handler installation must reuse the same specialized actions.
        from core.runtime.bindings import build_components
        from core.runtime.context import RuntimeContext
        from core.runtime.manifest import COMPONENTS, REQUIRED_DISPATCH_TYPES
        before = {key: task_gateway.operation_action(*key) for key in expected}
        hooks = build_components()
        worker_context = RuntimeContext("worker")
        dispatch_types_by_component = {
            definition.worker_handler.name: set(definition.dispatch_types)
            for definition in OPERATION_DEFINITIONS if definition.worker_handler is not None
        }
        for spec in COMPONENTS:
            if spec.kind == "handlers":
                previous = set(task_gateway.registered_dispatch_types())
                hooks[spec.name].start(worker_context)
                new_types = set(task_gateway.registered_dispatch_types()) - previous
                assert new_types == dispatch_types_by_component[spec.name], (spec.name, new_types)
            if spec.name == "verify_handlers":
                hooks[spec.name].start(worker_context)
                break
        assert REQUIRED_DISPATCH_TYPES == set(task_gateway.registered_dispatch_types())
        assert REQUIRED_DISPATCH_TYPES == set(action_types) - {"account_inspection_batch", "sub2api_sync"}
        for key, handler in before.items():
            assert task_gateway.operation_action(*key) is handler, key
        assert operation_handlers.RUNTIME_HANDLER_TYPES <= set(task_gateway.registered_operation_types())
        from core.accounts.email_change import service as email_change
        assert task_gateway._OPERATION_HANDLERS["email_change"] is email_change._handle_email_change
        assert task_gateway._DISPATCH_HANDLERS["email_change"][1] == ("native_operations",)

        # 在真实的运行时回调中执行周期任务的登记前置步骤，省略线程创建。
        with patch.object(jobs._SCHEDULER, "start", side_effect=lambda loop, *, before_start: before_start()):
            hooks["sub2api_sync"].start(worker_context)
        registered_types = set(task_gateway.registered_dispatch_types())
        assert registered_types == REQUIRED_DISPATCH_TYPES | {"sub2api_sync"}

        from config.concurrency import WORKER_KEYS
        from core.operations import concurrency
        from core.operations.diagnostics.catalog import DIAGNOSTIC_ADAPTERS
        from core.operations.stages import TASK_TEMPLATES
        independent_types = {"registration", "twofa_retry", "bulk_mutation", "task_terminate_bulk"}
        assert set(TASK_TEMPLATES) == set(DIAGNOSTIC_ADAPTERS) == (
            set(action_types) | READ_COMPATIBILITY_OPERATION_TYPES | independent_types
        )
        for task_type, operation in OPERATION_TYPES.items():
            assert operation.step_template == task_type and TASK_TEMPLATES[operation.step_template]
            assert DIAGNOSTIC_ADAPTERS[task_type].keywords["domain"] == operation.diagnostic_domain
        for task_type in registered_types:
            policy = concurrency.resolve_admission_class(task_type)
            expected_class = "registration_roxy" if task_type == "registration_resume" else OPERATION_TYPES[task_type].admission_class
            assert policy.key == expected_class, (task_type, policy)
            assert policy.config_key in WORKER_KEYS, (task_type, policy)
        print(json.dumps({"ok": True, "task_types": len(RUNTIME_TYPES | NATIVE_TYPES),
                          "route_actions": len(writes) + queue_sync.call_count, "worker_catalog": True}))


def probe_team():
    """全新 Web 进程直接重跑已有 Team 父任务，不依赖 worker 预先登记。"""
    import socket
    import threading

    def forbidden(*_args, **_kwargs):
        raise AssertionError("Team 动作登记触发了执行注册、线程或外部 I/O")

    retried = []

    def retry_team(task, *, request_key=None):
        retried.append((int(task["id"]), request_key))
        return {"accepted": True, "reused": False, "task_id": 301,
                "run_id": 302, "status": "queued"}

    with ExitStack() as stack:
        directory = Path(tempfile.mkdtemp(prefix="turb-web-team-actions-"))
        stack.callback(directory.rmdir)
        stack.enter_context(patch.object(threading.Thread, "start", forbidden))
        stack.enter_context(patch.object(socket.socket, "connect", forbidden))
        stack.enter_context(patch.object(socket, "create_connection", forbidden))
        from core.storage import postgres
        stack.enter_context(patch.object(postgres, "connect", forbidden))
        stack.enter_context(patch.object(postgres, "connect_dedicated", forbidden))
        from core.operations import task_gateway
        from core.teams import execution
        stack.enter_context(patch.object(execution, "retry_task", retry_team))
        stack.enter_context(patch.object(execution, "_store", forbidden))
        stack.enter_context(patch.object(execution, "_operations", forbidden))
        with patch.object(task_gateway, "register_operation_handler", forbidden), \
                patch.object(task_gateway, "register_dispatch_handler", forbidden):
            from core.runtime.assembly import install
            from core.runtime.bootstrap import RuntimeBootstrap
            from webui.app import create_app
            runtime = install(RuntimeBootstrap("web", "team-action-fixture", directory, "b" * 40))
            runtime.controller.start()
            app = create_app(auth_code="test-web-team-actions")

        missing = []
        for task_type in execution.TASK_TYPES:
            for action in ("retry", "cancel", "terminate"):
                if not callable(task_gateway.operation_action(
                    task_type, action, source_system="team_management",
                )):
                    missing.append(f"{task_type}/{action}")
                assert task_gateway.operation_action(
                    task_type, action, source_system="native_operations",
                ) is None, (task_type, action)

        from core import operation_task_store
        from core.bulk_operations import service as bulk_service
        task = {
            "id": 301, "task_type": "team_member_leave", "source_system": "team_management",
            "team_id": 41, "status": "failed", "last_run_id": 300,
            "data": {"team_id": 41}, "runs": [{"id": 300, "status": "failed"}],
        }
        with patch.object(operation_task_store, "get_task", return_value=task), \
                patch.object(task_gateway, "operation_is_deactivated", return_value=False), \
                patch.object(bulk_service, "retry_managed_task", return_value=None):
            response = app.test_client().post(
                "/api/operations/301/retry",
                headers={"X-Auth-Code": "test-web-team-actions",
                         "Idempotency-Key": "team-cold-retry-301"},
            )
        assert response.status_code == 202, (
            response.status_code, response.get_json(), missing,
        )
        assert response.get_json() == {
            "ok": True, "accepted": True, "reused": False,
            "task_id": 301, "run_id": 302, "status": "queued",
        }
        assert retried == [(301, "team-cold-retry-301")], retried
        assert not missing, missing
        assert not runtime.controller.context.executes
        assert runtime.owner is None
        assert not task_gateway.registered_dispatch_types()
        assert not task_gateway.registered_operation_types()
        from core.operations.bulk_mutation_worker import registered_bulk_mutation_operations
        assert not registered_bulk_mutation_operations(), "Web 安装了可执行批量回调"
        print(json.dumps({"ok": True, "team_types": len(execution.TASK_TYPES),
                          "route_actions": len(retried), "worker_catalog": False}))


class WebActionCatalogTests(unittest.TestCase):
    def test_declaration_import_uses_only_the_standard_library(self):
        script = """\
import sys
from contracts.operation_definitions import OPERATION_DEFINITIONS
assert OPERATION_DEFINITIONS
assert not [name for name in sys.modules if name.split('.')[0] in {'config', 'core', 'flask', 'webui'}]
"""
        completed = subprocess.run([sys.executable, "-S", "-c", script], cwd=ROOT,
                                   capture_output=True, text=True, timeout=15)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_fresh_web_controls_existing_tasks_without_execution_registration(self):
        env = {key: value for key, value in os.environ.items()
               if key in {"PATH", "HOME", "TMPDIR", "LANG", "LC_ALL", "SYSTEMROOT"}}
        env.update(PYTHON_DOTENV_DISABLED="1", DATABASE_URL="", TURB_DB_SCHEMA="test_web_actions",
                   TURB_RUNTIME_MODE="web", TURB_ALLOW_PRODUCTION_DB="0", PYTHONPATH=str(ROOT))
        completed = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--probe"],
                                   cwd=ROOT, env=env, capture_output=True, text=True, timeout=45)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        result = json.loads(completed.stdout.strip().splitlines()[-1])
        self.assertEqual(result, {"ok": True, "task_types": 25, "route_actions": 18, "worker_catalog": True})

    def test_fresh_web_retries_team_parent_without_execution_registration(self):
        env = {key: value for key, value in os.environ.items()
               if key in {"PATH", "HOME", "TMPDIR", "LANG", "LC_ALL", "SYSTEMROOT"}}
        env.update(PYTHON_DOTENV_DISABLED="1", DATABASE_URL="", TURB_DB_SCHEMA="test_web_team_actions",
                   TURB_RUNTIME_MODE="web", TURB_ALLOW_PRODUCTION_DB="0", PYTHONPATH=str(ROOT))
        completed = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--team-probe"],
                                   cwd=ROOT, env=env, capture_output=True, text=True, timeout=45)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        result = json.loads(completed.stdout.strip().splitlines()[-1])
        self.assertEqual(result, {"ok": True, "team_types": 10, "route_actions": 1, "worker_catalog": False})


if __name__ == "__main__":
    if "--probe" in sys.argv:
        probe()
    elif "--team-probe" in sys.argv:
        probe_team()
    else:
        unittest.main()
