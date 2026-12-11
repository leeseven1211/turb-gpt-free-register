"""异常收口保留清理所见结果及远端回执围栏，使用替身运行。"""
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch, sentinel

import pytest

from core.accounts.liveness import service


@pytest.fixture
def execution():
    events = MagicMock()
    events.db.mark_account_live_check_running.return_value = True
    events.db.get_account.return_value = {"access_token": "fixture-at"}
    events.db.update_account_liveness.return_value = True
    events.activate.return_value = sentinel.activation
    events.claims.return_value = {}
    events.route.return_value = SimpleNamespace(
        proxy_url="http://route.example.test:8080", public_dict=lambda: {"network_route": "proxy"}, release=events.release,
    )
    context = SimpleNamespace(
        run_id=10, remote_request_started=events.remote_start, remote_request_receipt=events.remote_receipt,
    )

    def run(*, refresh=False):
        return service._run_live_check(
            account_id=7, email="fixture@example.test", proxy="http://route.example.test:8080",
            trigger="fixture", task_id=9, operation_context=context if refresh else None,
            force_refresh=refresh, refresh_driver="browser_roxy" if refresh else None, release_queue_slot=True,
            config_snapshot={"auth_raw_context_enabled": False, "refresh_roxy_debug_enabled": True},
        )

    with (
        patch.multiple(service, db=events.db, logger=events.logger, _append_log=events.append_log,
                       _reporter=Mock(return_value=events.reporter), _checkpoint=events.check,
                       _refresh_execution_runner=Mock(return_value=events.driver),
                       _resolve_protocol_identity=Mock(return_value=None),
                       run_probe=events.probe, token_claims=events.claims,
                       _finish_execution_cleanup=events.cleanup),
        patch("core.proxy.account_routes.acquire_account_proxy", events.route),
        patch("core.accounts.operation_results.own_account_route", side_effect=lambda _ctx, route, **_kwargs: route),
        patch("core.operations.debug.activate", events.activate),
    ):
        yield events, run


def names(events, *wanted):
    return [name for name, _, _ in events.mock_calls if name in wanted]


@pytest.mark.parametrize("cancelled,late_step", [(True, "save"), (True, "report"), (False, "save"), (False, "report")])
def test_cleanup_sees_the_same_published_result_if_cancel_or_failure_raises_again(execution, cancelled, late_step):
    events, run = execution
    interruption = service.OperationCancelled("fixture cancelled") if cancelled else RuntimeError("fixture failure")
    events.probe.side_effect = interruption
    late = service.account_task_store.OperationSettlementPending("fixture settlement")
    if late_step == "save":
        events.db.update_account_liveness.side_effect = late
    else:
        events.reporter.finish.side_effect = late

    with pytest.raises(service.account_task_store.OperationSettlementPending) as raised:
        run()
    saved = events.db.update_account_liveness.call_args.args[1]
    assert raised.value is late
    assert events.cleanup.call_args.kwargs["result"] is saved
    assert saved["status"] == ("cancelled" if cancelled else "failed")
    assert events.cleanup.call_args.kwargs["debug_cancelled"] is cancelled
    expected = ["probe", "db.update_account_liveness"]
    if late_step == "report":
        expected += ["reporter.finish"]
    assert names(events, "probe", "db.update_account_liveness", "reporter.finish", "cleanup") == [
        *expected, "cleanup",
    ]


@pytest.mark.parametrize("cancelled", [True, False])
def test_cleanup_keeps_old_result_when_remote_receipt_raise_precedes_publication(execution, cancelled):
    events, run = execution
    fresh = {"ok": True, "status": "live", "access_token": "fixture-new", "session": {}}
    events.driver.return_value = fresh
    early = service.OperationCancelled("fixture cancelled") if cancelled else RuntimeError("fixture persistence")
    # 成功结果已生成，但尚未进入有自己回执语义的业务写回。
    events.project.side_effect = early
    fence = service.account_task_store.OperationSettlementFenced("fixture receipt fence")

    def receipt(**fields):
        if fields["outcome"] == "unknown":
            raise fence

    events.remote_receipt.side_effect = receipt

    with (
        patch.object(service, "_attach_auth_projection", events.project),
        pytest.raises(service.account_task_store.OperationSettlementFenced) as raised,
    ):
        run(refresh=True)
    assert raised.value is fence
    assert [called.kwargs["outcome"] for called in events.remote_receipt.call_args_list] == [
        "response_received", "unknown",
    ]
    assert events.cleanup.call_args.kwargs["debug_cancelled"] is cancelled
    assert events.cleanup.call_args.kwargs["result"] is fresh
    assert events.cleanup.call_args.kwargs["result"]["ok"] is True
