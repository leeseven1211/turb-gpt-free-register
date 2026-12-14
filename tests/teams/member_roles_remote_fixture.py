"""远端替身，保持纯测试行为。"""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime, timezone

class _RoleRemote:
    """仅替换业务远端，受理、Run、互斥与写回走真实实现。"""

    def __init__(self, members):
        self.members = deepcopy(members)
        self.calls = []
        self.unknown = set()
        self.rejected = set()
        self.after_remote = None

    def change_member_role(self, manager_account_id, workspace_id, remote_user_id, role):
        from core.teams.remote import TeamRemoteError

        self.calls.append(remote_user_id)
        if remote_user_id in self.unknown:
            raise TeamRemoteError("team_role_change_unconfirmed", "远端角色尚未确认", retryable=True)
        if remote_user_id in self.rejected:
            raise TeamRemoteError("team_role_change_too_early", "远端限制三十天内转移角色", retryable=True)
        self.members[remote_user_id]["role"] = role
        if self.after_remote:
            callback, self.after_remote = self.after_remote, None
            callback()
        return {"remote_user_id": remote_user_id, "role": role, "verified": True,
                "checked_at": datetime.now(timezone.utc).isoformat()}
