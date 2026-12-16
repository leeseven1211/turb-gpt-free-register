"""统一刷新驱动的线路、回调与旧冻结任务边界。"""
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from core.accounts.liveness.execution_preflight import ExecutionPreflight
from core.accounts.liveness.refresh_execution import bind_refresh_runner, execute_primary_refresh


def execute(driver, *, proxy=None, completion_auth=False, reuse_session=False):
    runner = Mock(return_value={"ok": True})
    entry = SimpleNamespace(
        _refresh_execution_runner=Mock(return_value=runner), _append_log=Mock(), _checkpoint=Mock(),
    )
    routes = SimpleNamespace(
        acquire_retry=Mock(return_value="fixture-route"),
        acquire_explicit=Mock(return_value="fixture-route"), refresh_country="US", view={},
    )
    callback = Mock()
    result = execute_primary_refresh(
        entry, selected_refresh_driver=driver, routes=routes, proxy=proxy,
        email="fixture@example.test", trigger="fixture", reporter=Mock(), operation_context=object(),
        auth_context_recorder=object(), refresh_authenticated_hook=callback,
        invoke_refresh=lambda call, **kwargs: call(lambda: None), protocol_identity={"device_id": "fixture"},
        account_id=7, reuse_session=reuse_session, force_refresh=True,
        completion_auth=completion_auth, publish_result=Mock(),
    )
    assert result["ok"] is True
    return runner.call_args.kwargs, routes, entry


@pytest.mark.parametrize("proxy", [None, "fixture-route"])
def test_protocol_preserves_fresh_session_and_callback_recovery_on_both_routes(proxy):
    arguments, routes, entry = execute("protocol", proxy=proxy)
    assert arguments["reuse_session"] is False
    assert arguments["account_id"] == 7
    assert arguments["callback_recovery"] is True
    arguments["callback_checkpoint"]()
    assert entry._checkpoint.call_count == 2
    if proxy is None:
        assert arguments["proxy_supplier"] is routes.acquire_retry
        routes.acquire_explicit.assert_not_called()
    else:
        routes.acquire_explicit.assert_called_once_with()
        assert "proxy_supplier" not in arguments


def test_completion_owns_its_callback_policy():
    arguments, _, _ = execute("protocol", completion_auth=True)
    assert "callback_recovery" not in arguments
    assert "callback_checkpoint" not in arguments


@pytest.mark.parametrize("proxy", [None, "fixture-route"])
def test_rust_keeps_native_country_and_receives_no_python_callback_policy(proxy):
    arguments, _, _ = execute("rust", proxy=proxy)
    assert arguments["country"] == "US"
    assert arguments["reuse_session"] is False
    assert "callback_recovery" not in arguments
    assert "callback_checkpoint" not in arguments


@pytest.mark.parametrize("driver", ["legacy", "protocol_v2", "protocol_v3", "v1", "v2", "v3"])
def test_retired_driver_cannot_enter_runtime_dispatch(driver):
    with pytest.raises(ValueError, match="已退役"):
        bind_refresh_runner(SimpleNamespace(), driver)


def test_canonical_python_binding_resolves_unified_entry():
    from core.accounts.liveness.protocol import refresh
    assert bind_refresh_runner(SimpleNamespace(), "protocol") is refresh.refresh_access_token


def test_direct_worker_preflight_rejects_original_frozen_snapshot_before_route_binding():
    reporter, routes = Mock(), Mock()
    entry = SimpleNamespace(_resolve_refresh_driver=Mock())
    context = SimpleNamespace(run={"data": {
        "refresh_driver": "v2", "config_snapshot": {"refresh_protocol_version": "v2"},
    }})
    preflight = ExecutionPreflight(entry, reporter, context, {"refresh_driver": "protocol"})
    with pytest.raises(ValueError, match="旧任务冻结的刷新协议已退役"):
        preflight.prepare(
            account_id=7, email="fixture@example.test", proxy=None, force_refresh=True,
            driver=None, refresh_driver="protocol", routes=routes,
        )
    reporter.start.assert_not_called()
    routes.bind_acquisition.assert_not_called()
    entry._resolve_refresh_driver.assert_not_called()
