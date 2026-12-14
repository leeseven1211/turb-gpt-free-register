"""远端替身，保持纯测试行为。"""
from __future__ import annotations

class _Remote:
    """只替代真实远端，持久受理、账号锁及业务写回仍走正式实现。"""

    def __init__(self, accounts):
        self.accounts = accounts
        self.fail_snapshot = False
        self.joined = False
        self.invited = False
        self.invite_accounts = []
        self.accept_accounts = []
        self.invitation_email = "execution-1@example.test"
        self.on_discover = None

    def discover(self, account_id, target_workspace_id=None):
        if self.on_discover is not None:
            callback, self.on_discover = self.on_discover, None
            callback()
        return {"workspaces": [{
            "workspace_id": "workspace-execution", "workspace_type": "team", "name": "执行团队",
            "role": "owner", "can_manage": True,
            "capabilities": {"read_members": True, "read_invitations": True, "invite_members": True},
            "purchased_seats": 3,
        }]}

    def snapshot(self, manager_account_id, workspace_id):
        if self.fail_snapshot:
            from core.teams.remote import TeamRemoteError
            raise TeamRemoteError("team_workspace_unavailable", "测试工作区暂不可见", retryable=True)
        return {
            "workspace": {"id": workspace_id, "name": "执行团队", "role": "owner", "can_manage": True},
            "members": [{"remote_user_id": "owner", "email": "execution-0@example.test",
                         "account_id": self.accounts[0], "role": "owner"}],
            "invitations": ([{"remote_invitation_id": "invite-test", "email": self.invitation_email,
                              "invitation_state": "pending"}] if self.invited else []),
            "members_complete": True, "invitations_complete": True,
            "confirmed_member_count": 1, "pending_invite_count": 0, "purchased_seats": 3,
        }

    def invite(self, manager_account_id, workspace_id, email):
        self.invited = True
        self.invitation_email = email
        self.invite_accounts.append(manager_account_id)
        return {"workspace_id": workspace_id, "remote_invitation_id": "invite-test",
                "invitation_state": "pending", "email": email}

    def accept(self, account_id, workspace_id, invitation):
        self.joined = True
        self.accept_accounts.append(account_id)
        return {"workspace_id": workspace_id, "invitation_state": "accepted"}

    def verify_member(self, account_id, workspace_id):
        return {
            "workspace_id": workspace_id, "joined": self.joined,
            "member": {"remote_user_id": "user-test", "role": "member"},
            "auth_context": {"account_id": account_id, "email": "execution-1@example.test",
                             "user_id": "user-test", "workspace_id": workspace_id},
        }
