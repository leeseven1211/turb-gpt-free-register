"""恢复 Team 只读认证，个人协议会话与账号材料保持独立。"""
from __future__ import annotations

import json
import logging
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

from core.teams.errors import TeamError
from core.auth.state_machine import CancellationRequested
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost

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


class TeamAuthenticator:
    """在现有账号锁内恢复认证，不创建子任务，不写个人会话或凭据。"""

    def __init__(self, *, account_loader=None, account_session_loader=None,
                 context_loader=None, login_cache_loader=None, route_factory=None):
        self._account_loader = account_loader
        self._account_session_loader = account_session_loader
        self._context_loader = context_loader
        self._login_cache_loader = login_cache_loader
        self._route_factory = route_factory

    @contextmanager
    def open(self, account_id: int, workspace_id: str | None = None, *, reuse_only: bool = False):
        from core.auth.protocol.session import BrowserSession
        from core.proxy.account_routes import acquire_account_proxy
        from core.storage import accounts

        account_loader = self._account_loader or accounts.get_account
        try:
            account = account_loader(int(account_id))
            if not account:
                raise TeamRemoteError("account_not_found", "目标账号不存在", retryable=False)
            email = str(account.get("email") or "").strip().lower()
            saved = _object(account.get("chatgpt_session"))
            if not saved:
                session_loader = self._account_session_loader or accounts.get_account_chatgpt_session
                saved = _object(session_loader(int(account_id)))
            # 普通账号读模型会剔除 Session；仅使用它补充同一用户的身份依据。
            account = {**account, "user_id": account.get("user_id") or _object(saved.get("user")).get("id")}
            context_loader = self._context_loader or self._load_context
            context = _object(context_loader(int(account_id), workspace_id, email)) if workspace_id else {}
        except (CancellationRequested, OperationCancelled, OperationLeaseLost):
            raise
        except TeamError:
            raise
        except Exception as exception:
            from core.accounts.liveness.protocol.v2 import _reraise_control
            _reraise_control(exception)
            raise TeamRemoteError("team_auth_context_invalid", "账号认证材料读取失败") from None
        route = None
        session = None
        attempts = []
        device_identity = None
        try:
            from core.accounts.device_profile_service import resolve_account_device_identity

            device_identity = resolve_account_device_identity(
                int(account_id), email, target_kernel="protocol", allow_backfill=False,
            )
        except Exception as exc:
            logger.warning("[Team认证] 读取账号设备档案失败，沿用默认会话（type=%s）", type(exc).__name__)
            device_identity = None
        try:
            try:
                route_factory = self._route_factory or acquire_account_proxy
                for route_attempt in range(2):
                    route = route_factory(account_id=int(account_id), email=email, purpose="plan-check-team",
                                          rotation_index=route_attempt)
                    session_kwargs = {"proxy": route.proxy_url, "detect_exit_geo": False}
                    if device_identity is not None:
                        session_kwargs.update(identity=device_identity, preserve_identity=True)
                    session = BrowserSession(**session_kwargs)
                    try:
                        info = self._reuse(session, account, saved, context, attempts=attempts)
                    except TeamRemoteError as error:
                        if not _route_connect_failure(error):
                            raise
                        _close(session)
                        session = None
                        try:
                            route.release("team_auth_connect_failed", fault=True)
                        except Exception:
                            pass
                        route = None
                        if route_attempt == 0:
                            continue
                        raise
                    break
                if info is None:
                    if reuse_only:
                        details = _auth_details(attempts)
                        raise TeamRemoteError(
                            "team_auth_required", "没有可复用的现有会话，工作区状态尚未确认",
                            http_status=details.get("http_status"), details=details,
                        )
                    _close(session)
                    session = None
                    login_kwargs = {"attempts": attempts}
                    if device_identity is not None:
                        login_kwargs["identity"] = device_identity
                    session, info = self._login(account, saved, route.proxy_url, **login_kwargs)
                verify_identity(account, info)
            except (CancellationRequested, OperationCancelled, OperationLeaseLost):
                raise
            except Exception as exception:
                _raise_auth_error(exception, stage="authenticate", attempts=attempts)
            # yield 的下游错误不进入恢复逻辑，防止已发送邀请后再次登录重放。
            yield TeamAuthentication(
                int(account_id), email, str(info["user"]["id"]), str(info["accessToken"]),
                session, workspace_id, info, info.get("_team_accounts_check"),
            )
        finally:
            _close(session)
            if route is not None:
                try:
                    route.release("completed")
                except Exception:
                    pass

    @staticmethod
    def _request(session, path, *, token=None, attempts=None, source=None, auth_stage=None):
        attempts = attempts if attempts is not None else []
        event = {"request_method": "GET", "request_path": path.split("?", 1)[0],
                 **({"source": source} if source else {}),
                 **({"auth_stage": auth_stage} if auth_stage else {})}

        def failure(code, message, *, http_status=None, retryable=True, **diagnostics):
            final = {**event, **diagnostics, "code": code}
            if http_status is not None:
                final.update(http_status=http_status, response_observed=True)
            attempts.append(final)
            return TeamRemoteError(code, message, http_status=http_status, retryable=retryable,
                                   details=_auth_details(attempts, final))

        headers = session.get_chatgpt_headers(referer="https://chatgpt.com/")
        if token:
            headers["authorization"] = "Bearer " + token
        else:
            headers = session.get_nextauth_headers(referer="https://chatgpt.com/")
        try:
            result = session.get("https://chatgpt.com" + path, headers=headers,
                                 allow_redirects=False, timeout=20)
        except (CancellationRequested, OperationCancelled, OperationLeaseLost):
            raise
        except Exception as exception:
            from core.accounts.liveness.protocol.v2 import _reraise_control
            _reraise_control(exception)
            raise failure("team_auth_network_failed", "读取账号会话时网络失败",
                          **request_failure_details(exception, method="GET", path=path)) from None
        status = int(result.status_code)
        if not 200 <= status < 300:
            try:
                rejected = result.json()
            except Exception:
                rejected = {}
            rejected = rejected if isinstance(rejected, dict) else {}
            codes = [rejected.get("code")]
            codes.extend(value.get("code") for value in (rejected.get("error"), rejected.get("detail"))
                         if isinstance(value, dict))
            unusable = next((value for value in codes if isinstance(value, str) and value in _ACCOUNT_UNUSABLE), None)
            remote_code = unusable or next((value for value in codes
                                if isinstance(value, str) and len(value) <= 100
                                and value.isascii() and value.replace("_", "").replace("-", "").isalnum()), None)
            fields = {"remote_code": remote_code} if remote_code else {}
            if remote_code in _ACCOUNT_UNUSABLE:
                raise failure(remote_code, "账号已停用", http_status=status, retryable=False, **fields)
            error = failure("team_auth_required", "账号会话暂无法核验",
                            http_status=status, **fields)
            if status == 401:
                return None
            raise error
        try:
            value = result.json()
        except Exception:
            raise failure("team_auth_response_invalid", "账号会话响应无法解析",
                          http_status=status) from None
        if not isinstance(value, dict):
            raise failure("team_auth_response_invalid", "账号会话响应格式不符", http_status=status)
        attempts.append({**event, "code": "success", "http_status": status, "response_observed": True})
        return value

    def _reuse(self, session, account, saved, context, *, attempts=None):
        from core.accounts.plans.client import normalize_token, token_claims
        from core.accounts.liveness.protocol import v3
        from core.storage.accounts import protocol_sessions

        attempts = attempts if attempts is not None else []
        errors, checked_tokens = [], {}

        def read(path, *, source, stage, token=None):
            try:
                return self._request(session, path, token=token, attempts=attempts,
                                     source=source, auth_stage=stage)
            except TeamRemoteError as error:
                if error.code not in {"team_auth_required", "team_auth_network_failed", "team_auth_response_invalid"}:
                    raise
                if _route_connect_failure(error):
                    raise
                errors.append(error)
                return None

        def probe(candidate, *, source, stage):
            if candidate in checked_tokens:
                return checked_tokens[candidate]
            data = read(_CHECK, token=candidate, source=source, stage=stage)
            if data is not None and not isinstance(data.get("accounts"), dict):
                final = {"source": source, "auth_stage": stage, "request_method": "GET",
                         "request_path": _CHECK, "http_status": 200, "response_observed": True,
                         "code": "team_auth_response_invalid"}
                attempts.append(final)
                errors.append(TeamRemoteError(
                    "team_auth_response_invalid", "账号权限响应格式不符", details=_auth_details(attempts, final),
                ))
                data = None
            checked_tokens[candidate] = data
            return data

        target_saved = _object(context.get("session"))
        candidates = (
            (context.get("access_token"), target_saved, "workspace_context"),
            (account.get("access_token"), saved, "account"),
            (saved.get("accessToken"), saved, "account_session"),
        )
        seen = set()
        for candidate, material, source in candidates:
            candidate = normalize_token(str(candidate or ""))
            if not candidate or candidate in seen:
                continue
            seen.add(candidate)
            claims = token_claims(candidate)
            if claims.get("token_expired") is True or not claims.get("user_id") or not claims.get("email"):
                continue
            # 不借用本地 user/email 给 opaque AT 伪造身份验证。
            info = {"user": {"id": claims["user_id"], "email": claims["email"]},
                    "account": {"id": claims.get("account_id")}, "accessToken": candidate}
            verify_identity(account, info)
            data = probe(candidate, source=source, stage="token_probe")
            if data is None:
                continue
            if material:
                verify_identity(account, {**material, "accessToken": candidate,
                    "account": info["account"]})
                info = {**material, **info}
            return {**info, "_team_accounts_check": data}
        seen_cookies = set()
        for material, source in ((target_saved, "workspace_context"), (saved, "account_session")):
            cookie = str(material.get("sessionToken") or material.get("session_token") or "")
            if not cookie or cookie in seen_cookies:
                continue
            seen_cookies.add(cookie)
            session.session.cookies.set("__Secure-next-auth.session-token", cookie,
                                        domain="chatgpt.com", path="/")
            info = read("/api/auth/session", source=source, stage="cookie_session")
            if info and info.get("accessToken") and token_claims(info["accessToken"]).get("token_expired") is not True:
                verify_identity(account, info)
                data = probe(normalize_token(info["accessToken"]), source=source, stage="cookie_token_probe")
                if data is not None:
                    return {**info, "_team_accounts_check": data}
        # 只读取既有协议 Cookie；失效时不删除或覆盖个人缓存。
        cache_loader = self._login_cache_loader or protocol_sessions.load_session
        cached = cache_loader(int(account["id"]), account["email"])
        if cached:
            v3._restore_cookies(session, cached)
            info = read("/api/auth/session", source="protocol_session", stage="cookie_session")
            if info and info.get("accessToken") and token_claims(info["accessToken"]).get("token_expired") is not True:
                verify_identity(account, info)
                cached_user = str(cached.get("user_id") or "")
                if cached_user and info["user"]["id"] != cached_user:
                    raise TeamRemoteError("account_identity_changed", "已有会话与认证用户不一致")
                data = probe(normalize_token(info["accessToken"]), source="protocol_session", stage="cookie_token_probe")
                if data is not None:
                    return {**info, "_team_accounts_check": data}
        if errors:
            error = next((row for row in reversed(errors) if row.code == "team_auth_network_failed"), None)
            error = error or next((row for row in reversed(errors)
                                   if row.code != "team_auth_required" or row.http_status != 403), None)
            if error is not None:
                error.details.update(_auth_details(attempts, error.details.get("auth_diagnostics")))
                raise error
        return None

    def _login(self, account, saved, proxy, *, attempts=None, identity=None):
        from core.accounts.credentials import get_account_login_credentials
        from core.accounts.liveness.protocol import v3
        from core.auth.email_guard import email_auth_session

        attempts = attempts if attempts is not None else []
        session = None
        stage = "credentials"
        try:
            with email_auth_session(account["email"]):
                if self._account_loader is None:
                    password, secret = get_account_login_credentials(account["email"])
                else:
                    # 注入账号材料的离线恢复不再读取另一数据库里的同名账号；
                    # password 字段属于邮箱服务，不能当成 OpenAI 登录密码。
                    extra = _object(account.get("extra_json"))
                    password = str(
                        extra.get("account_password") or extra.get("login_password")
                        or extra.get("registration_password") or account.get("account_password")
                        or account.get("login_password") or account.get("registration_password") or ""
                    ).strip()
                    secret = str(account.get("totp_secret") or extra.get("totp_pending_secret") or "").strip()
                stage = "preflight"
                preflight_kwargs = {"max_attempts": 1}
                if identity is not None:
                    preflight_kwargs["identity"] = identity
                session, authorize = v3._network_preflight_with_retry(
                    account["email"], proxy, **preflight_kwargs,
                )
                stage = "authenticate"
                # 目标 Team 可能尚未加入：登录沿已有个人/可访问工作区，绝不
                # 把待接受 workspace 当作当前身份，也不调用写缓存的 _success。
                target = {**account, "chatgpt_session": saved}
                info, _methods = v3._authenticate(
                    session, authorize, email=account["email"], target=target,
                    password=password, secret=secret, progress={"methods": [], "attempted": ""},
                )
                if not isinstance(info, dict) or not str(info.get("accessToken") or "").strip():
                    raise TeamRemoteError("team_auth_response_invalid", "账号登录未取得有效会话")
                from core.accounts.plans.client import token_claims
                if token_claims(info["accessToken"]).get("token_expired") is True:
                    raise TeamRemoteError("team_auth_required", "账号登录返回过期会话")
                verify_identity(account, info)
                data = self._request(session, _CHECK, token=str(info["accessToken"]),
                                     attempts=attempts, source="login", auth_stage="login_token_probe")
                if data is None:
                    details = _auth_details(attempts)
                    raise TeamRemoteError("team_auth_required", "登录返回的 AT 尚未通过远端核验",
                                          http_status=details.get("http_status"), details=details)
                if not isinstance(data.get("accounts"), dict):
                    diagnostic = {"source": "login", "auth_stage": "login_token_probe",
                                  "request_method": "GET", "request_path": _CHECK,
                                  "http_status": 200, "response_observed": True,
                                  "code": "team_auth_response_invalid"}
                    attempts.append(diagnostic)
                    raise TeamRemoteError("team_auth_response_invalid", "登录后的账号权限响应格式不符",
                                          http_status=200, details=_auth_details(attempts, diagnostic))
                return session, {**info, "_team_accounts_check": data}
        except (CancellationRequested, OperationCancelled, OperationLeaseLost):
            _close(session)
            raise
        except Exception as exception:
            _close(session)
            _raise_auth_error(exception, stage=stage, attempts=attempts)

    @staticmethod
    def _load_context(account_id: int, workspace_id: str, email: str) -> dict:
        from core.storage.teams import repository
        from core.storage.runtime_config import RuntimeConfigStoreError, decrypt_private_text

        row = repository.find_auth_context(account_id, workspace_id)
        if not row:
            return {}
        try:
            value = json.loads(decrypt_private_text(row["encrypted_context"]))
        except (ValueError, TypeError, KeyError, RuntimeConfigStoreError):
            raise TeamRemoteError("team_auth_context_invalid", "工作区认证材料无法恢复") from None
        if (not isinstance(value, dict) or value.get("account_id") != account_id
                or value.get("workspace_id") != workspace_id
                or str(value.get("email") or "").strip().lower() != email):
            raise TeamRemoteError("account_identity_changed", "工作区认证材料与目标身份不一致")
        return value
