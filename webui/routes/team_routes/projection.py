"""Team HTTP 响应公开字段及安全投影。"""
from __future__ import annotations

from datetime import date, datetime


_LOCAL_IDS = {
    "id", "team_id", "account_id", "probe_id", "invitation_id", "member_id", "join_request_id",
    "selection_id", "task_id", "run_id", "batch_id", "existing_team_id", "existing_join_request_id",
}


def _fields(names):
    return {name: None for name in names.split()}


_ACCOUNT = _fields("id email archived")
_TEAM_REF = _fields("id workspace_id name display_name")
_TASK = _fields("task_id run_id status")
_ERROR_INFO = _fields("code message stage retryable")
_ALLOWED = _fields("enabled reason_code")
_TEAM = {
    **_fields("id workspace_id name display_name role purchased_seats planned_member_limit "
              "confirmed_member_count pending_invite_count processing_count last_synced_at last_sync_status revision"),
    "manager_account": _ACCOUNT,
    "availability": _fields("status reason_code message checked_at checked_by_account_id"),
    "last_sync_error": _fields("code message stage retryable"),
    "latest_sync_task": _fields("task_id run_id status"),
}
_ACTION = _fields("accepted reused team_id task_id run_id status")
_MEMBER = {
    **_fields("id team_id remote_user_id email role membership_state joined_at last_verified_at"),
    "account": _ACCOUNT, "latest_task": _TASK,
}
_INVITATION = {
    **_fields("id team_id remote_invitation_id email_snapshot invitation_state membership_state "
              "invite_only updated_at last_verified_at"),
    "account": _ACCOUNT,
    "latest_execution": {
        **_fields("task_id run_id status stage waiting_reason_code"), "error_info": _ERROR_INFO,
    },
    "actions": {"continue": _ALLOWED, "retry": _ALLOWED, "view_task": _ALLOWED},
}
_CANDIDATE = {
    **_fields("category auth_capability has_access_token has_password totp_enabled email_status disabled reason_code"),
    "account": _ACCOUNT, "other_teams": [_TEAM_REF],
}
_CAPACITY = _fields("basis purchased_seats planned_member_limit effective_limit occupied_count available_count "
                    "additional_required can_submit blocking_reason_code")
_JOIN_COUNTS = _fields("requested_count unique_count duplicate_count pending_count accepted_count reused_count "
                       "skipped_count failed_count")
_JOIN = {
    **_fields("id team_id operation accepted reused status waiting_reason_code selection_id selection_revision "
              "batch_id task_id run_id created_at items_url"),
    "counts": _JOIN_COUNTS, "capacity": _CAPACITY,
}
_JOIN_ITEM = _fields("ordinal account_id invitation_id acceptance_status task_id run_id execution_status reason_code message")
_PROBE = {
    **_fields("id revision status stage task_id run_id suggested_workspace_id completed_at expires_at"),
    "manager_account": _ACCOUNT, "error_info": _ERROR_INFO,
    "workspaces": [{
        **_fields("workspace_id workspace_type name role can_manage purchased_seats"),
        "capabilities": _fields("read_members read_invitations invite_members"),
    }],
}
_PREVIEW = {
    **_fields("team_id selection_id selection_revision snapshot_revision snapshot_at team_last_synced_at requires_sync"),
    "counts": _fields("requested_count unique_count duplicate_count unavailable_count another_team_count "
                      "already_member_count same_team_active_count missing_auth_count resume_invite_count "
                      "new_count eligible_count"),
    "capacity": _CAPACITY,
}
_BULK_SYNC = {
    **_fields("accepted batch_id requested_count unique_count duplicate_count reused_count accepted_count skipped_count failed_count"),
    "items": [_fields("team_id task_id run_id acceptance_status execution_status reason_code")],
}
_RESOLVE = {
    **_fields("requested_count unique_count duplicate_count"),
    "items": [{**_fields("input match_status reason_code"), "candidates": [_CANDIDATE]}],
}
_TEAM_DETAIL = {
    "team": _TEAM, "actions": {"sync": _ALLOWED, "reverify": _ALLOWED, "join": _ALLOWED,
                              "invite_external": _ALLOWED},
    "permission_verified_at": None,
}


def _project(value, shape=None, *, key=""):
    """按窄对象白名单序列化，未知内部字段不进入 API。"""
    if value is None:
        return None
    if isinstance(shape, dict):
        return {field: _project(value[field], child, key=field)
                for field, child in shape.items() if field in value}
    if isinstance(shape, list):
        return [_project(item, shape[0]) for item in value]
    if isinstance(value, (dict, list, tuple, set)):
        raise TypeError("Team DTO 标量字段不能包含内部对象。")
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if key in _LOCAL_IDS and type(value) is int:
        return str(value)
    return value
