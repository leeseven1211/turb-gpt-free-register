"""账号 Codex 授权目标；Team 成员事实优先于个人会话及套餐展示标签。"""
from __future__ import annotations

from core.storage import accounts
from core.storage.teams.repository import get_account_memberships


def resolve_workspace_target(account: dict) -> dict:
    """每次执行在账号租约内重新读取归属，避免排队后入组仍沿用个人目标。"""
    from core.codex.workspace_policy import CodexWorkspaceError

    account_id = int(account.get("id") or 0)
    memberships = get_account_memberships([account_id]).get(account_id, [])
    joined = {
        str(row["workspace_id"]): row for row in memberships
        if row.get("membership_state") == "joined" and row.get("workspace_id")
    }
    if len(joined) > 1:
        raise CodexWorkspaceError("codex_workspace_ambiguous", "账号存在多个已确认 Team 归属，目标工作区不唯一")
    if joined:
        workspace_id, row = next(iter(joined.items()))
        return {
            "kind": "team", "workspace_id": workspace_id,
            "team_id": str(row["team_id"]), "name": str(row.get("name") or ""),
        }

    saved = accounts.get_account_chatgpt_session(account_id) or {}
    current = saved.get("account") if isinstance(saved.get("account"), dict) else {}
    workspace_id = str(current.get("id") or "")
    # 历史 Team 会话可能来自已退出的关系，不能替代当前 joined 成员事实。
    return {
        "kind": "personal",
        "workspace_id": workspace_id if current.get("structure") == "personal" else "",
    }
