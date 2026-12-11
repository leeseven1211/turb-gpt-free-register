"""普通 AT 探测的代理归属与写回顺序，不调用远端。"""
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from core.accounts.liveness import service


def test_rotated_probe_uses_current_route_and_leaves_final_release_to_worker():
    events = Mock()
    first = SimpleNamespace(
        proxy_url="http://first.example.test:8080", public_dict=lambda: first_context,
        release=events.release_old,
    )
    last = SimpleNamespace(
        proxy_url="http://last.example.test:8080", public_dict=lambda: last_context,
        release=events.release_final,
    )
    first_context = {"network_route": "proxy", "proxy_provider": "fixture-a", "proxy_used": first.proxy_url}
    last_context = {"network_route": "proxy", "proxy_provider": "fixture-b", "proxy_used": last.proxy_url}
    events.acquire.side_effect = [first, last]
    failure = {"http_status": 503, "error": "fixture failure", "error_category": "network"}
    success = {"ok": True, "http_status": 200, "current_plan_type": "free"}
    events.probe.side_effect = [failure, success]
    events.accounts.mark_account_live_check_running.return_value = True
    events.accounts.get_account.return_value = {"access_token": "fixture-at"}
    events.accounts.update_account_liveness.return_value = True
    snapshot = {"auth_raw_context_enabled": False, "proxy_retry_limit": 0}
    names = {
        "db": events.accounts, "_reporter": Mock(return_value=events.reporter), "_append_log": Mock(),
        "run_probe": events.probe, "check_account_plan": events.plan, "_browser_live_check_probe": events.browser,
        "token_claims": Mock(return_value={"token_expires_at": "fixture-time"}),
        "_refresh_execution_runner": Mock(side_effect=AssertionError("普通查活不得启动刷新驱动")),
    }
    with (
        patch.multiple(service, **names),
        patch("core.proxy.account_routes.acquire_account_proxy", events.acquire),
    ):
        result = service._run_live_check(
            account_id=7, email="fixture@example.test", proxy=None, trigger="fixture", config_snapshot=snapshot,
        )

    assert [item.kwargs["rotation_index"] for item in events.acquire.call_args_list] == [0, 1]
    assert [item.kwargs["route_context"] for item in events.probe.call_args_list] == [first_context, last_context]
    assert all(item.kwargs["max_attempts"] == 1 for item in events.probe.call_args_list)
    assert all(item.kwargs["probe"] is events.plan and item.kwargs["browser_probe"] is events.browser
               for item in events.probe.call_args_list)
    assert events.probe.call_args_list[0].kwargs["route_context"] is first_context
    assert events.probe.call_args_list[1].kwargs["route_context"] is last_context
    assert result["access_token"] == "fixture-at" and result["proxy_provider"] == "fixture-b"
    events.accounts.update_account_liveness.assert_called_once_with(7, result)
    assert events.reporter.finish.call_args.kwargs["status"] == "success"
    names = {"acquire", "probe", "release_old", "release_final", "accounts.update_account_liveness", "reporter.finish"}
    assert [name for name, _, _ in events.mock_calls if name in names] == [
        "acquire", "probe", "release_old", "acquire", "probe",
        "accounts.update_account_liveness", "reporter.finish", "release_final",
    ]
    assert events.release_old.call_args == call(reason="live-check-7-preflight-rotate")
    assert events.release_final.call_args == call(reason="live-check-7")


def test_successful_probe_result_is_visible_to_cleanup_if_stage_reporting_loses_the_lease():
    import pytest

    events = Mock()
    route = SimpleNamespace(
        proxy_url=None, public_dict=lambda: {"network_route": "direct"},
        release=events.release,
    )
    events.accounts.mark_account_live_check_running.return_value = True
    events.accounts.get_account.return_value = {"access_token": "fixture-at"}
    events.probe.return_value = {"ok": True, "http_status": 200}
    events.is_transport_failure.return_value = False
    loss = service.account_task_store.OperationLeaseLost("合成的执行权丢失")

    def report(stage, status, message, **_):
        if (stage, status) == ("access_token", "success"):
            raise loss

    events.reporter.stage.side_effect = report
    with (
        patch.multiple(
            service, db=events.accounts, _reporter=Mock(return_value=events.reporter),
            _append_log=Mock(), run_probe=events.probe, token_claims=Mock(return_value={}),
            _is_proxy_transport_failure=events.is_transport_failure,
        ),
        patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
    ):
        with pytest.raises(type(loss)) as caught:
            service._run_live_check(
                account_id=8, email="fixture@example.test", proxy=None, trigger="fixture",
                config_snapshot={"auth_raw_context_enabled": False},
            )

    assert caught.value is loss
    result = events.is_transport_failure.call_args.args[0]
    assert result["ok"] and result["access_token"] == "fixture-at"
    events.release.assert_called_once_with(reason="live-check-8")
    events.accounts.update_account_liveness.assert_not_called()
