"""同步执行期间聚合精确工作区的只读证据，不保存账号或工作区状态。"""
from __future__ import annotations

from datetime import datetime, timezone

from core.operations import task_gateway as gateway
from core.teams.errors import TeamError


def _now():
    return datetime.now(timezone.utc).isoformat()


def _availability(status, *, account_id, reason_code=None, message=None, checked_at=None):
    return {
        "status": status, "reason_code": reason_code, "message": message,
        "checked_at": checked_at or _now(), "checked_by_account_id": account_id,
    }


def _unknown(error, account_id):
    from core.accounts.liveness.protocol.v2 import _reraise_control

    if isinstance(error, gateway.SETTLEMENT_CONTROL_ERRORS):
        raise error
    if error is not None:
        _reraise_control(error)
    if isinstance(error, TeamError):
        code, message = error.code, error.message
    elif error is not None:
        code = "team_workspace_status_check_failed"
        message = f"工作区状态核验失败（{type(error).__name__}）"
    else:
        code, message = "team_workspace_status_unknown", "尚未取得目标工作区的明确状态证据"
    return _availability("unknown", account_id=account_id, reason_code=code, message=message)


def _snapshot_availability(snapshot, workspace_id, manager_account_id):
    if not isinstance(snapshot, dict):
        return None
    workspace = snapshot.get("workspace")
    workspace = workspace if isinstance(workspace, dict) else {}
    returned_id = workspace.get("workspace_id") or workspace.get("id") or snapshot.get("workspace_id")
    if returned_id and str(returned_id) != str(workspace_id):
        return _availability(
            "unknown", account_id=manager_account_id, reason_code="team_workspace_mismatch",
            message="同步证据中的工作区与目标 Team 不一致",
        )
    if not returned_id:
        return None
    checked_at = snapshot.get("checked_at") or snapshot.get("members_checked_at")
    if workspace.get("is_deactivated") is True:
        return _availability(
            "deactivated", account_id=manager_account_id,
            reason_code="team_workspace_deactivated", message="远端已确认工作区停用",
            checked_at=checked_at,
        )
    explicit_active = (
        workspace.get("is_deactivated") is False
        and workspace.get("can_access_with_session") is True
    )
    members_read = (
        snapshot.get("members_complete") is True
        and isinstance(snapshot.get("members"), list)
        and bool(snapshot.get("members_checked_at"))
    )
    if explicit_active or workspace.get("membership_confirmed") is True or members_read:
        return _availability("available", account_id=manager_account_id, checked_at=checked_at)
    return None


def _associated_accounts(context, team, store, account_loader):
    """按已关联成员分页去重，优先使用尚未失效且有身份声明的 AT。"""
    from core.accounts.liveness.protocol.v2 import _reraise_control
    from core.accounts.plans.client import token_claims

    manager_id = int(team["manager_account_id"])
    account_ids, seen = [], {manager_id}
    page, loaded = 1, 0
    while True:
        context.checkpoint()
        result = store.list_members(team["id"], {
            "linked": "linked", "page": page, "page_size": 100, "membership_state": "joined",
        })
        items = result.get("items") or []
        for row in items:
            account_id = row.get("account_id")
            if account_id is None:
                continue
            account_id = int(account_id)
            if account_id > 0 and account_id not in seen:
                seen.add(account_id)
                account_ids.append(account_id)
        loaded += len(items)
        if not items or loaded >= int(result["total"]):
            break
        page += 1

    if account_loader is None:
        from core.storage import accounts
        account_loader = accounts.get_account
    priorities = {}
    for account_id in account_ids:
        context.checkpoint()
        try:
            account = account_loader(account_id) or {}
            claims = token_claims(str(account.get("access_token") or ""))
            priorities[account_id] = not (
                claims.get("token_expired") is False
                and claims.get("user_id") and claims.get("email")
            )
        except gateway.SETTLEMENT_CONTROL_ERRORS:
            raise
        except Exception as error:
            _reraise_control(error)
            # 排序材料读取失败仍允许沿已有工作区认证上下文核验。
            priorities[account_id] = True
    return sorted(account_ids, key=priorities.get)


def _member_availability(value, account_id):
    if not isinstance(value, dict) or value.get("status") not in {
        "available", "deactivated", "unavailable", "unknown",
    }:
        return _availability(
            "unknown", account_id=account_id, reason_code="team_remote_response_invalid",
            message="工作区状态核验响应格式不符",
        )
    status = value["status"]
    code, message = value.get("reason_code"), value.get("message")
    if status == "deactivated":
        code = code or "team_workspace_deactivated"
        message = message or "远端已确认工作区停用"
    elif status == "available":
        code, message = None, None
    else:
        # 成员无法访问仅代表该身份的可见性，不推断工作区删除或停用。
        status = "unknown"
        code = code or "team_workspace_status_unknown"
        message = message or "该成员尚未取得目标工作区的明确状态证据"
    return _availability(
        status, account_id=account_id, reason_code=code, message=message,
        checked_at=value.get("checked_at"),
    )


def check_workspace_availability(context, team, *, adapter, store, snapshot=None, error=None,
                                 account_loader=None):
    """复用同步证据，失败时只用已关联成员的既有认证材料核验工作区。

    调用方负责统一持久化返回值。认证与网络失败保留为 unknown，任何成员对
    精确工作区给出的明确停用证据优先于其他成员的可访问证据。
    """
    context.checkpoint()
    manager_id = int(team["manager_account_id"])
    details = getattr(error, "details", None)
    if (isinstance(error, TeamError) and error.code == "team_workspace_deactivated"
            and isinstance(details, dict)
            and str(details.get("workspace_id") or "") == str(team["workspace_id"])):
        return _availability(
            "deactivated", account_id=details.get("checked_by_account_id") or manager_id,
            reason_code="team_workspace_deactivated", message="远端已确认工作区停用",
            checked_at=details.get("checked_at"),
        )
    observed = _snapshot_availability(snapshot, team["workspace_id"], manager_id)
    if observed is not None and observed["status"] in {"available", "deactivated"}:
        return observed
    unknown = observed or _unknown(error, manager_id)
    try:
        account_ids = _associated_accounts(context, team, store, account_loader)
    except gateway.SETTLEMENT_CONTROL_ERRORS:
        raise
    except Exception as member_error:
        return _unknown(member_error, manager_id)
    available = None
    for account_id in account_ids:
        context.checkpoint()
        try:
            value = adapter.workspace_status(account_id, team["workspace_id"], reuse_only=True)
            context.checkpoint()
            current = _member_availability(value, account_id)
        except gateway.SETTLEMENT_CONTROL_ERRORS:
            raise
        except Exception as member_error:
            current = _unknown(member_error, account_id)
        if current["status"] == "deactivated":
            return current
        if current["status"] == "available":
            available = available or current
        else:
            unknown = current
    return available or unknown
