"""直接核验执行器报告的真实阶段边界，不调用远端或生产存储。"""
from contextlib import ExitStack, nullcontext
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from core.accounts.inspection import service as inspection
from core.sales import jobs, runtime as sales, service as sales_service
from core.sales.errors import SalesError
from core.teams import execution as teams
from tests.accounts.test_account_inspection import token


def _inspection_context():
    events = []
    return SimpleNamespace(
        account_id=17, resource_family="openai_interactive", execution_fence={},
        config_snapshot={}, checkpoint=lambda: None, lease=lambda **_: nullcontext(),
        report=lambda **event: events.append(event),
    ), events


@pytest.mark.parametrize(("account", "expected"), [
    (None, ["skipped"]),
    ({"email": "fixture@example.test", "account_status": "deactivated"}, ["skipped"]),
    ({"email": "fixture@example.test", "access_token": token(9999999999)}, ["skipped"]),
])
def test_inspection_local_return_explains_unexecuted_plan(account, expected):
    context, events = _inspection_context()
    with patch.object(inspection.store, "reserve_pipeline", return_value=True), patch.object(
        inspection.accounts, "get_account", return_value=account
    ), patch.object(inspection.live_check_service, "run_account_live_check_inline") as refresh:
        result = inspection._handle(context)
    assert result.status == "success"
    assert not refresh.called
    plan = [event for event in events if event.get("stage") == "plan_check"]
    assert [event.get("state") for event in plan] == expected
    assert all(event.get("message") for event in plan)
    states = lambda stage: [event.get("state") for event in events if event.get("stage") == stage]
    local_valid = account is not None and "access_token" in account
    assert states("preflight") == ["running", "success" if local_valid else "skipped"]
    assert states("network") == ["skipped"]
    assert states("authenticate") == ["skipped"]
    assert states("token") == ["success" if local_valid else "skipped"]


@pytest.mark.parametrize(("plan", "saved", "expected"), [
    ({"ok": True, "current_plan_type": "free"}, True, "success"),
    ({"ok": False, "error": "套餐响应未确认"}, True, "failed"),
    ({"ok": True, "current_plan_type": "free"}, False, "failed"),
])
def test_inspection_plan_closes_from_its_own_query_and_writeback(plan, saved, expected):
    context, events = _inspection_context()
    trace = []
    account = {"email": "fixture@example.test", "access_token": token(1)}
    session = SimpleNamespace(proxy=None)

    def inline(**kwargs):
        trace.append("refresh")
        result = kwargs["on_authenticated"]({"ok": True, "status": "live", "access_token": "fresh"}, session)
        return {"accepted": True, "result": result}

    def save_token(*args, **kwargs):
        trace.append("token_saved")
        return True

    def query(**kwargs):
        assert kwargs["session"] is session
        assert kwargs["access_token"] == "fresh"
        trace.append("query")
        return dict(plan)

    def save_plan(*args, **kwargs):
        trace.append("plan_saved")
        return saved

    with ExitStack() as stack:
        stack.enter_context(patch.object(inspection.store, "reserve_pipeline", return_value=True))
        stack.enter_context(patch.object(inspection.accounts, "get_account", return_value=account))
        stack.enter_context(patch.object(inspection.live_check_service, "run_account_live_check_inline", side_effect=inline))
        stack.enter_context(patch.object(inspection.store, "save_liveness", side_effect=save_token))
        stack.enter_context(patch.object(inspection.plan_check_service, "_query_account_plan", side_effect=query))
        stack.enter_context(patch.object(inspection.store, "save_plan", side_effect=save_plan))
        result = inspection._handle(context)
    assert trace == ["refresh", "token_saved", "query", "plan_saved"]
    assert result.status == "success"
    assert result.summary["plan_ok"] is (expected == "success")
    assert [event.get("state") for event in events if event.get("stage") == "plan_check"] == ["running", expected]


def test_inspection_without_reusable_session_skips_plan():
    context, events = _inspection_context()
    with patch.object(inspection.store, "reserve_pipeline", return_value=True), patch.object(
        inspection.accounts, "get_account", return_value={"email": "fixture@example.test", "access_token": token(1)}
    ), patch.object(inspection.live_check_service, "run_account_live_check_inline", return_value={
        "accepted": True, "result": {"ok": True, "status": "live"},
    }), patch.object(inspection.plan_check_service, "_query_account_plan") as query:
        result = inspection._handle(context)
    assert not query.called
    assert result.status == "success" and result.summary["plan_ok"] is False
    assert [event.get("state") for event in events if event.get("stage") == "plan_check"] == ["skipped"]


@pytest.mark.parametrize(("payload", "method", "stage"), [
    ({"action": "list", "shop_id": 3, "product_id": 4, "item_chunks": [[7]]}, "execute_listing", "sales_listing"),
    ({"action": "sync", "shop_id": 3}, "execute_sync", "sales_sync"),
    ({"action": "sync", "shop_id": 3, "archive_only": True, "item_chunks": [[7]]}, "process_archives", "sales_archive"),
])
@pytest.mark.parametrize("failed", [False, True])
def test_sales_action_reports_its_own_returned_result(payload, method, stage, failed):
    events, trace = [], []
    summary = {"items": [], "total": 1, "success_count": 0 if failed else 1, "failed_count": int(failed)}
    if failed:
        summary.update(error_code="shop_auth_invalid", error_message="店铺认证未完成")
    context = SimpleNamespace(run={"data": payload}, report=lambda **event: events.append(event), checkpoint=lambda: None)

    def execute(*args, **kwargs):
        trace.append((args, kwargs))
        return dict(summary)

    with patch.object(sales, "_check_payload_owner"), patch.object(jobs, "execution", side_effect=lambda *a, **k: nullcontext()), patch.object(
        sales_service, method, side_effect=execute
    ):
        result = sales._execute(context)
    assert len(trace) == 1
    assert result.status == ("failed" if failed else "success")
    assert [(event.get("stage"), event.get("state")) for event in events] == [(stage, "running"), (stage, "failed" if failed else "success")]


def test_sales_preflight_rejection_does_not_report_action_success():
    events = []
    context = SimpleNamespace(run={"data": {"action": "sync", "shop_id": 3}}, report=lambda **event: events.append(event))
    with patch.object(jobs, "execution", side_effect=lambda *a, **k: nullcontext()), patch.object(
        sales, "_check_payload_owner", side_effect=SalesError("shop_auth_invalid", "店铺认证未完成")
    ), patch.object(jobs, "diagnostic_issue"):
        result = sales._execute(context)
    assert result.status == "failed"
    assert [(event.get("stage"), event.get("state")) for event in events] == [("sales_sync", "failed")]


def test_sales_new_terminal_report_failure_keeps_business_result_and_call_count():
    calls = []

    def report(**event):
        if event.get("state") == "success":
            raise RuntimeError("模拟新增阶段写入失败")

    context = SimpleNamespace(run={"data": {"action": "sync", "shop_id": 3}}, report=report)
    with patch.object(jobs, "execution", side_effect=lambda *a, **k: nullcontext()), patch.object(
        sales, "_check_payload_owner"
    ), patch.object(sales_service, "execute_sync", side_effect=lambda shop: calls.append(shop) or {
        "items": [], "total": 1, "success_count": 1, "failed_count": 0,
    }):
        result = sales._execute(context)
    assert calls == [3]
    assert result.status == "success"


@pytest.mark.parametrize("error_type", [inspection.OperationCancelled, inspection.task_gateway.OperationLeaseLost, PermissionError])
def test_new_phase_report_keeps_control_exceptions(error_type):
    from core.operations.phase_reporting import report_phase

    def report(**event):
        raise error_type("控制异常")

    with pytest.raises(error_type):
        report_phase(report, stage="plan_check", state="success", message="确认结果")


def test_new_phase_report_keeps_authentication_cancellation():
    from core.auth.state_machine import CancellationRequested
    from core.operations.phase_reporting import report_phase

    def report(**event):
        raise CancellationRequested("认证已取消")

    with pytest.raises(CancellationRequested):
        report_phase(report, stage="member_auth", state="success", message="确认认证结果")


def test_non_interrupting_diagnostic_preserves_required_local_settlement():
    from core.operations.phase_reporting import report_phase

    events = []

    def report(**event):
        events.append(event)
        raise inspection.OperationCancelled("诊断回调取消不得代替既有业务检查点")

    report_phase(report, non_interrupting=True, stage="persist", state="running", message="准备保存已确认远端回执")
    assert events == [{"stage": "persist", "state": "running", "message": "准备保存已确认远端回执"}]


@pytest.mark.parametrize("failures", [1, 2])
def test_outbox_round_never_reports_success_when_any_delivery_is_released_for_retry(failures):
    events, trace = [], []
    rows = [{"id": i, "kind": "team_probe", "lease_token": f"lease-{i}", "dedupe_key": f"key-{i}"} for i in range(2)]
    store = SimpleNamespace(claim_outbox=lambda **_: rows, transaction=lambda: nullcontext(),
        complete_outbox=lambda *a, **k: True,
        release_outbox=lambda identity, *a, **k: trace.append(("retry", identity)))

    def enqueue(conn, kind, payload):
        index = int(payload["dedupe_key"].split("-")[-1])
        trace.append(("enqueue", index))
        if index < failures:
            raise RuntimeError("模拟单项出站入队失败")
        return {"task_id": 9, "run_id": 10}

    context = SimpleNamespace(checkpoint=lambda: None, report=lambda **event: events.append(event),
        defer=lambda **_: {"status": "deferred"})
    with patch.object(teams, "_store", return_value=store), patch.object(teams, "enqueue_operation", side_effect=enqueue), patch.object(
        teams, "_attach_outbox_result"
    ), patch.object(teams, "reconcile_execution_projections"), patch.object(teams.gateway, "notify_dispatch"):
        result = teams._drain(context)
    assert result == {"status": "deferred"}
    assert [value for kind, value in trace if kind == "enqueue"] == [0, 1]
    assert [value for kind, value in trace if kind == "retry"] == list(range(failures))
    assert [event.get("state") for event in events if event.get("stage") == "dispatch"] == ["running", "failed"]


@pytest.mark.parametrize(("counts", "expected"), [
    ({"accepted_count": 0, "reused_count": 0, "skipped_count": 1, "failed_count": 0}, "skipped"),
    ({"accepted_count": 0, "reused_count": 0, "skipped_count": 0, "failed_count": 1}, "failed"),
    ({"accepted_count": 1, "reused_count": 0, "skipped_count": 0, "failed_count": 1}, "failed"),
])
def test_team_request_dispatch_state_uses_actual_acceptance_counts(counts, expected):
    events = []
    store = SimpleNamespace(update_join_request=lambda *a, **k: None, get_pending_join_items=lambda *a, **k: [],
        get_join_request=lambda *a: {"counts": counts}, summarize_join_execution=lambda *a: {"active_count": 0, "failed_count": 0})
    context = SimpleNamespace(run={"data": {"team_id": 1, "request_id": 2}}, task_id=3, run_id=4,
        checkpoint=lambda: None, report=lambda **event: events.append(event))
    with patch.object(teams, "_store", return_value=store), patch.object(teams, "_join_result_items", return_value=[]):
        result = teams._join_request(context)
    assert result.status == ("partial_success" if counts["failed_count"] else "success")
    assert [event.get("state") for event in events if event.get("stage") == "dispatch"] == [expected]
    assert [event.get("state") for event in events if event.get("stage") == "state_check"] == ["running", "success"]


def test_team_invite_new_diagnostic_cancellation_cannot_interrupt_confirmed_invite_writeback():
    trace = []
    team = {"id": 1, "workspace_id": "workspace", "manager_account_id": 17, "manager_revision": 1}
    invitation = {"id": 2, "invite_only": True, "membership_state": "none", "invitation_state": "none", "email_snapshot": "fixture@example.test"}

    def report(**event):
        if event.get("stage") == "persist" and event.get("state") == "running":
            raise inspection.OperationCancelled("远端邀请已确认，新增诊断不得中断原回执保存")

    def receipt(*args):
        trace.append("save")
        invitation["invitation_state"] = "pending"

    store = SimpleNamespace(get_invitation=lambda *a: invitation, transaction=lambda: nullcontext(),
        get_team=lambda *a, **k: team, reserve_capacity=lambda *a, **k: {"reserved": True})
    context = SimpleNamespace(run={"data": {"manager_revision": 1, "intent_fence": 1}}, account_id=17, run_id=19,
        checkpoint=lambda: None, lease=lambda **_: nullcontext(), report=report,
        remote_request_started=lambda *a, **k: None, remote_request_receipt=lambda **_: trace.append("confirmed"))
    adapter = SimpleNamespace(invite=lambda *a: trace.append("remote") or {"remote_invitation_id": "invite", "invitation_state": "pending"})
    with patch.object(teams, "_store", return_value=store), patch.object(teams, "_invitation_for_child", return_value=(team, invitation)), patch.object(
        teams, "_validate_target"
    ), patch.object(teams, "_snapshot", return_value={"_snapshot_result": {"members_complete": True, "invitations_complete": True}}), patch.object(
        teams, "remote_adapter", return_value=adapter
    ), patch.object(teams, "_receipt", side_effect=receipt):
        result = teams._invite(context)
    assert result.status == "success"
    assert trace == ["remote", "save", "confirmed"]
