from unittest.mock import patch

from core.operations import progress, stages
from core.operations.progress import build_progress_snapshot
from tests.operations.support_task_progress import _event, _run, _step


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
        patch.object(stages, "resolve_step", wraps=stages.resolve_step) as resolve_step,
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
