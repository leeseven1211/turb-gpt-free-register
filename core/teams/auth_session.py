"""Team 既有会话复用、只读权限探测与独立登录恢复。"""
from __future__ import annotations

import json

from core.auth.state_machine import CancellationRequested
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost
from core.teams.auth_context import (
    _ACCOUNT_UNUSABLE, _CHECK, TeamRemoteError, _auth_details, _close, _object,
    _raise_auth_error, _route_connect_failure, request_failure_details, verify_identity,
)


class AuthSessionRecovery:
    """认证入口持有材料和线路，本层仅恢复会话并核验远端身份。"""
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
