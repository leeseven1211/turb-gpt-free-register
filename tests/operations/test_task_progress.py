# -*- coding: utf-8 -*-
from unittest.mock import patch

from core.operations import progress
from core.operations.progress import build_progress_snapshot
from core.operations.stages import flow_for


TASK_TYPES = [
    "registration", "registration_resume", "codex_retry", "twofa_retry",
    "account_setup_retry", "password_setup", "password_change", "twofa_setup",
    "twofa_change", "account_completion", "live_check", "token_refresh",
    "codex_token_refresh", "plan_check", "deactivation_mail", "extract_link",
    "email_change",
]


def _event(event_id, stage, state=None, *, message="", detail=None, created_at=None):
    payload = dict(detail or {})
    if state is not None:
        payload.setdefault("step_state", state)
    return {
        "id": event_id, "stage": stage,
        "event_type": f"stage.{state}" if state else "note.info",
        "message": message, "created_at": created_at, "detail": payload,
    }


def _run(status="running", *, progress_stage="", **extra):
    value = {"id": 44422, "status": status, "progress_stage": progress_stage, "result_summary": {}}
    value.update(extra)
    return value


def _step(snapshot, step_id):
    return next(item for item in snapshot["main_steps"] if item["id"] == step_id)


def test_registration_summary_keeps_last_business_stage_when_closing():
    steps = {
        "email_otp": {"state": "running", "started_at": "2026-11-20T01:01:00Z"},
        "complete": {"state": "running", "started_at": "2026-11-20T01:02:00Z"},
    }
    run = _run(progress_stage="complete", progress_steps=steps, recorded_progress=[
        {"stage": stage, "state": step["state"]} for stage, step in steps.items()
    ])
    detailed = build_progress_snapshot(1, 2, "registration", run, [])["current"]
    summary = progress.registration_progress_summary("registration", run["status"], run)["current"]
    assert summary["step_id"] == detailed["step_id"] == "authenticate"
    assert summary["label"] == detailed["label"] == "验证邮箱验证码"
    assert not progress.registration_progress_summary("registration", "running", _run(progress_stage="email_otp"))


def test_registration_summary_excludes_recovered_and_unrecorded_failures():
    steps = {
        "email_otp": {"state": "failed", "evidence": "explicit", "started_at": "2026-11-20T01:01:00Z"},
        "authenticate": {"state": "success", "started_at": "2026-11-20T01:02:00Z"},
    }
    run = _run("partial_success", progress_stage="authenticate", progress_steps=steps, recorded_progress=[
        {"stage": stage, "state": step["state"], "evidence": step.get("evidence")} for stage, step in steps.items()
    ])
    events = [_event(1, "email_otp", "failed", created_at=steps["email_otp"]["started_at"]),
              _event(2, "authenticate", "success", created_at=steps["authenticate"]["started_at"])]
    assert build_progress_snapshot(1, 2, "registration", run, events)["failure"] is None
    assert not progress.registration_progress_summary("registration", run["status"], run)
    for status in ("stopped", "cancelled", "partial_success"):
        assert not progress.registration_progress_summary("registration", status, _run(status, progress_stage="email_otp"))


def test_codex_node_runtime_error_is_not_attributed_to_successful_proxy_allocation():
    from core.operations.query_service import public_operation_record

    error = (
        "RuntimeError: 未找到 Node 可执行文件，请确认已安装 Node.js 并加入 PATH，"
        "或通过 NODE_EXECUTABLE 环境变量指定绝对路径。"
    )
    run = _run("attention_required", progress_stage="network", failure_stage="network",
               error_message=error, result_summary={"outcome": "request_unknown", "message": error})
    events = [_event(1, "network", "success", message="OAuth 网络预检通过")]

    task = public_operation_record(dict(run, task_type="codex_retry"))
    assert task["error_info"]["code"] == "configuration.missing"
    assert task["error_info"]["stage"] == "login"
    assert task["error_info"]["summary"] == "授权后台运行环境找不到 Node.js"
    assert task["error_info"]["reconcile_required"] is True

    snapshot = build_progress_snapshot(1, 2, "codex_retry", run, events)
    assert _step(snapshot, "network")["state"] == "success"
    assert snapshot["failure"]["step_id"] == "authenticate"
    assert snapshot["failure"]["stage"] == "login"
    assert snapshot["failure"]["error_info"] == task["error_info"]
    assert snapshot["failure"]["message"] == error
    assert snapshot["failure"]["event_id"] is None
    assert snapshot["failure"]["reconcile_required"] is True


def test_codex_proxy_pool_timeout_retains_network_failure_evidence():
    error = "ProxyPoolTimeout: 代理池暂时没有符合要求的可用线路，领取等待超时"
    run = _run("failed", progress_stage="network", error_message=error)
    events = [_event(1, "network", "failed", message=error)]

    snapshot = build_progress_snapshot(1, 2, "codex_retry", run, events)
    assert snapshot["failure"]["stage"] == "network"
    assert snapshot["failure"]["error_info"]["code"] == "external.proxy"
    assert snapshot["failure"]["event_id"] == "1"


def test_historical_roxy_login_failure_classifies_saved_error_without_changing_stage_facts():
    import copy

    raw = ("Roxy RuntimeError: 邮箱入口未挂载且 NextAuth 兜底失败："
           "{'ok': False, 'stage': 'timeout', 'reason': 'nextauth_budget_exhausted', 'not_dispatched': True}")
    message = "Roxy 浏览器登录未完成"
    for task_type in ("token_refresh", "live_check"):
        for source in ("run", "detail", "fields", "detail_fields"):
            event = {**_event(7, "authenticate", "failed", message=message), "run_id": 2}
            run = _run("attention_required", error_code="roxy_login_failed", result_summary={
                "cause_code": "roxy_login_failed", "reconcile_required": True,
            })
            if source == "run":
                run["error_message"] = raw
            elif source == "detail":
                event["detail"]["error"] = raw
            elif source == "fields":
                event["fields"] = {"error": raw}
            else:
                event["detail"]["fields"] = {"error": raw}
            original = copy.deepcopy((run, event))

            snapshot = build_progress_snapshot(1, 2, task_type, run, [event])
            failure = snapshot["failure"]

            assert failure["error_info"]["code"] == "roxy_login_page_timeout", (task_type, source)
            assert failure["error_info"]["display_code"] == "ROXY-REFRESH-008"
            assert failure["message"] == message
            assert failure["stage"] == "authenticate"
            assert failure["event_id"] == "7"
            assert failure["evidence"] == "explicit"
            assert failure["reconcile_required"] is True
            assert snapshot["outcome"]["status"] == "attention_required"
            assert (run, event) == original


def test_historical_roxy_login_failure_uses_only_matching_failure_event():
    raw = ("Roxy RuntimeError: 邮箱入口未挂载且 NextAuth 兜底失败："
           "{'ok': False, 'stage': 'timeout', 'reason': 'nextauth_budget_exhausted', 'not_dispatched': True}")
    run = _run("failed", error_code="roxy_login_failed", result_summary={"cause_code": "roxy_login_failed"})
    current = {**_event(7, "authenticate", "failed", message="Roxy 浏览器登录未完成"), "run_id": 2}
    unrelated = [
        {**_event(7, "authenticate", "failed", detail={"error": raw}), "run_id": 99},
        {**_event(8, "authenticate", "running", detail={"error": raw}), "run_id": 2},
        {**_event(9, "refresh_token", "success", detail={"error": raw}), "run_id": 2},
    ]

    failure = build_progress_snapshot(1, 2, "token_refresh", run, [*unrelated, current])["failure"]

    assert failure["error_info"]["code"] == "roxy_login_failed"
    assert failure["stage"] == "authenticate"
    assert failure["event_id"] == "7"


def test_historical_roxy_login_error_does_not_override_other_stage_or_child_failure():
    raw = ("Roxy RuntimeError: 邮箱入口未挂载且 NextAuth 兜底失败："
           "{'ok': False, 'stage': 'timeout', 'reason': 'nextauth_budget_exhausted', 'not_dispatched': True}")
    run = _run("failed", error_message=raw, error_code="roxy_login_failed",
               result_summary={"cause_code": "roxy_login_failed"})
    for stage, detail in (("email_otp", {}), ("refresh_token", {}), ("authenticate", {
        "child_task_id": 10, "child_run_id": 20, "child_task_type": "token_refresh",
    })):
        event = _event(7, stage, "failed", message="Roxy 浏览器登录未完成", detail=detail)

        failure = build_progress_snapshot(1, 2, "token_refresh", run, [event])["failure"]

        assert failure["error_info"]["code"] == "roxy_login_failed", (stage, detail)
        assert failure["stage"] == stage
        assert failure["event_id"] == "7"
        assert failure["child_task_id"] == detail.get("child_task_id")


def test_historical_roxy_login_error_rejects_run_error_from_explicit_other_failure_stage():
    raw = ("Roxy RuntimeError: 邮箱入口未挂载且 NextAuth 兜底失败："
           "{'ok': False, 'stage': 'timeout', 'reason': 'nextauth_budget_exhausted', 'not_dispatched': True}")
    for source in ("run", "data", "result_summary"):
        run = _run("failed", error_message=raw, error_code="roxy_login_failed",
                   result_summary={"cause_code": "roxy_login_failed"})
        owner = run if source == "run" else run.setdefault(source, {})
        owner["failure_stage"] = "refresh_token"
        event = _event(7, "authenticate", "failed", message="Roxy 浏览器登录未完成")

        failure = build_progress_snapshot(1, 2, "token_refresh", run, [event])["failure"]

        assert failure["error_info"]["code"] == "roxy_login_failed", source
        assert failure["stage"] == "authenticate"
        assert failure["event_id"] == "7"


def test_plan_country_failure_uses_latest_evidence_from_current_run():
    def record(event_id, country, ok, error=None, http_status=None, run_id=2):
        event = _event(event_id, "plan_check", detail={
            "country": country, "ok": ok, "error": error, "http_status": http_status,
        })
        event.update(event_type="promotion.query.recorded", run_id=run_id)
        return event

    events = [
        record(1, "JP", False, "AT已过期/失效，请手动查活刷新"),
        record(2, "VN", False, "ProxyError: curl: (56) Proxy CONNECT aborted"),
        record(3, "IN", False, "AT已过期/失效，请手动查活刷新", 401),
        record(4, "JP", True),
        record(5, "VN", False, "HTTP 403", 403, run_id=99),
        _event(6, "plan_check", "failed", message="国家查询完成：1/3 成功"),
    ]
    events[-1]["run_id"] = 2
    run = _run("partial_success", result_summary={"failed_countries": ["VN", "IN"]})
    snapshot = build_progress_snapshot(1, 2, "plan_check", run, events)
    failures = snapshot["failure"]["country_failures"]
    assert [(f["country"], f["code"]) for f in failures] == [
        ("VN", "proxy_connect_failed"), ("IN", "token_http_401"),
    ]
    assert "VN" in snapshot["failure"]["message"]
    assert "IN" in snapshot["failure"]["message"]
    assert "JP" not in snapshot["failure"]["message"]


def test_plan_country_failure_distinguishes_local_expiry_and_missing_detail():
    events = []
    for index, (country, error, status) in enumerate((
        ("JP", "AT已过期/失效，请手动查活刷新", None),
        ("VN", "ConnectionError: curl: (7) CONNECT tunnel failed, response 502", None),
        ("IN", "TimeoutError: 读取超时", None),
        ("US", "Bearer secret-value https://example.invalid", None),
    ), 1):
        event = _event(index, "plan_check", detail={
            "country": country, "ok": False, "error": error, "http_status": status,
        })
        event["event_type"] = "promotion.query.recorded"
        events.append(event)
    events.append(_event(5, "plan_check", "failed", message="全部国家查询失败"))
    snapshot = build_progress_snapshot(1, 2, "plan_check", _run("failed"), events)
    failures = snapshot["failure"]["country_failures"]
    assert [f["code"] for f in failures] == ["token_local_expired", "proxy_tunnel_failed", "timeout", "detail_incomplete"]
    assert "本地" in failures[0]["summary"]
    assert "secret-value" not in str(snapshot["failure"])
    assert "example.invalid" not in str(snapshot["failure"])


def test_plan_country_warning_without_http_evidence_does_not_infer_local_expiry():
    events = [
        {**_event(1, "plan_check", message="JP 套餐查询失败，继续其他国家", detail={"country": "JP", "ok": False,
                                            "error": "AT已过期/失效，请手动查活刷新"}),
         "event_type": "note.warning"},
        _event(2, "plan_check", "failed", message="全部国家查询失败"),
    ]
    failure = build_progress_snapshot(1, 2, "plan_check", _run("failed"), events)["failure"]
    assert failure["country_failures"][0]["code"] == "token_expired_or_rejected"
    assert "未发起" not in failure["message"]


def test_legacy_single_country_failure_uses_only_latest_response_from_current_run():
    def receipt(event_id, *, run_id=2, ok=False, error="TimeoutError: 请求超时", status=None):
        return {**_event(event_id, "plan_check", detail={"ok": ok, "error": error, "http_status": status}),
                "event_type": "promotion.query.recorded", "run_id": run_id}

    failed = {**_event(8, "plan_check", "failed", message="注册后套餐查询失败"), "run_id": 2}
    current = receipt(2, error="ProxyError: Proxy CONNECT aborted")
    events = [receipt(1), current, receipt(3, run_id=99, error="HTTP 403", status=403),
              receipt(4, run_id=None, error="HTTP 401", status=401), failed]
    snapshot = build_progress_snapshot(1, 2, "plan_check", _run("failed"), events)
    failure = snapshot["failure"]
    assert failure["error_info"]["code"] == "proxy_connect_failed"
    assert failure["message"] == "代理连接失败"
    assert failure["event_id"] == "2"
    assert failure["evidence"] == "explicit"
    assert not failure.get("country_failures")

    for unsupported in (
        [receipt(1, run_id=99), failed],
        [receipt(1, run_id=None), failed],
        [receipt(1), receipt(2, ok=True, error=None, status=200), failed],
    ):
        snapshot = build_progress_snapshot(1, 2, "plan_check", _run("failed"), unsupported)
        assert (snapshot["failure"].get("error_info") or {}).get("code") != "timeout"
        assert snapshot["failure"].get("event_id") != "1"


def test_plan_auto_refresh_is_optional_and_authentication_events_share_its_step():
    without = build_progress_snapshot(1, 2, "plan_check", _run("success"), [
        _event(1, "plan_check", "success", message="套餐查询完成"),
    ])
    assert "refresh_token" not in {step["id"] for step in without["main_steps"]}
    events = [
        _event(1, "refresh_token", "running", message="开始刷新 AT"),
        _event(2, "login_password", "success", message="密码验证完成"),
        _event(3, "email_otp", "success", message="邮箱验证完成"),
        _event(4, "mfa_challenge", "failed", message="MFA 未通过"),
        _event(5, "refresh_token", "failed", message="刷新 AT 失败"),
        {**_event(6, "plan_check", detail={"country": "JP", "ok": False, "http_status": 401}),
         "event_type": "promotion.query.recorded"},
    ]
    run = _run("failed", error_message="全部国家查询失败：JP", result_summary={
        "auto_refresh_at": {"attempted": True, "ok": False, "error": "MFA 未通过", "cause_code": "mfa_rejected"},
    })
    snapshot = build_progress_snapshot(1, 2, "plan_check", run, events)
    refresh = _step(snapshot, "refresh_token")
    assert refresh["label"] == "刷新 AT"
    assert {"login_password", "email_otp", "mfa_challenge"} <= {item["id"] for item in refresh["children"]}
    assert snapshot["failure"]["step_id"] == "refresh_token"
    assert snapshot["failure"]["error_info"]["code"] == "mfa_rejected"
    assert snapshot["failure"]["message"].startswith("自动刷新 AT 失败")
    assert snapshot["failure"]["country_failures"][0]["code"] == "token_http_401"


def test_partial_plan_success_reports_failed_countries_without_changing_outcome():
    events = [
        {**_event(1, "plan_check", detail={"country": "JP", "ok": True}),
         "event_type": "promotion.query.recorded"},
        {**_event(2, "plan_check", detail={"country": "VN", "ok": False, "http_status": 403}),
         "event_type": "promotion.query.recorded"},
        _event(3, "plan_check", "success", message="国家查询完成：1/2 成功"),
    ]
    snapshot = build_progress_snapshot(1, 2, "plan_check", _run("partial_success"), events)
    assert snapshot["failure"]["country_failures"][0]["country"] == "VN"
    assert "HTTP 403" in snapshot["failure"]["message"]
    assert snapshot["outcome"]["status"] == "partial_success"


def test_historical_mfa_diagnostic_corrects_only_matching_failed_stage():
    for previous, message in (("login_password", "Protocol v2 密码认证未完成"), ("email_otp", "邮箱验证码未完成")):
        events = [
            _event(1, previous, "failed", message=message, detail={"auth_method": "password"}),
            _event(2, "mfa_challenge", "skipped", message="本次认证未进入 TOTP MFA"),
        ]
        run = _run("deactivated", failure_stage=previous, result_summary={
            "auth_diagnostics": {"operation": "mfa_verify", "http_status": 403},
        })
        snapshot = build_progress_snapshot(1, 2, "token_refresh", run, events)
        assert snapshot["failure"]["stage"] == "mfa_challenge"
        auth = _step(snapshot, "authenticate")
        mfa = next(child for child in auth["children"] if child["id"] == "mfa_challenge")
        assert mfa["state"] == "failed"
        assert events[0]["stage"] == previous


def test_historical_mfa_correction_requires_diagnostic_and_matching_event():
    events = [_event(1, "login_password", "failed", message="Protocol v2 密码认证未完成")]
    for summary in ({}, {"auth_diagnostics": {"operation": "password_verify"}}):
        snapshot = build_progress_snapshot(1, 2, "token_refresh", _run("failed", result_summary=summary), events)
        assert snapshot["failure"]["stage"] == "login_password"
    summary = {"auth_diagnostics": {"operation": "mfa_verify"}}
    other = [_event(1, "login_password", "failed", message="密码被拒绝")]
    snapshot = build_progress_snapshot(1, 2, "token_refresh", _run("failed", result_summary=summary), other)
    assert snapshot["failure"]["stage"] == "login_password"
    snapshot = build_progress_snapshot(1, 2, "registration", _run("failed", result_summary=summary), events)
    assert snapshot["failure"]["stage"] == "login_password"


def test_historical_mfa_corrects_combined_password_and_email_misreports():
    import copy

    method = "password_email_otp"
    events = [
        _event(1, "login_password", "failed", message="Protocol v2 密码认证未完成", detail={"auth_method": method}),
        _event(2, "mfa_challenge", "skipped", message="本次认证未进入 TOTP MFA", detail={"auth_method": method}),
        _event(3, "email_otp", "failed", message="邮箱验证码未完成", detail={"auth_method": method}),
    ]
    original = copy.deepcopy(events)
    run = _run("deactivated", result_summary={"auth_diagnostics": {"operation": "mfa_verify", "http_status": 403}})
    snapshot = build_progress_snapshot(1, 2, "token_refresh", run, events)
    assert snapshot["failure"]["stage"] == "mfa_challenge"
    children = _step(snapshot, "authenticate")["children"]
    assert [(child["id"], child["state"]) for child in children if child["state"] == "failed"] == [("mfa_challenge", "failed")]
    assert not any(child["state"] == "success" for child in children)
    assert events == original


def test_historical_fallback_cause_operation_identifies_mfa_without_password_success():
    method = "password_fallback_email_otp"
    events = [
        _event(1, "login_password", "failed", message="Protocol v2 密码认证未完成", detail={"auth_method": method}),
        _event(2, "mfa_challenge", "skipped", message="本次认证未进入 TOTP MFA", detail={"auth_method": method}),
        _event(3, "email_otp", "failed", message="邮箱验证码未完成", detail={"auth_method": method}),
    ]
    run = _run("failed", result_summary={"auth_diagnostics": {
        "operation": "password_email_fallback", "cause_operation": "mfa_verify",
    }})
    snapshot = build_progress_snapshot(1, 2, "token_refresh", run, events)
    assert snapshot["failure"]["stage"] == "mfa_challenge"
    assert not any(child["state"] == "success" for child in _step(snapshot, "authenticate")["children"])


def test_debug_pause_preserves_execution_facts_and_only_marks_current_running_steps():
    events = [
        _event(1, "page", "running", created_at="2026-10-13T10:00:00Z"),
        _event(2, "page", "success", created_at="2026-10-13T10:00:10Z"),
        _event(3, "submit_email", "running", created_at="2026-10-13T10:00:12Z"),
    ]
    pause = {"state": "paused", "paused_at": "2026-10-13T10:00:30Z", "hold_until": "2026-10-13T10:30:30Z", "reason": "不可投影"}
    run = _run(debug_pause=pause)
    snapshot = build_progress_snapshot(1, 2, "registration_resume", run, events)
    auth = _step(snapshot, "authenticate")
    assert run["status"] == "running"
    assert auth["state"] == "running"
    assert auth["display_status"] == "debug_paused"
    assert auth["completed_at"] is None
    assert auth["duration_ms"] is None
    assert [(child["id"], child["display_status"]) for child in auth["children"]] == [("page", "success"), ("submit_email", "debug_paused")]
    assert _step(snapshot, "profile")["display_status"] == "pending"
    assert _step(snapshot, "result")["display_status"] == "pending"
    assert "reason" not in snapshot["debug_pause"]
    assert snapshot["debug_pause"]["paused_at"] == pause["paused_at"]
    resumed = build_progress_snapshot(1, 2, "registration_resume", _run(), events)
    assert _step(resumed, "authenticate")["display_status"] == "running"
    assert snapshot["revision"] != resumed["revision"]
    assert "debug_pause" not in resumed


def test_debug_pause_does_not_override_failed_steps_or_invent_missing_time():
    events = [_event(1, "login_password", "failed", created_at="2026-10-13T10:00:00Z")]
    snapshot = build_progress_snapshot(1, 2, "registration", _run(debug_pause={"state": "paused", "hold_until": "2026-10-13T10:30:00Z"}), events)
    auth = _step(snapshot, "authenticate")
    assert auth["state"] == auth["display_status"] == "failed"
    assert auth["children"][0]["display_status"] == "failed"
    assert snapshot["debug_pause"]["paused_at"] is None
    terminal = build_progress_snapshot(1, 2, "registration", _run("failed", debug_pause={"state": "paused"}), events)
    assert "debug_pause" not in terminal


def test_result_waits_for_its_own_event_while_run_is_active():
    for status in ("queued", "running", "waiting", "settling", "stopping"):
        snapshot = build_progress_snapshot(1, 2, "registration", _run(status), [_event(1, "login", "running")])
        assert _step(snapshot, "result")["display_status"] == "pending"
        assert not _step(snapshot, "result")["active"]
        assert snapshot["outcome"]["status"] == status
    snapshot = build_progress_snapshot(1, 2, "registration", _run(), [_event(1, "complete", "running")])
    assert _step(snapshot, "result")["display_status"] == "running"


def test_registration_task_closeout_without_route_preserves_total_duration():
    started_at, completed_at = "2026-10-14T01:00:00Z", "2026-10-14T01:02:00Z"
    events = [
        {**_event("network", "network", "success", detail={
            "route_attempt_no": 1, "started_at": started_at,
            "completed_at": "2026-10-14T01:00:05Z",
        }), "run_id": 2},
        {**_event("complete", "complete", "success", created_at=completed_at, detail={
            "evidence": "run_status", "started_at": started_at, "completed_at": completed_at,
        }), "run_id": 2, "source_system": "registration_progress_events"},
    ]
    for task_type in ("registration", "registration_resume"):
        snapshot = build_progress_snapshot(1, 2, task_type, _run("success", route_attempt_no=1), events)
        result = _step(snapshot, "result")
        assert result["display_status"] == "success"
        assert result["started_at"] == started_at
        assert result["completed_at"] == completed_at
        assert result["duration_ms"] == 120000
        assert result["event_ids"] == ["complete"]
        assert not snapshot.get("history_unknown")


def test_registration_closeout_rejects_late_old_route_foreign_run_and_unowned_events():
    started_at, completed_at = "2026-10-14T01:00:00Z", "2026-10-14T01:02:00Z"
    events = [
        {**_event("current-network", "network", "success", detail={
            "route_attempt_no": 2, "started_at": "2026-10-14T01:01:00Z",
            "completed_at": "2026-10-14T01:01:05Z",
        }), "run_id": 2},
        {**_event("current-complete", "complete", "success", created_at=completed_at, detail={
            "evidence": "run_status", "started_at": started_at, "completed_at": completed_at,
        }), "run_id": 2},
        {**_event("late-old-route", "complete", "success", created_at="2026-10-14T01:03:00Z", detail={
            "evidence": "run_status", "route_attempt_no": 1,
            "started_at": "2026-10-14T00:50:00Z", "completed_at": "2026-10-14T01:03:00Z",
        }), "run_id": 2},
        {**_event("foreign-run", "complete", "success", created_at="2026-10-14T01:04:00Z", detail={
            "evidence": "run_status", "started_at": "2026-10-14T00:40:00Z",
            "completed_at": "2026-10-14T01:04:00Z",
        }), "run_id": 99},
        _event("unowned", "complete", "success", created_at="2026-10-14T01:05:00Z", detail={
            "evidence": "run_status", "started_at": "2026-10-14T00:30:00Z",
            "completed_at": "2026-10-14T01:05:00Z",
        }),
    ]
    snapshot = build_progress_snapshot(1, 2, "registration", _run("success", route_attempt_no=2), events)
    result = _step(snapshot, "result")
    assert snapshot["selected_route_attempt_no"] == 2
    assert result["started_at"] == started_at
    assert result["completed_at"] == completed_at
    assert result["duration_ms"] == 120000
    assert result["event_ids"] == ["current-complete"]
    assert [item["event_id"] for item in snapshot["history_unknown"]] == ["unowned"]
    assert snapshot["history_unknown"][0]["reason"] == "事件缺少 Run 归属"


def test_registration_current_run_legacy_closeout_survives_explicit_event_run_filter():
    started_at, completed_at = "2026-10-14T01:00:00Z", "2026-10-14T01:02:00Z"
    run = _run("success", route_attempt_no=1, progress_steps={
        "complete": {
            "state": "success", "evidence": "run_status", "started_at": started_at,
            "completed_at": completed_at, "occurred_at": completed_at,
        },
    })
    events = [{**_event("network", "network", "success", detail={
        "route_attempt_no": 1, "started_at": started_at,
        "completed_at": "2026-10-14T01:00:05Z",
    }), "run_id": 2}]
    snapshot = build_progress_snapshot(1, 2, "registration", run, events)
    result = _step(snapshot, "result")
    assert result["display_status"] == "success"
    assert result["started_at"] == started_at
    assert result["completed_at"] == completed_at
    assert result["duration_ms"] == 120000
    assert len(result["attempts"]) == 1
    assert result["attempts"][0]["evidence"] == "run_status"
    assert not snapshot.get("history_unknown")


def test_registration_closeout_missing_time_does_not_invent_total_duration():
    run = _run("success", route_attempt_no=1, duration_ms=120000)
    events = [
        {**_event("network", "network", "success", detail={"route_attempt_no": 1}), "run_id": 2},
        {**_event("complete", "complete", "success", detail={"evidence": "run_status"}), "run_id": 2},
    ]
    result = _step(build_progress_snapshot(1, 2, "registration", run, events), "result")
    assert result["display_status"] == "success"
    assert result["started_at"] is None
    assert result["completed_at"] is None
    assert result["duration_ms"] is None


def test_active_registration_without_closeout_keeps_result_pending_without_time():
    for status in ("queued", "running", "waiting", "settling", "stopping"):
        run = _run(status, route_attempt_no=1, started_at="2026-10-14T01:00:00Z")
        events = [{**_event("network", "network", "running", detail={
            "route_attempt_no": 1, "started_at": "2026-10-14T01:00:00Z",
        }), "run_id": 2}]
        result = _step(build_progress_snapshot(1, 2, "registration", run, events), "result")
        assert result["display_status"] == "pending"
        assert not result["active"]
        assert result["started_at"] is None
        assert result["completed_at"] is None
        assert result["duration_ms"] is None


def test_registration_disabled_branches_are_skipped_before_execution():
    for task_type in ("registration", "registration_resume"):
        for status in ("queued", "running", "success", "failed"):
            run = _run(status, data={"config_snapshot": {
                "codex_enabled": False, "twofa_enabled": False, "plan_check_enabled": False,
            }})
            snapshot = build_progress_snapshot(1, 2, task_type, run, [])
            for step_id in ("codex", "set_twofa", "plan_check"):
                step = _step(snapshot, step_id)
                assert step["display_status"] == "skipped"
                assert step["evidence"] == "config_snapshot"
                assert not step["event_ids"] and step["started_at"] is None


def test_registration_config_does_not_hide_observed_or_unknown_branches():
    for state in ("running", "success", "failed", None):
        snapshot = build_progress_snapshot(1, 2, "registration", _run(data={"config_snapshot": {"codex_enabled": False}}), [_event(1, "codex", state)])
        assert _step(snapshot, "codex")["display_status"] != "skipped"
    for config in ({}, {"codex_enabled": True}, {"codex_enabled": None}):
        snapshot = build_progress_snapshot(1, 2, "registration", _run(data={"config_snapshot": config}), [])
        assert _step(snapshot, "codex")["display_status"] == "pending"


def test_all_task_types_share_v2_template_and_result_tail():
    for task_type in TASK_TYPES:
        flow = flow_for(task_type)
        snapshot = build_progress_snapshot(1, 2, task_type, _run(), [])
        assert flow and flow[-1]["id"] == "result"
        assert snapshot["flow_version"] == 2
        assert snapshot["main_steps"][-1]["id"] == "result"


def test_at_refresh_projects_browser_and_navigation_under_authentication():
    events = [
        _event("b0", "browser", "running", detail={"child_step_id": "browser"}),
        _event("b1", "browser", "success", detail={"child_step_id": "browser"}),
        _event("p0", "page", "running", detail={"child_step_id": "page"}),
    ]
    for task_type, parent_id in (("token_refresh", "authenticate"), ("plan_check", "refresh_token")):
        snapshot = build_progress_snapshot(1, 2, task_type, _run(), events)
        assert snapshot["current"]["step_id"] == parent_id
        assert snapshot["current"]["child_step_id"] == "page"
        assert snapshot["current"]["label"] == "打开页面"
        children = _step(snapshot, parent_id)["children"]
        assert [(child["id"], child["state"]) for child in children] == [("browser", "success"), ("page", "running")]


def test_protocol_at_refresh_preparation_projects_identity_without_browser_or_password():
    events = [_event("a", "authenticate", "running")]
    snapshot = build_progress_snapshot(1, 2, "token_refresh", _run(), events)
    assert snapshot["current"]["step_id"] == "authenticate"
    assert snapshot["current"]["child_step_id"] is None
    assert _step(snapshot, "authenticate")["children"] == []


def test_observed_order_event_ids_and_children_are_retained():
    events = [
        _event("n", "network", "success", created_at="2026-01-01T00:00:00Z"),
        _event("b", "browser", "running", created_at="2026-01-01T00:00:01Z"),
        _event("l", "login", "success", created_at="2026-01-01T00:00:02Z"),
        _event("o", "email_otp", "running", message="等待验证码", created_at="2026-01-01T00:00:03Z"),
        _event("p", "login_password", "running", created_at="2026-01-01T00:00:04Z"),
    ]
    snapshot = build_progress_snapshot(44430, 44422, "password_setup", _run(progress_stage="login_password"), events)
    assert [item["id"] for item in snapshot["main_steps"]] == ["network", "browser", "authenticate", "set_password", "result"]
    assert _step(snapshot, "browser")["event_ids"] == ["b"]
    assert _step(snapshot, "set_password")["last_event_id"] == "p"
    assert _step(snapshot, "authenticate")["children"][0]["id"] == "login"
    assert _step(snapshot, "authenticate")["children"][1]["id"] == "email_otp"
    assert snapshot["current"]["child_step_id"] == "login_password"
    assert _step(snapshot, "set_password")["started_at"] == "2026-01-01T00:00:04Z"


def test_account_setup_lifecycle_does_not_start_password_or_mask_login_failure():
    events = [
        _event("outer-start", "account_setup", "running", created_at="2026-10-16T06:02:02Z"),
        _event("login-start", "login", "running", created_at="2026-10-16T06:02:16Z"),
        _event("login-failed", "login", "failed", message="登录页面未就绪", created_at="2026-10-16T06:03:20Z"),
        _event("outer-failed", "account_setup", "failed", created_at="2026-10-16T06:03:21Z"),
    ]
    for task_type in ("password_setup", "password_change", "account_setup_retry"):
        snapshot = build_progress_snapshot(1, 2, task_type, _run("failed"), events)
        assert not any(item["id"].startswith("unknown:") for item in snapshot["main_steps"])
        password = _step(snapshot, "set_password")
        assert password["started_at"] is None
        assert password["observed_order"] is None
        assert password["display_status"] == "not_executed"
        assert _step(snapshot, "authenticate")["started_at"] == "2026-10-16T06:02:16Z"
        assert snapshot["failure"]["step_id"] == "authenticate"
        assert snapshot["failure"]["event_id"] == "login-failed"
        lifecycle = snapshot["task_lifecycle"][0]
        assert lifecycle["id"] == "account_setup"
        assert lifecycle["event_ids"] == ["outer-start", "outer-failed"]
        assert lifecycle["state"] == "failed"
        assert lifecycle["started_at"] == "2026-10-16T06:02:02Z"


def test_missing_resource_observations_keep_template_positions_before_login():
    events = [_event("login", "login", "running", created_at="2026-10-16T06:02:16Z")]
    snapshot = build_progress_snapshot(1, 2, "password_setup", _run(), events)
    assert [item["id"] for item in snapshot["main_steps"]] == ["network", "browser", "authenticate", "set_password", "result"]
    for step_id in ("network", "browser", "set_password"):
        step = _step(snapshot, step_id)
        assert step["observed_order"] is None
        assert step["state"] == "pending"
        assert step["started_at"] is None
    assert snapshot["current"]["step_id"] == "authenticate"


def test_lifecycle_does_not_activate_twofa_and_retains_unconfirmed_state():
    events = [
        _event("start", "account_setup", "running"),
        _event("unconfirmed", "account_setup_result", "pending", detail={"evidence": "unconfirmed"}),
    ]
    for task_type in ("twofa_setup", "twofa_change", "twofa_retry"):
        snapshot = build_progress_snapshot(1, 2, task_type, _run("request_unknown"), events)
        twofa = _step(snapshot, "set_twofa")
        assert twofa["evidence"] == "unobserved"
        assert twofa["started_at"] is None
        assert snapshot["task_lifecycle"][0]["event_ids"] == ["start", "unconfirmed"]
        assert snapshot["task_lifecycle"][0]["evidence"] == "unconfirmed"
        assert snapshot["outcome"]["status"] == "request_unknown"


def test_real_password_event_starts_password_after_outer_setup_and_login():
    events = [
        _event("outer", "account_setup", "running", created_at="2026-10-16T06:00:00Z"),
        _event("login", "login", "success", created_at="2026-10-16T06:00:10Z"),
        _event("password", "password_reset", "running", created_at="2026-10-16T06:00:20Z"),
    ]
    snapshot = build_progress_snapshot(1, 2, "password_setup", _run(), events)
    assert _step(snapshot, "set_password")["started_at"] == "2026-10-16T06:00:20Z"
    assert snapshot["current"]["step_id"] == "set_password"
    assert snapshot["task_lifecycle"][0]["last_event_id"] == "outer"


def test_setup_lifecycle_prevents_never_started_guess_when_run_start_is_missing():
    snapshot = build_progress_snapshot(1, 2, "password_setup", _run("failed", started_at=None), [
        _event("outer", "account_setup", "running", created_at="2026-10-16T06:02:02Z"),
    ])
    for step in snapshot["main_steps"]:
        if step["id"] != "result":
            assert step["display_status"] == "record_incomplete"
            assert step["started_at"] is None
    assert snapshot["task_lifecycle"][0]["started_at"] == "2026-10-16T06:02:02Z"


def test_password_reauthentication_unknown_keeps_real_password_time_and_missing_resource_positions():
    events = [
        _event("outer", "account_setup", "running", created_at="2026-10-16T06:02:02Z"),
        _event("login-ready", "login", "success", created_at="2026-10-16T06:02:40Z"),
        _event("reset", "password_reset", "running", created_at="2026-10-16T06:02:50Z"),
        _event("login-again", "login", "running", created_at="2026-10-16T06:03:07Z"),
    ]
    snapshot = build_progress_snapshot(1, 2, "password_setup", _run("attention_required", progress_stage="login"), events)
    assert [step["id"] for step in snapshot["main_steps"]] == ["network", "browser", "authenticate", "set_password", "result"]
    for step_id in ("network", "browser"):
        step = _step(snapshot, step_id)
        assert step["display_status"] == "record_incomplete"
        assert step["started_at"] is None
        assert step["observed_order"] is None
    password = _step(snapshot, "set_password")
    assert password["state"] == "pending"
    assert password["display_status"] == "attention_required"
    assert password["started_at"] == "2026-10-16T06:02:50Z"
    assert password["completed_at"] is None
    assert password["event_ids"] == ["reset"]
    assert snapshot["failure"]["step_id"] == "authenticate"
    assert snapshot["failure"]["event_id"] == "login-again"
    assert snapshot["current"] is None


def test_parent_setup_dispatch_remains_business_step_and_route_lifecycle_stays_job_level():
    from core.operations.stages import resolve_step
    assert resolve_step("password_setup", "account_setup") is None
    assert resolve_step("twofa_setup", "account_setup") is None
    assert resolve_step("account_completion", "account_setup") == "account_setup_dispatch"
    parent = build_progress_snapshot(1, 2, "account_completion", _run(), [_event("dispatch", "account_setup", "running")])
    assert _step(parent, "account_setup_dispatch")["event_ids"] == ["dispatch"]
    assert parent["task_lifecycle"] == []
    events = [
        {**_event("outer", "account_setup", "running"), "run_id": 2},
        {**_event("login", "login", "running", detail={"route_attempt_no": 1}), "run_id": 2},
    ]
    snapshot = build_progress_snapshot(1, 2, "password_setup", _run(route_attempt_no=1), events)
    assert snapshot["task_lifecycle"][0]["event_ids"] == ["outer"]
    assert not snapshot.get("history_unknown")


def test_setup_account_status_confirmation_preserves_deactivated_result_and_failure_location():
    cases = [
        ("password_setup", "login", "authenticate"),
        ("password_change", "login", "authenticate"),
        ("account_setup_retry", "login", "authenticate"),
        ("twofa_retry", "login", "authenticate"),
        ("twofa_change", "login", "authenticate"),
        ("twofa_setup", "twofa", "set_twofa"),
    ]
    for task_type, failure_stage, failure_step in cases:
        events = [
            _event("outer", "account_setup", "running"),
            _event("failure", failure_stage, "failed", message="账号已停用", detail={"error_code": "account_deactivated"}),
            _event("persisted", "account_status", "success", detail={"status": "deactivated", "persisted": True, "evidence": "explicit"}),
        ]
        snapshot = build_progress_snapshot(1, 2, task_type, _run("deactivated"), events)
        assert not any(step["id"].startswith("unknown:") for step in snapshot["main_steps"])
        result = _step(snapshot, "result")
        assert result["state"] == "failed"
        assert result["display_status"] == "deactivated"
        assert result["attempts"][0]["raw_stage"] == "account_status"
        assert result["attempts"][0]["evidence"] == "explicit"
        assert result["attempts"][0]["state"] == "success"
        assert snapshot["outcome"]["status"] == "deactivated"
        assert snapshot["failure"]["step_id"] == failure_step
        assert snapshot["failure"]["event_id"] == "failure"


def test_account_status_confirmation_is_not_task_completion_or_global_stage_alias():
    from core.operations.stages import resolve_step
    snapshot = build_progress_snapshot(1, 2, "password_setup", _run(), [
        _event("persisted", "account_status", "success"),
    ])
    assert _step(snapshot, "result")["display_status"] == "pending"
    assert snapshot["outcome"]["status"] == "running"
    assert snapshot["failure"] is None
    assert snapshot["current"] is None
    for task_type in ("registration", "token_refresh", "codex_retry", "account_completion"):
        assert resolve_step(task_type, "account_status") is None


def test_unknown_explicit_stage_is_inserted_before_result():
    snapshot = build_progress_snapshot(99, 100, "password_setup", _run("running"), [_event("u1", "new_executor_stage", "running"), _event("u2", "new_executor_stage", "success")])
    assert snapshot["main_steps"][-1]["id"] == "result"
    unknown = snapshot["main_steps"][0]
    assert unknown["id"] == "unknown:new_executor_stage"
    assert unknown["raw_stages"] == ["new_executor_stage"]
    assert unknown["event_ids"] == ["u1", "u2"]
    assert snapshot["source"] == "explicit"


def test_twofa_protocol_and_browser_fallback_preserve_attempts():
    events = [
        _event("1", "network", "success"),
        _event("2", "twofa", "running", detail={"driver": "protocol"}),
        _event("3", "twofa", "failed", detail={"driver": "protocol"}),
        _event("4", "twofa", "running", detail={"driver": "browser_fallback"}),
        _event("5", "browser", "running", detail={"driver": "browser_fallback"}),
    ]
    snapshot = build_progress_snapshot(3, 4, "twofa_setup", _run(), events)
    step = _step(snapshot, "set_twofa")
    assert {child["id"] for child in step["children"]} == {"protocol_attempt", "browser_fallback"}
    assert len(step["attempts"]) == 4
    assert snapshot["current"]["step_id"] == "set_twofa"


def test_plan_subset_and_actual_order_do_not_add_unplanned_steps():
    run = _run(progress_stage="plan_check")
    run["result_summary"] = {"planned_steps": ["plan_check"]}
    snapshot = build_progress_snapshot(5, 6, "account_setup_retry", run, [_event("1", "plan_check", "running"), _event("2", "browser", "running")])
    # browser is an explicit late stage and therefore survives the narrow plan
    assert [item["id"] for item in snapshot["main_steps"]][-1] == "result"
    assert snapshot["current"]["step_id"] == "browser"
    assert "plan_check" in [item["id"] for item in snapshot["main_steps"]]


def test_terminal_success_does_not_mass_close_running_stage():
    events = [_event("1", "network", "success"), _event("2", "browser", "running")]
    snapshot = build_progress_snapshot(11, 12, "password_setup", _run("success", progress_stage="browser"), events)
    browser = _step(snapshot, "browser")
    assert browser["state"] == "pending"
    assert browser["display_status"] == "unconfirmed"
    assert browser["evidence"] == "unconfirmed"
    assert snapshot["current"] is None
    assert snapshot["outcome"]["status"] == "success"


def test_run_status_remains_authoritative_over_complete_event():
    snapshot = build_progress_snapshot(11, 12, "password_setup", _run("request_unknown"), [_event("1", "complete", "success")])
    assert snapshot["outcome"]["status"] == "request_unknown"
    assert snapshot["outcome"]["state"] == "pending"
    assert snapshot["current"] is None


def test_route_projection_keeps_old_route_failure_out_of_current_run_step():
    run = _run("running", route_attempt_no=2, duration_ms=12000)
    events = [
        _event("old-network", "network", "failed", message="旧线路不可用", detail={"route_attempt_no": 1, "started_at": "2026-10-13T01:00:00Z", "completed_at": "2026-10-13T01:00:04Z"}),
        _event("old-login", "login", "failed", message="旧线路登录失败", detail={"route_attempt_no": 1, "started_at": "2026-10-13T01:00:04Z", "completed_at": "2026-10-13T01:00:05Z"}),
        _event("current-network", "network", "running", detail={"route_attempt_no": 2, "started_at": "2026-10-13T01:00:10Z"}),
    ]
    snapshot = build_progress_snapshot(1, 2, "registration", run, events)
    assert snapshot["selected_route_attempt_no"] == 2
    assert _step(snapshot, "network")["state"] == "running"
    assert snapshot["failure"] is None
    assert {route["route_attempt_no"] for route in snapshot["routes"]} == {1, 2}
    assert next(route for route in snapshot["routes"] if route["route_attempt_no"] == 1)["failure"]["step_id"] == "authenticate"
    assert snapshot["time_basis"]["run_duration_ms"] == 12000


def test_route_projection_reuses_default_stage_resolution_and_only_hashes_outer_revision():
    run = _run("success", route_attempt_no=2)
    events = [
        _event("old", "login", "success", detail={"route_attempt_no": 1, "started_at": "2026-10-13T01:00:01Z"}),
        _event("current", "login", "running", detail={"route_attempt_no": 2, "started_at": "2026-10-13T01:00:02Z"}),
        _event("finished", "login", "success", detail={"route_attempt_no": 2}),
        _event("explicit", "login", "success", detail={"route_attempt_no": 2, "main_step_id": "browser"}),
    ]
    with (
        patch.object(progress, "resolve_step", wraps=progress.resolve_step) as resolve_step,
        patch.object(progress.hashlib, "sha256", wraps=progress.hashlib.sha256) as sha256,
    ):
        snapshot = build_progress_snapshot(1, 2, "registration", run, events)

    assert _step(snapshot, "authenticate")["event_ids"] == ["current", "finished"]
    assert _step(snapshot, "browser")["event_ids"] == ["explicit"]
    assert len(snapshot["revision"]) == 16
    assert [route["started_at"] for route in snapshot["routes"]] == [
        "2026-10-13T01:00:01Z", "2026-10-13T01:00:02Z",
    ]
    assert all("execution" in route["steps"][0] for route in snapshot["routes"])
    assert resolve_step.call_count == 2
    sha256.assert_called_once()


def test_projection_ignores_event_from_another_run_even_when_route_matches():
    run = _run("running", route_attempt_no=2)
    events = [
        _event("foreign", "network", "failed", detail={"route_attempt_no": 2}),
        {**_event("current", "network", "running", detail={"route_attempt_no": 2}), "run_id": 2},
    ]
    events[0]["run_id"] = 99
    snapshot = build_progress_snapshot(1, 2, "registration", run, events)
    assert _step(snapshot, "network")["state"] == "running"
    assert _step(snapshot, "network")["event_ids"] == ["current"]


def test_late_old_route_event_cannot_change_current_route_duration_or_state():
    run = _run("running", route_attempt_no=2)
    events = [
        _event("current-start", "login", "running", detail={"route_attempt_no": 2, "started_at": "2026-10-13T02:00:00Z"}),
        _event("old-late", "login", "failed", created_at="2026-10-13T01:00:00Z", detail={"route_attempt_no": 1, "started_at": "2026-10-13T00:59:00Z", "completed_at": "2026-10-13T01:00:00Z"}),
    ]
    snapshot = build_progress_snapshot(1, 2, "registration", run, events)
    login = _step(snapshot, "authenticate")
    assert login["state"] == "running"
    assert login["started_at"] == "2026-10-13T02:00:00Z"
    assert login["event_ids"] == ["current-start"]


def test_explicit_step_instances_are_retained_under_selected_route():
    run = _run("running", route_attempt_no=2)
    events = [
        _event("instance-a-start", "login", "running", detail={"route_attempt_no": 2, "step_instance_id": "a", "started_at": "2026-10-13T03:00:00Z"}),
        _event("instance-a-end", "login", "failed", detail={"route_attempt_no": 2, "step_instance_id": "a", "completed_at": "2026-10-13T03:00:01Z"}),
        _event("instance-b-start", "login", "running", detail={"route_attempt_no": 2, "step_instance_id": "b", "started_at": "2026-10-13T03:00:03Z"}),
    ]
    snapshot = build_progress_snapshot(1, 2, "registration", run, events)
    login = _step(snapshot, "authenticate")
    assert [item["step_instance_id"] for item in login["step_instances"]] == ["a", "b"]
    assert login["step_instances"][0]["state"] == "failed"
    assert login["step_instances"][1]["state"] == "running"


def test_late_running_same_step_instance_does_not_reopen_completed_projection():
    run = _run("running", route_attempt_no=2)
    events = [
        _event("network-start", "network", "running", detail={
            "route_attempt_no": 2, "step_instance_id": "network-a",
            "started_at": "2026-10-13T03:00:00Z",
        }),
        _event("network-end", "network", "success", detail={
            "route_attempt_no": 2, "step_instance_id": "network-a",
            "started_at": "2026-10-13T03:00:00Z",
            "completed_at": "2026-10-13T03:00:01Z",
        }),
        _event("network-late", "network", "running", detail={
            "route_attempt_no": 2, "step_instance_id": "network-a",
            "started_at": "2026-10-13T03:00:03Z",
        }),
    ]
    network = _step(build_progress_snapshot(1, 2, "registration", run, events), "network")
    assert network["state"] == "success"
    assert network["completed_at"] == "2026-10-13T03:00:01Z"
    assert network["duration_ms"] == 1000
    assert network["step_instances"][0]["state"] == "success"
    assert network["step_instances"][0]["completed_at"] == "2026-10-13T03:00:01Z"
    assert network["step_instances"][0]["duration_ms"] == 1000
    assert set(network["step_instances"][0]["event_ids"]) == {"network-start", "network-end", "network-late"}


def test_unmarked_late_event_is_history_unknown_when_run_and_route_are_known():
    run = _run("running", route_attempt_no=2)
    events = [
        {**_event("current", "login", "running", detail={"route_attempt_no": 2}), "run_id": 2},
        _event("late-unknown", "login", "failed", detail={"message": "旧回调"}),
    ]
    snapshot = build_progress_snapshot(1, 2, "registration", run, events)
    login = _step(snapshot, "authenticate")
    assert login["state"] == "running"
    assert login["event_ids"] == ["current"]
    assert snapshot["history_unknown"][0]["event_id"] == "late-unknown"
    assert snapshot["history_unknown"][0]["reason"] in {"事件缺少 Run 归属", "事件缺少线路归属"}


def test_known_run_job_level_prepare_event_can_precede_route_assignment():
    run = _run("running", route_attempt_no=2)
    events = [
        {**_event("prepare", "network", "running", detail={"job_level": True}), "run_id": 2},
        {**_event("route", "network", "success", detail={"route_attempt_no": 2}), "run_id": 2},
    ]
    snapshot = build_progress_snapshot(1, 2, "registration", run, events)
    network = _step(snapshot, "network")
    assert network["state"] == "success"
    assert "prepare" in network["event_ids"]
    assert not snapshot.get("history_unknown")


def test_current_authenticate_time_uses_each_child_instance_union():
    run = _run("running", route_attempt_no=2)
    events = [
        _event("login-start", "login", "running", detail={"route_attempt_no": 2, "step_instance_id": "login-a", "started_at": "2026-10-13T03:00:00Z"}),
        _event("login-end", "login", "success", detail={"route_attempt_no": 2, "step_instance_id": "login-a", "completed_at": "2026-10-13T03:00:01Z"}),
        _event("otp-start", "email_otp", "running", detail={"route_attempt_no": 2, "step_instance_id": "otp-a", "started_at": "2026-10-13T03:00:02Z"}),
        _event("otp-end", "email_otp", "success", detail={"route_attempt_no": 2, "step_instance_id": "otp-a", "completed_at": "2026-10-13T03:00:03Z"}),
    ]
    authenticate = _step(build_progress_snapshot(1, 2, "registration", run, events), "authenticate")
    assert authenticate["state"] == "success"
    assert authenticate["started_at"] == "2026-10-13T03:00:00Z"
    assert authenticate["completed_at"] == "2026-10-13T03:00:03Z"
    assert authenticate["duration_ms"] == 3000


def test_registration_page_completion_keeps_authentication_open_and_its_own_duration():
    for task_type in ("registration", "registration_resume"):
        events = [
            _event("page-start", "page", "running", created_at="2026-10-13T08:48:18Z", detail={
                "step_instance_id": "page-a", "started_at": "2026-10-13T08:48:18Z",
            }),
            _event("page-end", "page", "success", created_at="2026-10-13T08:49:09Z", detail={
                "step_instance_id": "page-a", "started_at": "2026-10-13T08:48:18Z",
                "completed_at": "2026-10-13T08:49:09Z",
            }),
        ]
        auth = _step(build_progress_snapshot(1, 2, task_type, _run(), events), "authenticate")
        assert auth["state"] == "running"
        assert auth["completed_at"] is None
        assert auth["children"][0]["state"] == "success"
        assert auth["children"][0]["duration_ms"] == 51000
        assert auth["attempts"][1]["created_at"] == "2026-10-13T08:49:09Z"
        assert auth["attempts"][1]["started_at"] == "2026-10-13T08:48:18Z"
        assert auth["attempts"][1]["raw_stage_label"] == "打开页面"

        events.append(_event("email-start", "submit_email", "running", created_at="2026-10-13T08:49:09Z", detail={
            "step_instance_id": "email-a", "started_at": "2026-10-13T08:49:09Z",
        }))
        auth = _step(build_progress_snapshot(1, 2, task_type, _run(), events), "authenticate")
        assert [child["id"] for child in auth["children"]] == ["page", "submit_email"]
        assert auth["started_at"] == "2026-10-13T08:48:18Z"
        assert auth["children"][0]["duration_ms"] == 51000
        assert auth["children"][1]["started_at"] == "2026-10-13T08:49:09Z"
        assert auth["children"][1]["completed_at"] is None


def test_registration_authentication_children_finish_only_after_confirmed_verification():
    for explicit_instances in (True, False):
        events = []
        for index, raw_stage in enumerate(("page", "submit_email", "auth_redirect", "login_password", "email_otp")):
            start = f"2026-10-13T09:00:{index * 2:02d}Z"
            end = f"2026-10-13T09:00:{index * 2 + 1:02d}Z"
            detail = {"started_at": start, "completed_at": end}
            if explicit_instances:
                detail["step_instance_id"] = raw_stage + "-a"
            events.append(_event(raw_stage, raw_stage, "success", created_at=end, detail=detail))
            auth = _step(build_progress_snapshot(1, 2, "registration", _run(), events), "authenticate")
            assert auth["state"] == ("success" if raw_stage == "email_otp" else "running")
        assert [child["id"] for child in auth["children"]] == ["page", "submit_email", "auth_redirect", "login_password", "email_otp"]
        assert all(child["duration_ms"] == 1000 for child in auth["children"])
        assert auth["duration_ms"] == 9000
        assert auth["started_at"] == "2026-10-13T09:00:00Z"
        assert auth["completed_at"] == "2026-10-13T09:00:09Z"


def test_registration_redirect_cannot_be_hidden_by_completed_password_child():
    events = [
        _event("password-end", "login_password", "success", detail={
            "step_instance_id": "password-a", "started_at": "2026-10-13T09:00:00Z",
            "completed_at": "2026-10-13T09:00:01Z",
        }),
        _event("redirect-start", "auth_redirect", "running", detail={
            "step_instance_id": "redirect-a", "started_at": "2026-10-13T09:00:02Z",
        }),
    ]
    auth = _step(build_progress_snapshot(1, 2, "registration", _run(), events), "authenticate")
    assert auth["state"] == "running"
    assert auth["completed_at"] is None
    assert [(child["id"], child["state"]) for child in auth["children"]] == [
        ("login_password", "success"), ("auth_redirect", "running"),
    ]


def test_registration_later_phase_start_cannot_confirm_authentication():
    events = [
        _event("password-end", "login_password", "success", created_at="2026-10-13T09:00:01Z"),
        _event("profile-start", "profile", "running", created_at="2026-10-13T09:00:02Z"),
    ]
    auth = _step(build_progress_snapshot(1, 2, "registration", _run(), events), "authenticate")
    assert auth["state"] == "running"
    events.append(_event("token-confirmed", "token", "success", created_at="2026-10-13T09:00:03Z"))
    auth = _step(build_progress_snapshot(1, 2, "registration", _run(), events), "authenticate")
    assert auth["state"] == "success"
    assert auth["completed_at"] == "2026-10-13T09:00:03Z"
    assert auth["reason"] == "已取得登录会话，身份验证已确认"


def test_registration_confirmed_otp_duration_stays_closed_when_token_arrives():
    events = [
        _event("page", "page", "success", detail={
            "step_instance_id": "page-a", "started_at": "2026-10-13T09:23:57Z",
            "completed_at": "2026-10-13T09:24:20Z",
        }),
        _event("otp", "email_otp", "success", detail={
            "step_instance_id": "otp-a", "started_at": "2026-10-13T09:25:54Z",
            "completed_at": "2026-10-13T09:26:23Z",
        }),
    ]
    before = _step(build_progress_snapshot(1, 2, "registration", _run(), events), "authenticate")
    events.append(_event("token", "token", "success", created_at="2026-10-13T09:26:55Z"))
    after = _step(build_progress_snapshot(1, 2, "registration", _run("success"), events), "authenticate")
    for auth in (before, after):
        assert auth["state"] == "success"
        assert auth["completed_at"] == "2026-10-13T09:26:23Z"
        assert auth["duration_ms"] == 146000
        assert auth["reason"] is None


def test_registration_late_running_does_not_reopen_confirmed_authentication():
    events = [
        _event("otp-start", "email_otp", "running", created_at="2026-10-13T09:25:54Z", detail={
            "step_instance_id": "otp-a", "started_at": "2026-10-13T09:25:54Z",
        }),
        _event("otp-end", "email_otp", "success", created_at="2026-10-13T09:26:23Z", detail={
            "step_instance_id": "otp-a", "started_at": "2026-10-13T09:25:54Z",
            "completed_at": "2026-10-13T09:26:23Z",
        }),
        _event("otp-late", "email_otp", "running", created_at="2026-10-13T09:26:25Z", detail={
            "step_instance_id": "otp-a", "started_at": "2026-10-13T09:26:25Z",
        }),
    ]
    for task_type in ("registration", "registration_resume"):
        snapshot = build_progress_snapshot(1, 2, task_type, _run(), events)
        auth = _step(snapshot, "authenticate")
        assert auth["state"] == "success"
        assert auth["completed_at"] == "2026-10-13T09:26:23Z"
        assert auth["duration_ms"] == 29000
        assert len(auth["attempts"]) == 3
        assert auth["last_event_id"] == "otp-end"
        assert snapshot["current"]["state"] == "success"
        new_instance = _event("otp-reentry", "email_otp", "running", created_at="2026-10-13T09:26:30Z", detail={
            "step_instance_id": "otp-b", "started_at": "2026-10-13T09:26:30Z",
        })
        reopened = _step(build_progress_snapshot(1, 2, task_type, _run(), [*events, new_instance]), "authenticate")
        assert reopened["state"] == "running"
        assert reopened["completed_at"] is None


def test_unknown_legacy_event_time_does_not_fall_back_to_stage_start():
    event = _event("old-running", "submit_email", "running", detail={
        "started_at": "2026-10-13T09:24:23Z", "event_time_known": False,
    })
    for run, events in (
        (_run(), [event]),
        (_run(progress_steps={"submit_email": {"state": "running", "started_at": "2026-10-13T09:24:23Z"}}), []),
        (_run(progress_steps={"submit_email": {
            "state": "pending", "evidence": "unconfirmed", "started_at": "2026-10-13T09:24:23Z",
            "occurred_at": "2026-10-13T09:24:53Z",
        }}), []),
    ):
        auth = _step(build_progress_snapshot(1, 2, "registration", run, events), "authenticate")
        assert auth["started_at"] == "2026-10-13T09:24:23Z"
        assert auth["attempts"][0]["created_at"] is None
        assert auth["attempts"][0]["event_time_known"] is False


def test_same_route_authenticate_reentry_closes_parent_only_for_current_children():
    run = _run("running", route_attempt_no=2)
    events = [
        _event("login-old", "login", "success", detail={"route_attempt_no": 2, "step_instance_id": "login-old", "started_at": "2026-10-13T03:00:00Z", "completed_at": "2026-10-13T03:00:01Z"}),
        _event("otp-current", "email_otp", "success", detail={"route_attempt_no": 2, "step_instance_id": "otp-current", "started_at": "2026-10-13T03:00:01Z", "completed_at": "2026-10-13T03:00:02Z"}),
        _event("login-new", "login", "running", detail={"route_attempt_no": 2, "step_instance_id": "login-new", "started_at": "2026-10-13T03:00:03Z"}),
    ]
    authenticate = _step(build_progress_snapshot(1, 2, "registration", run, events), "authenticate")
    login = next(child for child in authenticate["children"] if child["id"] == "login")
    assert authenticate["state"] == "running"
    assert authenticate["completed_at"] is None
    assert [item["step_instance_id"] for item in login["step_instances"]] == ["login-old", "login-new"]
    assert login["state"] == "running"


def test_registration_credential_prepare_is_a_labeled_authentication_child():
    events = [
        _event("credential-start", "credential_prepare", "running", detail={
            "route_attempt_no": 1, "step_instance_id": "credential-1",
            "started_at": "2026-10-13T03:00:00Z",
        }),
        _event("credential-done", "credential_prepare", "success", detail={
            "route_attempt_no": 1, "step_instance_id": "credential-1",
            "started_at": "2026-10-13T03:00:00Z", "completed_at": "2026-10-13T03:00:10Z",
        }),
        _event("otp-done", "email_otp", "success", detail={
            "route_attempt_no": 1, "step_instance_id": "otp-1",
            "started_at": "2026-10-13T03:00:10Z", "completed_at": "2026-10-13T03:00:20Z",
        }),
    ]

    snapshot = build_progress_snapshot(1, 2, "registration", _run("success", route_attempt_no=1), events)
    authenticate = _step(snapshot, "authenticate")
    credential = next(child for child in authenticate["children"] if child["id"] == "credential_prepare")

    assert credential["label"] == "准备注册凭证"
    assert credential["display_status"] == "success"
    assert not any(step["id"] == "unknown:credential_prepare" for step in snapshot["main_steps"])


def test_registration_password_is_a_labeled_authentication_child():
    events = [
        _event("password-start", "password", "running", created_at="2026-10-22T03:00:00Z"),
        _event("password-done", "password", "success", created_at="2026-10-22T03:00:10Z"),
        _event("otp-done", "email_otp", "success", created_at="2026-10-22T03:00:20Z"),
    ]
    for task_type in ("registration", "registration_resume"):
        snapshot = build_progress_snapshot(1, 2, task_type, _run("success"), events)
        authenticate = _step(snapshot, "authenticate")
        assert "password" in [child["id"] for child in authenticate["children"]]
        password = next(child for child in authenticate["children"] if child["id"] == "password")

        assert password["label"] == "提交注册密码"
        assert password["display_status"] == "success"
        assert password["event_ids"] == ["password-start", "password-done"]
        assert password["started_at"] == "2026-10-22T03:00:00Z"
        assert password["completed_at"] == "2026-10-22T03:00:10Z"
        assert password["duration_ms"] == 10000
        assert password["attempts"][1]["raw_stage"] == "password"
        assert password["attempts"][1]["raw_stage_label"] == "提交注册密码"
        assert authenticate["state"] == "success"
        assert not any(step["id"] == "unknown:password" for step in snapshot["main_steps"])


def test_historical_registration_password_running_is_not_fabricated_as_success():
    started_at = "2026-10-22T03:00:00Z"
    for task_type in ("registration", "registration_resume"):
        for source in ("events", "progress_steps"):
            for later_stage, expected_display in ((None, "unconfirmed"), ("token", "record_incomplete")):
                run = _run("success")
                events = []
                if source == "events":
                    events.append(_event("password-start", "password", "running", created_at=started_at))
                else:
                    run["progress_steps"] = {"password": {"state": "running", "started_at": started_at}}
                if later_stage:
                    events.append(_event("token-done", later_stage, "success", created_at="2026-10-22T03:00:20Z"))

                snapshot = build_progress_snapshot(1, 2, task_type, run, events)
                authenticate = _step(snapshot, "authenticate")
                assert "password" in [child["id"] for child in authenticate["children"]]
                password = next(child for child in authenticate["children"] if child["id"] == "password")

                assert password["label"] == "提交注册密码"
                assert password["state"] == "pending"
                assert password["display_status"] == expected_display
                assert password["evidence"] == "unconfirmed"
                assert password["started_at"] == started_at
                assert password["completed_at"] is None
                assert password["duration_ms"] is None
                assert len(password["attempts"]) == 1
                assert password["attempts"][0]["state"] == "running"
                assert authenticate["state"] == ("success" if later_stage == "token" else "pending")
                assert authenticate["display_status"] == ("success" if later_stage == "token" else expected_display)
                assert authenticate["record_status"] == "gaps"
                assert not any(step["id"] == "unknown:password" for step in snapshot["main_steps"])
                assert snapshot["outcome"]["status"] == "success"


def test_registration_pending_password_closeout_keeps_child_record_gap():
    events = [
        _event("password-start", "password", "running", created_at="2026-10-22T03:00:00Z"),
        _event("otp-done", "email_otp", "success", created_at="2026-10-22T03:00:10Z"),
        _event("token-done", "token", "success", created_at="2026-10-22T03:00:20Z"),
        _event("password-closeout", "password", "pending", created_at="2026-10-22T03:00:30Z",
               message="任务已结束，但此阶段缺少完成记录", detail={"evidence": "unconfirmed"}),
    ]
    for task_type in ("registration", "registration_resume"):
        snapshot = build_progress_snapshot(1, 2, task_type, _run("success"), events)
        authenticate = _step(snapshot, "authenticate")
        password = next(child for child in authenticate["children"] if child["id"] == "password")

        assert password["state"] == "pending"
        assert password["display_status"] == "record_incomplete"
        assert password["evidence"] == "unconfirmed"
        assert password["started_at"] == "2026-10-22T03:00:00Z"
        assert password["completed_at"] is None
        assert password["duration_ms"] is None
        assert password["event_ids"] == ["password-start", "password-closeout"]
        assert [attempt["state"] for attempt in password["attempts"]] == ["running", "pending"]
        assert snapshot["outcome"]["status"] == "success"


def test_registration_unconfirmed_password_survives_legacy_authentication_child():
    for task_type in ("registration", "registration_resume"):
        for later_token, expected_display in ((False, "unconfirmed"), (True, "record_incomplete")):
            events = [
                _event("password-start", "password", "running", created_at="2026-10-22T03:00:00Z"),
                _event("otp-done", "email_otp", "success", created_at="2026-10-22T03:00:10Z"),
            ]
            if later_token:
                events.append(_event("token-done", "token", "success", created_at="2026-10-22T03:00:20Z"))
            events.append(_event("password-closeout", "password", "pending", created_at="2026-10-22T03:00:30Z",
                                 message="任务已结束，但此阶段缺少完成记录", detail={"evidence": "unconfirmed"}))
            run = _run("success", progress_steps={
                "submit_email": {
                    "state": "success", "evidence": "explicit", "started_at": "2026-10-22T02:59:50Z",
                    "completed_at": "2026-10-22T02:59:55Z",
                },
            })
            snapshot = build_progress_snapshot(1, 2, task_type, run, events)
            authenticate = _step(snapshot, "authenticate")
            password = next(child for child in authenticate["children"] if child["id"] == "password")
            submit_email = next(child for child in authenticate["children"] if child["id"] == "submit_email")

            assert authenticate["state"] == ("success" if later_token else "pending")
            assert authenticate["display_status"] == ("success" if later_token else expected_display)
            assert authenticate["record_status"] == "gaps"
            assert authenticate["completed_at"] is None
            assert authenticate["duration_ms"] is None
            assert password["state"] == "pending"
            assert password["display_status"] == expected_display
            assert password["completed_at"] is None
            assert password["event_ids"] == ["password-start", "password-closeout"]
            assert submit_email["state"] == submit_email["display_status"] == "success"
            assert snapshot["outcome"]["status"] == "success"


def test_registration_password_failure_retains_authentication_failure_location():
    events = [
        _event("password-start", "password", "running", created_at="2026-10-22T03:00:00Z"),
        _event("password-failed", "password", "failed", created_at="2026-10-22T03:00:10Z",
               message="注册密码提交失败", detail={"error_code": "password_registration_failed"}),
    ]
    for task_type in ("registration", "registration_resume"):
        snapshot = build_progress_snapshot(1, 2, task_type, _run("failed", progress_stage="password"), events)
        authenticate = _step(snapshot, "authenticate")
        assert "password" in [child["id"] for child in authenticate["children"]]
        password = next(child for child in authenticate["children"] if child["id"] == "password")

        assert password["state"] == password["display_status"] == "failed"
        assert password["completed_at"] == "2026-10-22T03:00:10Z"
        assert password["event_ids"] == ["password-start", "password-failed"]
        assert authenticate["state"] == "failed"
        assert snapshot["failure"]["step_id"] == "authenticate"
        assert snapshot["failure"]["event_id"] == "password-failed"
        assert password["attempts"][-1]["error_code"] == "password_registration_failed"
        assert not any(step["id"] == "unknown:password" for step in snapshot["main_steps"])


def test_registration_reused_password_skips_submission_without_failing_authentication():
    events = [
        _event("password-reused", "password", "skipped", created_at="2026-10-22T03:00:00Z",
               message="复用已确认的注册密码"),
        _event("otp-done", "email_otp", "success", created_at="2026-10-22T03:00:20Z"),
    ]
    for task_type in ("registration", "registration_resume"):
        snapshot = build_progress_snapshot(1, 2, task_type, _run("success"), events)
        authenticate = _step(snapshot, "authenticate")
        assert "password" in [child["id"] for child in authenticate["children"]]
        password = next(child for child in authenticate["children"] if child["id"] == "password")

        assert password["state"] == password["display_status"] == "skipped"
        assert password["event_ids"] == ["password-reused"]
        assert password["message"] == "复用已确认的注册密码"
        assert authenticate["state"] == "success"
        assert snapshot["failure"] is None
        assert not any(step["id"] == "unknown:password" for step in snapshot["main_steps"])


def test_legacy_progress_steps_preserve_evidence_without_events():
    run = _run("running")
    run["progress_steps"] = {
        "network": {"state": "success", "evidence": "explicit"},
        "browser": {"state": "pending", "evidence": "not_executed"},
    }
    snapshot = build_progress_snapshot(1, 2, "password_setup", run, [])
    assert _step(snapshot, "network")["evidence"] == "explicit"
    assert _step(snapshot, "browser")["evidence"] == "not_executed"


def test_failure_prefers_unrecovered_event_and_classifies_unknown_reconcile():
    events = [
        _event("1", "network", "failed", message="线路失败"),
        _event("2", "network", "success"),
        _event("3", "login", "failed", message="远端请求结果待确认"),
    ]
    snapshot = build_progress_snapshot(1, 2, "password_setup", _run("request_unknown", progress_stage="login", result_summary={"outcome": "request_unknown", "error_code": "request_unknown"}), events)
    assert snapshot["failure"]["event_id"] == "3"
    assert snapshot["failure"]["evidence"] == "explicit"
    assert snapshot["failure"]["reconcile_required"] is True
    assert snapshot["failure"]["error_info"]["error_code"] == "login_receipt_missing"
    assert snapshot["failure"]["error_info"]["original_error_code"] == "request_unknown"
    assert snapshot["failure"]["error_info"]["reconcile_required"] is True


def test_failed_run_without_failed_event_uses_inferred_last_activity():
    snapshot = build_progress_snapshot(1, 2, "plan_check", _run("failed", progress_stage="plan_check", message="执行结束但阶段记录不足"), [_event("1", "preflight", "running")])
    assert snapshot["failure"]["evidence"] == "inferred"
    assert snapshot["failure"]["event_id"] is None or snapshot["failure"]["event_id"] == "1"
    assert snapshot["failure"]["step_id"] in {"preflight", "result"}


def test_historical_extract_only_failure_uses_business_evidence_before_payment_skip():
    run = _run(
        "attention_required", failure_stage="payment", error_code="extract_link_receipt_missing",
        error_message="平台提链失败", result_summary={
            "mode": "extract_only", "extraction_status": "failed", "payment_status": "not_started",
            "failure_stage": "payment", "outcome": "request_unknown", "reconcile_required": True,
        },
    )
    events = [
        _event("extract-start", "extraction", "running", message="开始平台提链"),
        _event("payment-skip", "payment", "skipped", message="仅提链模式未触发任何支付接口"),
    ]
    failure = build_progress_snapshot(1, 2, "extract_link", run, events)["failure"]
    assert failure["step_id"] == "extract_link"
    assert failure["stage"] == "extraction"
    assert failure["label"] == "平台提链"
    assert failure["message"] == "平台提链失败"
    assert failure["event_id"] is None
    assert failure["evidence"] == "inferred"
    assert failure["reconcile_required"] is True
    assert failure["error_info"]["display_code"] == "LINK-FAILED"
    assert failure["error_info"]["reconcile_required"] is True
    assert run["failure_stage"] == run["result_summary"]["failure_stage"] == "payment"


def test_historical_extract_failure_does_not_override_explicit_failure_or_unknown_facts():
    base_summary = {"mode": "extract_only", "extraction_status": "failed", "payment_status": "not_started"}
    for summary, message, events in (
        (base_summary, "平台提链失败", [_event("real-failure", "preflight", "failed", message="配置缺失")]),
        ({**base_summary, "extraction_status": "running"}, "平台提链失败", []),
        ({**base_summary, "payment_status": "paid"}, "平台提链失败", []),
        ({**base_summary, "mode": "extract_and_pay"}, "平台提链失败", []),
        (base_summary, "平台提链结果待确认", []),
    ):
        run = _run("attention_required", failure_stage="payment", error_message=message, result_summary=summary)
        failure = build_progress_snapshot(1, 2, "extract_link", run, events)["failure"]
        assert failure["stage"] != "extraction"
        if events:
            assert failure["event_id"] == "real-failure"
            assert failure["evidence"] == "explicit"


def test_extract_payment_condition_keeps_chinese_label_without_planning_payment():
    empty = build_progress_snapshot(1, 2, "extract_link", _run(), [])
    assert not any("payment" in step["raw_stages"] for step in empty["main_steps"])
    snapshot = build_progress_snapshot(1, 2, "extract_link", _run("failed"), [
        _event("payment-skip", "payment", "skipped", message="仅提链模式未触发任何支付接口"),
        _event("unrecognized", "unrecognized_condition", "skipped"),
    ])
    payment = _step(snapshot, "payment")
    assert payment["label"] == "支付处理"
    assert payment["state"] == "skipped"
    assert payment["evidence"] == "explicit"
    assert _step(snapshot, "unknown:unrecognized_condition")["label"] == "未知阶段：unrecognized_condition"


def test_flow_for_exposes_stable_business_ids_and_raw_stage_projection():
    flow = flow_for("account_setup_retry")
    assert [item["id"] for item in flow] == ["network", "plan_check", "browser", "authenticate", "set_password", "set_twofa", "result"]
    assert flow[-1]["key"] == "complete"
    assert flow[-1]["id"] == "result"
    assert "login_password" in next(item for item in flow if item["id"] == "set_password")["raw_stages"]


def test_special_terminal_states_close_unfinished_children_without_success():
    for status in ('unknown', 'deactivated', 'unsupported', 'cancelled'):
        snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run(status), [_event(1, 'email_otp', 'running')])
        assert snapshot['current'] is None
        assert _step(snapshot, 'authenticate')['state'] == 'pending'
        assert _step(snapshot, 'authenticate')['children'][0]['state'] == 'pending'
        assert snapshot['outcome']['status'] == status


def test_child_failure_keeps_child_location_under_parent_dispatch():
    child = {'task_id': 3, 'run_id': 4, 'task_type': 'account_setup_retry', 'status': 'failed', 'failure_stage': 'email_otp', 'failure_event_id': 9, 'error_code': 'email_otp_timeout', 'error_message': '邮箱验证码超时'}
    snapshot = build_progress_snapshot(1, 2, 'account_completion', _run('partial_success', result_summary={'child_tasks': [child]}), [])
    assert snapshot['failure']['step_id'] == 'account_setup_dispatch'
    assert snapshot['failure']['stage'] == 'email_otp'
    assert snapshot['failure']['child_task_id'] == 3
    assert snapshot['outcome']['child_tasks'][0]['failure_event_id'] == 9
    single = build_progress_snapshot(1, 2, 'account_completion', _run('partial_success', result_summary={'child_result': child, 'child_status': 'failed'}), [])
    assert single['failure']['child_run_id'] == 4


def test_normalized_event_keeps_original_stage_and_database_id():
    event = _event(7, 'credential', 'success', detail={'raw_stage': 'credential_persist'})
    event['event_uuid'] = 'different-uuid'
    snapshot = build_progress_snapshot(1, 2, 'codex_retry', _run('success'), [event])
    step = _step(snapshot, 'credential')
    assert step['children'][0]['id'] == 'credential_persist'
    assert step['event_ids'] == ['7']
    assert step['reason'] is None


def test_legacy_node_order_uses_start_time_not_completion_time():
    events = [_event(1, 'login', 'success', created_at='2026-01-01T00:00:02Z'), _event(2, 'browser', 'success', detail={'started_at': '2026-01-01T00:00:01Z'}, created_at='2026-01-01T00:00:05Z')]
    snapshot = build_progress_snapshot(1, 2, 'codex_retry', _run('success'), events)
    observed = [step['id'] for step in snapshot['main_steps'] if step['observed_order'] is not None]
    assert observed == ['browser', 'authenticate']
    assert [step['id'] for step in snapshot['main_steps']][:5] == ['preflight', 'network', 'browser', 'auth_url', 'authenticate']


def test_fallback_success_recovers_business_failure_without_masking_login_failure():
    snapshot = build_progress_snapshot(1, 2, 'twofa_setup', _run('success'), [_event(1, 'twofa', 'failed', detail={'driver': 'protocol'}), _event(2, 'twofa', 'success', detail={'driver': 'browser_fallback'})])
    assert snapshot['failure'] is None
    assert _step(snapshot, 'set_twofa')['state'] == 'success'
    assert _step(snapshot, 'set_twofa')['children'][0]['display_status'] == 'recovered'
    auth = build_progress_snapshot(1, 2, 'codex_retry', _run('failed'), [_event(1, 'email_otp', 'failed'), _event(2, 'login_password', 'success')])
    assert _step(auth, 'authenticate')['state'] == 'failed'
    assert auth['failure']['stage'] == 'email_otp'


def test_canonical_ids_have_chinese_labels_and_resolve_directly():
    from core.operations.stages import resolve_step
    for task_type in TASK_TYPES:
        for step in flow_for(task_type):
            assert resolve_step(task_type, step['id']) == step['id']
            assert step['label'] != step['id']


def test_legacy_registration_text_detail_is_safe_and_remains_readable():
    run = _run('failed', progress_steps={'email_otp': {'state': 'failed', 'detail': '等待验证码超时', 'started_at': '2026-10-09T12:00:00+08:00'}})
    snapshot = build_progress_snapshot(1, 2, 'registration', run, [])
    assert _step(snapshot, 'authenticate')['message'] == '等待验证码超时'
    assert snapshot['outcome']['status'] == 'failed'


def test_optional_skipped_child_does_not_erase_observed_success():
    snapshot = build_progress_snapshot(1, 2, 'registration', _run('success'), [_event(1, 'login', 'success'), _event(2, 'email_otp', 'skipped')])
    assert _step(snapshot, 'authenticate')['state'] == 'success'


def test_group_success_does_not_hide_unclosed_sibling_or_change_first_start():
    events = [_event(1, 'login_password', 'running', created_at='2026-10-09T01:00:01Z'), _event(2, 'email_otp', 'success', created_at='2026-10-09T01:00:02Z')]
    snapshot = build_progress_snapshot(1, 2, 'codex_retry', _run(), events)
    assert _step(snapshot, 'authenticate')['state'] == 'running'
    repeat = build_progress_snapshot(1, 2, 'plan_check', _run(), [_event(1, 'network', 'failed', detail={'started_at': '2026-10-09T01:00:00Z'}), _event(2, 'network', 'running', detail={'started_at': '2026-10-09T01:00:05Z'})])
    assert _step(repeat, 'network')['started_at'] == '2026-10-09T01:00:00Z'


def test_parent_plan_failure_links_to_actual_child_failure():
    child = {'task_type': 'token_refresh', 'task_id': 3, 'run_id': 4, 'status': 'failed', 'failure_stage': 'email_otp', 'failure_event_id': 9, 'error_message': '验证码超时'}
    event = _event(1, 'plan', 'failed', detail={'child_task_id': 3})
    snapshot = build_progress_snapshot(1, 2, 'account_completion', _run('partial_success', result_summary={'child_result': child, 'child_status': 'failed'}), [event])
    assert snapshot['failure']['step_id'] == 'refresh_dispatch'
    assert snapshot['failure']['stage'] == 'email_otp'


def test_unexecuted_generated_steps_have_no_actual_order_or_fake_time():
    events = [_event(1, 'email', 'skipped', detail={'evidence': 'not_executed'}, created_at='2026-10-09T01:00:05Z'), _event(2, 'network', 'success', created_at='2026-10-09T01:00:01Z')]
    snapshot = build_progress_snapshot(1, 2, 'registration', _run('success'), events)
    email = _step(snapshot, 'email')
    assert email['observed_order'] is None
    assert email['started_at'] is None
    assert snapshot['main_steps'][0]['id'] == 'network'
    assert _step(snapshot, 'profile')['display_status'] == 'record_incomplete'


def test_cancelled_before_start_has_explicit_unexecuted_template():
    snapshot = build_progress_snapshot(1, 2, 'plan_check', _run('cancelled', started_at=None), [])
    assert _step(snapshot, 'network')['display_status'] == 'not_executed'


def test_named_parent_summary_exposes_child_run_reference():
    snapshot = build_progress_snapshot(1, 2, 'account_completion', _run('waiting', result_summary={'codex': {'task_id': 3, 'run_id': 4, 'accepted': True}}), [])
    assert snapshot['outcome']['child_tasks'][0]['task_type'] == 'codex_retry'
    assert snapshot['outcome']['child_tasks'][0]['run_id'] == 4


def test_waiting_for_child_partial_result_does_not_invent_failure():
    snapshot = build_progress_snapshot(1, 2, 'account_completion', _run('partial_success', result_summary={'awaiting_steps': ['codex'], 'codex': {'task_id': 3, 'run_id': 4, 'accepted': True}}), [_event(1, 'codex', 'success')])
    assert snapshot['failure'] is None
    assert snapshot['outcome']['status'] == 'partial_success'


def test_unknown_child_reconciliation_is_retained_by_parent_snapshot():
    snapshot = build_progress_snapshot(1, 2, 'account_completion', _run('partial_success', result_summary={'child_tasks': [{'task_id': 3, 'run_id': 4, 'task_type': 'token_refresh', 'status': 'attention_required', 'failure_stage': 'email_otp'}]}), [])
    assert snapshot['failure']['reconcile_required'] is True


def test_all_registered_raw_stages_have_shared_chinese_labels():
    from core.operations.stages import TASK_FLOWS, stage_label
    for stages in TASK_FLOWS.values():
        for stage in stages:
            assert stage_label(stage) != stage


def test_historical_success_with_open_preflight_is_neutral_without_fabricated_success():
    events = [_event(1, 'preflight', 'running'), _event(2, 'network', 'success'), _event(3, 'plan_check', 'success')]
    snapshot = build_progress_snapshot(1, 2, 'plan_check', _run('success'), events)
    preflight = _step(snapshot, 'preflight')
    assert preflight['state'] == 'pending'
    assert preflight['display_status'] == 'record_incomplete'
    assert preflight['event_ids'] == ['1']
    assert preflight['completed_at'] is None
    assert _step(snapshot, 'plan_check')['state'] == 'success'


def test_failed_authentication_leaves_unentered_token_steps_unexecuted():
    events = [_event(1, 'preflight', 'running'), _event(2, 'network', 'success'), _event(3, 'email_otp', 'failed', message='本次认证未使用邮箱验证码')]
    snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run('failed'), events)
    for step_id in ('refresh_token', 'token'):
        step = _step(snapshot, step_id)
        assert step['display_status'] == 'not_executed'
        assert step['started_at'] is None
        assert step['attempts'] == []
        assert '失败' in step['reason']
    assert _step(snapshot, 'preflight')['display_status'] == 'record_incomplete'
    assert _step(snapshot, 'authenticate')['state'] == 'failed'


def test_unknown_auth_receipt_keeps_result_unknown_and_later_local_steps_unexecuted():
    events = [
        _event(1, 'network', 'success'), _event(2, 'login_password', 'running'),
        _event(3, 'login_password', detail={'remote_request_started': True}),
        _event(4, 'login_password', detail={'remote_receipt': 'unknown'}),
        _event(5, 'email_otp', 'failed', message='本次认证未使用邮箱验证码'),
    ]
    snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run('attention_required'), events)
    assert snapshot['outcome']['status'] == 'attention_required'
    assert snapshot['failure']['reconcile_required'] is True
    assert _step(snapshot, 'authenticate')['state'] == 'failed'
    assert _step(snapshot, 'authenticate')['children'][0]['display_status'] == 'attention_required'
    assert _step(snapshot, 'refresh_token')['display_status'] == 'not_executed'
    assert _step(snapshot, 'token')['display_status'] == 'not_executed'


def test_started_or_noted_later_stage_is_not_falsely_marked_unexecuted():
    for event in (_event(2, 'refresh_token', 'running'), _event(2, 'refresh_token', message='刷新请求回执待确认')):
        snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run('request_unknown'), [_event(1, 'email_otp', 'failed'), event])
        refresh = _step(snapshot, 'refresh_token')
        assert refresh['display_status'] != 'not_executed'
        if refresh['started_at'] or refresh['attempts']:
            assert refresh['display_status'] == 'request_unknown'


def test_terminal_without_explicit_failure_does_not_guess_unexecuted_steps():
    for status in ('success', 'failed', 'attention_required'):
        snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run(status), [])
        assert _step(snapshot, 'refresh_token')['display_status'] == 'record_incomplete'
        assert _step(snapshot, 'refresh_token')['state'] == 'pending'


def test_parent_parallel_child_summary_does_not_infer_unexecuted_by_template_order():
    summary = {'child_tasks': [{'task_id': 3, 'run_id': 4, 'task_type': 'codex_retry', 'status': 'running', 'accepted': True}]}
    snapshot = build_progress_snapshot(1, 2, 'account_completion', _run('failed', result_summary=summary), [_event(1, 'plan', 'failed')])
    assert _step(snapshot, 'codex_dispatch')['display_status'] != 'not_executed'


def test_declared_dependencies_propagate_failed_preflight_without_order_guessing():
    for task_type, downstream in (
        ('live_check', ('network', 'access_token')),
        ('plan_check', ('network', 'plan_check')),
        ('token_refresh', ('network', 'authenticate', 'refresh_token', 'token')),
        ('codex_token_refresh', ('refresh_token', 'credential')),
    ):
        snapshot = build_progress_snapshot(1, 2, task_type, _run('failed'), [_event(1, 'preflight', 'failed')])
        assert _step(snapshot, 'preflight')['state'] == 'failed'
        for step_id in downstream:
            assert _step(snapshot, step_id)['display_status'] == 'not_executed'


def test_recovered_dependency_failure_does_not_block_unobserved_or_executed_steps():
    events = [_event(1, 'network', 'failed'), _event(2, 'network', 'success'), _event(3, 'login_password', 'success')]
    snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run('success'), events)
    assert snapshot['failure'] is None
    assert _step(snapshot, 'refresh_token')['display_status'] == 'record_incomplete'
    assert _step(snapshot, 'authenticate')['state'] == 'success'


def test_dependency_cannot_overwrite_actual_reverse_order_or_started_later_step():
    events = [
        _event(1, 'token', 'success', created_at='2026-10-09T01:00:00Z'),
        _event(2, 'email_otp', 'failed', created_at='2026-10-09T01:00:01Z'),
        _event(3, 'refresh_token', 'running', created_at='2026-10-09T01:00:02Z'),
    ]
    snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run('failed'), events)
    observed = [value['id'] for value in snapshot['main_steps'] if value['observed_order'] is not None]
    assert observed == ['token', 'authenticate', 'refresh_token']
    assert _step(snapshot, 'token')['state'] == 'success'
    assert _step(snapshot, 'refresh_token')['display_status'] == 'unconfirmed'


def test_child_submission_evidence_blocks_unexecuted_inference():
    summary = {'child_tasks': [{'task_id': 3, 'run_id': 4, 'step_id': 'refresh_token', 'status': 'running'}]}
    snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run('failed', result_summary=summary), [_event(1, 'email_otp', 'failed')])
    assert _step(snapshot, 'refresh_token')['display_status'] == 'record_incomplete'
    assert _step(snapshot, 'token')['display_status'] == 'record_incomplete'


def test_unknown_failures_do_not_block_by_template_order_while_failed_business_steps_do():
    unknown = build_progress_snapshot(1, 2, 'token_refresh', _run('failed'), [_event(1, 'new_driver_stage', 'failed')])
    assert _step(unknown, 'refresh_token')['display_status'] == 'record_incomplete'
    branch = build_progress_snapshot(1, 2, 'password_setup', _run('failed'), [_event(1, 'network', 'failed')])
    assert _step(branch, 'set_password')['display_status'] == 'not_executed'


def test_multiple_dependencies_only_block_on_unrecovered_failed_prerequisite(monkeypatch):
    from core.operations import stages as task_stages
    template = tuple(dict(value, depends_on=('network', 'preflight')) if value['id'] == 'plan_check' else dict(value) for value in task_stages.TASK_TEMPLATES['plan_check'])
    monkeypatch.setitem(task_stages.TASK_TEMPLATES, 'plan_check', template)
    events = [_event(1, 'preflight', 'failed'), _event(2, 'network', 'success')]
    snapshot = build_progress_snapshot(1, 2, 'plan_check', _run('failed'), events)
    assert _step(snapshot, 'plan_check')['display_status'] == 'not_executed'
    recovered = build_progress_snapshot(1, 2, 'plan_check', _run('failed'), [*events, _event(3, 'preflight', 'success')])
    assert _step(recovered, 'plan_check')['display_status'] == 'record_incomplete'


def test_template_dependency_contract_uses_independent_immutable_values():
    original = flow_for('token_refresh')
    assert next(value for value in original if value['id'] == 'refresh_token')['depends_on'] == ('authenticate',)
    next(value for value in original if value['id'] == 'refresh_token')['depends_on'] = ('unrelated',)
    assert next(value for value in flow_for('token_refresh') if value['id'] == 'refresh_token')['depends_on'] == ('authenticate',)


def test_cancellation_after_started_or_completed_preflight_does_not_invent_failure():
    for status in ('cancelled', 'canceled', 'stopped', 'interrupted'):
        for phase_state in ('running', 'success'):
            run = _run(status, started_at='2026-10-09T01:00:00Z')
            events = [_event(1, 'preflight', phase_state, message='套餐查询预检通过' if phase_state == 'success' else '开始查询账号套餐'), _event(2, 'preflight', detail={'cancelled': True})]
            snapshot = build_progress_snapshot(1, 2, 'plan_check', run, events)
            assert snapshot['failure'] is None
            assert _step(snapshot, 'preflight')['display_status'] == ('success' if phase_state == 'success' else 'interrupted')


def test_cancellation_keeps_real_unrecovered_failure_and_child_failure():
    snapshot = build_progress_snapshot(1, 2, 'plan_check', _run('interrupted'), [_event(1, 'network', 'failed', message='网络线路申请失败')])
    assert snapshot['failure']['stage'] == 'network'
    assert snapshot['failure']['evidence'] == 'explicit'
    child = {'task_id': 3, 'run_id': 4, 'task_type': 'token_refresh', 'status': 'failed', 'failure_stage': 'email_otp'}
    parent = build_progress_snapshot(1, 2, 'account_completion', _run('cancelled', result_summary={'child_tasks': [child]}), [])
    assert parent['failure']['child_task_id'] == 3


def test_not_executed_evidence_never_copies_detail_timing_or_duration():
    for evidence in ('not_executed', 'unobserved'):
        event = _event(1, 'browser', 'skipped', detail={
            'evidence': evidence, 'started_at': '2026-10-09T01:00:00Z',
            'completed_at': '2026-10-09T01:00:01Z', 'duration_ms': 1000,
        }, created_at='2026-10-09T01:00:02Z')
        snapshot = build_progress_snapshot(1, 2, 'password_setup', _run('failed'), [event])
        browser = _step(snapshot, 'browser')
        assert browser['started_at'] is None
        assert browser['completed_at'] is None
        assert browser['duration_ms'] is None
        assert browser['observed_order'] is None
        assert browser['attempts'][0]['created_at'] is None
        assert browser['attempts'][0].get('duration_ms') is None


def test_missing_run_start_does_not_overwrite_resource_or_remote_activity_evidence():
    for event_type in ('resource.acquired', 'remote.request_started', 'note.warning'):
        event = _event(1, 'network', message='阶段已有实际活动记录')
        event['event_type'] = event_type
        snapshot = build_progress_snapshot(1, 2, 'plan_check', _run('cancelled', started_at=None), [event])
        assert _step(snapshot, 'network')['display_status'] != 'not_executed'
        assert snapshot['failure'] is None


def test_unmapped_remote_or_dynamic_stage_activity_prevents_never_started_but_keeps_depends_on_blocking():
    for event in (_event(2, 'future_driver_step', 'running'), _event(2, 'event', message='远端请求已发出')):
        if event['stage'] == 'event':
            event['event_type'] = 'remote.request_started'
        snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run('request_unknown'), [_event(1, 'email_otp', 'failed'), event])
        assert _step(snapshot, 'refresh_token')['display_status'] == 'not_executed'
        cancelled = build_progress_snapshot(1, 2, 'token_refresh', _run('cancelled', started_at=None), [event])
        assert _step(cancelled, 'refresh_token')['display_status'] != 'not_executed'
    dynamic_only = build_progress_snapshot(1, 2, 'password_setup', _run('request_unknown'), [
        _event(1, 'network', 'failed'),
        _event(2, 'future_driver_step', 'running'),
    ])
    assert _step(dynamic_only, 'set_password')['display_status'] in {'record_incomplete', 'not_executed'}


def test_real_token_refresh_boundary_events_bind_to_started_authentication():
    started = _event(4, 'remote_request', detail={'action': 'token_refresh', 'intent_kind': 'remote_write'})
    started['event_type'] = 'remote.request_started'
    unknown = _event(5, 'reconcile', detail={'action': 'token_refresh', 'outcome': 'unknown', 'response_observed': False})
    unknown['event_type'] = 'remote.receipt_unknown'
    events = [
        _event(1, 'preflight', 'running'), _event(2, 'network', 'success'),
        _event(3, 'login_password', 'running'), started, unknown,
        _event(6, 'login_password', 'skipped'), _event(7, 'mfa_challenge', 'skipped'),
        _event(8, 'email_otp', 'failed', message='本次认证未使用邮箱验证码'),
    ]
    snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run('attention_required'), events)
    assert snapshot['outcome']['status'] == 'attention_required'
    assert snapshot['failure']['reconcile_required'] is True
    assert snapshot['failure']['stage'] == 'email_otp'
    authenticate = _step(snapshot, 'authenticate')
    assert authenticate['state'] == 'failed'
    assert {'4', '5'} <= set(authenticate['event_ids'])
    assert {'remote_request', 'reconcile'} <= set(authenticate['raw_stages'])
    assert all(attempt['event_id'] not in {'4', '5'} for attempt in authenticate['attempts'])
    assert _step(snapshot, 'refresh_token')['display_status'] == 'not_executed'
    assert _step(snapshot, 'token')['display_status'] == 'not_executed'


def test_remote_boundary_without_matching_action_or_auth_context_stays_conservative():
    for action, raw, context in (
        ('other_action', 'remote_request', [_event(1, 'login_password', 'running')]),
        ('token_refresh', 'remote_request', [_event(1, 'network', 'success')]),
        ('token_refresh', 'future_driver_stage', [_event(1, 'login_password', 'running')]),
    ):
        remote = _event(2, raw, detail={'action': action})
        remote['event_type'] = 'remote.request_started'
        snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run('attention_required'), [*context, remote, _event(3, 'email_otp', 'failed')])
        assert '2' not in _step(snapshot, 'authenticate')['event_ids']
        assert _step(snapshot, 'refresh_token')['display_status'] == 'not_executed'
        assert _step(snapshot, 'token')['display_status'] == 'not_executed'


def test_explicit_remote_trigger_stage_can_associate_without_text_inference():
    remote = _event(1, 'reconcile', detail={'action': 'token_refresh', 'trigger_stage': 'login_password'})
    remote['event_type'] = 'remote.receipt_unknown'
    snapshot = build_progress_snapshot(1, 2, 'token_refresh', _run('attention_required'), [remote, _event(2, 'email_otp', 'failed')])
    assert _step(snapshot, 'authenticate')['event_ids'] == ['1', '2']
    assert _step(snapshot, 'refresh_token')['display_status'] == 'not_executed'


def test_sentinel_rs_registration_flow_does_not_show_browser_step():
    from core.operations.stages import flow_for

    run = {"data": {"config_snapshot": {"registration_driver": "sentinel_rs"}}}
    steps = [step["id"] for step in flow_for("registration", run)]
    assert "browser" not in steps
    assert "authenticate" in steps
    protocol_steps = [step["id"] for step in flow_for("registration", {"data": {"config_snapshot": {"registration_driver": "protocol_oss_2"}}})]
    assert "browser" in protocol_steps


def test_plan_check_pre_refresh_failure_scopes_inline_liveness_and_marks_downstream_unexecuted():
    events = [
        _event(1, "preflight", "success", message="套餐查询预检通过", created_at="2026-11-20T10:00:00Z"),
        _event(2, "refresh_token", "running", message="套餐查询发现 AT 不可用，开始自动刷新", created_at="2026-11-20T10:00:01Z"),
        _event(3, "preflight", "success", message="查活预检完成", created_at="2026-11-20T10:00:02Z"),
        _event(4, "network", "running", message="正在分配查活线路", created_at="2026-11-20T10:00:03Z"),
        {**_event(5, "network", message="已分配查活线路", created_at="2026-11-20T10:00:04Z"), "event_type": "resource.acquired"},
        _event(6, "network", "success", message="查活线路已就绪", created_at="2026-11-20T10:00:05Z"),
        _event(7, "login_password", "success", message="密码校验通过", created_at="2026-11-20T10:00:08Z"),
        _event(8, "email_otp", "failed", message="等待验证码超时", created_at="2026-11-20T10:01:08Z",
               detail={"error_code": "email_otp_no_mail"}),
        _event(9, "nested_live_check", "failed", message="内联查活未完成", created_at="2026-11-20T10:01:09Z"),
        _event(10, "refresh_token", "failed", message="套餐自动刷新 AT 失败", created_at="2026-11-20T10:01:10Z"),
        _event(11, "plan_check", "failed", message="套餐查询失败", created_at="2026-11-20T10:01:10Z",
               detail={"duration_ms": 0}),
    ]
    run = _run("failed", error_message="自动刷新 AT 失败：未收到登录验证码邮件", result_summary={
        "auto_refresh_at": {
            "attempted": True, "ok": False, "status": "failed",
            "cause_code": "email_otp_no_mail", "error": "未收到登录验证码邮件",
        },
    })
    snapshot = build_progress_snapshot(479524, 9001, "plan_check", run, events)
    assert [step["id"] for step in snapshot["main_steps"]] == [
        "preflight", "refresh_token", "network", "plan_check", "result",
    ]
    refresh = _step(snapshot, "refresh_token")
    child_by_id = {child["id"]: child for child in refresh["children"]}
    assert {"preflight", "network", "login_password", "email_otp", "nested_live_check"} <= set(child_by_id)
    assert child_by_id["preflight"]["label"] == "刷新前预检"
    assert child_by_id["network"]["label"] == "分配刷新网络"
    assert child_by_id["nested_live_check"]["label"] == "内联查活收尾"
    for unentered_id in ("network", "plan_check"):
        step = _step(snapshot, unentered_id)
        assert step["state"] == "pending"
        assert step["display_status"] == "not_executed"
        assert step["started_at"] is None
        assert step["duration_ms"] is None
    assert snapshot["failure"]["step_id"] == "refresh_token"
    assert snapshot["failure"]["stage"] == "email_otp"


def test_plan_check_partial_success_sets_step_display_status_and_keeps_first_network_order():
    events = [
        _event(1, "preflight", "success", detail={"started_at": "2026-11-20T10:00:00Z", "completed_at": "2026-11-20T10:00:01Z"}),
        _event(2, "network", "success", detail={
            "step_instance_id": "net-1", "started_at": "2026-11-20T10:00:02Z", "completed_at": "2026-11-20T10:00:03Z",
        }),
        _event(3, "plan_check", "running", detail={
            "step_instance_id": "plan-1", "started_at": "2026-11-20T10:00:04Z",
        }),
        _event(4, "refresh_token", "running", detail={"started_at": "2026-11-20T10:00:06Z"}),
        _event(5, "refresh_token", "success", detail={
            "started_at": "2026-11-20T10:00:06Z", "completed_at": "2026-11-20T10:00:10Z",
        }),
        _event(6, "network", "success", detail={
            "step_instance_id": "net-2", "started_at": "2026-11-20T10:00:12Z", "completed_at": "2026-11-20T10:00:13Z",
        }),
        _event(7, "plan_check", "success", message="国家查询完成：1/2 成功", detail={
            "step_instance_id": "plan-2", "started_at": "2026-11-20T10:00:14Z",
            "completed_at": "2026-11-20T10:00:16Z", "partial_success": True,
        }),
    ]
    snapshot = build_progress_snapshot(472307, 9002, "plan_check", _run("partial_success"), events)
    assert [step["id"] for step in snapshot["main_steps"]] == [
        "preflight", "network", "plan_check", "refresh_token", "result",
    ]
    plan_step = _step(snapshot, "plan_check")
    assert plan_step["state"] == "success"
    assert plan_step["display_status"] == "partial_success"
    assert all(not any(key.startswith("_") for key in step) for step in snapshot["main_steps"])


def test_historical_c2a_note_only_runs_keep_stage_record_gaps_without_fabricating_success():
    scan_ok = build_progress_snapshot(
        479604, 9003, "c2a_scan",
        _run("success", started_at="2026-11-20T11:00:00Z", completed_at="2026-11-20T11:00:15Z"),
        [
            _event(1, "c2a_scan", message="正在读取 C2A 账号和巡检进度", created_at="2026-11-20T11:00:01Z"),
            _event(2, "c2a_repair", message="正在推进已受理修复并汇总新异常", created_at="2026-11-20T11:00:05Z"),
        ],
    )
    assert scan_ok["source"] == "legacy_derived"
    for step_id in ("preflight", "c2a_scan", "c2a_repair"):
        assert _step(scan_ok, step_id)["state"] == "pending"
        assert _step(scan_ok, step_id)["completed_at"] is None
        assert _step(scan_ok, step_id)["duration_ms"] is None
    assert _step(scan_ok, "c2a_scan")["record_status"] == "gaps"

    scan_fail = build_progress_snapshot(
        480181, 9004, "c2a_scan",
        _run("failed", started_at="2026-11-20T11:05:00Z", completed_at="2026-11-20T11:05:04Z",
             error_message="C2A 异常巡检未完成", result_summary={"ok": False, "stage": "c2a_scan", "error_code": "c2a_scan_in_progress"}),
        [_event(1, "c2a_scan", message="正在读取 C2A 账号和巡检进度", created_at="2026-11-20T11:05:01Z")],
    )
    assert _step(scan_fail, "preflight")["state"] == "pending"
    assert _step(scan_fail, "c2a_scan")["record_status"] == "gaps"
    assert scan_fail["failure"]["stage"] == "c2a_scan"
    assert _step(scan_fail, "c2a_repair")["state"] == "pending"

    reimport_fail = build_progress_snapshot(
        473242, 9005, "c2a_session_reimport",
        _run("failed", started_at="2026-11-20T11:10:00Z", completed_at="2026-11-20T11:10:12Z",
             error_message="C2A 管理接口拒绝更新", result_summary={"stage": "c2a_update", "error_code": "c2a_update_rejected"}),
        [
            _event(1, "c2a_resolve", message="正在定位远端账号", created_at="2026-11-20T11:10:02Z"),
            _event(2, "c2a_safety", message="正在确认安全策略", created_at="2026-11-20T11:10:06Z"),
        ],
    )
    assert _step(reimport_fail, "preflight")["state"] == "pending"
    assert _step(reimport_fail, "c2a_resolve")["record_status"] == "gaps"
    assert _step(reimport_fail, "c2a_safety")["record_status"] == "gaps"
    assert _step(reimport_fail, "c2a_update")["state"] == "pending"
    assert reimport_fail["failure"]["stage"] == "c2a_update"


def test_cancelled_before_business_stage_and_stopped_mid_authentication_mark_unexecuted():
    cancelled = build_progress_snapshot(
        476707, 9006, "plan_check",
        _run("cancelled", started_at="2026-11-20T12:00:00Z"),
        [_event(1, "cancelling", "running", message="收到取消请求")],
    )
    for step_id in ("preflight", "network", "plan_check"):
        step = _step(cancelled, step_id)
        assert step["display_status"] == "not_executed"
        assert step["reason"] == "任务在开始执行前已取消"

    stopped = build_progress_snapshot(
        474418, 9007, "registration",
        _run("stopped", started_at="2026-11-20T12:05:00Z"),
        [
            _event(1, "network", "success", created_at="2026-11-20T12:05:01Z"),
            _event(2, "email", "success", created_at="2026-11-20T12:05:02Z"),
            _event(3, "browser", "success", created_at="2026-11-20T12:05:04Z"),
            _event(4, "email_otp", "running", message="等待邮箱验证码", created_at="2026-11-20T12:05:10Z"),
        ],
    )
    assert _step(stopped, "authenticate")["display_status"] == "interrupted"
    for step_id in ("profile", "token", "codex", "set_twofa", "plan_check"):
        assert _step(stopped, step_id)["display_status"] == "not_executed"


def test_multi_route_registration_preserves_reused_email_and_marks_downstream_unexecuted():
    events = [
        {**_event(1, "network", "success", detail={
            "route_attempt_no": 1, "started_at": "2026-11-20T13:00:00Z", "completed_at": "2026-11-20T13:00:02Z",
        }), "run_id": 2},
        {**_event(2, "email", "running", detail={
            "route_attempt_no": 1, "started_at": "2026-11-20T13:00:02Z",
        }), "run_id": 2},
        {**_event(3, "email", "success", detail={
            "route_attempt_no": 1, "started_at": "2026-11-20T13:00:02Z", "completed_at": "2026-11-20T13:00:04Z",
        }), "run_id": 2},
        {**_event(4, "browser", "success", detail={
            "route_attempt_no": 1, "started_at": "2026-11-20T13:00:04Z", "completed_at": "2026-11-20T13:00:06Z",
        }), "run_id": 2},
        {**_event(5, "page", "failed", message="线路 1 页面超时", detail={
            "route_attempt_no": 1, "started_at": "2026-11-20T13:00:06Z", "completed_at": "2026-11-20T13:00:20Z",
        }), "run_id": 2},
        {**_event(6, "network", "success", detail={
            "route_attempt_no": 2, "started_at": "2026-11-20T13:00:22Z", "completed_at": "2026-11-20T13:00:24Z",
        }), "run_id": 2},
        {**_event(7, "page", "success", detail={
            "route_attempt_no": 2, "started_at": "2026-11-20T13:00:25Z", "completed_at": "2026-11-20T13:00:28Z",
        }), "run_id": 2},
        {**_event(8, "email_otp", "failed", message="线路 2 验证码超时", detail={
            "route_attempt_no": 2, "started_at": "2026-11-20T13:00:29Z", "completed_at": "2026-11-20T13:01:29Z",
        }), "run_id": 2},
    ]
    snapshot = build_progress_snapshot(478308, 2, "registration", _run("failed", route_attempt_no=2), events)
    assert _step(snapshot, "email")["display_status"] == "success"
    assert _step(snapshot, "email")["event_ids"] == ["2", "3"]
    assert _step(snapshot, "browser")["display_status"] == "success"
    assert _step(snapshot, "authenticate")["display_status"] == "failed"
    assert "5" not in _step(snapshot, "authenticate")["event_ids"]
    for step_id in ("profile", "token", "codex", "set_twofa", "plan_check"):
        assert _step(snapshot, step_id)["display_status"] == "not_executed"


def test_extract_link_scopes_inline_liveness_and_active_current_exposes_next_step():
    extract_events = [
        _event(1, "preflight", "success", created_at="2026-11-20T14:00:00Z"),
        _event(2, "network", "success", created_at="2026-11-20T14:00:01Z"),
        _event(3, "access_token", "failed", message="AT 已过期", created_at="2026-11-20T14:00:02Z"),
        _event(4, "network", "success", created_at="2026-11-20T14:00:03Z"),
        _event(5, "login_password", "success", created_at="2026-11-20T14:00:05Z"),
        _event(6, "email_otp", "success", created_at="2026-11-20T14:00:08Z"),
        _event(7, "refresh_token", "success", created_at="2026-11-20T14:00:09Z"),
        _event(8, "token", "success", created_at="2026-11-20T14:00:10Z"),
    ]
    snapshot = build_progress_snapshot(422120, 9008, "extract_link", _run("running"), extract_events)
    assert not any(step["id"].startswith("unknown:") for step in snapshot["main_steps"])
    assert [child["id"] for child in _step(snapshot, "access_token")["children"]] == ["network"]
    assert {"network", "login_password", "email_otp", "session_token"} <= {
        child["id"] for child in _step(snapshot, "refresh_token")["children"]
    }
    assert snapshot["current"]["step_id"] == "refresh_token"
    assert snapshot["current"]["state"] == "success"
    assert snapshot["current"]["next_step_id"] == "extract_link"
    assert snapshot["current"]["next_label"] == "提炼"


def test_plan_check_prerefresh_failure_ignores_legacy_progress_steps_and_token_refresh_skips_unentered_token():
    plan_events = [
        _event(1, "preflight", "running", created_at="2026-11-25T18:07:48Z"),
        _event(2, "preflight", "success", created_at="2026-11-25T18:07:48Z"),
        _event(3, "refresh_token", "running", created_at="2026-11-25T18:07:49Z"),
        _event(4, "network", "running", created_at="2026-11-25T18:07:50Z"),
        _event(5, "network", "success", created_at="2026-11-25T18:07:51Z"),
        _event(6, "email_otp", "failed", message="邮箱验证码未完成", created_at="2026-11-25T18:11:47Z"),
        _event(7, "refresh_token", "failed", message="套餐自动刷新 AT 失败", created_at="2026-11-25T18:11:48Z"),
        _event(8, "plan_check", "failed", message="国家查询完成：0/1 成功；失败国家：IN", created_at="2026-11-25T18:11:48Z"),
    ]
    legacy_steps = {
        "preflight": {"state": "success"},
        "refresh_token": {"state": "failed"},
        "network": {"state": "success"},
        "plan_check": {"state": "failed"},
    }
    plan_snap = build_progress_snapshot(
        479524, 482008, "plan_check",
        _run("failed", progress_steps=legacy_steps, result_summary={
            "auto_refresh_at": {"attempted": True, "ok": False, "error": "email_otp_failed"},
            "country_failures": [{"country": "IN", "code": "at_refresh_failed", "summary": "自动刷新 AT 失败，未发起本轮套餐请求"}],
        }),
        plan_events,
    )
    assert [s["id"] for s in plan_snap["main_steps"]] == ["preflight", "refresh_token", "network", "plan_check", "result"]
    assert _step(plan_snap, "network")["display_status"] == "not_executed"
    assert _step(plan_snap, "plan_check")["display_status"] == "not_executed"
    assert plan_snap["failure"]["step_id"] == "refresh_token"
    assert plan_snap["failure"]["stage"] == "email_otp"

    refresh_events = [
        _event(1, "preflight", "success", created_at="2026-11-25T10:41:00Z"),
        _event(2, "network", "success", created_at="2026-11-25T10:41:02Z"),
        _event(3, "login", "running", created_at="2026-11-25T10:41:05Z"),
        _event(4, "token", "failed", message="本次未取得并保存有效 AT", created_at="2026-11-25T10:43:08Z"),
        _event(5, "authenticate", "failed", message="Roxy 浏览器登录未完成", created_at="2026-11-25T10:43:08Z"),
    ]
    refresh_snap = build_progress_snapshot(476548, 479032, "token_refresh", _run("failed"), refresh_events)
    assert _step(refresh_snap, "authenticate")["display_status"] == "failed"
    assert _step(refresh_snap, "refresh_token")["display_status"] == "not_executed"
    assert _step(refresh_snap, "token")["display_status"] == "not_executed"


def test_extract_link_outer_preflight_wrapper_failure_and_summary_only_background_tasks():
    extract_events = [
        _event(1, "preflight", "running", message="正在检查账号与 AT", created_at="2026-11-25T09:00:00Z"),
        _event(2, "preflight", "success", message="查活配置预检通过", detail={"force_refresh": False}, created_at="2026-11-25T09:00:01Z"),
        _event(3, "access_token", "failed", message="AT 在线验证未通过", created_at="2026-11-25T09:00:02Z"),
        _event(4, "refresh_token", "running", message="AT 已确认失效，正在刷新", created_at="2026-11-25T09:00:03Z"),
        _event(5, "preflight", "success", message="查活配置预检通过", detail={"force_refresh": True}, created_at="2026-11-25T09:00:04Z"),
        _event(6, "login_password", "failed", message="Protocol v2 认证未完成", created_at="2026-11-25T09:00:10Z"),
        _event(7, "preflight", "failed", message="提链前预检失败：AT 刷新结果待确认", created_at="2026-11-25T09:00:11Z"),
    ]
    extract_snap = build_progress_snapshot(422120, 424535, "extract_link", _run("failed"), extract_events)
    assert _step(extract_snap, "preflight")["display_status"] == "success"
    assert _step(extract_snap, "access_token")["display_status"] == "failed"
    assert _step(extract_snap, "refresh_token")["display_status"] == "failed"
    assert _step(extract_snap, "extract_link")["display_status"] == "not_executed"
    assert extract_snap["failure"]["step_id"] == "refresh_token"
    assert extract_snap["failure"]["label"] == "刷新 Token"
    assert extract_snap["failure"]["stage"] == "login_password"

    sub2_scan = build_progress_snapshot(
        478234, 480718, "sub2api_scan",
        _run("success", started_at="2026-11-25T12:00:00Z", completed_at="2026-11-25T12:00:03Z",
             result_summary={"enabled": True, "processed": 7}),
        [],
    )
    assert [s["display_status"] for s in sub2_scan["main_steps"]] == ["record_incomplete", "success", "success", "success"]
    assert _step(sub2_scan, "sub2api_scan")["record_status"] == "gaps"
    assert _step(sub2_scan, "sub2api_scan")["duration_ms"] is None

    bulk_term = build_progress_snapshot(
        480999, 483000, "task_terminate_bulk",
        _run("partial_success", started_at="2026-11-25T12:05:00Z", completed_at="2026-11-25T12:05:02Z",
             result_summary={"updated_count": 3, "failed_count": 1}),
        [],
    )
    assert _step(bulk_term, "bulk_terminate")["display_status"] == "partial_success"
    assert _step(bulk_term, "result")["display_status"] == "partial_success"


def test_password_change_protocol_flow_maps_replay_refresh_and_completion_without_unknown_stages():
    run = _run(
        "running",
        data={"steps": ["password"], "force_password_reset": True, "config_snapshot": {"password_driver": "protocol"}},
    )
    mid_events = [
        _event(1, "network", "running", created_at="2026-12-01T00:00:00Z"),
        _event(2, "network", "success", created_at="2026-12-01T00:00:01Z"),
        _event(3, "device_replay", "skipped", message="注册设备证据不足，本次按普通改密执行", created_at="2026-12-01T00:00:02Z"),
        _event(4, "refresh_at", "running", message="改密前建立完整登录上下文", created_at="2026-12-01T00:00:03Z"),
        _event(5, "refresh_at", "success", message="改密前登录上下文已就绪", created_at="2026-12-01T00:00:10Z"),
        _event(6, "password_reset", "running", created_at="2026-12-01T00:00:11Z"),
        _event(7, "password_reset_otp", "running", created_at="2026-12-01T00:00:12Z"),
        _event(8, "password_reset_otp", "success", created_at="2026-12-01T00:00:25Z"),
        _event(9, "login_password", "running", detail={"checkpoint": "password_reset_submitted"}, created_at="2026-12-01T00:00:26Z"),
        _event(10, "password_reset", "success", created_at="2026-12-01T00:00:30Z"),
        _event(11, "login_password", "running", detail={"checkpoint": "password_change_verification"}, created_at="2026-12-01T00:00:31Z"),
        _event(12, "login_password_result", "success", detail={"checkpoint": "password_change_confirmed"}, created_at="2026-12-01T00:00:40Z"),
        _event(13, "password_authentication", "running", created_at="2026-12-01T00:00:41Z"),
        _event(14, "password_authentication", "success", created_at="2026-12-01T00:00:41.200Z"),
        _event(15, "credential_writeback", "running", created_at="2026-12-01T00:00:41.300Z"),
        _event(16, "credential_writeback", "success", created_at="2026-12-01T00:00:41.500Z"),
        _event(17, "credential_readback", "running", created_at="2026-12-01T00:00:41.600Z"),
        _event(18, "credential_readback", "success", created_at="2026-12-01T00:00:41.800Z"),
        _event(19, "private_session_readback", "running", created_at="2026-12-01T00:00:41.900Z"),
        _event(20, "private_session_readback", "success", created_at="2026-12-01T00:00:42.000Z"),
        _event(21, "business_verification", "running", created_at="2026-12-01T00:00:42.100Z"),
    ]
    mid = build_progress_snapshot(901, 902, "password_change", run, mid_events)
    assert [item["id"] for item in mid["main_steps"]] == [
        "network", "authenticate", "set_password", "password_completion", "result",
    ]
    assert not any(item["id"].startswith("unknown:") for item in mid["main_steps"])
    assert _step(mid, "network")["state"] == "success"
    assert _step(mid, "authenticate")["state"] == "success"
    assert _step(mid, "set_password")["state"] == "success"
    assert _step(mid, "password_completion")["state"] == "running"
    assert mid["current"]["step_id"] == "password_completion"
    assert mid["current"]["child_step_id"] == "business_verification"
    assert mid["current"]["label"] == "核验新 AT 业务身份"

    done_events = [
        *mid_events,
        _event(22, "business_verification", "success", created_at="2026-12-01T00:00:44.000Z"),
        _event(23, "credential_completion", "running", created_at="2026-12-01T00:00:44.100Z"),
        _event(24, "credential_completion", "success", created_at="2026-12-01T00:00:44.500Z"),
    ]
    done = build_progress_snapshot(901, 902, "password_change", {**run, "status": "success"}, done_events)
    assert [item["display_status"] for item in done["main_steps"]] == [
        "success", "success", "success", "success", "success",
    ]
    completion = _step(done, "password_completion")
    assert all(child["state"] == "success" for child in completion["children"])
    assert [child["id"] for child in completion["children"]] == [
        "password_authentication", "credential_writeback", "credential_readback",
        "private_session_readback", "business_verification", "credential_completion",
    ]


def test_password_change_historical_unclosed_events_avoid_unknown_cards():
    historical = [
        _event(1, "network", "success", created_at="2026-12-01T00:00:00Z"),
        _event(2, "device_replay", "running", created_at="2026-12-01T00:00:01Z"),
        _event(3, "refresh_at", "running", created_at="2026-12-01T00:00:02Z"),
        _event(4, "login_password_result", "success", detail={"checkpoint": "password_change_confirmed"}, created_at="2026-12-01T00:01:40Z"),
        _event(5, "password_authentication", "running", created_at="2026-12-01T00:01:41Z"),
        _event(6, "credential_writeback", "running", created_at="2026-12-01T00:01:41.500Z"),
        _event(7, "credential_readback", "running", created_at="2026-12-01T00:01:41.800Z"),
        _event(8, "private_session_readback", "running", created_at="2026-12-01T00:01:42.000Z"),
        _event(9, "business_verification", "running", created_at="2026-12-01T00:01:42.200Z"),
    ]
    snap = build_progress_snapshot(
        903, 904, "password_change",
        _run("running", data={"force_password_reset": True, "config_snapshot": {"password_driver": "protocol"}}),
        historical,
    )
    assert [item["id"] for item in snap["main_steps"]] == [
        "network", "authenticate", "set_password", "password_completion", "result",
    ]
    assert not any(item["id"].startswith("unknown:") for item in snap["main_steps"])
    assert snap["current"]["label"] == "核验新 AT 业务身份"
