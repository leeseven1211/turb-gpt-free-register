"""管理母号移除成员的远端边界，单次写入后只读核验。"""
from __future__ import annotations

import time
from urllib.parse import quote

from core.teams.auth import TeamRemoteError
from core.teams.remote import _role


def _email(value):
    return str(value or "").strip().casefold()


def _error(reason, message, *, details=None, http_status=None):
    return TeamRemoteError("team_member_remove_" + reason, message,
                           details=details, http_status=http_status)


def _members(adapter, authentication, workspace_id):
    members, complete, _, checked_at = adapter._pages(authentication, workspace_id, "users")
    identities = [str(row.get("id") or "") for row in members]
    if not complete or not all(identities) or len(identities) != len(set(identities)):
        raise _error("members_incomplete", "成员名单尚未完整读取，无法核验移除目标")
    return members, set(identities), checked_at


def _manager_workspace(adapter, authentication, workspace_id):
    # 认证时缓存的工作区清单不能代替发送前的新鲜权限证据。
    workspace = adapter._workspace(adapter._discover(authentication, workspace_id), workspace_id)
    if workspace.get("is_deactivated") is True:
        raise TeamRemoteError("team_workspace_deactivated", "远端工作区已停用")
    if workspace.get("role") not in {"owner", "admin"} or not workspace.get("membership_confirmed"):
        raise _error("permission_denied", "移出成员需要已确认的 Owner 或 Admin 管理母号")
    user_id = str(authentication.user_id or "")
    if not user_id or workspace.get("remote_account_user_id") != user_id + "__" + workspace_id:
        raise TeamRemoteError("account_identity_changed", "管理母号的工作区身份不一致")
    return workspace


def _target(members, remote_user_id, email):
    matches = [row for row in members if str(row.get("id") or "") == remote_user_id
               or email and _email(row.get("email")) == email]
    if not matches:
        return None
    if (len(matches) != 1 or str(matches[0].get("id") or "") != remote_user_id
            or email and _email(matches[0].get("email")) != email):
        raise _error("target_changed", "远端成员身份或邮箱已变化，请重新同步后选择")
    return matches[0]


def _preflight(adapter, authentication, workspace_id, remote_user_id, email):
    workspace = _manager_workspace(adapter, authentication, workspace_id)
    if remote_user_id == str(authentication.user_id):
        raise _error("manager", "请先更换管理母号，再移出原管理母号")
    members, identities, checked_at = _members(adapter, authentication, workspace_id)
    if str(authentication.user_id) not in identities:
        raise TeamRemoteError("account_identity_changed", "完整成员名单中缺少当前管理母号")
    target = _target(members, remote_user_id, email)
    if target is None:
        return None, identities, checked_at
    target_relation = target.get("account_user_id")
    if target_relation and str(target_relation) != remote_user_id + "__" + workspace_id:
        raise _error("target_changed", "移除目标的工作区关系身份不一致")
    role = _role(target.get("role"))
    if workspace["role"] == "admin" and role != "member":
        raise _error("permission_denied", "Admin 只能移出普通成员，无法移出 Admin 或 Owner")
    if not any(_role(row.get("role")) == "owner"
               and str(row.get("id")) != remote_user_id for row in members):
        raise _error("last_owner", "工作区至少需要保留一位 Owner")
    return target, identities - {remote_user_id}, checked_at


def _uncertain(error=None, *, response_observed=False):
    details = {"action_submitted": True, "action_response_observed": response_observed}
    if error is not None:
        details.update(error.details)
        details["cause_code"] = error.code
    return _error("unconfirmed", "移除请求已发送，远端结果尚未完整确认，请重跑核验",
                  details=details, http_status=getattr(error, "http_status", None))


def _delete(adapter, authentication, workspace_id, remote_user_id):
    path = ("/backend-api/accounts/" + quote(workspace_id, safe="")
            + "/users/" + quote(remote_user_id, safe=""))
    try:
        adapter._request(authentication, path, workspace_id=workspace_id,
                         method="DELETE", allow_empty=True, allow_any_json=True)
    except TeamRemoteError as error:
        if (error.code in {"team_remote_network_failed", "team_remote_response_invalid"}
                or error.http_status is not None and error.http_status >= 500):
            raise _uncertain(error, response_observed=bool(error.details.get("response_observed"))) from None
        details = {**error.details, "cause_code": error.code}
        if error.http_status == 429:
            raise _error("rate_limited", "远端移除成员请求受到限流，请稍后重跑",
                         details=details, http_status=error.http_status) from None
        if error.http_status == 401:
            raise
        if error.http_status == 403:
            raise _error("permission_denied", "管理母号没有移除此成员的权限",
                         details=details, http_status=error.http_status) from None
        raise _error("rejected", "远端拒绝移除成员请求",
                     details=details, http_status=error.http_status) from None


def _readback(adapter, authentication, workspace_id, remote_user_id, email, expected):
    # 远端列表可能短暂返回旧内容；回读只重试 GET，绝不重发 DELETE。
    for delay in (0, 0.5, 1):
        if delay:
            time.sleep(delay)
        try:
            members, identities, checked_at = _members(adapter, authentication, workspace_id)
        except TeamRemoteError as error:
            raise _uncertain(error, response_observed=True) from None
        target_present = remote_user_id in identities or email and any(
            _email(row.get("email")) == email for row in members)
        if not target_present and expected.issubset(identities):
            return len(identities), checked_at
    raise _uncertain(response_observed=True)


def remove_member(adapter, manager_account_id, workspace_id, remote_user_id, *, email=None,
                  on_authenticated=None, before_remove=None):
    """由母号精确移出成员，目标账号停用或缺少本地凭据不影响执行。"""
    workspace_id = str(workspace_id or "").strip()
    remote_user_id = str(remote_user_id or "").strip()
    try:
        manager_account_id = int(manager_account_id)
    except (TypeError, ValueError):
        manager_account_id = 0
    if not workspace_id or not remote_user_id or manager_account_id <= 0:
        raise TeamRemoteError("parameter_invalid", "移除成员的母号、工作区或成员身份无效", retryable=False)
    normalized_email = _email(email)
    with adapter.auth.open(manager_account_id, workspace_id) as authentication:
        if on_authenticated is not None:
            on_authenticated()
        if str(authentication.account_id) != str(manager_account_id):
            raise TeamRemoteError("account_identity_changed", "当前认证账号与管理母号不一致")
        target, remaining, checked_at = _preflight(
            adapter, authentication, workspace_id, remote_user_id, normalized_email)
        result = {"workspace_id": workspace_id, "manager_account_id": manager_account_id,
                  "remote_user_id": remote_user_id, "verified": True,
                  "already_removed": target is None, "checked_at": checked_at,
                  "remaining_count": len(remaining)}
        if target is None:
            return result
        if before_remove is not None:
            before_remove()
        _delete(adapter, authentication, workspace_id, remote_user_id)
        count, checked_at = _readback(
            adapter, authentication, workspace_id, remote_user_id, normalized_email, remaining)
        return {**result, "remaining_count": count, "checked_at": checked_at}
