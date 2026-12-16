"""查活执行按原顺序收尾，原生租约与远端调用均使用替身。"""
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, call, patch, sentinel

import pytest

from core.accounts.liveness import service


@pytest.fixture
def execution():
    events = MagicMock()
    route = SimpleNamespace(
        proxy_url="http://route.example.test:8080",
        public_dict=lambda: {"network_route": "proxy"},
        release=events.release,
    )
    events.db.mark_account_live_check_running.return_value = True
    events.db.get_account.side_effect = [
        {"access_token": "fixture-at"},
        {"access_token": "fixture-new", "live_check_status": "live", "live_check_ok": True},
    ]
    events.db.update_account_liveness.return_value = True
    events.route.return_value = route
    events.lock.__exit__.return_value = False
    events.activate.return_value = sentinel.activation
    parts = {
        "db": events.db, "_LOCK": events.lock, "_RUNNING": events.running, "_QUEUE_SLOTS": events.queue,
        "_append_log": Mock(), "_reporter": Mock(return_value=events.reporter), "_checkpoint": Mock(),
        "token_claims": Mock(return_value={}), "_resolve_protocol_identity": Mock(return_value=None),
        "_refresh_execution_runner": Mock(return_value=events.runner),
        "check_account_liveness": Mock(side_effect=AssertionError("测试必须使用替身驱动")),
        "_is_proxy_transport_failure": events.transport_failure,
    }
    events.transport_failure.return_value = False
    events.runner.return_value = {
        "ok": True, "status": "live", "access_token": "fixture-new", "session": {}, "live_check_driver": "browser_roxy",
    }
    with (
        patch.multiple(service, **parts),
        patch("core.proxy.account_routes.acquire_account_proxy", events.route),
        patch("core.accounts.operation_results.own_account_route", side_effect=lambda _ctx, route, **_kwargs: route),
        patch("core.operations.debug.activate", events.activate),
        patch("core.operations.debug.deactivate", events.deactivate),
    ):
        yield events


def run(*, queue_slot=True, proxy="http://route.example.test:8080", refresh_driver="browser_roxy"):
    context = SimpleNamespace(run_id=10, remote_request_started=Mock(), remote_request_receipt=Mock())
    return service._run_live_check(
        account_id=7, email="fixture@example.test", proxy=proxy,
        trigger="fixture", task_id=9, operation_context=context,
        force_refresh=True, refresh_driver=refresh_driver, release_queue_slot=queue_slot,
        config_snapshot={
            "auth_raw_context_enabled": False, "refresh_at_country": "JP",
            "refresh_roxy_debug_enabled": True, "roxy_fallback_enabled": False,
        },
    )


@pytest.mark.parametrize("fault,queue_slot", [(False, True), (True, False)])
def test_cleanup_releases_route_then_running_slot_and_debug(execution, fault, queue_slot):
    execution.transport_failure.return_value = fault
    assert run(queue_slot=queue_slot)["ok"]
    expected_release = {"reason": "live-check-7", **({"fault": True} if fault else {})}
    names = {"release", "lock.__enter__", "lock.__exit__", "running.add", "running.discard",
             "queue.release", "deactivate"}
    events = [item for item in execution.mock_calls if item[0] in names]
    assert events == [
        call.lock.__enter__(), call.running.add(7), call.lock.__exit__(None, None, None),
        call.release(**expected_release), call.lock.__enter__(), call.running.discard(7),
        call.lock.__exit__(None, None, None),
        *([call.queue.release()] if queue_slot else []),
        call.deactivate(sentinel.activation, status="success"),
    ]


def test_route_release_exception_propagates_and_stops_later_cleanup(execution):
    error = RuntimeError("fixture release failure")
    execution.release.side_effect = error
    with pytest.raises(RuntimeError) as raised:
        run()
    assert raised.value is error
    execution.release.assert_called_once_with(reason="live-check-7")
    execution.running.discard.assert_not_called()
    execution.queue.release.assert_not_called()
    execution.deactivate.assert_not_called()


def test_failed_rotation_release_leaves_the_same_route_for_final_cleanup(execution):
    def attempt(_email, *, proxy_supplier, **_kwargs):
        proxy_supplier(1)
        proxy_supplier(2)
        pytest.fail("线路释放失败后进入了下一次认证")

    execution.runner.side_effect = attempt
    execution.release.side_effect = [RuntimeError("fixture rotation release failure"), None]
    assert run(proxy=None, refresh_driver="protocol")["ok"] is False
    assert execution.route.call_count == 1
    assert execution.release.call_args_list == [
        call(reason="live-check-7-preflight-rotate"),
        call(reason="live-check-7"),
    ]


def test_cleanup_releases_debug_activation_if_preflight_reporting_raises(execution):
    def report(stage, state, *_args, **_kwargs):
        if stage == "preflight" and state == "success":
            raise RuntimeError("fixture preflight report failure")

    execution.reporter.stage.side_effect = report
    assert run()["ok"] is False
    execution.route.assert_not_called()
    execution.deactivate.assert_called_once_with(sentinel.activation, status="failed")


def test_credential_wrapper_keeps_private_reference_and_publishes_email_marking(execution):
    marker = {"status": "marked", "cause_code": "email_resource_invalid"}
    private_marker = {**marker, "private_credential": "fixture-private"}

    def mark(_account_id, _email, result, **_kwargs):
        result["email_invalid_marking"] = private_marker

    with (
        patch("core.storage.accounts.credential_results.capture_reference", return_value=sentinel.reference),
        patch("core.accounts.email_invalid.mark_invalid_email_result", side_effect=mark),
    ):
        result = run()
    assert result["ok"]
    assert result["email_invalid_marking"] == marker
    stored = execution.db.update_account_liveness.call_args.args[1]
    assert stored.credential_reference is sentinel.reference
    assert "credential_reference" not in result
    summary = execution.reporter.finish.call_args.kwargs["result_summary"]
    assert summary["email_invalid_marking"] == marker
    assert "credential_reference" not in summary
