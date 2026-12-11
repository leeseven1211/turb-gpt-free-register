
from core.operations.progress import build_progress_snapshot
from tests.operations.support_task_progress import _event, _run, _step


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
