"""仅为 C2A 实际上传准备同一次 Platform OAuth 返回的 AT 与 RT。"""
from __future__ import annotations

import re
from typing import Any

from core.auth.protocol.session_state_steps import _restore_cookies
from core.accounts.liveness.service import run_account_live_check_inline
from core.auth.protocol.session import BrowserSession
from core.integrations.c2a import platform_oauth
from core.operations.runtime import OperationCancelled
from core.operations.diagnostics.catalog import get_reason
from core.operations.task_gateway import OperationLeaseLost
from core.storage.accounts import protocol_sessions


class _AuthenticationContext:
    """保留父任务所有权，把上传前认证与之后的 C2A 写入边界区分开。"""

    def __init__(self, context):
        self._context = context
        self._request_id = None

    def __getattr__(self, name):
        return getattr(self._context, name)

    def remote_request_started(self, action, **kwargs):
        if action == "token_refresh":
            self._request_id = kwargs.get("request_id")
            # 保留认证提交证据，不占用父任务专门保护 C2A 写入的远端回执槽。
            return self._context.report(
                stage="c2a_authenticate", event_type="c2a.authentication.request_started",
                message="C2A 上传前账号认证请求已提交",
                detail={"authentication_action": "token_refresh", "authentication_submission": True,
                        "authentication_request_id": self._request_id},
            )
        return self._context.remote_request_started(action, **kwargs)

    def remote_request_receipt(self, **kwargs):
        if kwargs.get("action") == "token_refresh" or (
            self._request_id and kwargs.get("request_id") == self._request_id
        ):
            outcome = str(kwargs.get("receipt_state") or kwargs.get("outcome") or "unknown")
            detail = kwargs.get("detail") or {}
            detail = detail if isinstance(detail, dict) else {}
            safe_detail = {
                key: detail[key] for key in (
                    "remote_result_confirmed", "local_business_writeback_confirmed", "local_readback_confirmed",
                    "response_observed", "cancelled", "mutation_submitted", "action_dispatched",
                ) if type(detail.get(key)) is bool
            }
            return self._context.report(
                stage="c2a_authenticate", event_type="c2a.authentication.receipt_received",
                message="C2A 上传前账号认证回执已记录",
                detail={"authentication_action": "token_refresh", "authentication_outcome": outcome,
                        "authentication_request_id": self._request_id, **safe_detail},
            )
        return self._context.remote_request_receipt(**kwargs)


def _authentication_error(checked, result) -> platform_oauth.PlatformOAuthError:
    """只保留目录内的原因标识，禁止把原始认证正文带进上传错误。"""
    checked = checked if isinstance(checked, dict) else {}
    result = result if isinstance(result, dict) else {}
    diagnostic = checked.get("diagnostic")
    diagnostic = diagnostic if isinstance(diagnostic, dict) else {}
    primary = diagnostic.get("primary")
    primary = primary if isinstance(primary, dict) else {}
    for candidate in (primary.get("reason_code"), result.get("error_code"), result.get("code"), checked.get("error_code")):
        if not isinstance(candidate, str) or not re.fullmatch(r"[a-z][a-z0-9_.]{0,95}", candidate):
            continue
        reason = get_reason(candidate)
        if reason.specificity not in {"identified", "coarse"} or reason.category == "diagnostics":
            continue
        error = platform_oauth.PlatformOAuthError(
            candidate, f"C2A 上传前账号认证失败：{reason.short_label}，请查看认证阶段原因后重试", "c2a_authenticate",
        )
        error.upstream_cause_code = candidate
        return error
    return platform_oauth.PlatformOAuthError(
        "c2a_authenticate_failed", "C2A 上传前账号认证未完成，请查看认证阶段原因后重试", "c2a_authenticate",
    )


def _restored_session(context, result: dict[str, Any]):
    """Rust 桥没有活 Python 会话时，沿用原线路和已保存的私有会话。"""
    payload = result.get("_protocol_session")
    if not isinstance(payload, dict):
        payload = protocol_sessions.load_session(int(context.account_id), context.email)
    if (
        not isinstance(payload, dict) or not payload.get("cookies")
        or not str(payload.get("device_id") or "").strip()
        or not isinstance(payload.get("browser_profile"), dict)
        or "proxy_used" not in result
    ):
        raise platform_oauth.PlatformOAuthError(
            "c2a_platform_session_unavailable", "C2A 上传缺少可复用的完整认证会话，请重新认证后重试",
        )
    session = BrowserSession(
        proxy=str(result.get("proxy_used") or ""), detect_exit_geo=False,
        identity={"device_id": payload["device_id"], "browser_profile": payload["browser_profile"]},
    )
    try:
        _restore_cookies(session, payload)
    except BaseException:
        session.session.close()
        raise
    return session


def _prepare_attempt(context, *, driver: str | None = None, reuse_session: bool | None = None):
    """每轮独立持有凭据与错误，让网页刷新先完成原有写回和收尾。"""
    credentials = None
    pending_error: BaseException | None = None

    def authenticated(result, session):
        nonlocal credentials, pending_error
        if not isinstance(result, dict) or not result.get("ok"):
            return result
        restored = None
        try:
            context.checkpoint()
            context.report(stage="c2a_authenticate", state="success", message="账号认证会话已就绪")
            context.report(stage="c2a_platform_oauth", state="running", message="正在取得 C2A 上传所需的 Platform 凭据")
            if session is None:
                try:
                    restored = session = _restored_session(context, result)
                except (OperationCancelled, OperationLeaseLost):
                    raise
                except platform_oauth.PlatformOAuthError:
                    raise
                except Exception:
                    raise platform_oauth.PlatformOAuthError(
                        "c2a_platform_session_unavailable", "C2A 上传认证会话无法恢复，请重新认证后重试",
                    ) from None
            info = result.get("session")
            info = info if isinstance(info, dict) else {}
            user, account = info.get("user"), info.get("account")
            user = user if isinstance(user, dict) else {}
            account = account if isinstance(account, dict) else {}
            credentials = platform_oauth.obtain_platform_credentials(
                session, context.email, checkpoint=context.checkpoint,
                target_user_id=str(user.get("id") or ""),
                target_workspace_id=str(account.get("id") or ""),
            )
            context.report(stage="c2a_platform_oauth", state="success", message="C2A 上传所需的 Platform 凭据已取得")
        except (OperationCancelled, OperationLeaseLost, platform_oauth.PlatformOAuthError) as exc:
            # 共享刷新服务先完成网页 AT 写回，不能把上传授权失败改写成网页认证失败。
            pending_error = exc
        except Exception:
            pending_error = platform_oauth.PlatformOAuthError(
                "c2a_platform_request_failed", "C2A 上传的 Platform 凭据准备未完成，请稍后重试",
            )
        finally:
            if restored is not None:
                try:
                    restored.session.close()
                except Exception:
                    pass
        return result

    context.checkpoint()
    context.report(stage="c2a_authenticate", state="running", message="正在复用或刷新账号认证会话")
    checked = run_account_live_check_inline(
        account_id=int(context.account_id), email=context.email, trigger="c2a_platform_upload",
        force_refresh=True, operation_context=_AuthenticationContext(context), on_authenticated=authenticated,
        parent_step_id="c2a_authenticate",
        **({"driver": driver} if driver is not None else {}),
        **({"reuse_session": reuse_session} if reuse_session is not None else {}),
    )
    return checked, credentials, pending_error


def prepare_upload_credentials(context) -> platform_oauth.PlatformCredentials:
    """仅在缓存会话缺少 Platform 登录时，允许上传专属的一次新登录。"""
    driver = None
    for attempt in range(2):
        checked, credentials, pending_error = _prepare_attempt(
            context, driver=driver, reuse_session=False if attempt else None,
        )
        result = checked.get("result") if isinstance(checked, dict) else None
        result = result if isinstance(result, dict) else {}
        actual_driver = result.get("live_check_driver")
        if (
            attempt == 0 and result.get("ok") is True
            and actual_driver in {"protocol", "protocol_v3", "rust"}
            and (result.get("session_reused") is True or result.get("auth_method") == "session_cookie")
            and isinstance(pending_error, platform_oauth.PlatformOAuthError)
            and pending_error.code == "c2a_platform_login_required"
        ):
            # 首轮已完全返回，网页 AT 写回与线路清理均已完成；下一轮固定同一驱动。
            context.checkpoint()
            context.report(
                stage="c2a_authenticate", state="running",
                message="缓存会话无法完成 Platform 授权，正在进行一次独立新登录",
            )
            driver = "protocol" if actual_driver == "protocol_v3" else actual_driver
            continue
        if pending_error is not None:
            raise pending_error
        context.checkpoint()
        if not result.get("ok"):
            raise _authentication_error(checked, result)
        if credentials is None:
            raise platform_oauth.PlatformOAuthError(
                "c2a_platform_session_unavailable", "账号刷新未交付可用认证会话，未向 C2A 上传凭据",
            )
        return credentials
    raise AssertionError("C2A 上传认证轮次未收口")
