
from core.operations.progress import build_progress_snapshot
from tests.operations.support_task_progress import _event, _run, _step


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
