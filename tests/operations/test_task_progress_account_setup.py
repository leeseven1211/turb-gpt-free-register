
from core.operations.progress import build_progress_snapshot
from tests.operations.support_task_progress import _event, _run, _step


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
