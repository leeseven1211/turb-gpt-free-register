
from core.operations.progress import build_progress_snapshot
from tests.operations.support_task_progress import _event, _run, _step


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
