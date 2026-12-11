
from core.operations import progress
from core.operations.progress import build_progress_snapshot
from core.operations.stages import flow_for
from tests.operations.support_task_progress import _event, _run, _step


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


def test_sentinel_rs_registration_flow_does_not_show_browser_step():

    run = {"data": {"config_snapshot": {"registration_driver": "sentinel_rs"}}}
    steps = [step["id"] for step in flow_for("registration", run)]
    assert "browser" not in steps
    assert "authenticate" in steps
    protocol_steps = [step["id"] for step in flow_for("registration", {"data": {"config_snapshot": {"registration_driver": "protocol_oss_2"}}})]
    assert "browser" in protocol_steps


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
