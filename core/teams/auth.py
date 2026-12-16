"""恢复 Team 只读认证，个人协议会话与账号材料保持独立。"""
from __future__ import annotations

import logging
from contextlib import contextmanager

from core.auth.state_machine import CancellationRequested
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost
from core.teams.errors import TeamError
from core.teams.auth_context import (
    TeamAuthentication as TeamAuthentication,
    TeamRemoteError as TeamRemoteError,
    _auth_details, _close, _object, _raise_auth_error, _route_recovery_failure,
    request_failure_details as request_failure_details,
    verify_identity as verify_identity,
)
from core.teams.auth_session import AuthSessionRecovery

logger = logging.getLogger(__name__)


class TeamAuthenticator(AuthSessionRecovery):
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
                        if not _route_recovery_failure(error):
                            raise
                        _close(session)
                        session = None
                        try:
                            reason = ("team_auth_timeout" if error.details.get("curl_error_code") == 28
                                      else "team_auth_connect_failed")
                            route.release(reason, fault=True)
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
