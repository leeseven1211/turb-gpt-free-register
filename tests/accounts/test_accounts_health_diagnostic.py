"""账号维护按已经观察到的步骤输出诊断。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from core.accounts.liveness import service as live
from core.accounts.plans import service as plans


def test_unavailable_liveness_preserves_terminal_summary_and_records_preflight():
    unavailable = {"error_code": "browser_unavailable_on_deployment", "error": "当前部署不支持浏览器"}
    context = SimpleNamespace(account_id=7, run={"data": {"force_refresh": True}}, config_snapshot={})
    with patch.object(live, "deployment_unavailable", return_value=unavailable):
        result = live._handle_live_operation(context)
    assert result.status == "failed"
    assert dict(result.summary) == unavailable
    assert result.diagnostic["primary"]["reason_code"] == "browser_unavailable_on_deployment"
    assert result.diagnostic["primary"]["location"]["stage"] == "preflight"


def test_plan_preflight_without_token_records_no_remote_submission():
    context = SimpleNamespace(account_id=7, task_id=5, run={"data": {}}, config_snapshot={},
                              report=Mock(return_value=None), finish=Mock())
    with patch.object(plans.db, "get_account", return_value={"access_token": "", "email": "fixture@example.test"}), \
         patch.object(plans.db, "update_account_plan_check") as update:
        plans._handle_plan_operation(context)
    assert update.call_count == 1
    finished = context.finish.call_args.kwargs
    assert finished["status"] == "failed"
    assert finished["error"] == "账号缺少 access_token"
    assert finished["diagnostic"]["primary"]["reason_code"] == "token_missing"
    assert finished["diagnostic"]["actions"][0]["submission"] == "not_submitted"


def test_inspection_keeps_success_with_independent_plan_http_issue():
    from contextlib import nullcontext
    from core.accounts.inspection import service as inspection

    context = SimpleNamespace(account_id=7, config_snapshot={}, resource_family="inspection",
                              execution_fence={}, lease=Mock(return_value=nullcontext()),
                              checkpoint=Mock(), report=Mock())
    account = {"email": "fixture@example.test", "access_token": "expired"}

    def run_inline(**kwargs):
        result = kwargs["on_authenticated"]({"ok": True, "access_token": "fresh"}, SimpleNamespace(proxy=None))
        return {"result": result}

    with patch.object(inspection.store, "reserve_pipeline", return_value=True), \
         patch.object(inspection.accounts, "get_account", return_value=account), \
         patch.object(inspection.store, "save_liveness", return_value=True), \
         patch.object(inspection.store, "save_plan", return_value=True), \
         patch.object(inspection.live_check_service, "run_account_live_check_inline", side_effect=run_inline), \
         patch.object(inspection.plan_check_service, "_query_account_plan",
                      return_value={"ok": False, "http_status": 429, "error": "HTTP 429"}) as query:
        result = inspection._handle(context)
    assert query.call_count == 1
    assert result.status == "success"
    assert result.summary["live_ok"] is True
    assert result.summary["plan_ok"] is False
    assert result.diagnostic["primary"] is None
    issue = result.diagnostic["issues"][0]
    assert issue["reason_code"] == "plan_http_rate_limited"
    assert issue["evidence"]["http_status"] == 429


def test_inline_auth_diagnostic_uses_underlying_mfa_action_and_safe_transport():
    from core.operations.diagnostics.adapters.accounts_health import liveness_observation

    result = {"ok": False, "error_code": "password_rejected_email_fallback_failed"}
    auth = {
        "operation": "password_email_fallback", "cause_operation": "mfa_verify",
        "cause_code": "mfa_verify_failed", "http_status": 429, "response_observed": True,
        "request_body": "fixture-sensitive-value",
    }
    observation = liveness_observation(result, status="failed", refresh=True, diagnostics=auth)
    primary = observation["primary"]
    assert primary["reason_code"] == "mfa_verify_http_rate_limited"
    assert primary["location"]["stage"] == "mfa_challenge"
    assert primary["location"]["operation"] == "mfa_verify"
    assert primary["evidence"]["http_status"] == 429
    assert "fixture-sensitive-value" not in str(observation)


def test_refresh_local_receipt_does_not_overstate_failed_readback():
    from core.operations.diagnostics.adapters.accounts_health import refresh_action

    boundary = {
        "receipt_outcome": "local_commit_required",
        "request_id": "refresh:fixture",
        "diagnostic_receipt_detail": {"remote_result_confirmed": True, "local_business_writeback_confirmed": True},
    }
    action = refresh_action(boundary, {}, {})
    assert action["business_result"] == "confirmed_success"
    assert action["local_result"] == "saved"


@pytest.mark.parametrize("received,expected", [(True, "received"), (False, "not_received")])
def test_unknown_refresh_receipt_keeps_observed_response(received, expected):
    from core.operations.diagnostics.adapters.accounts_health import refresh_action

    context = SimpleNamespace(remote_request_receipt=Mock())
    boundary = {"action": "token_refresh", "request_id": "refresh:fixture"}
    live._record_refresh_receipt(context, boundary, "unknown", {"response_observed": received})
    action = refresh_action(boundary, {}, {})
    assert context.remote_request_receipt.call_args.kwargs["detail"] == {"response_observed": received}
    assert action["response"] == expected
    assert action["submission"] == "unobserved"
    assert action["business_result"] == "unconfirmed"
    assert action["local_result"] == "unobserved"


@pytest.mark.parametrize("field", ["cause_code", "error_code"])
def test_unknown_structured_auth_reason_is_kept_with_other_known_evidence(field):
    from core.operations.diagnostics.adapters.accounts_health import liveness_observation
    from core.operations.diagnostics.normalize import normalize_diagnostic

    result = {"ok": False, field: "new_provider_error", "error": "secret message"}
    observation = liveness_observation(result, status="failed", refresh=True)
    assert observation["primary"]["reason_code"] == "new_provider_error"
    assert observation["primary"]["resolution"] == "missing"
    assert "secret message" not in str(observation)
    with_known = liveness_observation(
        result, status="failed", refresh=True, diagnostics={
            "operation": "mfa_verify", "cause_code": "mfa_verify_failed", "http_status": 429,
        },
    )
    complete = normalize_diagnostic(context={"status": "failed"}, observation=with_known, evidence=[], legacy={})
    assert complete["primary"]["reason_code"] == "mfa_verify_http_rate_limited"
    assert [(issue["reason_code"], issue["resolution"]) for issue in complete["issues"]] == [
        ("new_provider_error", "missing"),
    ]


@pytest.mark.parametrize("entry", ["native", "legacy", "inline", "registration"])
@pytest.mark.parametrize("raises", [False, True])
def test_plan_terminal_writeback_preserves_query_and_original_result(entry, raises):
    context = SimpleNamespace(task_id=5, run_id=6, account_id=7, checkpoint=Mock(), report=Mock(), finish=Mock())
    route = SimpleNamespace(proxy_url="fixture-route", public_dict=lambda: {}, release=Mock())
    query_result = {"ok": True, "http_status": 200, "current_plan_type": "free"}
    account = {"email": "fixture@example.test", "access_token": "fixture-at"}

    with ExitStack() as stack:
        for name, value in (("mark_account_plan_check_running", True), ("claim_account_plan_check", True),
                            ("get_account", account), ("account_is_deactivated", False)):
            stack.enter_context(patch.object(plans.db, name, return_value=value))
        for item in (
            patch.object(plans, "_query_account_plan", return_value=query_result),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch("core.accounts.operation_results.own_account_route", return_value=route),
            patch.object(plans, "_log_plan_result"),
            patch.object(plans, "_reconcile_extract_payment_after_plan"),
        ):
            stack.enter_context(item)
        finish = stack.enter_context(patch.object(plans.account_task_store, "finish_task"))
        stack.enter_context(patch.object(plans.account_task_store, "create_task", return_value=5))
        stack.enter_context(patch.object(plans.account_task_store, "start_task"))
        stack.enter_context(patch.object(plans.account_task_store, "append_event"))
        stack.enter_context(patch.object(plans, "get_config_snapshot", return_value={"PLAN_CHECK_COUNTRIES": []}))
        write = stack.enter_context(patch.object(
            plans.db, "update_account_plan_check",
            side_effect=[RuntimeError("写回故障"), True] if raises else None,
            return_value=False,
        ))
        common = {"account_id": 7, "email": account["email"], "access_token": account["access_token"]}
        if entry == "inline":
            reply = plans.run_account_plan_check_inline(**common, operation_context=context, trigger="extract")
            assert reply["accepted"] is True
            result = reply["result"]
            observation = reply.get("diagnostic")
            context.finish.assert_not_called()
        elif entry == "registration":
            result = plans.check_registration_account_plan(**common, proxy="fixture-route")
            observation = finish.call_args.kwargs.get("diagnostic")
        else:
            result = plans._run_plan_check(
                **common, proxy="fixture-route", task_id=5, trigger="manual", timezone_offset_min="-",
                operation_context=context if entry == "native" else None, config_snapshot={},
            )
            observation = (context.finish if entry == "native" else finish).call_args.kwargs.get("diagnostic")

    if entry != "inline":
        settled = (context.finish if entry == "native" else finish).call_args.kwargs
        assert settled["status"] == ("failed" if raises else "success")
        assert settled["error"] == ("RuntimeError: 写回故障" if raises else None)
    assert write.call_count == (2 if raises else 1)
    assert result["ok"] is (not raises)
    assert "写回故障" in result.get("error", "") if raises else result["http_status"] == 200
    assert observation["last_success"]["stage"] == "plan_check"
    if raises:
        problem = observation["primary"]
        assert problem["evidence"]["exception_type"] == "RuntimeError"
    else:
        assert observation["primary"] is None
        problem, = observation["issues"]
    assert problem["reason_code"] == "plan_local_commit_failed"
    assert problem["location"]["operation"] == "plan_writeback"


def test_snapshot_creates_diagnostic_from_actual_terminal_run_before_leaving_cursor():
    from core.storage.accounts import inspections
    from core.storage.operations import diagnostic_bulk

    run = {"id": 50, "task_id": 40, "status": "failed",
           "result_summary": {"inspection_outcome": "rejected"}}
    cursor = Mock()
    rows = iter([[{"account_id": 7}], [{"id": 40, "task_uuid": "fixture-task"}],
                 [{"id": 50, "task_id": 40}], [run]])
    cursor.fetchall.side_effect = lambda: next(rows)
    with patch.object(inspections.uuid, "uuid4", return_value=SimpleNamespace(hex="fixture-task")), \
         patch.object(inspections.task_run_log, "append"), \
         patch.object(diagnostic_bulk, "write_terminal_run_diagnostics_cur") as write:
        inspections._create_children(cursor, accounts=[{"id": 7, "email": "fixture@example.test", "deactivated": False}],
                                     batch_id=2, parent_id=3, config_snapshot={})
    write.assert_called_once()
    assert write.call_args.args == (cursor,)
    assert list(write.call_args.kwargs["observations"]) == [run["id"]]
    assert write.call_args.kwargs["observations"][run["id"]]["primary"]["reason_code"] == "account_busy"


@pytest.mark.parametrize("raises", [False, True])
def test_country_plan_terminal_writeback_keeps_existing_country_result(raises):
    from core.storage.accounts import plan_countries

    context = SimpleNamespace(task_id=5, run_id=6, account_id=7, checkpoint=Mock(), report=Mock(), finish=Mock())
    rows = [{"country": "JP", "status": "success", "result": {"ok": True, "http_status": 200}}]
    progress = {"countries": {"JP": {"pending": False, "history": []}}, "max_attempts": 1}
    with (
        patch.object(plan_countries, "mark_country_task_running", return_value=True),
        patch.object(plan_countries, "initialize_country_checks", return_value=(rows, progress)),
        patch.object(plan_countries, "finish_unfinished_countries", return_value=rows),
        patch.object(plan_countries, "save_country_summary",
                     side_effect=[RuntimeError("写回故障"), True] if raises else None, return_value=False) as write,
    ):
        result = plans._run_plan_check(
            account_id=7, email="fixture@example.test", access_token="fixture-at", proxy=None, task_id=5,
            trigger="manual", timezone_offset_min="-", operation_context=context, countries=["JP"], config_snapshot={},
        )
    assert write.call_count == (2 if raises else 1)
    assert result["ok"] is (not raises)
    assert result["country_success_count"] == 1
    settled = context.finish.call_args.kwargs
    assert settled["status"] == ("failed" if raises else "success")
    observation = settled["diagnostic"]
    assert observation["last_success"]["stage"] == "plan_check"
    problem = observation["primary"] if raises else observation["issues"][0]
    assert problem["reason_code"] == "plan_local_commit_failed"
    assert problem["location"]["operation"] == "plan_writeback"


def test_historical_plan_uses_run_scoped_country_evidence_with_final_success_precedence():
    from core.operations.diagnostics.adapters import accounts_health
    from core.operations.diagnostics.normalize import normalize_diagnostic

    run = {"id": 5, "task_type": "plan_check", "status": "partial_success", "result_summary": {"ok": True}}
    evidence = [
        {"id": 11, "run_id": 5, "stage": "plan_check", "event_type": "promotion.query.recorded",
         "detail": {"ok": False, "country": "US", "error": "curl: (6) Could not resolve host"}},
        {"id": 12, "run_id": 5, "stage": "plan_check", "event_type": "promotion.query.recorded",
         "detail": {"ok": False, "country": "JP", "http_status": 401}},
        {"id": 13, "run_id": 5, "stage": "plan_check", "event_type": "promotion.query.recorded",
         "detail": {"ok": True, "country": "JP", "http_status": 200}},
        {"id": 14, "run_id": 6, "stage": "plan_check", "event_type": "promotion.query.recorded",
         "detail": {"ok": False, "country": "VN", "http_status": 403}},
    ]
    observation = accounts_health.historical_observation(run, evidence)
    diagnostic = normalize_diagnostic(
        context={"task_type": "plan_check", "run_id": 5, "status": run["status"]},
        observation=observation, evidence=evidence, legacy=run,
    )
    issue, = diagnostic["issues"]
    assert issue["reason_code"] == "network_dns_failed"
    assert issue["evidence"]["country"] == "US"


def test_historical_inspection_keeps_success_and_independent_plan_issue():
    from core.operations.diagnostics.adapters import accounts_health
    from core.operations.diagnostics.normalize import normalize_diagnostic

    run = {"task_type": "account_inspection", "status": "success", "result_summary": {
        "live_ok": True, "plan_ok": False, "plan_error": "套餐结果保存失败：忽略的原文",
    }}
    observation = accounts_health.historical_observation(run, [])
    diagnostic = normalize_diagnostic(context={"task_type": run["task_type"], "status": run["status"]},
                                      observation=observation, evidence=[], legacy=run)
    assert diagnostic["primary"] is None
    issue, = diagnostic["issues"]
    assert issue["reason_code"] == "plan_local_commit_failed"
    assert issue["location"]["operation"] == "plan_writeback"
    assert "忽略的原文" not in str(diagnostic)
    assert accounts_health.historical_observation({**run, "result_summary": {"plan_ok": False}}, []) is None


@pytest.mark.parametrize("different_reasons", [False, True])
def test_historical_plan_primary_binds_actual_country_failure_tokens(different_reasons):
    from core.operations.diagnostics.adapters import accounts_health
    from core.operations.diagnostics.normalize import normalize_diagnostic
    from core.storage.operations.diagnostics import _bind_adopted_events

    run = {"id": 5, "task_type": "plan_check", "status": "failed", "result_summary": {}}
    evidence = [
        {"id": index, "event_uuid": f"fixture-{index}", "run_id": 5, "token": f"token-{index}",
         "stage": "plan_check", "event_type": "promotion.query.recorded",
         "detail": {"ok": False, "country": country, "error": "curl: (6) Could not resolve host"}}
        for index, country in enumerate(("US", "JP", "VN", "GB", "CA"), 1)
    ]
    if different_reasons:
        evidence[-1]["detail"].update(http_status=403)
    else:
        evidence = evidence[:1]
    observation = accounts_health.historical_observation(run, evidence)
    diagnostic = normalize_diagnostic(
        context={"task_type": run["task_type"], "run_id": 5, "status": run["status"]},
        observation=observation, evidence=evidence, legacy=run,
    )
    _bind_adopted_events(diagnostic, evidence)
    primary = diagnostic["primary"]
    adopted = [evidence[index] for index in (0, 4, 1, 2)] if different_reasons else evidence
    assert primary["reason_code"] == ("plan_country_mixed_failures" if different_reasons else "network_dns_failed")
    assert primary["evidence"]["source"] == "legacy_event"
    assert diagnostic["origin"] == "legacy_adapter"
    assert [ref["event_uuid"] for ref in primary["evidence"]["refs"]] == [event["event_uuid"] for event in adopted]
    assert diagnostic["basis"]["evidence_tokens"] == [event["token"] for event in sorted(adopted, key=lambda event: event["id"])]
    assert len(diagnostic["issues"]) == len(evidence)


def test_historical_successful_country_cannot_support_failure_primary():
    from core.operations.diagnostics.adapters import accounts_health

    run = {"id": 5, "task_type": "plan_check", "status": "failed", "result_summary": {}}
    evidence = [
        {"id": index, "run_id": 5, "stage": "plan_check", "event_type": "promotion.query.recorded",
         "detail": {"country": "US", "ok": ok, "http_status": http}}
        for index, ok, http in ((10, False, 403), (11, True, 200))
    ]
    assert accounts_health.historical_observation(run, evidence) is None


def test_inspection_retry_directly_settled_runs_use_bulk_writer():
    from core.storage.accounts import inspection_retry_many
    from core.storage.operations import diagnostic_bulk

    cursor = Mock()
    cursor.fetchall.side_effect = [
        [{"id": 101, "task_uuid": "busy-task"}, {"id": 102, "task_uuid": "dead-task"}],
        [{"id": 201, "task_id": 101}, {"id": 202, "task_id": 102}],
        [{"id": 201, "status": "failed", "result_summary": {"inspection_outcome": "rejected"}},
         {"id": 202, "status": "success", "result_summary": {"inspection_outcome": "deactivated_skipped"}}],
        [{"id": 300, "task_id": 200, "status": "success", "total": 2, "active": 0,
          "summary": {"failed_count": 1}}],
    ]
    children = [
        {"task_uuid": "busy-task", "status": "failed", "result_summary": {"inspection_outcome": "rejected"}},
        {"task_uuid": "dead-task", "status": "success", "result_summary": {"inspection_outcome": "deactivated_skipped"}},
    ]
    parents = [{"task_id": 200, "run_id": 300, "status": "success", "total": 2, "failed": 1, "active": 0}]
    with patch.object(diagnostic_bulk, "write_terminal_run_diagnostics_cur") as write:
        inspection_retry_many._write_children(cursor, children)
        inspection_retry_many._finish_parents(cursor, parents)
    child_write, parent_write = write.call_args_list
    assert child_write.args == parent_write.args == (cursor,)
    observations = child_write.kwargs["observations"]
    assert observations[201]["primary"]["reason_code"] == "account_busy"
    assert observations[202]["issues"][0]["reason_code"] == "account.deactivated"
    assert parent_write.kwargs["observations"][300]["aggregate"]["counts"] == {"total": 2, "succeeded": 1, "failed": 1}


def test_formal_country_success_only_recovers_failure_for_same_country_and_action():
    from core.operations.diagnostics.adapters import accounts_health
    from core.operations.diagnostics.normalize import normalize_diagnostic

    run = {"id": 5, "task_id": 9, "task_type": "plan_check", "status": "failed", "result_summary": {}}
    failed_us = {"id": 1, "run_id": 5, "task_id": 9, "stage": "plan_check", "event_type": "promotion.query.recorded",
                 "detail": {"country": "US", "ok": False, "http_status": 401, "request_id": "fixture-request"}}
    success_jp = {**failed_us, "id": 2, "detail": {"country": "JP", "ok": True, "request_id": "fixture-request"}}
    wrong_warning = {**failed_us, "id": 3, "event_type": "note.warning", "message": "其它阶段",
                     "detail": {"country": "VN", "ok": False, "http_status": 403}}
    evidence = [failed_us, success_jp, wrong_warning]
    observation = accounts_health.historical_observation(run, evidence)
    diagnostic = normalize_diagnostic(context={"task_type": "plan_check", "task_id": 9, "run_id": 5, "status": "failed"},
                                      observation=observation, evidence=evidence, legacy=run)
    assert diagnostic["primary"]["reason_code"] == "token_http_401"
    assert [item["evidence"]["country"] for item in diagnostic["issues"]] == ["US"]
    assert diagnostic["primary"]["evidence"]["refs"][0]["event_id"] == "1"
    success_us = {**success_jp, "id": 4, "detail": {**success_jp["detail"], "country": "US"}}
    assert accounts_health.historical_observation(run, [*evidence, success_us]) is None
