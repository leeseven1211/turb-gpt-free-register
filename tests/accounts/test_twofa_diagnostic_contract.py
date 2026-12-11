"""待确认的旧 2FA 激活与本次提交事实分别记录。"""
from contextlib import ExitStack, nullcontext
import logging
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock, Mock, call, patch
import uuid

from flask import Flask
import pytest

from core import db, operation_task_store
from core.accounts import operation_results, operation_settings, setup_execution
from core.codex import retry_service
from core.operations import operation_run_dispatcher, run_log, runtime, task_gateway
from core.storage.operations import legacy_task_store, projection
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from webui import runtime as web_runtime
from webui.routes import operations


def _use_native_twofa_handler(test_case):
    # 原生往返直接走 gateway 的执行入口，只需临时替换执行 handler。
    test_case.enterContext(patch.dict(
        task_gateway._OPERATION_HANDLERS, {"twofa_setup": setup_execution.handle_native_account_setup},
    ))


def test_native_twofa_fixture_restores_previously_registered_handler(monkeypatch):
    registry_names = (
        "_OPERATION_HANDLERS", "_OPERATION_HANDLER_ALLOWLISTS", "_OPERATION_ACTIONS",
        "_OPERATION_ACTION_SOURCES", "_DISPATCH_HANDLERS", "_DISPATCH_CAPACITY_HANDLERS",
    )
    with ExitStack() as isolated_registries:
        for name in registry_names:
            isolated_registries.enter_context(patch.dict(getattr(task_gateway, name), clear=True))
        monkeypatch.setattr(operation_run_dispatcher, "_RUN_DISPATCH_WAKE", Mock())
        task_gateway.register_operation_handler(
            "twofa_setup", Mock(), config_allowlist={"fixture": "FIXTURE"},
            retry_handler=Mock(), cancel_handler=Mock(), source_systems=("webui_runtime",),
            dispatch_capacity_key=Mock(), dispatch_capacity_limit=Mock(),
        )
        before = {name: dict(getattr(task_gateway, name)) for name in registry_names}
        test_case = TestCase()

        try:
            _use_native_twofa_handler(test_case)
            assert task_gateway._OPERATION_HANDLERS["twofa_setup"] is setup_execution.handle_native_account_setup
        finally:
            test_case.doCleanups()

        assert {name: getattr(task_gateway, name) for name in registry_names} == before


@pytest.fixture
def pending_account(monkeypatch):
    account = {
        "id": 42, "email": "fixture@example.test", "totp_secret": "",
        "extra_json": {"totp_pending_secret": "fixture-candidate"},
    }
    route = Mock(proxy_url="http://fixture.invalid", mode="pool", provider="test", region="JP")
    route.public_dict.return_value = {"network_route": "proxy"}
    monkeypatch.setattr(retry_service.db, "get_account_by_email", Mock(return_value=account))
    monkeypatch.setattr(retry_service, "check_stop_requested", Mock())
    for name in ("create_task", "start_task", "append_event", "finish_task"):
        monkeypatch.setattr(retry_service.account_task_store, name, Mock())
    monkeypatch.setattr(retry_service.account_task_store, "get_task", Mock(return_value={}))
    monkeypatch.setattr("config.reload_all", Mock())
    monkeypatch.setattr("core.proxy.account_routes.acquire_account_proxy", Mock(return_value=route))
    return account


@pytest.mark.parametrize("observer_error", [None, RuntimeError("测试观察写入失败")])
def test_native_pending_preserves_normal_stage_and_cancellation_track(pending_account, tmp_path, observer_error):
    network_event = {"id": 501, "run_id": 91, "event_uuid": "network-success", "event_type": "stage.success"}
    reporter = Mock(side_effect=[None, network_event])
    observer = Mock(return_value={"id": 502, "run_id": 91}, side_effect=observer_error)
    checker = Mock(return_value=False)
    token = runtime.CancellationToken(91, "fixture-execution", checker, poll_interval=0)
    with runtime.operation_context(token, reporter=reporter, observer=observer):
        result = retry_service.run_twofa_worker(
            pending_account["email"], task_id=0, manage_task=False, steps={"twofa"},
            target_log_path=tmp_path / "run.jsonl", clear_log=False,
        )

    assert [(c.kwargs["stage"], c.kwargs["state"]) for c in reporter.call_args_list] == [
        ("network", "running"), ("network", "success"),
    ]
    assert checker.call_args_list == [call(91, "fixture-execution"), call(91, "fixture-execution")]
    assert result["status"] == "failed"
    assert result["remote_receipt_state"] == "unknown"
    assert result["mutation_submitted"] is False
    observer.assert_called_once()
    assert observer.call_args.kwargs["stage"] == "twofa"
    diagnostic = result["diagnostic"]
    assert diagnostic["last_observed_stage"] == "network"
    assert diagnostic["last_success"]["evidence_ref"]["event_id"] == "501"
    primary = diagnostic["primary"]
    assert primary["location"]["stage"] == "twofa"
    assert primary["location"]["evidence_ref"].get("event_id") != "501"
    assert primary["location"]["evidence_ref"]["kind"] == ("event" if observer_error is None else "run_result")


def test_zero_id_without_operation_context_creates_no_task(pending_account, tmp_path):
    result = retry_service.run_twofa_worker(
        pending_account["email"], task_id=0, manage_task=False, steps={"twofa"},
        target_log_path=tmp_path / "run.jsonl", clear_log=False,
    )
    retry_service.account_task_store.create_task.assert_not_called()
    retry_service.account_task_store.append_event.assert_not_called()
    assert result["diagnostic"]["primary"]["location"]["evidence_ref"] == {"kind": "run_result"}
    assert result["diagnostic"]["last_observed_stage"] == "network"
    assert result["diagnostic"].get("last_success") is None


def test_positive_id_observes_its_legacy_run_and_keeps_terminal_summary(pending_account, tmp_path):
    reporter = Mock()
    native_observer = Mock()
    legacy_observer = Mock(return_value={"id": 502, "run_id": 91})
    legacy_network_uuid = "legacy-network-event-uuid"
    retry_service.account_task_store.append_event.side_effect = [None, {"event_uuid": legacy_network_uuid}]
    token = runtime.CancellationToken(92, "fixture-other-execution", Mock(return_value=False), poll_interval=0)
    with runtime.operation_context(token, reporter=reporter, observer=native_observer), patch(
        "core.storage.operations.observations.record_legacy_observation", legacy_observer,
    ):
        result = retry_service.run_twofa_worker(
            pending_account["email"], task_id=42, steps={"twofa"},
            target_log_path=tmp_path / "run.jsonl", clear_log=False,
        )

    reporter.assert_not_called()
    native_observer.assert_not_called()
    token.checker.assert_not_called()
    legacy_observer.assert_called_once()
    assert legacy_observer.call_args.args == (42,)
    assert legacy_observer.call_args.kwargs["stage"] == "twofa"
    assert [(c.args[0], c.kwargs["state"]) for c in retry_service.account_task_store.append_event.call_args_list] == [
        (42, "running"), (42, "success"),
    ]
    assert not retry_service.account_task_store.append_event.call_args_list[0].kwargs.get("return_event_ref")
    assert retry_service.account_task_store.append_event.call_args_list[1].kwargs["return_event_ref"] is True
    assert result["diagnostic"]["last_success"]["evidence_ref"] == {"kind": "event", "event_uuid": legacy_network_uuid}
    finish = retry_service.account_task_store.finish_task.call_args.kwargs
    assert finish["status"] == "failed"
    assert finish["result_summary"]["cause_code"] == "account_action_request_unknown"
    assert finish["result_summary"]["step_results"]["twofa"]["remote_receipt_state"] == "unknown"
    assert "diagnostic" not in finish["result_summary"]
    assert "diagnostic" not in finish["result_summary"]["step_results"]["twofa"]
    assert finish["diagnostic"] == result["diagnostic"]


def test_unknown_receipt_keeps_diagnostic_through_native_terminal_result(pending_account, tmp_path):
    context = SimpleNamespace(
        run={"data": {"steps": ["twofa"]}, "log_file": str(tmp_path / "run.jsonl")},
        task_type="twofa_setup", config_snapshot={}, task_id=90, run_id=91,
        execution_fence={"run_id": 91}, account_id=42, email=pending_account["email"],
        report=Mock(), finished=False, last_result=None, lease=Mock(return_value=nullcontext()),
        remote_request_started=Mock(), remote_request_receipt=Mock(), finish=Mock(),
    )
    with patch.object(operation_settings, "completion_settings_from_snapshot", return_value={"twofa_driver": "protocol"}), \
         patch("core.runtime.capabilities.browser_enabled", return_value=True):
        result = setup_execution.handle_native_account_setup(context).as_dict()

    context.remote_request_started.assert_called_once_with(
        "account_setup", intent_kind="remote_write", request_id="account-setup:91",
        detail={"steps": ["twofa"], "checkpoint": "setup_dispatch"},
    )
    context.remote_request_receipt.assert_called_once_with(
        outcome="unknown", action="account_setup", request_id="account-setup:91",
        detail={"remote_response_received": True, "remote_result_confirmed": False,
                "setup_step_receipts": [{"step": "twofa", "ok": False, "receipt_state": "unknown"}]},
    )
    assert result["status"] == "request_unknown"
    assert result["result_summary"]["cause_code"] == "account_action_request_unknown"
    assert result["result_summary"]["remote_receipt_state"] == "unknown"
    assert "diagnostic" not in result["result_summary"]
    assert result["diagnostic"]["actions"][0]["submission"] == "not_submitted"
    assert result["diagnostic"]["related_causes"][0]["relation"] == "historical"


def test_account_adapter_keeps_diagnostic_outside_business_summary():
    diagnostic = {"actions": [{"operation": "mfa_activate", "submission": "not_submitted"}]}
    result = operation_results.safe_operation_result({
        "status": "failed", "error_code": "account_action_request_unknown", "diagnostic": diagnostic,
    }).as_dict()
    assert result["result_summary"] == {"status": "failed", "cause_code": "account_action_request_unknown"}
    assert result["diagnostic"] == diagnostic


def test_legacy_finish_forwards_only_diagnostic_to_canonical_projection(monkeypatch):
    cursor = MagicMock()
    cursor.__enter__.return_value = cursor
    cursor.fetchone.side_effect = [
        {"batch_id": None, "started_at": None, "log_file": None}, {"id": 56},
    ]
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value = cursor
    monkeypatch.setattr(legacy_task_store, "_connect", lambda: connection)
    monkeypatch.setattr(legacy_task_store, "init", Mock())
    monkeypatch.setattr(legacy_task_store.postgres_store, "schema_name", lambda: legacy_task_store._SCHEMA)
    append_log = Mock()
    monkeypatch.setattr(legacy_task_store.task_run_log, "append", append_log)
    sync = Mock()
    monkeypatch.setattr(projection, "sync_account_task", sync)
    summary = {"cause_code": "account_action_request_unknown"}
    diagnostic = {"actions": [{"operation": "mfa_activate", "submission": "not_submitted"}]}

    legacy_task_store.finish_task(
        42, status="failed", message="账号配置重试失败", error="原激活待确认",
        result_summary=summary, diagnostic=diagnostic,
    )

    assert all("mfa_activate" not in repr(entry) for entry in cursor.execute.call_args_list)
    assert append_log.call_args.kwargs["fields"] == summary
    sync.assert_called_once_with(42, diagnostic=diagnostic)


@pytest.mark.parametrize("return_event_ref", [None, True])
def test_legacy_stage_only_returns_persisted_event_uuid_on_request(monkeypatch, return_event_ref):
    cursor = MagicMock()
    cursor.__enter__.return_value = cursor
    cursor.fetchone.side_effect = [{"log_file": None}, {"id": 56}]
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value = cursor
    monkeypatch.setattr(legacy_task_store, "_connect", lambda: connection)
    monkeypatch.setattr(legacy_task_store, "init", Mock())
    sync = Mock()
    append_log = Mock()
    monkeypatch.setattr(legacy_task_store, "_sync_operation_task", sync)
    monkeypatch.setattr(legacy_task_store.task_run_log, "append", append_log)
    kwargs = {"return_event_ref": True} if return_event_ref else {}

    event = task_gateway.append_event(42, stage="network", state="success", message="已分配线路", **kwargs)

    expected_uuid = uuid.uuid5(uuid.NAMESPACE_URL, "turb-console:event:account_action_events:56").hex
    assert append_log.call_args.kwargs["event_uuid"] == expected_uuid
    assert cursor.execute.call_count == 2
    sync.assert_called_once_with(42)
    assert event == ({"event_uuid": expected_uuid} if return_event_ref else None)


class TwofaDiagnosticRoundTripTests(PostgresTestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        self.addCleanup(run_log.clear_current_context)
        legacy_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()
        self.email = "pending-twofa@example.test"
        self.account_id = db.insert_account(email=self.email, access_token="fixture-at")
        self.assertTrue(db.stage_account_totp_secret(self.email, "fixture-candidate"))
        app = Flask(__name__)
        app.register_blueprint(operations.create_operations_blueprint(web_runtime.WebUIContext(app, logging.getLogger(__name__))))
        self.client = app.test_client()

        route = Mock(proxy_url="http://fixture.invalid", mode="pool", provider="test", region="JP")
        route.public_dict.return_value = {"network_route": "proxy"}
        self.enterContext(patch("config.reload_all"))
        self.enterContext(patch("core.proxy.account_routes.acquire_account_proxy", return_value=route))
        self.enroll = self.enterContext(patch("core.accounts.export.setup_2fa_protocol"))
        self.open_browser = self.enterContext(patch("core.codex.roxy.oauth.run_roxy_chatgpt_account_action"))

    def _read_trace(self, task_id, run_id):
        detail = self.client.get(f"/api/operations/{task_id}")
        self.assertEqual(200, detail.status_code)
        task = detail.get_json()["task"]
        run = next(item for item in task["runs"] if str(item["id"]) == str(run_id))
        events_api = self.client.get(f"/api/operations/{task_id}/runs/{run_id}/events")
        self.assertEqual(200, events_api.status_code)
        events = events_api.get_json()["items"]
        success = next(item for item in events if item["event_type"] == "stage.success" and item["stage"] == "network")
        observed = [item for item in events if item["event_type"] == "diagnostic.observation"]
        self.assertEqual(1, len(observed))
        self.assertEqual("twofa", observed[0]["stage"])
        self.assertEqual(str(run_id), str(observed[0]["run_id"]))
        progress_api = self.client.get(f"/api/operations/{task_id}/runs/{run_id}/progress")
        self.assertEqual(200, progress_api.status_code)
        progress = progress_api.get_json()["progress"]
        network = next(step for step in progress["main_steps"] if step["step_id"] == "network")
        self.assertEqual("success", network["state"])
        return task, run, progress, success, observed[0]

    def _assert_diagnostic(self, diagnostic, success, observed):
        primary = diagnostic["primary"]
        self.assertEqual("twofa_prior_activation_unconfirmed", primary["reason_code"])
        location = primary["location"]
        self.assertEqual("set_twofa", location["step_id"])
        self.assertEqual("twofa", location["stage"])
        self.assertEqual("twofa_candidate_check", location["operation"])
        self.assertEqual(str(observed["id"]), location["evidence_ref"]["event_id"])
        self.assertNotEqual(str(success["id"]), location["evidence_ref"]["event_id"])
        self.assertEqual("not_submitted", diagnostic["actions"][0]["submission"])
        self.assertEqual("historical", diagnostic["related_causes"][0]["relation"])
        self.assertIsNone(diagnostic["related_causes"][0]["run_id"])

    def test_native_pending_observation_reaches_terminal_receipt_and_api(self):
        self.enterContext(patch("core.runtime.capabilities.browser_enabled", return_value=True))
        self.enterContext(patch.object(operation_settings, "completion_settings_from_snapshot", return_value={"twofa_driver": "protocol"}))
        _use_native_twofa_handler(self)
        fixture = install_native_settlement_fixture(self)
        created = operation_task_store.create_runtime_task(
            task_type="twofa_setup", account_id=self.account_id, email=self.email, trigger="test",
            data={"steps": ["twofa"]},
        )
        task_id, run_id = created["id"], created["run"]["id"]
        result = task_gateway._execute_operation_handler("twofa_setup", run_id)
        fixture.wait_for_run_released(run_id)

        self.assertEqual("attention_required", result["database_status"], result)
        self.assertEqual(1, result["diagnostic_revision"])
        _, run, progress, success, observed = self._read_trace(task_id, run_id)
        stored = operation_task_store.get_run(run_id)
        self.assertEqual("unknown", stored["result_summary"]["remote_receipt_state"])
        self.assertEqual("account_action_request_unknown", stored["result_summary"]["cause_code"])
        self.assertEqual(stored["execution_id"], observed["detail"]["execution_id"])
        self.assertEqual(result["diagnostic"], stored["diagnostic"])
        self.assertEqual(stored["diagnostic"], run["diagnostic"])
        self._assert_diagnostic(run["diagnostic"], success, observed)
        self.assertEqual(str(success["id"]), run["diagnostic"]["last_success"]["evidence_ref"]["event_id"])
        self.assertEqual("twofa", progress["failure"]["stage"])
        self.assertNotEqual(str(success["id"]), str(progress["failure"].get("event_id")))
        self.enroll.assert_not_called()
        self.open_browser.assert_not_called()

    def test_legacy_pending_observation_reaches_its_own_projected_run(self):
        legacy_id = legacy_task_store.create_task(
            task_type="twofa_retry", account_id=self.account_id, email=self.email, trigger="test",
        )
        retry_service.run_twofa_worker(self.email, task_id=legacy_id, steps={"twofa"}, clear_log=False)
        old = legacy_task_store.get_task(legacy_id)
        self.assertEqual("failed", old["status"])
        self.assertEqual("account_action_request_unknown", old["result_summary"]["cause_code"])
        self.assertNotIn("diagnostic", old["result_summary"])
        projected = operation_task_store.find_task_by_source("account_action_tasks", str(legacy_id))
        task, run, _, success, observed = self._read_trace(projected["id"], projected["last_run_id"])
        self.assertEqual(1, run["diagnostic_revision"])
        self._assert_diagnostic(run["diagnostic"], success, observed)
        self.assertEqual(str(success["id"]), run["diagnostic"]["last_success"]["evidence_ref"]["event_id"])
        self.assertEqual("retry", task["next_actions"][0]["action"])
        self.enroll.assert_not_called()
        self.open_browser.assert_not_called()
