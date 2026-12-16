"""Team 认证身份、上下文和脱敏失败证据。"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from core.teams.errors import TeamError

_CHECK = "/backend-api/accounts/check/v4-2023-04-27"
_ACCOUNT_UNUSABLE = {"account_deactivated", "account_deleted", "account_banned"}


def _auth_details(attempts, final=None):
    """只保留认证步骤、远端分类和传输定位，不携带认证材料。"""
    if final is None:
        final = next((row for row in reversed(attempts) if row.get("code") != "success"), {})
    details = {key: final[key] for key in (
        "request_method", "request_path", "failure_kind", "exception_type",
        "response_observed", "http_status", "curl_error_code", "auth_stage", "remote_code",
    ) if key in final}
    if final:
        details["cause_code"] = final.get("remote_code") or final.get("code")
        details["auth_diagnostics"] = dict(final)
    if attempts:
        details["auth_attempts"] = [dict(row) for row in attempts]
    return details


def _route_connect_failure(error):
    details = getattr(error, "details", {})
    return (getattr(error, "code", None) == "team_auth_network_failed"
            and details.get("curl_error_code") in {5, 7, 97}
            and details.get("response_observed") is False
            and details.get("request_method") == "GET"
            and details.get("request_path") in {_CHECK, "/api/auth/session"})


def _route_recovery_failure(error):
    """只读认证无响应的超时在候选材料耗尽后允许再换一条线路。"""
    details = getattr(error, "details", {})
    return _route_connect_failure(error) or (
        getattr(error, "code", None) == "team_auth_network_failed"
        and details.get("curl_error_code") == 28
        and details.get("response_observed") is False
        and details.get("request_method") == "GET"
        and details.get("request_path") in {_CHECK, "/api/auth/session"}
    )


class TeamRemoteError(TeamError):
    """远端阶段可分类、可重跑的失败，不携带认证材料。"""

    def __init__(self, code: str, message: str | None = None, *, retryable: bool = True,
                 http_status: int | None = None, details: dict | None = None):
        super().__init__(code, message, retryable=retryable, details=details)
        self.http_status = http_status


def request_failure_details(exception: Exception, *, method: str, path: str) -> dict:
    """保留请求定位与传输分类，不保存异常正文、请求头或查询参数。"""
    from core.network.at_transport_recovery import network_failure

    diagnostics = network_failure(exception) or {
        "failure_kind": "request_exception", "exception_type": type(exception).__name__,
    }
    return {"request_method": method.upper(), "request_path": path.split("?", 1)[0], **diagnostics}


def _object(value: Any) -> dict:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, TypeError):
            return {}
    return value if isinstance(value, dict) else {}


def verify_identity(account: dict, info: dict) -> None:
    """校验用户身份；个人 workspace 与目标 Team 不要求相等。"""
    from core.accounts.plans.client import token_claims

    user = _object(info.get("user"))
    email = str(account.get("email") or "").strip().lower()
    expected_user = str(account.get("user_id") or _object(account.get("user")).get("id") or "")
    if not email or str(user.get("email") or "").strip().lower() != email:
        raise TeamRemoteError("account_identity_changed", "认证邮箱与目标账号不一致")
    actual_user = str(user.get("id") or "")
    if not actual_user or (expected_user and actual_user != expected_user):
        raise TeamRemoteError("account_identity_changed", "认证用户与目标账号不一致")
    token = str(info.get("accessToken") or "")
    if token:
        claims = token_claims(token)
        if ((claims.get("email") and str(claims["email"]).strip().lower() != email)
                or (claims.get("user_id") and str(claims["user_id"]) != actual_user)):
            raise TeamRemoteError("account_identity_changed", "认证 Token 身份与目标账号不一致")
        current_workspace = str(_object(info.get("account")).get("id") or "")
        if (current_workspace and claims.get("account_id")
                and str(claims["account_id"]) != current_workspace):
            raise TeamRemoteError("account_identity_changed", "认证 Token 与当前工作区不一致")


def _close(session) -> None:
    """清理失败不覆盖原始业务结果或控制信号。"""
    if session is not None:
        try:
            session.session.close()
        except Exception:
            pass


def _raise_auth_error(exception: Exception, *, stage: str, attempts=None) -> None:
    from core.accounts.liveness.protocol.v2 import ProtocolV2AuthError, _reraise_control
    from core.auth.protocol.openai_auth import AccountUnusableError
    from core.operations.error_labels import label_for_code

    _reraise_control(exception)
    if isinstance(exception, TeamError):
        if attempts:
            exception.details["auth_attempts"] = [dict(row) for row in attempts]
        raise exception
    if isinstance(exception, AccountUnusableError):
        code = getattr(exception, "error_code", "")
        code = code if code in {"account_deactivated", "account_deleted", "account_banned"} else "account_deactivated"
        raise TeamRemoteError(code, "账号已停用", retryable=False) from None
    if isinstance(exception, ProtocolV2AuthError):
        code = exception.code
        message = label_for_code("cause_code", code) if isinstance(code, str) and code.isascii() else None
        if message:
            supplied = getattr(exception, "diagnostics", None)
            supplied = supplied if isinstance(supplied, dict) else {}
            diagnostic = {key: supplied[key] for key in (
                "operation", "http_status", "response_observed", "curl_error_code",
                "failure_kind", "exception_type", "remote_code",
            ) if key in supplied}
            from core.network.response_diagnostics import safe_auth_error, safe_response_headers
            for key, normalize in (("auth_error", safe_auth_error), ("response_headers", safe_response_headers)):
                value = normalize(supplied.get(key))
                if value:
                    diagnostic[key] = value
            diagnostic.update(auth_stage=stage, source="login", code=code)
            raise TeamRemoteError(code, message, retryable=exception.retryable,
                                  http_status=diagnostic.get("http_status"),
                                  details=_auth_details(attempts or [], diagnostic)) from None
    from core.network.at_transport_recovery import network_failure
    transport = network_failure(exception)
    if transport:
        diagnostic = {**transport, "auth_stage": stage, "source": "login",
                      "code": "team_auth_network_failed"}
        raise TeamRemoteError("team_auth_network_failed", "账号认证时网络失败",
                              details=_auth_details(attempts or [], diagnostic)) from None
    code, message = {
        "credentials": ("team_auth_context_invalid", "账号登录凭据读取失败"),
        "preflight": ("team_auth_network_failed", "账号登录预检失败"),
    }.get(stage, ("team_auth_required", "账号登录尚未完成"))
    diagnostic = {"auth_stage": stage, "source": "login", "code": code,
                  "exception_type": type(exception).__name__}
    raise TeamRemoteError(code, message, details=_auth_details(attempts or [], diagnostic)) from None


@dataclass
class TeamAuthentication:
    account_id: int
    email: str
    user_id: str
    access_token: str
    session: Any
    workspace_id: str | None
    session_info: dict
    accounts_check: dict | None = None

    def context(self, workspace_id: str) -> dict:
        """仅交付给私有加密仓储，不能进入公开响应或日志。"""
        return {
            "version": 1, "account_id": self.account_id, "email": self.email,
            "user_id": self.user_id, "workspace_id": workspace_id,
            "access_token": self.access_token,
            "session": {key: self.session_info[key] for key in ("user", "account", "sessionToken")
                        if key in self.session_info},
        }
