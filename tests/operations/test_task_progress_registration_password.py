
from core.operations.progress import build_progress_snapshot
from tests.operations.support_task_progress import _event, _run, _step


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
