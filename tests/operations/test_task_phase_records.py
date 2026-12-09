"""阶段只读投影：业务回执与过程记录完整性分别验证。"""
import copy

import pytest

from core.operations.progress import build_progress_snapshot
from core.operations.stages import TASK_TEMPLATES, flow_for


def event(number, stage, state=None, *, run_id=2, timestamp=None, **detail):
    return {"id": number, "run_id": run_id, "stage": stage,
            "created_at": timestamp, "event_type": f"stage.{state}" if state else "note.info",
            "detail": {**({"step_state": state} if state else {}), **detail}}


def snapshot(task_type, events=(), **run):
    return build_progress_snapshot(1, 2, task_type, {"status": "success", **run}, events)


def step(value, key):
    return next(item for item in value["main_steps"] if item["id"] == key)


def test_actual_inspection_type_uses_refresh_and_plan_template_instead_of_dispatch():
    value = snapshot("account_inspection", [event(1, "login_password", "success"),
        event(2, "token", "success"), event(3, "plan_check", "success")])
    ids = [item["id"] for item in value["main_steps"]]
    assert ids == ["preflight", "network", "authenticate", "token", "plan_check", "result"]
    assert step(value, "authenticate")["state"] == "success"
    assert not any(key.startswith("unknown:") for key in ids)


@pytest.mark.parametrize("outcome,reason", [
    ("valid", "AT 本地有效，无需网络请求"),
    ("deleted_skipped", "账号已删除，本次未进入网络巡检"),
    ("deactivated_skipped", "账号已标记为已废，本次未进入网络巡检"),
])
def test_inspection_local_receipts_only_skip_explicitly_unentered_network_branches(outcome, reason):
    value = snapshot("account_inspection", result_summary={"inspection_outcome": outcome})
    for key in ("network", "authenticate", "token", "plan_check"):
        item = step(value, key)
        assert item["state"] == "skipped"
        assert item["reason"] == reason
        assert item["execution"]["condition"]["state"] == "not_met"
        assert item["started_at"] is item["completed_at"] is item["duration_ms"] is None
        assert item["attempts"] == []
    assert not any(item["id"] == "dispatch" for item in value["main_steps"])


@pytest.mark.parametrize("data,want", [
    ({"action": "list"}, ["preflight", "sales_listing", "result"]),
    ({"action": "sync"}, ["preflight", "sales_sync", "result"]),
    ({"action": "sync", "archive_only": True}, ["preflight", "sales_archive", "result"]),
])
def test_sales_template_contains_only_branch_selected_by_frozen_action(data, want):
    assert [item["id"] for item in flow_for("sales_sync", {"data": data})] == want


def test_sales_unknown_action_does_not_claim_condition_was_not_met_and_observed_branch_survives():
    missing = snapshot("sales_sync", status="running")
    assert step(missing, "sales_archive")["execution"]["condition"]["state"] == "unknown"
    observed = snapshot("sales_sync", [event(1, "sales_archive", "success")], data={"action": "list"})
    assert step(observed, "sales_archive")["state"] == "success"
    assert step(observed, "sales_archive")["execution"]["condition"]["state"] == "met"


@pytest.mark.parametrize("task_type", ["registration", "registration_resume"])
def test_current_token_confirms_auth_business_without_finishing_missing_internal_record(task_type):
    events = [event(1, "password", "running", timestamp="2026-12-09T00:00:00Z", step_instance_id="pw-1"),
              event(2, "token", "success", timestamp="2026-12-09T00:00:10Z")]
    original = copy.deepcopy(events)
    auth = step(snapshot(task_type, events), "authenticate")
    assert auth["state"] == auth["display_status"] == "success"
    assert auth["record_status"] == "gaps"
    assert auth["record_gaps"] == [{"step_id": "password", "reason": "子阶段已开始，但缺少结束事件"}]
    assert auth["completed_at"] is auth["duration_ms"] is None
    child = auth["children"][0]
    assert child["state"] == "pending"
    assert child["display_status"] == "record_incomplete"
    assert child["completed_at"] is child["duration_ms"] is None
    assert child["step_instances"][0]["state"] == "running"
    assert events == original


def test_token_before_unconfirmed_closeout_still_confirms_but_new_instance_reentry_does_not():
    events = [event(1, "password", "running", step_instance_id="pw-1"), event(2, "token", "success"),
              event(3, "password", "pending", evidence="unconfirmed", step_instance_id="pw-1")]
    assert step(snapshot("registration", events), "authenticate")["state"] == "success"
    events.append(event(4, "password", "running", step_instance_id="pw-2"))
    assert step(snapshot("registration", events), "authenticate")["state"] != "success"


def test_token_cannot_cross_run_route_or_unresolved_failure_and_history_is_preserved():
    for token in (event(2, "token", "success", run_id=99), event(2, "token", "success", route_attempt_no=1)):
        events = [event(1, "password", "running", route_attempt_no=2), token]
        assert step(snapshot("registration", events, route_attempt_no=2), "authenticate")["state"] != "success"
    events = [event(1, "password", "failed"), event(2, "token", "success")]
    value = snapshot("registration", events)
    assert step(value, "authenticate")["state"] == "failed"
    assert value["failure"]["event_id"] == "1"
    assert step(value, "authenticate")["attempts"][0]["state"] == "failed"


@pytest.mark.parametrize("task_type", list(TASK_TEMPLATES))
def test_all_templates_distinguish_confirmed_terminal_record_open_record_and_unknown(task_type):
    # 直接记录业务主阶段，不依赖执行器和数据库；更换为首个真实阶段仍应保持同一边界。
    key = next(item["id"] for item in flow_for(task_type) if item["id"] != "result")
    closed = snapshot(task_type, [event(1, key, "success", main_step_id=key,
        timestamp="2026-12-09T00:00:10Z", started_at="2026-12-09T00:00:00Z")])
    assert step(closed, key)["record_status"] == "complete"
    assert step(closed, key)["record_gaps"] == []
    open_record = snapshot(task_type, [event(1, key, "running", main_step_id=key)])
    assert step(open_record, key)["record_status"] == "gaps"
    assert step(open_record, key)["record_gaps"][0]["step_id"] == key
    unknown = snapshot(task_type, status="queued")
    assert step(unknown, key)["record_status"] == "unknown"
    assert step(unknown, key)["record_gaps"] == []


def test_c2a_note_only_history_does_not_manufacture_stage_success_or_duration():
    value = snapshot("c2a_session_reimport", [event(1, "c2a_resolve", timestamp="2026-12-09T00:00:01Z"),
        event(2, "c2a_safety", timestamp="2026-12-09T00:00:02Z")],
        started_at="2026-12-09T00:00:00Z", completed_at="2026-12-09T00:00:03Z")
    for key in ("preflight", "c2a_resolve", "c2a_safety"):
        item = step(value, key)
        assert item["state"] != "success"
        assert item["completed_at"] is item["duration_ms"] is None


def test_summary_only_background_completion_does_not_fabricate_stage_clock():
    value = snapshot("sub2api_scan", result_summary={"processed": 1},
        started_at="2026-12-09T00:00:00Z", completed_at="2026-12-09T00:00:03Z")
    for item in value["main_steps"]:
        if item["id"] != "result":
            assert item["started_at"] is item["completed_at"] is item["duration_ms"] is None
            assert item["record_status"] in {"unknown", "gaps"}


@pytest.mark.parametrize("task_type", list(TASK_TEMPLATES))
def test_run_success_without_business_receipt_does_not_complete_unrecorded_stages(task_type):
    value = snapshot(task_type)
    assert all(item["state"] != "success" for item in value["main_steps"] if item["id"] != "result")


# 由实际入口逐项核对的业务 ID；不从模板生成期望，避免模板错配与测试一起漏报。
AUDITED_PHASES = {
    "registration": "network email browser authenticate profile token codex set_twofa plan_check",
    "registration_resume": "network email browser authenticate profile token codex set_twofa plan_check",
    "codex_retry": "preflight network browser auth_url authenticate workspace phone_verify consent callback credential sub2api_sync",
    "twofa_retry": "network browser authenticate set_twofa plan_check",
    "account_setup_retry": "network plan_check browser authenticate set_password set_twofa",
    "password_setup": "network browser authenticate set_password",
    "password_change": "network browser authenticate set_password password_completion",
    "password_reset_required": "network authenticate set_password password_completion",
    "twofa_setup": "network set_twofa",
    "twofa_change": "network browser authenticate set_twofa",
    "account_completion": "plan refresh_dispatch account_setup_dispatch network plan_check browser authenticate set_password set_twofa codex_dispatch",
    "live_check": "preflight network access_token",
    "token_refresh": "preflight network authenticate refresh_token token",
    "codex_token_refresh": "preflight refresh_token credential",
    "c2a_scan": "preflight c2a_scan c2a_repair",
    "c2a_session_reimport": "preflight c2a_resolve c2a_authenticate c2a_platform_oauth c2a_safety c2a_update",
    "sub2api_scan": "preflight sub2api_scan sub2api_repair",
    "sub2api_sync": "preflight sub2api_sync",
    "sub2api_manual_upload": "preflight sub2api_sync",
    "bulk_mutation": "bulk_mutation",
    "bulk_terminate": "bulk_terminate",
    "task_terminate_bulk": "bulk_terminate",
    "account_inspection": "preflight network authenticate token plan_check",
    "account_inspection_batch": "preflight dispatch",
    "account_inspection_item": "preflight network authenticate token plan_check",
    "team_probe": "manager_auth workspace_discovery permission_check",
    "team_sync": "manager_verify state_check persist",
    "team_reverify": "manager_verify persist",
    "team_join_request": "state_check dispatch",
    "team_join": "manager_verify state_check invite member_auth accept member_verify persist",
    "team_invite": "manager_verify state_check invite persist",
    "team_accept": "member_auth accept member_verify persist",
    "team_member_roles": "manager_verify state_check role_change persist",
    "team_member_leave": "member_auth state_check member_leave persist",
    "team_outbox_drain": "dispatch",
    "sentinel_maintenance_check": "preflight sentinel_check",
    "sales_sync": "preflight sales_sync sales_listing sales_archive",
    "plan_check": "preflight network refresh_token plan_check",
    "deactivation_mail": "preflight mailbox_scan",
    "extract_link": "preflight access_token refresh_token extract_link remote_sync payment plus aftercare",
    "email_change": "email network submit_email login_password email_otp",
}


@pytest.mark.parametrize("task_type,phases", AUDITED_PHASES.items())
def test_audited_templates_keep_each_observed_business_stage_under_its_stable_id(task_type, phases):
    events = [event(number, key, "success", main_step_id=key) for number, key in enumerate(phases.split(), 1)]
    value = snapshot(task_type, events, status="running")
    assert {item["id"] for item in value["main_steps"]} == set(phases.split()) | {"result"}
    for number, key in enumerate(phases.split(), 1):
        assert str(number) in step(value, key)["event_ids"]
    assert len(AUDITED_PHASES) == len(TASK_TEMPLATES) == 41


def test_codex_refresh_actual_persist_and_readback_reports_share_stable_credential_phase():
    value = snapshot("codex_token_refresh", [event(1, "preflight", "success", timestamp="2026-12-09T00:00:00Z"),
        event(2, "refresh_token", "success", timestamp="2026-12-09T00:00:01Z"), event(3, "credential_persist", "running"),
        event(4, "credential_persist", "success", timestamp="2026-12-09T00:00:02Z", started_at="2026-12-09T00:00:01Z"), event(5, "credential_confirm", "running"),
        event(6, "credential_confirm", "success", timestamp="2026-12-09T00:00:04Z", started_at="2026-12-09T00:00:03Z")])
    assert [item["id"] for item in value["main_steps"]] == ["preflight", "refresh_token", "credential", "result"]
    credential = step(value, "credential")
    assert credential["state"] == "success"
    assert credential["record_status"] == "complete"
    assert [child["id"] for child in credential["children"]] == ["credential_persist", "credential_confirm"]


def test_token_confirms_direct_authentication_business_and_preserves_missing_main_end():
    value = snapshot("registration", [event(1, "authenticate", "running"), event(2, "token", "success")])
    auth = step(value, "authenticate")
    assert auth["state"] == "success"
    assert auth["record_status"] == "gaps"
    assert auth["record_gaps"] == [{"step_id": "authenticate", "reason": "阶段已开始，但没有记录结束结果"}]
    assert auth["completed_at"] is auth["duration_ms"] is None


@pytest.mark.parametrize("reason", ["backend_not_configured", "local_state_unavailable", "remote_scan_failed"])
@pytest.mark.parametrize("reason_format", ["mapping", "list"])
def test_sub2api_early_scan_failure_does_not_turn_initialized_processed_counter_into_success(reason, reason_format):
    value = snapshot("sub2api_scan", result_summary={"enabled": True, "processed": 0,
        "ok": False, "reasons": {reason: 1} if reason_format == "mapping" else [{"code": reason}]}, status="failed")
    assert step(value, "sub2api_scan")["state"] == "failed"
    assert step(value, "sub2api_repair")["state"] != "success"
    assert value["failure"]["step_id"] == "sub2api_scan"


@pytest.mark.parametrize("evidence", ["unobserved", "not_executed", "inferred", "unconfirmed", "run_status"])
def test_token_without_observed_session_evidence_cannot_confirm_authentication(evidence):
    value = snapshot("registration", [event(1, "password", "running"),
        event(2, "token", "success", evidence=evidence)])
    assert step(value, "authenticate")["state"] != "success"


def test_late_token_from_before_direct_authentication_reentry_does_not_confirm_current_business():
    value = snapshot("registration", [event(1, "authenticate", "running", timestamp="2026-12-09T00:00:10Z"),
        event(2, "token", "success", timestamp="2026-12-09T00:00:05Z")])
    assert step(value, "authenticate")["state"] != "success"


def test_explicit_conditional_skip_confirms_not_triggered_but_absence_remains_unknown():
    skipped = snapshot("codex_retry", [event(1, "phone_check", "skipped", message="授权页面未要求手机验证")])
    assert step(skipped, "phone_verify")["execution"]["condition"]["state"] == "not_met"
    absent = snapshot("codex_retry")
    assert step(absent, "phone_verify")["execution"]["condition"]["state"] == "unknown"


def test_inspection_invalid_at_does_not_override_explicit_plan_branch_skip():
    value = snapshot("account_inspection", [event(1, "plan_check", "skipped", message="登录驱动未提供可复用会话")],
        result_summary={"invalid": True, "live_ok": True})
    assert step(value, "plan_check")["execution"]["condition"]["state"] == "not_met"


def test_skipped_twofa_does_not_override_frozen_plan_condition_that_was_met():
    value = snapshot("twofa_retry", [event(1, "twofa", "skipped", message="账号已启用2FA")],
        result_summary={"planned_steps": ["twofa"]})
    assert step(value, "set_twofa")["execution"]["condition"]["state"] == "met"


@pytest.mark.parametrize("instance", [False, True])
def test_success_only_keeps_business_result_but_does_not_fabricate_start_or_duration(instance):
    detail = {"step_instance_id": "network-1"} if instance else {}
    events = [event(1, "network", "success", timestamp="2026-12-09T00:00:10Z", **detail)]
    original = copy.deepcopy(events)
    node = step(snapshot("registration", events), "network")
    assert node["state"] == "success"
    assert node["started_at"] is node["duration_ms"] is None
    assert node["completed_at"] == "2026-12-09T00:00:10Z"
    assert node["record_status"] == "gaps"
    assert node["record_gaps"] == [{"step_id": "network", "reason": "已记录完成结果，但缺少阶段开始记录或开始时间"}]
    if instance:
        assert node["step_instances"][0]["started_at"] is None
        assert node["step_instances"][0].get("duration_ms") is None
    assert events == original


@pytest.mark.parametrize("instance", [False, True])
def test_success_with_real_start_keeps_confirmed_clock_without_requiring_separate_running(instance):
    detail = {"step_instance_id": "network-1"} if instance else {}
    node = step(snapshot("registration", [event(1, "network", "success", timestamp="2026-12-09T00:00:10Z",
        started_at="2026-12-09T00:00:00Z", **detail)]), "network")
    assert node["state"] == "success"
    assert node["started_at"] == "2026-12-09T00:00:00Z"
    assert node["duration_ms"] == 10000
    assert node["record_status"] == "complete"
    assert node["record_gaps"] == []


@pytest.mark.parametrize("instance", [False, True])
def test_running_then_success_keeps_complete_observed_lifecycle(instance):
    detail = {"step_instance_id": "network-1"} if instance else {}
    node = step(snapshot("registration", [event(1, "network", "running", timestamp="2026-12-09T00:00:00Z", **detail),
        event(2, "network", "success", timestamp="2026-12-09T00:00:10Z", **detail)]), "network")
    assert node["state"] == "success"
    assert node["started_at"] == "2026-12-09T00:00:00Z"
    assert node["duration_ms"] == 10000
    assert node["record_status"] == "complete"
    assert node["record_gaps"] == []


@pytest.mark.parametrize("terminal", ["success", "failed", "skipped", "stopped"])
def test_each_terminal_only_record_keeps_end_without_fabricating_start_including_instances(terminal):
    from core.operations.progress import _project_step_instances, _record, _step

    node = _step({"id": "network", "label": "分配网络"})
    source = event(1, "network", terminal, timestamp="2026-12-09T00:00:10Z", step_instance_id="network-1")
    original = copy.deepcopy(source)
    attempt = _record(node, source, terminal, raw="network", child_id=None, order=0)
    assert node["state"] == terminal
    assert node["started_at"] is node["duration_ms"] is None
    assert node["completed_at"] == "2026-12-09T00:00:10Z"
    _project_step_instances([node], [{**attempt, "main_step_id": "network"}])
    assert node["step_instances"][0]["started_at"] is None
    assert node["step_instances"][0].get("duration_ms") is None
    assert source == original
