"""远端替身，保持纯测试行为。"""
from __future__ import annotations
from datetime import datetime, timezone

class _LeaveRemote:
    def __init__(self):
        self.calls = []
        self.unknown = set()
        self.auth_failed = set()
        self.state_check_failed = set()
        self.already_left = set()

    def leave_workspace(self, account_id, workspace_id, remote_user_id=None, *,
                        on_authenticated=None, before_leave=None):
        from core.teams.remote import TeamRemoteError

        self.calls.append(account_id)
        if account_id in self.auth_failed:
            raise TeamRemoteError("team_auth_network_failed", "认证网络连接失败", details={
                "request_method": "GET", "request_path": "/backend-api/accounts/check/v4-2023-04-27",
                "failure_kind": "transport_error", "curl_error_code": 7,
            })
        if on_authenticated is not None:
            on_authenticated()
        if account_id in self.state_check_failed:
            raise TeamRemoteError("team_remote_network_failed", "成员关系核验网络失败")
        already_left = account_id in self.already_left
        if not already_left and before_leave is not None:
            before_leave()
        if account_id in self.unknown:
            raise TeamRemoteError("team_member_leave_unconfirmed", "退出结果尚未确认", retryable=True)
        return {"account_id": account_id, "workspace_id": workspace_id, "remote_user_id": remote_user_id,
                "verified": True, "already_left": already_left,
                "checked_at": datetime.now(timezone.utc).isoformat()}
