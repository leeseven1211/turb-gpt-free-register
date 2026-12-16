# -*- coding: utf-8 -*-
"""Codex 授权补跑服务，供账号页和注册任务队列共同使用。"""
import json
import logging
import threading
import time
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

from config.operation_drivers import operation_driver_values, registration_codex_driver
from core import db
from core.codex.retry_log import prepare_retry_log
from core.codex.workspace_policy import CodexWorkspaceError
from core.operations import run_log as task_run_log
from core.operations.diagnostics.adapters import account_setup as setup_diagnostics
from core.accounts.credentials import get_account_totp_secret_candidate
from core.operations.runtime import OperationCancelled, record_account_setup_observation, report_stage
from core.operations import task_gateway as account_task_store
from core.auth.challenge import PasswordSetupNotReadyError, PasswordSetupUnsupportedError, auth_result_for_operation
from core.auth.protocol.openai_auth import AccountUnusableError
from core.auth.browser.auth_context import AuthExecutionContext, execution_context
from core.auth.state_machine import CancellationRequested
from core.operations.task_gateway import OperationLeaseLost
from core.runtime.paths import task_log_root

logger = logging.getLogger('core.codex_retry_service')

_LOG_DIR = task_log_root()
_RETRYING: set[str] = set()
_RETRYING_LOCK = threading.Lock()
_STOP_REQUESTED: set[str] = set()
_RUNNING_THREADS: dict[str, int] = {}
_RESERVED_AT: dict[str, float] = {}
_ACCOUNT_SETUP_DB_LOCK = threading.RLock()
_ACCOUNT_DEACTIVATED_CODES = frozenset({
    "account_deactivated",
    "account_deleted",
    "account_banned",
})
_BROWSER_SETUP_RETRY_LIMIT = 3
_BROWSER_SETUP_TRANSPORT_MARKERS = (
    "err_connection_closed",
    "err_connection_reset",
    "err_tunnel_connection_failed",
    "err_proxy_connection_failed",
    "err_connection_refused",
    "timed out receiving message from renderer",
    "timeout receiving message from renderer",
    "page load timeout",
    "timeout loading page",
    "disconnected: not connected to devtools",
    "chrome-error://",
)
_BROWSER_SETUP_PAGE_STATE_MARKERS = (
    "邮箱提交后未识别到密码、totp 或邮箱验证码分支",
    "staleelementreferenceexception",
    "设置页邮箱重认证后未返回 chatgpt 设置页",
)


def _report_account_setup_event(task_id: int | None, *, return_event_ref: bool = False, **event) -> object | None:
    """旧账号任务和原生 Run 共用阶段上报，零 ID 不再丢弃执行证据。"""
    if task_id:
        return account_task_store.append_event(
            task_id, **event, **({"return_event_ref": True} if return_event_ref else {}),
        )
    return report_stage(
        stage=event["stage"],
        message=event["message"],
        state=event.get("state"),
        level=event.get("level", "INFO"),
        detail=event.get("detail"),
    )


def _resolve_codex_device_identity(email: str) -> dict | None:
    """只读解析账号长期设备档案，供 Codex 协议 2FA 会话复用，失败脱敏回退。"""
    try:
        from core.accounts.device_profile_service import resolve_email_device_identity

        return resolve_email_device_identity(email, allow_backfill=False)
    except Exception as exc:
        logger.warning("[账号补跑][2FA] 读取设备档案失败，沿用默认会话（type=%s）", type(exc).__name__)
        return None


def _account_setup_event_ref(event: object) -> dict | None:
    if isinstance(event, dict):
        if event.get("id") and event.get("run_id"):
            return {"kind": "event", "event_id": str(event["id"]), "run_id": str(event["run_id"])}
        if event.get("event_uuid"):
            return {"kind": "event", "event_uuid": event["event_uuid"]}
    return None


def _pending_twofa_diagnostic(
    task_id: int | None, *, network_event: object, run_id: int | None, twofa_only: bool,
) -> dict:
    reason = "twofa_prior_activation_unconfirmed"
    result_ref = {"kind": "run_result", **({"run_id": str(run_id)} if run_id else {})}
    location = {"step_id": "set_twofa", "stage": "twofa", "operation": "twofa_candidate_check"}
    primary = {
        "kind": "blocked", "category": "account_state", "component": "openai_auth",
        "reason_code": reason, "resolution": "identified", "location": location,
        "evidence": {"source": "structured", "refs": []},
    }
    action = {
        "operation": "mfa_activate", "request_id": None, "submission": "not_submitted",
        "response": "not_applicable", "business_result": "not_applicable", "local_result": "not_attempted",
    }
    historical = {
        "relation": "historical", "task_id": None, "run_id": None, "execution_id": None,
        "reason_code": reason, "resolution": "coarse",
    }
    diagnostic = {"primary": primary, "actions": [action], "related_causes": [historical]}
    if twofa_only:
        diagnostic["last_observed_stage"] = "network"
        if network_ref := _account_setup_event_ref(network_event):
            diagnostic["last_success"] = {"step_id": "network", "stage": "network", "evidence_ref": network_ref}
    observed = record_account_setup_observation(
        task_id=task_id, stage="twofa", message="已检查旧 Authenticator 候选，本次未提交激活", diagnostic=diagnostic,
    )
    evidence = _account_setup_event_ref(observed) or result_ref
    location["evidence_ref"] = evidence
    primary["evidence"]["refs"] = [evidence]
    action["evidence_ref"] = evidence
    historical["evidence_ref"] = evidence
    return diagnostic


def _is_retryable_account_setup_error(exc: BaseException) -> bool:
    """Return whether a fresh browser/route may safely retry account setup."""
    if isinstance(exc, PasswordSetupNotReadyError):
        return True
    try:
        from selenium.common.exceptions import StaleElementReferenceException, TimeoutException

        if isinstance(exc, StaleElementReferenceException):
            return True
        if isinstance(exc, TimeoutException):
            return True
    except Exception:
        pass
    text = f"{type(exc).__name__}: {exc}".lower()
    return any(marker in text for marker in (
        *_BROWSER_SETUP_TRANSPORT_MARKERS,
        *_BROWSER_SETUP_PAGE_STATE_MARKERS,
    ))


def _account_setup_retry_reason(exc: BaseException) -> str:
    """Return a stable, non-secret reason code for a browser retry event."""
    if isinstance(exc, PasswordSetupNotReadyError):
        return PasswordSetupNotReadyError.code
    try:
        from selenium.common.exceptions import StaleElementReferenceException

        if isinstance(exc, StaleElementReferenceException):
            return "stale_element_reference"
    except Exception:
        pass
    text = f"{type(exc).__name__}: {exc}".lower()
    for marker in _BROWSER_SETUP_TRANSPORT_MARKERS:
        if marker in text:
            return marker.replace(" ", "_").replace("://", "_").strip("_")
    for marker in _BROWSER_SETUP_PAGE_STATE_MARKERS:
        if marker in text:
            if marker == "staleelementreferenceexception":
                return "stale_element_reference"
            if marker == "设置页邮箱重认证后未返回 chatgpt 设置页":
                return "settings_reauth_not_returned"
            return "login_challenge_branch_not_detected"
    code = str(getattr(exc, "code", "") or "").strip().lower()
    return code or "browser_transient_error"


def _account_setup_transport_failure(exc: BaseException) -> bool:
    """仅隔离明确的连接故障；渲染器、DevTools 和页面等待失败不代表坏代理。"""
    text = f"{type(exc).__name__}: {exc}".lower()
    return any(marker in text for marker in _BROWSER_SETUP_TRANSPORT_MARKERS
               if marker.startswith(("err_connection_", "err_tunnel_", "err_proxy_")))


def _account_deactivation_code(exc: BaseException) -> str:
    """Return a confirmed dead-account code without classifying generic failures."""
    if isinstance(exc, AccountUnusableError):
        return str(getattr(exc, "error_code", "") or "account_deactivated").strip().lower()
    code = str(
        getattr(exc, "error_code", "") or getattr(exc, "code", "") or ""
    ).strip().lower()
    return code if code in _ACCOUNT_DEACTIVATED_CODES else ""


def _attach_auth_projection(
    result: dict,
    *,
    auth_method: str,
    remote_identity: str = "existing",
) -> dict:
    """Attach the shared safe authentication projection to account operations."""
    if isinstance(result, dict):
        result.setdefault(
            "auth",
            auth_result_for_operation(
                result,
                auth_method=auth_method,
                remote_identity=remote_identity,
            ).as_dict(),
        )
    return result


def _select_password_replay_route(
    account: dict,
    *,
    password_driver: str,
    execution_settings: dict | None,
    force_password_reset: bool,
    task_id: int | None = None,
    execution_fence: dict | None = None,
) -> dict:
    """在账号改密入口选择重放来源，避免严格模式落入 Roxy mutation。"""
    from core.accounts.password_setup.replay import select_replay_context

    mode = str((execution_settings or {}).get("replay_mode") or "auto").strip().lower()
    selection = {
        "mode": mode,
        "status": "compatible",
        "driver": "",
        "snapshot": None,
        "reason": "",
    }
    if not force_password_reset:
        return {
            "password_driver": password_driver,
            "selection": selection,
            "pass_replay_mode": None,
        }
    try:
        from core.storage.accounts.password_recovery import (
            has_manual_password_change_checkpoint,
        )

        checkpoint_lookup = {}
        if isinstance(task_id, int) and task_id > 0:
            checkpoint_lookup["task_id"] = int(task_id)
        if isinstance(execution_fence, dict) and execution_fence.get("run_id"):
            checkpoint_lookup["operation_run_id"] = int(execution_fence["run_id"])
        if isinstance(execution_fence, dict) and execution_fence.get("execution_id"):
            checkpoint_lookup["operation_execution_id"] = str(execution_fence["execution_id"])
        has_checkpoint = has_manual_password_change_checkpoint(
            int(account.get("id") or 0),
            str(account.get("email") or ""),
            **checkpoint_lookup,
        )
    except Exception:
        return {
            "password_driver": "protocol",
            "selection": {
                **selection,
                "status": "deferred",
                "reason": "manual_password_change_checkpoint_read_failed",
            },
            "pass_replay_mode": mode if mode in {"strict", "compatible"} else None,
        }
    if has_checkpoint:
        return {
            "password_driver": "protocol",
            "selection": {
                **selection,
                "status": "deferred",
                "reason": "manual_password_change_checkpoint_present",
            },
            "pass_replay_mode": mode if mode in {"strict", "compatible"} else None,
        }
    if mode == "strict":
        # reset.py 需要先恢复 durable checkpoint，再在其内部拒绝缺失的
        # 注册快照；入口不能提前返回而跳过已完成改密的只读收尾。
        return {
            "password_driver": "protocol",
            "selection": {**selection, "status": "deferred"},
            "pass_replay_mode": "strict",
        }
    if mode == "compatible":
        return {
            "password_driver": password_driver,
            "selection": selection,
            "pass_replay_mode": "compatible" if password_driver == "protocol" else None,
        }
    try:
        selection = select_replay_context(account, mode="auto")
    except Exception:
        return {
            "password_driver": "protocol",
            "selection": {**selection, "status": "deferred", "reason": "registration_snapshot_read_failed"},
            "pass_replay_mode": None,
        }
    effective_driver = password_driver
    if selection.get("status") == "source_bound":
        # 受管改密必须先进入协议 reset 入口，由 reset.py 再按快照选择
        # 对应的源内核；这里不把 source driver 暴露成旧配置值。
        effective_driver = "protocol"
    elif selection.get("reason") == "registration_snapshot_read_failed":
        # 快照读取失败不能静默退回 Roxy；让 reset.py 保持协议入口并
        # 按其现有 auto 逻辑分类，避免跨 Run 误发浏览器 mutation。
        effective_driver = "protocol"
    return {
        "password_driver": effective_driver,
        "selection": selection,
        "pass_replay_mode": None,
    }


class CodexRetryStopped(RuntimeError):
    """用户手动停止 Codex 补跑。"""

    __module__ = "core.codex_retry_service"


def _totp_setup_pending(account: dict) -> bool:
    raw_extra = account.get("extra_json") or {}
    if isinstance(raw_extra, str):
        try:
            raw_extra = json.loads(raw_extra)
        except (TypeError, ValueError, json.JSONDecodeError):
            raw_extra = {}
    return bool(raw_extra.get("totp_setup_pending")) if isinstance(raw_extra, dict) else False


def _account_login_password(account: dict | None) -> str:
    """读取账号当前密码；旧账号兼容历史字段。"""
    raw_extra = (account or {}).get("extra_json") or {}
    if isinstance(raw_extra, str):
        try:
            raw_extra = json.loads(raw_extra)
        except (TypeError, ValueError, json.JSONDecodeError):
            raw_extra = {}
    if not isinstance(raw_extra, dict):
        return ""
    return str(
        raw_extra.get("account_password")
        or raw_extra.get("login_password")
        or raw_extra.get("registration_password")
        or ""
    ).strip()


def _persist_account_deactivated(email: str, exc: BaseException) -> bool:
    """Persist a confirmed unusable result without touching saved credentials."""
    code = _account_deactivation_code(exc) or "account_deactivated"
    try:
        account = db.get_account_by_email(email) or {}
        account_id = int(account.get("id") or 0)
        if not account_id:
            return False
        return bool(db.mark_account_deactivated(
            account_id,
            reason=code,
            source="account_setup",
        ))
    except Exception:
        logger.exception("写回废号账号状态失败：email=%s", email)
        return False


def _persist_account_deactivated_result(
    email: str,
    result: dict,
    *,
    source: str,
) -> bool:
    """Persist a deactivated result returned by an account-operation driver."""
    try:
        account = db.get_account_by_email(email) or {}
        account_id = int(account.get("id") or 0)
        if not account_id:
            return False
        reason = str(result.get("error_code") or result.get("error") or "").strip()
        if not reason and str(result.get("status") or "").lower() == "deactivated":
            reason = "account_deactivated"
        if not reason:
            reason = str(result.get("message") or "account_deactivated").strip()
        reason = reason[:500]
        return bool(db.mark_account_deactivated(account_id, reason=reason, source=source))
    except Exception:
        logger.exception("写回废号账号状态失败：email=%s source=%s", email, source)
        return False


def _should_browser_fallback_after_protocol_error(exc: BaseException) -> bool:
    """Avoid repeating browser OTP when the shared mailbox path already failed."""
    text = f"{type(exc).__name__}: {exc}".lower()
    mailbox_markers = (
        "forwardimaperror",
        "icloudhmeerror",
        "emailbutler",
        "email_butler",
        "imap",
        "mailbox",
        "尚未收到新的 openai 验证码",
        "等待新的邮箱验证码超时",
        "等待邮箱验证码超时",
    )
    return not any(marker in text for marker in mailbox_markers)


def _run_protocol_direct_twofa(
    email: str,
    account: dict,
    account_route,
    task_id: int | None,
    *,
    protocol_reauth_enabled: bool = True,
    route_recover=None,
    on_route_failure=None,
) -> dict:
    """Use the Protocol-first path to enable 2FA without opening Roxy when possible.

    ``BrowserSession`` here is the existing curl/cffi protocol client, not a
    visible browser.  Missing/stale AT enters protocol email reauthentication;
    the caller decides whether a protocol failure may continue into the
    browser fallback.
    """
    if (get_account_totp_secret_candidate(account)
            and (_totp_setup_pending(account) or not str(account.get("totp_secret") or "").strip())):
        from core.accounts.password_setup.route_recovery import AccountActionRouteError, AccountActionRouteFailure

        raise AccountActionRouteError(
            AccountActionRouteFailure("mfa_activate", "POST", request_unknown=True),
            code="account_action_request_unknown",
        )
    existing_secret = str(account.get("totp_secret") or "").strip()
    if existing_secret and not _totp_setup_pending(account):
        _report_account_setup_event(
            task_id,
            stage="twofa",
            message="账号已有 Authenticator 2FA，跳过重复设置",
            detail={
                "driver": "protocol",
                "auth_source": "existing_at",
                "browser_opened": False,
            },
            state="skipped",
        )
        return {
            "status": "success",
            "ok": True,
            "message": "账号已有 Authenticator 2FA，无需重复设置",
            "twofa_driver": "protocol",
            "auth_source": "existing_at",
            "browser_opened": False,
        }

    access_token = str(account.get("access_token") or "").strip()
    _report_account_setup_event(
        task_id,
        stage="twofa",
        message=(
            "账号已有 access_token，先使用协议开通 Authenticator 2FA"
            if access_token
            else "账号没有可复用 access_token，先通过协议重认证获取新 AT"
        ),
        detail={
            "driver": "protocol",
            "auth_source": "existing_at" if access_token else "protocol_reauth",
            "browser_opened": False,
            "protocol_reauth_enabled": bool(protocol_reauth_enabled),
        },
        state="running",
    )
    state = {"secret": ""}

    def _checkpoint(secret: str) -> None:
        normalized = str(secret or "").strip()
        if not normalized:
            raise RuntimeError("Authenticator key 检查点为空")
        with _ACCOUNT_SETUP_DB_LOCK:
            if not db.update_account_totp_secret(email, normalized, setup_pending=True):
                raise RuntimeError("Authenticator key 写入账号检查点失败")
        state["secret"] = normalized

    from core.accounts.export import TwofaEnrollmentAuthRequired, setup_2fa, setup_2fa_protocol
    from core.auth.protocol.session import BrowserSession

    device_identity = _resolve_codex_device_identity(email)
    session_kwargs = {"proxy": str(getattr(account_route, "proxy_url", "") or "")}
    if device_identity is not None:
        session_kwargs.update(identity=device_identity, preserve_identity=True)
    protocol_session = BrowserSession(**session_kwargs)
    raw_session = protocol_session
    if callable(route_recover):
        from core.accounts.password_setup.route_recovery import AccountActionSession
        from core.operations.runtime import check_cancelled

        def check_protocol_stop():
            check_cancelled()
            check_stop_requested(email)

        protocol_session = AccountActionSession(
            protocol_session, recover=route_recover, check=check_protocol_stop,
            observe=on_route_failure, signal_control=True,
        )
    auth_source_used = "existing_at" if access_token else "protocol_reauth"

    def _protocol_reauth() -> str:
        if not protocol_reauth_enabled:
            raise RuntimeError("协议 2FA 需要近期认证，但已关闭协议重认证")
        _report_account_setup_event(
            task_id,
            stage="twofa",
            message="协议 2FA 需要近期认证，转为协议邮箱重认证获取新 AT",
            detail={
                "driver": "protocol",
                "auth_source": "protocol_reauth",
                "browser_opened": False,
            },
            state="running",
        )

        def _save_refreshed_token(new_token: str) -> None:
            normalized = str(new_token or "").strip()
            if not normalized:
                raise RuntimeError("协议重认证未返回新的 access_token")
            if not db.update_account_session(email, normalized):
                raise RuntimeError("协议重认证取得新 AT，但写回账号失败")
            _report_account_setup_event(
                task_id,
                stage="token",
                message="协议邮箱重认证取得的新 AT 已写回账号",
                detail={"saved": True, "source": "protocol_reauth"},
                state="success",
            )

        nonlocal auth_source_used
        secret = setup_2fa(
            protocol_session,
            email,
            on_secret=_checkpoint,
            on_access_token=_save_refreshed_token,
        )
        auth_source_used = "protocol_reauth"
        return secret

    from core.accounts.password_setup.route_recovery import AccountActionControlHalt, AccountActionRouteHalt

    try:
        if access_token:
            try:
                secret = setup_2fa_protocol(
                    protocol_session,
                    access_token,
                    on_secret=_checkpoint,
                )
            except AccountUnusableError:
                raise
            except TwofaEnrollmentAuthRequired:
                secret = _protocol_reauth()
        else:
            secret = _protocol_reauth()
    except AccountActionRouteHalt as halted:
        raise halted.error from None
    except AccountActionControlHalt as halted:
        raise halted.reason
    except (CodexRetryStopped, OperationCancelled, CancellationRequested, OperationLeaseLost):
        raise
    except Exception as exc:
        from core.accounts.password_setup.route_recovery import AccountActionRouteError, AccountActionRouteFailure

        # 远端明确停用属于已确认账号事实，不能被已保存的候选密钥降为未知回执。
        if _account_deactivation_code(exc):
            raise
        receipt = getattr(protocol_session, "last_mfa_2xx", None)
        if state["secret"] or isinstance(receipt, AccountActionRouteFailure):
            # enroll 已返回但正文未能消费，或原密钥已保存却没有激活完成回执，
            # 都不能重新 enrollment 或用远端 enabled 冒充候选密钥匹配。
            failure = (
                receipt if isinstance(receipt, AccountActionRouteFailure)
                else AccountActionRouteFailure(
                    "mfa_activate", "POST", http_status=getattr(exc, "status_code", None), request_unknown=True,
                )
            )
            raise AccountActionRouteError(failure, code="account_action_request_unknown") from exc
        raise
    finally:
        close = getattr(raw_session, "close", None)
        if callable(close):
            try:
                close()
            except Exception:
                logger.warning("[账号配置] 关闭协议 2FA 会话失败，保留当前动作结果")
    if not state["secret"]:
        _checkpoint(secret)
    with _ACCOUNT_SETUP_DB_LOCK:
        if not db.update_account_totp_secret(email, state["secret"], setup_pending=False):
            error = RuntimeError("Authenticator 完成状态写入账号失败")
            error.setup_diagnostic = setup_diagnostics.twofa_writeback_failure(error, protocol=True)
            raise error
        if not db.update_account_twofa_status(email, "success", "Authenticator 2FA 已启用"):
            error = RuntimeError("Authenticator 结果状态写入账号失败")
            error.setup_diagnostic = setup_diagnostics.twofa_writeback_failure(error, protocol=True)
            raise error
    check_stop_requested(email)
    _report_account_setup_event(
        task_id,
        stage="twofa_result",
        message="协议已启用 Authenticator 2FA，未打开浏览器",
        detail={
            "enabled": True,
            "driver": "protocol",
            "auth_source": auth_source_used,
            "browser_opened": False,
        },
        state="success",
    )
    return {
        "status": "success",
        "ok": True,
        "message": "Authenticator 2FA 已通过协议启用",
        "twofa_driver": "protocol",
        "auth_source": auth_source_used,
        "browser_opened": False,
    }


def _run_retry_plan_check(
    email: str,
    account: dict,
    account_route,
    task_id: int | None,
    *,
    trigger: str,
    config_snapshot: dict | None = None,
) -> dict | None:
    """补跑前同步补查套餐；失败只记事件，不阻断后续账号动作。"""
    if str(account.get("plan_check_status") or "").lower() == "success":
        _report_account_setup_event(
            task_id,
            stage="plan_check",
            message="账号已有成功套餐记录，跳过重复查询",
            state="skipped",
        )
        return {"status": "success", "ok": True, "message": "账号已有成功套餐记录"}
    token = str(account.get("access_token") or "").strip()
    if not token:
        _report_account_setup_event(
            task_id,
            stage="plan_check",
            message="账号缺少 access_token，暂时无法补查套餐",
            level="WARNING",
            state="skipped",
        )
        return None
    _report_account_setup_event(
        task_id,
        stage="plan_check",
        message="账号缺少成功套餐记录，开始补查套餐",
        state="running",
    )
    try:
        from core.accounts.plans.service import check_registration_account_plan

        result = check_registration_account_plan(
            account_id=int(account.get("id") or 0),
            email=email,
            access_token=token,
            proxy=(getattr(account_route, "proxy_url", None) if account_route is not None else None),
            trigger=str(trigger or "retry_plan_check"),
            **({"config_snapshot": config_snapshot} if config_snapshot is not None else {}),
        )
        if str(result.get("status") or "").lower() == "deactivated":
            result["account_status_persisted"] = _persist_account_deactivated_result(
                email,
                result,
                source="plan_check",
            )
        if result.get("ok"):
            _report_account_setup_event(
                task_id,
                stage="plan_check_result",
                message="套餐查询完成",
                detail={
                    "current_plan_type": result.get("current_plan_type"),
                    "plus_trial_eligible": bool(result.get("plus_trial_eligible")),
                    "plus_discount_eligible": bool(result.get("plus_discount_eligible")),
                    "plus_promo_kind": result.get("plus_promo_kind"),
                },
                state="success",
            )
        else:
            _report_account_setup_event(
                task_id,
                stage="plan_check_result",
                message="套餐查询失败，继续执行其它补跑步骤",
                level="WARNING",
                detail={"error": result.get("error")},
                state="failed",
            )
        return result
    except Exception as exc:
        deactivation_code = _account_deactivation_code(exc)
        if deactivation_code:
            result = {
                "ok": False,
                "status": "deactivated",
                "checked_at": datetime.now().isoformat(timespec="seconds"),
                "error": deactivation_code,
            }
            result["account_status_persisted"] = _persist_account_deactivated_result(
                email,
                result,
                source="plan_check",
            )
            _report_account_setup_event(
                task_id,
                stage="plan_check_result",
                message="套餐查询确认账号已废号，已停止后续配置",
                level="ERROR",
                detail={
                    "status": "deactivated",
                    "reason": deactivation_code,
                    "persisted": result["account_status_persisted"],
                },
                state="failed",
            )
            return result
        _report_account_setup_event(
            task_id,
            stage="plan_check_result",
            message="套餐查询异常，继续执行其它补跑步骤",
            level="WARNING",
            detail={"error": f"{type(exc).__name__}: {str(exc)[:180]}"},
            state="failed",
        )
        logger.warning("[补跑][套餐] %s 补查异常：%s: %s", email, type(exc).__name__, str(exc)[:180])
        return None


def _thread_alive(thread_id: int | None) -> bool:
    if not thread_id:
        return False
    try:
        tid = int(thread_id)
    except Exception:
        return False
    return any(getattr(t, "ident", None) == tid and t.is_alive() for t in threading.enumerate())


def _clear_state_locked(key: str) -> None:
    _RETRYING.discard(key)
    _RUNNING_THREADS.pop(key, None)
    _RESERVED_AT.pop(key, None)


def log_path(email: str) -> Path:
    safe = email.replace("/", "_").replace("\\", "_").replace(":", "_")
    return _LOG_DIR / f"codex-retry-{safe}.log"


def reserve(email: str) -> bool:
    """进程内防止同一账号被重复补跑。"""
    key = (email or "").strip().lower()
    if not key:
        return False
    with _RETRYING_LOCK:
        if key in _RETRYING:
            thread_id = _RUNNING_THREADS.get(key)
            alive = _thread_alive(thread_id)
            age = time.time() - float(_RESERVED_AT.get(key) or 0)
            stop_req = key in _STOP_REQUESTED
            try:
                acc = db.get_account_by_email(email)
                status = str((acc or {}).get("codex_status") or "").lower()
            except Exception:
                status = ""
            # 修复“实际已停止/线程已结束，但进程内占位未释放”导致无法再次补跑。
            # 用户点停止后，部分浏览器/短信等待步骤可能不会立刻退出，UI 已是 stopped 但进程占位仍在。
            # 这种场景允许清理占位后重新补跑；旧线程仍保留 stop_requested，会在检查点退出。
            terminal_status = status in {"stopped", "failed", "success", "deactivated", "skipped", "cancelled"}
            if ((not alive) and (status != "retrying" or age > 15 * 60)) or (terminal_status and (stop_req or age > 30)):
                logger.warning(
                    "[Codex 补跑] 清理脏占位：email=%s status=%s thread_id=%s alive=%s stop_requested=%s age=%.1fs",
                    email, status or "-", thread_id or "-", alive, stop_req, age,
                )
                _clear_state_locked(key)
            else:
                return False
        _STOP_REQUESTED.discard(key)
        _RUNNING_THREADS.pop(key, None)
        _RETRYING.add(key)
        _RESERVED_AT[key] = time.time()
        return True


def release(email: str) -> None:
    key = (email or "").strip().lower()
    with _RETRYING_LOCK:
        _clear_state_locked(key)


def is_retrying(email: str) -> bool:
    with _RETRYING_LOCK:
        return (email or "").strip().lower() in _RETRYING


def is_stop_requested(email: str) -> bool:
    with _RETRYING_LOCK:
        return (email or "").strip().lower() in _STOP_REQUESTED


def check_stop_requested(email: str) -> None:
    if is_stop_requested(email):
        raise CodexRetryStopped("用户手动停止 Codex 补跑")


def _auth_execution_context(email: str) -> AuthExecutionContext:
    """Inject this service's stop signal into shared browser capabilities."""
    return AuthExecutionContext(
        cancellation=lambda: is_stop_requested(email),
        cancellation_error=lambda: CodexRetryStopped("用户手动停止 Codex 补跑"),
    )


def _build_roxy_twofa_setup(
    email: str,
    task_id: int,
    *,
    proxy: str | None = None,
    access_token: str | None = None,
    twofa_driver: str | None = None,
    browser_fallback_enabled: bool = True,
    force_reconfigure: bool = False,
):
    """为缺少 TOTP 的补跑构造一次性 2FA 前置步骤。"""
    state = {"secret": ""}

    def _setup(driver) -> bool:
        current = db.get_account_by_email(email) or {}
        active_secret = str(current.get("totp_secret") or "").strip()
        existing_secret = get_account_totp_secret_candidate(current) or state["secret"]
        setup_pending = _totp_setup_pending(current)
        if active_secret and not setup_pending and not force_reconfigure:
            state["secret"] = existing_secret
            _report_account_setup_event(
                task_id,
                stage="twofa",
                message="账号已有 Authenticator 2FA，跳过重复设置",
                state="skipped",
            )
            logger.info("[Codex 补跑][2FA] 本地已存在 Authenticator key，跳过重复设置：%s", email)
            return False

        check_stop_requested(email)
        _report_account_setup_event(
            task_id,
            stage="twofa",
            message="账号未设置 2FA，开始启用 Authenticator",
            state="running",
        )
        logger.info("[Codex 补跑][2FA] 账号缺少 Authenticator key，开始前置设置：%s", email)

        def _checkpoint(secret: str) -> None:
            normalized = str(secret or "").strip()
            if not normalized:
                raise RuntimeError("Authenticator key 写入账号检查点失败")
            with _ACCOUNT_SETUP_DB_LOCK:
                checkpoint_ok = (
                    db.stage_account_totp_secret(email, normalized)
                    if force_reconfigure
                    else db.update_account_totp_secret(email, normalized, setup_pending=True)
                )
                if not checkpoint_ok:
                    raise RuntimeError("Authenticator key 写入账号检查点失败")
            state["secret"] = normalized
            logger.info("[Codex 补跑][2FA] Authenticator key 已在激活前写入账号检查点")

        def _mark_remote_disabled() -> None:
            with _ACCOUNT_SETUP_DB_LOCK:
                if not db.mark_account_totp_disabled_for_rotation(email):
                    raise RuntimeError("旧 Authenticator 已关闭，但本地状态写回失败")
            _report_account_setup_event(
                task_id,
                stage="twofa",
                message="已确认远端旧 Authenticator 关闭，等待新密钥启用",
                detail={"rotation": "disabled", "old_secret_preserved": True},
                state="running",
            )

        selected_twofa_driver = None
        try:
            from config import twofa as twofa_cfg

            selected_twofa_driver = twofa_cfg.get_twofa_driver(twofa_driver) if twofa_driver else twofa_cfg.get_twofa_driver()
            if (selected_twofa_driver == "protocol" and browser_fallback_enabled and existing_secret
                    and (not active_secret or setup_pending) and not force_reconfigure):
                # 激活回执失败时远端可能已经启用；先核验开关，避免重新 enroll 覆盖恢复密钥。
                selected_twofa_driver = "browser"
                logger.info("[账号补跑][2FA] 已有待确认密钥，先通过安全设置核验远端 Authenticator 状态")
            if selected_twofa_driver == "protocol":
                # Roxy 负责登录和拿到本次新鲜 session；enroll/activate 直接走协议，
                # 若 OpenAI 要求 recent_auth，则复用当前已登录浏览器完成邮箱重认证，
                # 不能让整个账号配置任务直接失败。
                from core.auth.browser.selenium_auth import fetch_chatgpt_session as _fetch_chatgpt_session
                from core.auth.protocol.session import BrowserSession

                # 补密码可能触发设置页邮箱重认证，重认证后旧的 ChatGPT AT
                # 可能已经被 OpenAI 作废。这里必须在密码步骤结束后重新从
                # 当前浏览器登录态取一次 Token，不能复用进入设置页前的 AT。
                fresh_access_token = ""
                refreshed_session = None
                try:
                    with execution_context(_auth_execution_context(email)):
                        refreshed_session = _fetch_chatgpt_session(
                            driver,
                            timeout=60,
                            auto_jump_wait=5,
                        )
                    fresh_access_token = str((refreshed_session or {}).get("accessToken") or "").strip()
                    if fresh_access_token and fresh_access_token != str(access_token or "").strip():
                        expires_at = str((refreshed_session or {}).get("expires") or "") or None
                        session_kwargs = {"expires_at": expires_at}
                        if isinstance(refreshed_session, dict):
                            session_kwargs["chatgpt_session"] = refreshed_session
                        if not db.update_account_session(email, fresh_access_token, **session_kwargs):
                            logger.warning("[账号补跑][2FA] 已取得重认证后的 AT，但写回账号失败，继续使用当前会话")
                except Exception as exc:
                    logger.warning(
                        "[账号补跑][2FA] 重认证后刷新 AT 失败，将尝试使用已有 AT：%s: %s",
                        type(exc).__name__, str(exc)[:160],
                    )
                    fresh_access_token = str(access_token or "").strip()
                if not fresh_access_token:
                    raise RuntimeError("协议开通 2FA 未拿到新鲜 accessToken")
                reauth_identity = _resolve_codex_device_identity(email)
                reauth_kwargs = {"proxy": proxy}
                if reauth_identity is not None:
                    reauth_kwargs.update(identity=reauth_identity, preserve_identity=True)
                protocol_session = BrowserSession(**reauth_kwargs)
                if browser_fallback_enabled:
                    from core.auth.browser.selenium_auth import setup_protocol_2fa_with_browser_fallback

                    with execution_context(_auth_execution_context(email)):
                        secret, fallback_used = setup_protocol_2fa_with_browser_fallback(
                            driver,
                            email,
                            protocol_session,
                            fresh_access_token,
                            on_secret=_checkpoint,
                            existing_secret=existing_secret or None,
                        )
                else:
                    from core.accounts.export import setup_2fa_protocol

                    secret = setup_2fa_protocol(
                        protocol_session,
                        fresh_access_token,
                        on_secret=_checkpoint,
                    )
                    fallback_used = False
                logger.info(
                    "[账号补跑][2FA] 已开通 Authenticator：%s driver=%s",
                    email,
                    "browser_fallback" if fallback_used else "protocol",
                )
            else:
                from core.auth.browser.selenium_auth import setup_roxy_2fa

                setup_kwargs = {
                    "on_secret": _checkpoint,
                    "existing_secret": existing_secret or None,
                }
                if force_reconfigure:
                    setup_kwargs["force_reconfigure"] = True
                    setup_kwargs["on_disabled"] = _mark_remote_disabled
                with execution_context(_auth_execution_context(email)):
                    secret = setup_roxy_2fa(driver, email, **setup_kwargs)
                logger.info("[账号补跑][2FA] 使用 browser 安全设置页开通 Authenticator：%s", email)
            if not state["secret"]:
                _checkpoint(secret)
            with _ACCOUNT_SETUP_DB_LOCK:
                if not db.update_account_totp_secret(email, state["secret"], setup_pending=False):
                    error = RuntimeError("Authenticator 完成状态写入账号失败")
                    error.setup_diagnostic = setup_diagnostics.twofa_writeback_failure(
                        error, protocol=selected_twofa_driver == "protocol",
                    )
                    raise error
                if not db.update_account_twofa_status(email, "success", "Authenticator 2FA 已启用"):
                    error = RuntimeError("Authenticator 结果状态写入账号失败")
                    error.setup_diagnostic = setup_diagnostics.twofa_writeback_failure(
                        error, protocol=selected_twofa_driver == "protocol",
                    )
                    raise error
            check_stop_requested(email)
            _report_account_setup_event(
                task_id,
                stage="twofa_result",
                message="Authenticator 2FA 已启用",
                detail={"enabled": True},
                state="success",
            )
            logger.info("[Codex 补跑][2FA] Authenticator 2FA 已启用：%s", email)
            return True
        except CodexRetryStopped:
            raise
        except AccountUnusableError:
            raise
        except Exception as exc:
            with _ACCOUNT_SETUP_DB_LOCK:
                if force_reconfigure:
                    db.clear_account_totp_pending(email)
                db.update_account_twofa_status(
                    email,
                    "failed",
                    f"{type(exc).__name__}: {str(exc)[:220]}",
                )
            _report_account_setup_event(
                task_id,
                stage="twofa_result",
                message="Authenticator 2FA 设置失败，已停止后续账号流程",
                level="ERROR",
                detail={"enabled": False, "error": f"{type(exc).__name__}: {str(exc)[:220]}"},
                state="failed",
            )
            wrapped = RuntimeError(
                f"2FA 设置失败，已停止进入 Codex OAuth：{type(exc).__name__}: {str(exc)[:180]}"
            )
            wrapped.setup_diagnostic = setup_diagnostics.twofa_exception(exc, protocol=selected_twofa_driver == "protocol")
            raise wrapped from exc

    return _setup


def _build_roxy_account_setup(
    email: str,
    task_id: int,
    *,
    proxy: str | None = None,
    include_password: bool = True,
    include_twofa: bool = True,
    twofa_driver: str | None = None,
    browser_fallback_enabled: bool = True,
    force_twofa_change: bool = False,
    force_password_reset: bool = False,
    step_results: dict | None = None,
    password_reset_confirmed=None,
):
    """按步骤补账号密码/Authenticator 2FA；默认保持旧的组合行为。"""

    outcomes = step_results if step_results is not None else {}

    def record(step: str, *, ok: bool, status: str, message: str, exception=None, **detail) -> None:
        outcome = {"ok": ok, "status": status, "message": message, **detail}
        if exception is not None:
            outcome["diagnostic"] = (
                setup_diagnostics.twofa_exception(exception, protocol=False) if step == "twofa"
                else setup_diagnostics.step_diagnostic(step, outcome, exc=exception)
            )
        outcomes[step] = outcome

    def _setup(driver, session_info: dict | None = None) -> bool:
        account = db.get_account_by_email(email) or {}
        fresh_access_token = str((session_info or {}).get("accessToken") or "").strip()
        if fresh_access_token:
            session_kwargs = {
                "expires_at": str((session_info or {}).get("expires") or "") or None,
            }
            if isinstance(session_info, dict):
                session_kwargs["chatgpt_session"] = session_info
            if not db.update_account_session(
                email,
                fresh_access_token,
                **session_kwargs,
            ):
                raise RuntimeError("重新登录已取得 ChatGPT Token，但写回账号失败")
            _report_account_setup_event(
                task_id,
                stage="token",
                message="重新登录取得的 ChatGPT Token 已写回账号",
                detail={"saved": True},
                state="success",
            )
            account = db.get_account_by_email(email) or account
        account_token = str(account.get("access_token") or "").strip()
        from core.accounts.password_evidence import password_is_confirmed

        # 强制改密已在登录阶段确认时，不再追加添加密码；显式补密码仍核验远端。
        needs_password = (
            False if force_password_reset else bool(include_password and account_token)
        ) and not bool(outcomes.get("password", {}).get("ok"))
        needs_twofa = (
            bool(include_twofa)
            if force_twofa_change
            else bool(include_twofa) and (
                not bool(str(account.get("totp_secret") or "").strip())
                or _totp_setup_pending(account)
            )
        ) and not bool(outcomes.get("twofa", {}).get("ok"))
        if include_password and needs_password:
            record("password", ok=False, status="pending", message="账号密码尚未执行",
                   mutation_submitted=False, remote_receipt_state="not_submitted")
        if include_twofa:
            record("twofa", ok=not needs_twofa, status="pending" if needs_twofa else "success",
                   message="Authenticator 2FA 尚未执行" if needs_twofa else "已确认现有 Authenticator 2FA",
                   mutation_submitted=False, remote_receipt_state="not_submitted" if needs_twofa else "confirmed")
        if not include_password and task_id:
            _report_account_setup_event(
                task_id,
                stage="login_password",
                message="本次操作未请求补充账号密码，跳过此步骤",
                state="skipped",
            )
        if not include_twofa and task_id:
            _report_account_setup_event(
                task_id,
                stage="twofa",
                message="本次操作未请求补充 Authenticator 2FA，跳过此步骤",
                state="skipped",
            )
        if include_password and not needs_password:
            confirmed = (
                bool(callable(password_reset_confirmed) and password_reset_confirmed()) and password_is_confirmed(account)
                if force_password_reset
                else bool(outcomes.get("password", {}).get("ok")) or password_is_confirmed(account)
            )
            record("password", ok=confirmed, status="success" if confirmed else "failed",
                   message="账号密码已确认" if confirmed else "本轮改密尚未确认" if force_password_reset else "账号缺少可用登录态，尚未执行密码步骤",
                   error_code=None if confirmed else "password_recovery_unconfirmed" if force_password_reset else "password_setup_access_token_missing",
                   mutation_submitted=False, remote_receipt_state="confirmed" if confirmed else "not_submitted")
            _report_account_setup_event(
                task_id,
                stage="login_password",
                message="账号密码无需补充，跳过此步骤",
                state="skipped",
            )
        if include_twofa and not needs_twofa:
            _report_account_setup_event(
                task_id,
                stage="twofa",
                message="账号已有 Authenticator 2FA，跳过此步骤",
                state="skipped",
            )
        if not needs_password and not needs_twofa:
            return False

        from config import twofa as twofa_cfg
        from core.auth.twofa import canonical_twofa_executor

        selected_twofa_driver = canonical_twofa_executor(
            twofa_driver if twofa_driver is not None else twofa_cfg.get_twofa_driver()
        )
        # 密码补充、浏览器 2FA，以及协议 2FA 失败后的浏览器回退都会共享
        # 同一个 Selenium driver。Selenium driver 不是线程安全的；并发导航
        # 会把页面互相覆盖，常见结果就是只剩本地化的“设置”壳层。
        parallel_setup = False
        protocol_access_token = fresh_access_token or None

        twofa_setup = _build_roxy_twofa_setup(
            email,
            task_id,
            proxy=proxy,
            access_token=protocol_access_token,
            twofa_driver=selected_twofa_driver,
            browser_fallback_enabled=browser_fallback_enabled,
            force_reconfigure=force_twofa_change,
        )
        unsupported_errors: list[str] = []

        def _setup_password() -> tuple[bool, str | None]:
            # 没有完整 AT 时先完成登录；显式补密码不以本地保存值作为完成依据。
            if not needs_password:
                return False, None
            # The browser login may have recovered the password before this
            # account action starts. Re-read runtime truth to avoid opening the
            # security settings page and attempting a second password change.
            from core.accounts.password_evidence import password_is_confirmed

            refreshed_account = db.get_account_by_email(email) or {}
            if (password_is_confirmed(refreshed_account) and not password_is_confirmed(account)
                    and _account_login_password(refreshed_account) != _account_login_password(account)
                    and not force_password_reset):
                _report_account_setup_event(
                    task_id,
                    stage="login_password",
                    message="登录阶段已通过邮箱重置补齐账号密码，跳过设置页重复提交",
                    detail={"saved": True, "checkpoint": "password_reset_submitted"},
                    state="success",
                )
                record("password", ok=True, status="success", message="登录阶段已确认账号密码",
                       password_verified=True, mutation_submitted=False, remote_receipt_state="confirmed")
                return False, None
            from core.auth.browser.selenium_auth import registration_password, set_login_password

            # 已有值仍可添加到远端；提交结果未知后的重跑继续复用同一候选。
            password = _account_login_password(refreshed_account or account) or registration_password()
            password_saved = False
            password_dispatched = False

            def _checkpoint_submitted_password(value: str, *, prepared: bool = False) -> None:
                nonlocal password_saved, password_dispatched
                password_dispatched = password_dispatched or not prepared
                with _ACCOUNT_SETUP_DB_LOCK:
                    if not db.update_account_login_password(email, value, source="retry"):
                        raise RuntimeError("账号密码恢复候选写入检查点失败")
                password_saved = True
                record("password", ok=False, status="pending", message="候选密码已保存，等待确认",
                       mutation_submitted=password_dispatched,
                       remote_receipt_state="unknown" if password_dispatched else "not_submitted")
                _report_account_setup_event(
                    task_id,
                    stage="login_password",
                    message=("候选密码已保存，准备提交添加密码"
                             if prepared else "账号密码已提交，等待明确成功结果"),
                    detail={"saved": True, "checkpoint": "password_prepared" if prepared else "password_submitted"},
                    state="running",
                )

            _report_account_setup_event(
                task_id,
                stage="login_password",
                message="正在核验远端密码设置并尝试添加账号密码",
                state="running",
            )
            try:
                with execution_context(_auth_execution_context(email)):
                    set_login_password(
                        driver,
                        email,
                        password,
                        on_password_prepared=lambda value: _checkpoint_submitted_password(value, prepared=True),
                        on_password_submitted=_checkpoint_submitted_password,
                    )
                if not password_saved:
                    _checkpoint_submitted_password(password)
                if not db.update_account_login_password(email, password, source="retry", confirmed=True):
                    raise RuntimeError("账号密码已确认，但确认状态写入失败")
                db.update_account_password_capability(
                    email,
                    eligible=True,
                    reason="browser_add_password_succeeded",
                )
            except CodexRetryStopped:
                raise
            except AccountUnusableError:
                raise
            except PasswordSetupNotReadyError as exc:
                # The settings SPA was incomplete; let the outer browser
                # retry envelope acquire a fresh session/route instead of
                # persisting a false unsupported capability.
                record("password", ok=False, status="failed", message=f"{type(exc).__name__}: {str(exc)[:180]}",
                       error_code=str(getattr(exc, "code", "") or "password_setup_page_not_ready"),
                       mutation_submitted=password_dispatched,
                       remote_receipt_state="unknown" if password_dispatched else "not_submitted", exception=exc)
                raise
            except PasswordSetupUnsupportedError as exc:
                record("password", ok=False, status="unsupported", message=str(exc),
                       error_code="password_setup_unsupported", mutation_submitted=password_dispatched,
                       remote_receipt_state="unknown" if password_dispatched else "rejected", exception=exc)
                db.update_account_password_capability(
                    email,
                    eligible=False,
                    reason="remote_not_eligible",
                )
                _report_account_setup_event(
                    task_id,
                    stage="login_password_result",
                    message="本轮无法添加账号密码，保留缺项供再次重跑",
                    level="WARNING",
                    detail={"eligible": False, "reason": "remote_not_eligible"},
                    state="failed",
                )
                unsupported_errors.append(f"{type(exc).__name__}: {str(exc)[:180]}")
                if needs_twofa:
                    return False, None
                raise
            except Exception as exc:
                deactivation_code = _account_deactivation_code(exc)
                if deactivation_code:
                    raise AccountUnusableError(
                        str(exc), error_code=deactivation_code,
                    ) from exc
                unsupported_text = str(exc)
                password_entry_unavailable = (
                    "未找到“Add password/设置密码”入口" in unsupported_text
                    or "只提供当前密码输入框" in unsupported_text
                )
                if password_entry_unavailable:
                    record("password", ok=False, status="unsupported", message="设置页没有添加账号密码入口",
                           error_code="password_settings_entry_unavailable", mutation_submitted=password_dispatched,
                           remote_receipt_state="unknown" if password_dispatched else "rejected", exception=exc)
                    db.update_account_password_capability(
                        email,
                        eligible=False,
                        reason="password_settings_entry_unavailable",
                        evidence="stable_settings_page",
                    )
                    _report_account_setup_event(
                        task_id,
                        stage="login_password_result",
                        message="本轮设置页没有添加账号密码入口，保留密码缺项并继续其它步骤",
                        level="WARNING",
                        detail={
                            "eligible": False,
                            "reason": "password_settings_entry_unavailable",
                        },
                        state="failed",
                    )
                    unsupported_errors.append(
                        f"PasswordSetupUnsupportedError: {unsupported_text[:180]}"
                    )
                    if needs_twofa:
                        return False, None
                    raise PasswordSetupUnsupportedError(
                        "设置页没有添加账号密码入口"
                    ) from exc
                reason = str(getattr(exc, "code", "") or "")
                if reason == "password_setup_result_unconfirmed":
                    detail_error = f"{reason}: 添加密码已提交，远端结果尚未确认，已保留候选"
                else:
                    detail_error = f"{type(exc).__name__}: {str(exc)[:180]}"
                record("password", ok=False, status="failed", message=detail_error,
                       error_code=reason or "password_setup_runtime_failed", mutation_submitted=password_dispatched,
                       remote_receipt_state="unknown" if password_dispatched else "not_submitted", exception=exc)
                _report_account_setup_event(
                    task_id,
                    stage="login_password_result",
                    message="账号密码补充失败，保留结果并继续其它账号配置",
                    level="ERROR",
                    detail={"error": detail_error},
                    state="failed",
                )
                return False, detail_error
            record("password", ok=True, status="success", message="账号密码已补充并保存",
                   password_added=True, mutation_submitted=True, remote_receipt_state="confirmed")
            _report_account_setup_event(
                task_id,
                stage="login_password_result",
                message="账号密码已补充并保存",
                detail={"saved": True},
                state="success",
            )
            return True, None

        def _setup_twofa() -> tuple[bool, str | None]:
            if not needs_twofa:
                return False, None
            try:
                changed = bool(twofa_setup(driver))
            except Exception as exc:
                record("twofa", ok=False, status="failed", message=f"{type(exc).__name__}: {str(exc)[:180]}",
                       error_code=str(getattr(exc, "code", "") or "twofa_setup_failed"),
                       remote_receipt_state="unknown", exception=exc)
                raise
            record("twofa", ok=True, status="success", message="Authenticator 2FA 已完成或确认",
                   mutation_submitted=changed, remote_receipt_state="confirmed")
            return changed, None

        changed = False
        errors: list[str] = []

        def _collect(label: str, future_or_result) -> None:
            nonlocal changed
            try:
                if hasattr(future_or_result, "result"):
                    step_changed, error = future_or_result.result()
                else:
                    step_changed, error = future_or_result
            except CodexRetryStopped:
                raise
            except AccountUnusableError:
                raise
            except PasswordSetupNotReadyError:
                raise
            except PasswordSetupUnsupportedError as exc:
                step_changed, error = False, f"{type(exc).__name__}: {str(exc)[:180]}"
                unsupported_errors.append(error)
                # ChatGPT 的账号密码资格是账号级能力，不应阻断同一浏览器
                # 会话里仍可执行的 Authenticator 2FA。只有没有其它待执行
                # 步骤时，才把这个结果向外层报告为 unsupported。
                error = None
            except Exception as exc:
                deactivation_code = _account_deactivation_code(exc)
                if deactivation_code:
                    raise AccountUnusableError(
                        str(exc), error_code=deactivation_code,
                    ) from exc
                step_changed, error = False, f"{type(exc).__name__}: {str(exc)[:180]}"
            changed = changed or bool(step_changed)
            if error:
                errors.append(f"{label}：{error}")

        _report_account_setup_event(
            task_id,
            stage="account_setup",
            message="账号密码与 Authenticator 2FA 串行执行，避免覆盖同一浏览器会话",
            detail={"parallel": False, "twofa_driver": selected_twofa_driver},
        )
        _collect("账号密码", _setup_password())
        _collect("Authenticator 2FA", _setup_twofa())

        if errors:
            _report_account_setup_event(
                task_id,
                stage="account_setup_result",
                message="账号配置部分完成，存在失败步骤，可重跑补齐",
                level="ERROR",
                detail={
                    "errors": errors,
                    "unsupported": unsupported_errors,
                    "parallel": parallel_setup,
                },
            )
            raise RuntimeError("账号配置部分失败：" + "；".join(errors))
        if unsupported_errors:
            _report_account_setup_event(
                task_id,
                stage="account_setup_result",
                message="账号密码当前不支持，已继续执行其它账号配置步骤",
                level="WARNING",
                detail={"unsupported": unsupported_errors, "parallel": parallel_setup},
                state="skipped",
            )
            if not needs_twofa:
                raise PasswordSetupUnsupportedError("；".join(unsupported_errors))
        return changed

    return _setup


def request_stop(email: str) -> dict:
    """兼容入口：原生 Codex run 使用数据库取消令牌；旧账号配置任务只置停止位。"""
    from core.codex import operation_service as codex_operation_service

    native = codex_operation_service.request_cancel(email=email)
    if native.get("run_id") or native.get("state") != "empty":
        return native
    key = (email or "").strip().lower()
    if not key:
        return {"ok": False, "error": "email 为空", "status": 400}
    with _RETRYING_LOCK:
        retrying = key in _RETRYING
        thread_id = _RUNNING_THREADS.get(key)
        _STOP_REQUESTED.add(key)
    if not retrying:
        db.update_account_codex_status(email, "stopped", "用户手动停止（未发现运行中的补跑）")
        return {"ok": True, "message": "未发现运行中的补跑，已标记为已停止", "state": "stopped", "running": False}

    db.update_account_codex_status(email, "stopped", "用户手动停止 Codex 补跑")
    with _RETRYING_LOCK:
        if not _thread_alive(thread_id):
            _clear_state_locked(key)
    try:
        p = log_path(email)
        p.parent.mkdir(parents=True, exist_ok=True)
        task_run_log.append(
            p,
            level="WARNING",
            message="用户手动停止，已记录协作式停止信号",
            stage="cancelling",
            event_type="run.cancel_requested",
        )
    except Exception:
        logger.exception("写入 Codex 停止日志失败")
    return {"ok": True, "message": "已记录停止请求，将在安全检查点退出", "state": "cancelling", "running": True}


def _manual_password_recovery_owner(email: str, account_id: int, execution_fence: dict | None) -> dict:
    """手动改密沿用持久操作的当前执行及账号租约。"""
    fence = execution_fence if isinstance(execution_fence, dict) else {}
    if not account_id or not all(fence.get(key) for key in ("run_id", "execution_id", "lease_token")):
        raise RuntimeError("password_recovery_owner_missing: 手动改密缺少当前操作执行或账号租约")
    return {
        "email": email, "account_id": int(account_id), "purpose": "manual",
        "operation_run_id": int(fence["run_id"]), "operation_execution_id": str(fence["execution_id"]),
        "operation_lease_token": str(fence["lease_token"]), "attempt_id": None,
        "registration_run_id": None, "registration_execution_id": None,
    }


def _finalize_account_setup_results(result: dict, requested_steps: set[str], outcomes: dict) -> None:
    """逐项收口请求步骤，单项成功不能掩盖其它必需步骤的失败。"""
    aliases = {"password": "password_setup", "twofa": "twofa_setup", "plan_check": "plan_check"}
    steps = {}
    diagnostics = []
    for step in sorted(requested_steps):
        value = outcomes.get(step)
        if not isinstance(value, dict):
            value = {
                "ok": False, "status": "not_executed", "message": result.get("message") or "请求步骤尚未执行",
                "error_code": result.get("error_code") or "account_setup_step_not_executed", "mutation_submitted": False,
                "remote_receipt_state": "not_submitted",
            }
        diagnostics.append({"step": step, "diagnostic": setup_diagnostics.step_diagnostic(step, value)})
        steps[step] = {key: item for key, item in value.items() if key not in {"diagnostic", "step_diagnostics"}}
        result[aliases[step]] = dict(steps[step])
    result["step_results"] = steps
    result["setup_step_results"] = [{"step": step, "result": dict(value)} for step, value in steps.items()]
    result["step_diagnostics"] = diagnostics
    result["requested_steps"] = sorted(requested_steps)
    if result.get("status") not in {"success", "completed"} or result.get("ok") is not True:
        return
    incomplete = [value for value in steps.values() if not value.get("ok")]
    if not incomplete:
        result.update(ok=True, status="success")
        result.pop("error_code", None)
        return
    succeeded = any(value.get("ok") for value in steps.values())
    first = incomplete[0]
    result.update(
        ok=False,
        status="partial_success" if succeeded else "unsupported" if all(
            value.get("status") == "unsupported" for value in incomplete
        ) else "failed",
        message="；".join(str(value.get("message") or "请求步骤未完成") for value in incomplete),
        error_code=first.get("error_code") or result.get("error_code") or "account_setup_step_not_completed",
    )


def run_twofa_worker(
    email: str,
    *,
    clear_log: bool = True,
    target_log_path: str | Path | None = None,
    task_id: int | None = None,
    task_trigger: str = "manual",
    steps: set[str] | tuple[str, ...] | list[str] | None = None,
    manage_task: bool = True,
    twofa_driver_override: str | None = None,
    password_driver_override: str | None = None,
    plan_driver_override: str | None = None,
    force_password_reset: bool = False,
    force_password_reset_login: bool = False,
    force_twofa_change: bool = False,
    execution_fence: dict | None = None,
    proxy_country_override: str | None = None,
    execution_settings: dict | None = None,
) -> dict:
    """重新登录并执行指定账号配置步骤，不重复执行 Codex OAuth。

    ``steps`` 为空时兼容历史行为：执行 password + plan_check + twofa。
    ``manage_task=False`` 用于“补全账号”协调器复用同一个父任务生命周期。
    ``proxy_country_override`` 仅覆盖本次显式重跑及其换线，不改账号注册国家。
    """
    fh: logging.Handler | None = None
    root_logger = logging.getLogger()
    result: dict = {"status": "failed", "ok": False, "message": "账号配置重试未返回结果"}
    account_route = None
    plan_route = None
    route_summary: dict = {}
    plan_route_summary: dict = {}
    route_country = {"region": proxy_country_override} if proxy_country_override else {}
    browser_stage_started = False
    browser_stage_finished = False
    browser_retry_attempts = 0
    password_result = None
    plan_result = None
    setup_step_results: dict = {}
    password_proxy_fault = False
    protocol_failure = None
    protocol_diagnostic = None
    diagnostic_boundary = ("internal.storage", "postgres", None)
    browser_attempt_outcomes = {}
    action_route_context = ExitStack()
    action_route_no = 1
    failed_exit_ips = set()
    key = (email or "").strip().lower()
    requested_steps = {"password", "plan_check", "twofa"} if steps is None else {
        str(item or "").strip().lower() for item in steps
    }
    requested_steps &= {"password", "plan_check", "twofa"}
    if not requested_steps:
        return {"status": "success", "ok": True, "message": "没有需要执行的账号配置步骤"}
    setup_labels = [
        label for key_name, label in (
            ("password", "账号密码"), ("plan_check", "套餐"), ("twofa", "Authenticator 2FA"),
        ) if key_name in requested_steps
    ]
    setup_message = "、".join(setup_labels) + "已补齐或确认"
    try:
        account = db.get_account_by_email(email) or {}
        diagnostic_boundary = ("account_setup_execution_failed", "runtime", None)
        if task_id is None and manage_task:
            task_id = account_task_store.create_task(
                task_type=("password_setup" if requested_steps == {"password"} else "twofa_retry"),
                account_id=int(account.get("id") or 0) or None,
                email=email,
                trigger=str(task_trigger or "manual"),
            )
        with _RETRYING_LOCK:
            _RUNNING_THREADS[key] = threading.get_ident()
            _RESERVED_AT[key] = time.time()
        check_stop_requested(email)
        if manage_task:
            account_task_store.start_task(task_id, message=f"开始处理{ '、'.join(setup_labels) }")

        path = prepare_retry_log(
            target_log_path, task_id, fallback=lambda: log_path(email), clear_log=clear_log,
        )
        thread_name = threading.current_thread().name
        log_context = task_run_log.current_context()
        native_log_context = log_context.get("identifier_namespace") == "operation"
        native_log_bound = native_log_context and any(
            isinstance(getattr(handler, "log_file", None), (str, Path))
            and Path(handler.log_file).resolve() == path.resolve()
            and getattr(handler, "task_id", None) == log_context.get("task_id")
            and getattr(handler, "run_id", None) == log_context.get("run_id")
            for handler in root_logger.handlers
        )
        # 原生操作外层已接入当前 Run；重复注册会让每条普通日志写入两遍。
        if not native_log_bound:
            fh = task_run_log.TaskRunLogHandler(
                str(path), task_id=log_context.get("task_id") if native_log_context else task_id,
                run_id=log_context.get("run_id") if native_log_context else None, stage="account_setup",
            )
            fh.setLevel(logging.DEBUG)
            fh.addFilter(lambda record: record.threadName == thread_name)
            root_logger.addHandler(fh)

        diagnostic_boundary = ("configuration.invalid", "runtime", None)
        import config as config_pkg

        config_pkg.reload_all()
        from config import account as account_cfg
        from core.auth.twofa import normalize_twofa_mode, plan_twofa_context

        password_driver = str(
            password_driver_override
            if password_driver_override is not None
            else getattr(account_cfg, "ACCOUNT_PASSWORD_DRIVER", "roxy")
        ).strip().lower()
        replay_route = _select_password_replay_route(
            account,
            password_driver=password_driver,
            execution_settings=execution_settings,
            force_password_reset=force_password_reset,
            task_id=task_id,
            execution_fence=execution_fence,
        ) if "password" in requested_steps else {
            "password_driver": password_driver,
        }
        password_driver = str(replay_route["password_driver"]).strip().lower()
        plan_driver = str(
            plan_driver_override
            if plan_driver_override is not None
            else getattr(account_cfg, "ACCOUNT_PLAN_CHECK_DRIVER", "protocol")
        ).strip().lower()
        if "password" in requested_steps and password_driver not in operation_driver_values(
            "password_setup", include_aliases=True
        ):
            raise RuntimeError(f"账号密码补全不支持当前驱动={password_driver or '-'}")
        # 协议驱动同时支持补密码和重置密码；强制改密不再要求浏览器。
        protocol_password = "password" in requested_steps and password_driver == "protocol"
        if "plan_check" in requested_steps and plan_driver not in operation_driver_values(
            "plan_check", include_aliases=True
        ):
            raise RuntimeError(f"套餐补全当前仅支持 protocol 驱动，当前驱动={plan_driver or '-'}")
        if "twofa" in requested_steps:
            selected_twofa_mode = normalize_twofa_mode(str(
                twofa_driver_override
                if twofa_driver_override is not None
                else getattr(account_cfg, "ACCOUNT_2FA_DRIVER", "auto")
            ).strip().lower())
            if force_twofa_change:
                selected_twofa_mode = "browser"
        else:
            selected_twofa_mode = "auto"
        browser_fallback_enabled = bool((execution_settings or {}).get("twofa_browser_fallback_enabled",
            getattr(account_cfg, "ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED", True)))
        protocol_reauth_enabled = bool((execution_settings or {}).get("twofa_protocol_reauth_enabled",
            getattr(account_cfg, "ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED", True)))
        # 账号密码和显式 browser 2FA 需要浏览器会话；这和 Codex OAuth
        # 的驱动是两个独立边界，不能拿 CODEX_OAUTH_DRIVER 误拦截账号配置。
        browser_session_required = ("password" in requested_steps and not protocol_password) or (
            "twofa" in requested_steps and selected_twofa_mode == "browser"
        )

        diagnostic_boundary = ("account_setup_network_prepare_failed", "proxy_pool", "network")
        from core.proxy.account_routes import acquire_account_proxy

        plan_result = None
        if "plan_check" in requested_steps:
            _report_account_setup_event(
                task_id, stage="network", state="running",
                message="正在分配套餐查询线路",
            )
            plan_route = acquire_account_proxy(
                account_id=int(account.get("id") or 0) or None,
                email=email,
                purpose="plan-check",
                cancel=lambda: check_stop_requested(email),
                **route_country,
            )
            plan_route_summary = plan_route.public_dict()
            route_summary = plan_route_summary
            _report_account_setup_event(
                task_id,
                stage="network",
                message="已分配套餐查询线路",
                detail={
                    "network_route": plan_route_summary.get("network_route"),
                    "proxy_mode": plan_route.mode,
                    "proxy_provider": plan_route.provider,
                    "proxy_region": plan_route.region,
                },
                state="success",
            )
            try:
                diagnostic_boundary = ("account_setup_execution_failed", "openai", "plan_check")
                plan_result = _run_retry_plan_check(
                    email,
                    account,
                    plan_route,
                    task_id,
                    trigger=str(task_trigger or "manual") + "_plan_check",
                    **({"config_snapshot": execution_settings["child_execution"]["plan_check"]}
                       if isinstance((execution_settings or {}).get("child_execution", {}).get("plan_check"), dict) else {}),
                )
            finally:
                plan_route.release(reason=f"plan-check-{email}")
                plan_route = None
        if str((plan_result or {}).get("status") or "").lower() == "deactivated":
            result = {
                "status": "deactivated",
                "ok": False,
                "message": "账号已废号，已停止账号配置",
                "plan_check": plan_result,
                "account_status_persisted": bool(plan_result.get("account_status_persisted")),
                "proxy_provider": plan_route_summary.get("proxy_provider"),
                "proxy_region": plan_route_summary.get("proxy_region"),
                "proxy_mode": plan_route_summary.get("proxy_mode"),
            }
            return result
        if requested_steps == {"plan_check"}:
            plan_status = str((plan_result or {}).get("status") or "").lower()
            result = {
                "status": (
                    "deactivated" if plan_status == "deactivated"
                    else "success" if plan_result and plan_result.get("ok") else "failed"
                ),
                "ok": bool(plan_result and plan_result.get("ok")),
                "message": (
                    "账号已废号，已停止套餐补查" if plan_status == "deactivated"
                    else "套餐已补查并确认" if plan_result and plan_result.get("ok")
                    else "套餐补查未完成"
                ),
                "proxy_provider": plan_route_summary.get("proxy_provider"),
                "proxy_region": plan_route_summary.get("proxy_region"),
                "proxy_mode": plan_route_summary.get("proxy_mode"),
            }
            return result

        setup_proxy_purpose = "password-setup" if "password" in requested_steps else "twofa-setup"
        from core.operations.runtime import check_cancelled

        def check_account_action():
            check_cancelled()
            check_stop_requested(email)

        diagnostic_boundary = ("account_setup_network_prepare_failed", "proxy_pool", "network")
        _report_account_setup_event(
            task_id, stage="network", state="running",
            message="正在分配账号配置线路",
        )
        account_route = acquire_account_proxy(
            account_id=int(account.get("id") or 0) or None,
            email=email,
            purpose=setup_proxy_purpose,
            cancel=check_account_action,
            **route_country,
        )
        route_summary = account_route.public_dict()
        network_event = _report_account_setup_event(
            task_id,
            return_event_ref=requested_steps == {"twofa"},
            stage="network",
            message="已分配账号配置线路",
            detail={
                "network_route": route_summary.get("network_route"),
                "proxy_mode": account_route.mode,
                "proxy_provider": account_route.provider,
                "proxy_region": account_route.region,
            },
            state="success",
        )

        from core.accounts.password_setup.route_recovery import AccountActionRouteFailure
        from core.accounts.password_setup.proxy import is_proxy_transport_failure
        from core.network.protocol_traffic import correlation_context

        operation_context = task_run_log.current_context()
        native_operation = operation_context.get("identifier_namespace") == "operation"

        def bind_account_route():
            action_route_context.close()
            lease_id = getattr(getattr(account_route, "lease", None), "lease_id", None)
            action_route_context.enter_context(correlation_context(
                inherit=False, proxy_lease_id=lease_id if isinstance(lease_id, str) else None,
                account_id=account.get("id"), purpose=setup_proxy_purpose,
                operation_task_id=operation_context.get("task_id") if native_operation else None,
                operation_run_id=operation_context.get("run_id") if native_operation else None,
                route_attempt_no=action_route_no,
            ))

        def observe_account_failure(error):
            nonlocal password_proxy_fault
            fault = error.proxy_fault if isinstance(error, AccountActionRouteFailure) else is_proxy_transport_failure(error)
            password_proxy_fault = password_proxy_fault or fault

        def rotate_account_route(*, failure=None, reason="account-action-route-rotate"):
            nonlocal account_route, route_summary, password_proxy_fault, action_route_no
            from core.operations.runtime import check_cancelled

            check_cancelled()
            check_stop_requested(email)
            # 预检和步骤恢复共用现有四条线路额度，不因重新进入认证而重置。
            if action_route_no >= 4 or account_route is None:
                return None
            previous = account_route
            lease = getattr(previous, "lease", None)
            old_ip = getattr(lease, "exit_ip", None)
            country = getattr(previous, "region", None)
            if not isinstance(old_ip, str) or not old_ip or not isinstance(country, str) or not country:
                raise RuntimeError("account_action_route_unavailable: 原线路出口或国家无法核验")
            failed_exit_ips.add(old_ip)
            action_route_context.close()
            account_route = None
            previous.release(
                reason=reason, fault=failure.proxy_fault if failure is not None else password_proxy_fault,
            )
            password_proxy_fault = False
            action_route_no += 1
            _report_account_setup_event(
                task_id, stage="network", state="running",
                message=f"账号动作线路失败，正在更换代理（第 {action_route_no}/4 条线路）",
                detail={"route_attempt_no": action_route_no,
                        **(failure.public_dict() if failure is not None else {})},
            )
            check_stop_requested(email)
            check_cancelled()
            replacement = acquire_account_proxy(
                account_id=int(account.get("id") or 0) or None,
                email=email, purpose=setup_proxy_purpose, rotation_index=action_route_no - 1,
                region=country, excluded_exit_ips=tuple(sorted(failed_exit_ips)),
                cancel=check_account_action,
            )
            try:
                check_stop_requested(email)
                new_ip = getattr(getattr(replacement, "lease", None), "exit_ip", None)
                if (not isinstance(new_ip, str) or not new_ip or new_ip in failed_exit_ips
                        or str(replacement.region or "").upper() != country.upper()):
                    raise RuntimeError("account_action_route_unavailable: 新线路出口或国家未通过核验")
                account_route = replacement
                route_summary = replacement.public_dict()
                bind_account_route()
            except BaseException:
                account_route = None
                replacement.release(reason="account-action-route-not-delivered", fault=False)
                raise
            _report_account_setup_event(
                task_id, stage="network", state="success",
                message=f"账号动作已更换代理（第 {action_route_no}/4 条线路）",
                detail={"route_attempt_no": action_route_no},
            )
            return account_route.proxy_url

        def recover_account_request(failure, proxy):
            if account_route is None or str(account_route.proxy_url) != str(proxy):
                return None
            return rotate_account_route(failure=failure)

        bind_account_route()
        diagnostic_boundary = ("account_setup_execution_failed", "runtime", None)
        remaining_setup_steps = requested_steps & {"password", "twofa"}
        if protocol_password:
            from core.accounts.password_setup.service import run_protocol_password_setup

            def network_failed(error):
                observe_account_failure(error)

            with ExitStack() as route_context:
                def acquire_password_route(attempt):
                    check_stop_requested(email)
                    route_context.close()
                    if attempt > 1:
                        if rotate_account_route(reason="password-preflight-rotate") is None:
                            raise RuntimeError("account_action_route_exhausted: 账号动作线路额度已耗尽")
                    return account_route.proxy_url

                if force_password_reset:
                    from core.accounts.password_setup.reset import run_protocol_password_reset

                    def check_password_reset():
                        check_cancelled()
                        try:
                            check_stop_requested(email)
                        except CodexRetryStopped as exc:
                            raise OperationCancelled("用户停止改密任务") from exc

                    password_result = run_protocol_password_reset(
                        email, proxy=account_route.proxy_url, execution_fence=execution_fence,
                        checkpoint=check_password_reset,
                        report=lambda **event: _report_account_setup_event(task_id, **event),
                        proxy_supplier=acquire_password_route,
                        refresh_before_reset=(False if force_password_reset_login else bool((execution_settings or {}).get(
                            "password_change_refresh_before_reset",
                            getattr(account_cfg, "ACCOUNT_PASSWORD_CHANGE_REFRESH_BEFORE_RESET", True),
                        ))),
                        prime_login=force_password_reset_login,
                        **({"refresh_config_snapshot": {
                            "refresh_driver": execution_settings.get("at_refresh_driver"),
                            "refresh_protocol_version": execution_settings.get("protocol_version"),
                        }} if execution_settings else {}),
                        **({"replay_mode": str(execution_settings.get("replay_mode")).strip().lower()}
                           if str((execution_settings or {}).get("replay_mode") or "").strip().lower()
                           in {"strict", "compatible"} else {}),
                    )
                else:
                    password_result = run_protocol_password_setup(
                        email, proxy=account_route.proxy_url, execution_fence=execution_fence,
                        checkpoint=lambda: check_stop_requested(email),
                        report=lambda **event: _report_account_setup_event(task_id, **event),
                        proxy_supplier=acquire_password_route, on_network_failure=network_failed,
                        route_recover=recover_account_request,
                    )
            password_proxy_fault = password_proxy_fault or password_result.get("proxy_transport_failed") is True
            remaining_setup_steps.discard("password")
            account = db.get_account_by_email(email) or account
            if (account_route is None or not remaining_setup_steps or password_result.get("stop_requested")
                    or password_result.get("status") in {"deactivated", "stopped", "cancelled"}):
                result = {
                    **password_result,
                    "plan_check": plan_result or {"status": "skipped", "ok": True, "message": "本次未请求套餐补全"},
                    "proxy_provider": getattr(account_route, "provider", None),
                    "proxy_region": getattr(account_route, "region", None),
                    "proxy_mode": getattr(account_route, "mode", None),
                }
                if result.get("status") == "deactivated":
                    result["account_status_persisted"] = _persist_account_deactivated_result(
                        email, result, source="account_setup",
                    )
                elif password_result.get("stop_requested") and remaining_setup_steps:
                    result.update(ok=False, status="partial_success", message="账号密码已确认保存，已停止后续安全设置")
                return result

        if ("twofa" in remaining_setup_steps and not force_twofa_change
                and get_account_totp_secret_candidate(account)
                and (_totp_setup_pending(account) or not str(account.get("totp_secret") or "").strip())):
            # 远端 enabled 不能证明原候选可用；本轮保留原密钥，不新 enroll。
            pending_twofa = {
                "ok": False, "status": "failed", "error_code": "account_action_request_unknown",
                "message": "原 Authenticator 激活结果尚未确认，已保留原密钥",
                "mutation_submitted": False, "remote_receipt_state": "unknown", "browser_opened": False,
            }
            setup_step_results["twofa"] = dict(pending_twofa)
            result = {**pending_twofa,
                      "status": "partial_success" if password_result and password_result.get("ok") else "failed"}
            result["diagnostic"] = _pending_twofa_diagnostic(
                task_id, network_event=network_event, twofa_only=requested_steps == {"twofa"},
                run_id=operation_context.get("run_id") if native_operation and not task_id else None,
            )
            return result

        context_plan = plan_twofa_context(
            selected_twofa_mode,
            has_access_token=bool(str(account.get("access_token") or "").strip()),
            browser_session_required=browser_session_required,
        )
        browser_twofa_driver = context_plan.executor
        direct_protocol_failed = False
        if remaining_setup_steps == {"twofa"} and context_plan.executor == "protocol":
            try:
                direct_result = _run_protocol_direct_twofa(
                    email,
                    account,
                    account_route,
                    task_id,
                    protocol_reauth_enabled=protocol_reauth_enabled,
                    route_recover=recover_account_request,
                    on_route_failure=observe_account_failure,
                )
            except (CodexRetryStopped, OperationCancelled, CancellationRequested, OperationLeaseLost):
                raise
            except AccountUnusableError:
                raise
            except Exception as exc:
                deactivation_code = _account_deactivation_code(exc)
                if deactivation_code:
                    raise AccountUnusableError(
                        str(exc), error_code=deactivation_code,
                    ) from exc
                direct_protocol_failed = True
                direct_error = f"{type(exc).__name__}: {str(exc)[:220]}"
                failure = getattr(exc, "failure", None)
                protocol_failure = {
                    "cause_code": str(getattr(exc, "code", "") or "twofa_protocol_failed"),
                    "error_type": type(exc).__name__,
                    **(failure.public_dict() if isinstance(failure, AccountActionRouteFailure) else {
                        "operation": str(getattr(exc, "operation", "") or ""),
                        "transport_kind": str(getattr(exc, "cause_type", "") or ""),
                        "http_status": getattr(exc, "status_code", None),
                    }),
                }
                protocol_diagnostic = setup_diagnostics.twofa_exception(
                    exc, protocol=True, code=protocol_failure["cause_code"],
                )
                _report_account_setup_event(
                    task_id,
                    stage="twofa_result",
                    message="协议 2FA 开通失败",
                    level="WARNING",
                    detail={
                        "driver": "protocol",
                        "auth_source": context_plan.auth_source,
                        "browser_fallback_enabled": browser_fallback_enabled,
                        "protocol_reauth_enabled": protocol_reauth_enabled,
                        "error": direct_error,
                    },
                    state="failed",
                )
                if (account_route is None or getattr(exc, "request_unknown", False) or not browser_fallback_enabled
                        or protocol_failure["cause_code"] in {"account_action_rate_limited", "account_action_http_rejected"}
                        or not _should_browser_fallback_after_protocol_error(exc)):
                    db.update_account_twofa_status(email, "failed", direct_error)
                    if getattr(exc, "request_unknown", False):
                        message = "协议 2FA 请求结果未确认，已保留原密钥及当前事实"
                    elif protocol_failure["cause_code"] in {"account_action_rate_limited", "account_action_http_rejected"}:
                        message = "协议 2FA 已收到远端明确拒绝，保留原线路策略"
                    elif account_route is None:
                        message = "协议 2FA 未取得符合要求的新线路"
                    elif browser_fallback_enabled:
                        message = "邮箱收件链路失败，跳过浏览器兜底，避免重复等待验证码"
                    else:
                        message = "协议 2FA 失败，且已关闭浏览器兜底"
                    result = {
                        "status": "failed",
                        "ok": False,
                        "message": f"{message}：{direct_error}",
                        "twofa_driver": "protocol",
                        "auth_source": context_plan.auth_source,
                        "browser_opened": False,
                        "proxy_provider": getattr(account_route, "provider", None),
                        "proxy_region": getattr(account_route, "region", None),
                        "proxy_mode": getattr(account_route, "mode", None),
                        "error_code": protocol_failure["cause_code"],
                        "protocol_failure": protocol_failure,
                        "diagnostic": protocol_diagnostic,
                        **({"mutation_submitted": True, "remote_receipt_state": "unknown"}
                           if getattr(exc, "request_unknown", False) else {}),
                    }
                    setup_step_results["twofa"] = dict(result)
                    return result
                _report_account_setup_event(
                    task_id,
                    stage="twofa",
                    message="协议 2FA 未完成，按配置回退 Roxy 安全设置页面",
                    detail={
                        "driver": "browser_fallback",
                        "auth_source": "browser_session",
                        "protocol_error": direct_error,
                    },
                    state="running",
                )
                browser_twofa_driver = "browser"
            else:
                result = {
                    **direct_result,
                    "plan_check": {"status": "skipped", "ok": True, "message": "本次未请求套餐补全"},
                    "proxy_provider": account_route.provider,
                    "proxy_region": account_route.region,
                    "proxy_mode": account_route.mode,
                }
                if str(result.get("status") or "").lower() == "deactivated":
                    result["account_status_persisted"] = _persist_account_deactivated_result(
                        email,
                        result,
                        source="account_setup",
                    )
                return result
        diagnostic_boundary = ("account_setup_browser_fallback_failed", "browser", "browser")
        _report_account_setup_event(
            task_id,
            stage="browser",
            message=f"重新登录 ChatGPT，处理{ '、'.join(label for label in setup_labels if label != '套餐') }",
            state="running",
        )
        browser_stage_started = True
        from core.codex.roxy.oauth import run_roxy_chatgpt_account_action

        def _report_browser_login_stage(**event) -> None:
            _report_account_setup_event(
                task_id,
                stage=str(event.get("stage") or "browser"),
                message=str(event.get("message") or "浏览器登录处理中"),
                level=str(event.get("level") or "INFO"),
                detail=dict(event.get("detail") or {}),
                state=str(event.get("state") or "running"),
            )

        allow_password_reset = bool(
            "password" in remaining_setup_steps
            and (
                force_password_reset
                or (
                    (execution_settings or {}).get("password_reset_enabled",
                        getattr(account_cfg, "ACCOUNT_PASSWORD_RESET_ENABLED", False))
                    and not _account_login_password(account)
                )
            )
        )
        password_recovery = None
        if force_password_reset:
            from core.auth.browser.password_recovery import PasswordRecoverySession

            password_recovery = PasswordRecoverySession(**_manual_password_recovery_owner(
                email, int(account.get("id") or 0), execution_fence,
            ))
            password_recovery.resume()

        def _checkpoint_password_reset(value: str) -> None:
            with _ACCOUNT_SETUP_DB_LOCK:
                if not db.update_account_login_password(email, value, source="password_reset"):
                    raise RuntimeError("密码重置提交后写入账号检查点失败")
            _report_account_setup_event(
                task_id,
                stage="login_password",
                message="邮箱重置新密码提交后已写入本地检查点，等待页面确认",
                detail={"saved": True, "checkpoint": "password_reset_submitted"},
                state="running",
            )

        def _confirm_password_reset(value: str) -> None:
            checkpoint = password_recovery.checkpoint if password_recovery is not None else None
            if checkpoint is None or checkpoint.state != "confirmed" or checkpoint.password != value:
                raise RuntimeError("password_recovery_unconfirmed: 修改密码尚未完成私有检查点确认")
            _report_account_setup_event(
                task_id,
                stage="login_password_result",
                message="新密码已重新登录验证并写入本地",
                detail={"saved": True, "checkpoint": "password_change_confirmed"},
                state="success",
            )

        for browser_attempt in range(1, _BROWSER_SETUP_RETRY_LIMIT + 1):
            diagnostic_boundary = ("account_setup_browser_fallback_failed", "browser", "browser")
            browser_attempt_outcomes = setup_step_results.copy()
            try:
                action_kwargs = {
                    "proxy": account_route.proxy_url,
                    "stage_reporter": _report_browser_login_stage,
                    "action": _build_roxy_account_setup(
                        email,
                        task_id,
                        proxy=(account_route.proxy_url if account_route is not None else None),
                        include_password="password" in remaining_setup_steps,
                        include_twofa="twofa" in requested_steps,
                        twofa_driver=browser_twofa_driver,
                        browser_fallback_enabled=browser_fallback_enabled,
                        **({"force_twofa_change": True} if force_twofa_change else {}),
                        **({"force_password_reset": True} if force_password_reset else {}),
                        step_results=setup_step_results,
                        **({"password_reset_confirmed": lambda: bool(
                            password_recovery is not None and password_recovery.checkpoint is not None
                            and password_recovery.checkpoint.state == "confirmed"
                        )} if force_password_reset else {}),
                    ),
                    "allow_password_reset": allow_password_reset,
                }
                if "password" in remaining_setup_steps and not force_password_reset:
                    action_kwargs["allow_passwordless_fallback"] = True
                if allow_password_reset and not force_password_reset:
                    action_kwargs["on_password_reset_submitted"] = _checkpoint_password_reset
                if force_password_reset:
                    action_kwargs["on_password_confirmed"] = _confirm_password_reset
                    action_kwargs["force_password_reset"] = True
                    action_kwargs["password_recovery"] = password_recovery
                from core.network.protocol_traffic import correlation_context

                lease_id = getattr(getattr(account_route, "lease", None), "lease_id", None)
                operation_context = task_run_log.current_context()
                native_operation = operation_context.get("identifier_namespace") == "operation"
                # 每次换线后显式绑定当前账号租约，不让外层注册线路污染浏览器恢复资料。
                with correlation_context(
                    inherit=False, proxy_lease_id=lease_id if isinstance(lease_id, str) else None,
                    account_id=account.get("id"), purpose=setup_proxy_purpose,
                    operation_task_id=operation_context.get("task_id") if native_operation else None,
                    operation_run_id=operation_context.get("run_id") if native_operation else None,
                ):
                    run_roxy_chatgpt_account_action(
                        email,
                        **action_kwargs,
                    )
                if password_recovery is not None and (
                    password_recovery.checkpoint is None or password_recovery.checkpoint.state != "confirmed"
                ):
                    raise RuntimeError("password_recovery_unconfirmed: 手动改密尚未完成候选认证与密码同步")
                break
            except (CodexRetryStopped, AccountUnusableError):
                raise
            except Exception as exc:
                if (
                    browser_attempt >= _BROWSER_SETUP_RETRY_LIMIT
                    or not _is_retryable_account_setup_error(exc)
                ):
                    raise
                browser_retry_attempts += 1
                reason_code = _account_setup_retry_reason(exc)
                error_type = type(exc).__name__
                _report_account_setup_event(
                    task_id,
                    stage="browser",
                    message=(
                        f"浏览器账号配置遇到可恢复错误，准备刷新并更换线路重试 "
                        f"({browser_attempt + 1}/{_BROWSER_SETUP_RETRY_LIMIT})"
                    ),
                    level="WARNING",
                    detail={
                        "attempt": browser_attempt,
                        "next_attempt": browser_attempt + 1,
                        "max_attempts": _BROWSER_SETUP_RETRY_LIMIT,
                        "error_type": error_type,
                        "reason_code": str(reason_code),
                        "checkpoint_preserved": True,
                    },
                    event_type="note.warning",
                )
                logger.warning(
                    "[账号配置重试] 可恢复浏览器错误，准备更换线路开启第 %s/%s 次：email=%s type=%s reason=%s",
                    browser_attempt + 1,
                    _BROWSER_SETUP_RETRY_LIMIT,
                    email,
                    error_type,
                    str(reason_code),
                )
                if account_route is not None:
                    if _account_setup_transport_failure(exc):
                        account_route.release(reason=f"browser-retry-{browser_attempt}", fault=True)
                    else:
                        account_route.release(reason=f"browser-retry-{browser_attempt}")
                    account_route = None
                check_stop_requested(email)
                time.sleep(min(3.0, float(browser_attempt)))
                diagnostic_boundary = ("account_setup_network_prepare_failed", "proxy_pool", "network")
                account_route = acquire_account_proxy(
                    account_id=int(account.get("id") or 0) or None,
                    email=email,
                    purpose=f"{setup_proxy_purpose}-retry-{browser_attempt + 1}",
                    cancel=lambda: check_stop_requested(email),
                    **route_country,
                )
                route_summary = account_route.public_dict()
                _report_account_setup_event(
                    task_id,
                    stage="network",
                    message="已为浏览器账号配置重试更换线路",
                    detail={
                        "attempt": browser_attempt + 1,
                        "network_route": route_summary.get("network_route"),
                        "proxy_mode": account_route.mode,
                        "proxy_provider": account_route.provider,
                        "proxy_region": account_route.region,
                    },
                    state="success",
                )
        if task_id:
            _report_account_setup_event(
                task_id,
                stage="browser",
                message="ChatGPT 重新登录与账号配置检查已完成",
                state="success",
            )
        browser_stage_finished = True
        diagnostic_boundary = ("account_setup_execution_failed", "runtime", None)
        check_stop_requested(email)
        result = {
            "status": "success",
            "ok": True,
            "message": setup_message,
            "plan_check": (
                {
                    "status": str(plan_result.get("status") or "failed"),
                    "ok": bool(plan_result.get("ok")),
                    "message": plan_result.get("message"),
                }
                if "plan_check" in requested_steps and isinstance(plan_result, dict)
                else {"status": "skipped", "ok": True, "message": "本次未请求套餐补全"}
            ),
            "proxy_provider": account_route.provider,
            "proxy_region": account_route.region,
            "proxy_mode": account_route.mode,
            "twofa_driver": "browser_fallback" if direct_protocol_failed else context_plan.executor,
            "auth_source": "browser_session" if direct_protocol_failed else context_plan.auth_source,
            "browser_opened": True,
            "browser_retry_attempts": browser_retry_attempts,
            **({"protocol_failure": protocol_failure} if protocol_failure else {}),
        }
        return result
    except (CodexRetryStopped, OperationCancelled, CancellationRequested) as exc:
        if task_id and browser_stage_started and not browser_stage_finished:
            _report_account_setup_event(
                task_id,
                stage="browser",
                message="ChatGPT 重新登录流程已被用户停止",
                level="ERROR",
                state="failed",
            )
        result = {
            "status": "stopped", "ok": False, "message": str(exc) or "用户手动停止账号配置重试",
            "diagnostic": setup_diagnostics.setup_exception(
                exc, code="user.interrupted", component="operator", stage=diagnostic_boundary[2],
            ),
        }
        return result
    except OperationLeaseLost:
        raise
    except Exception as exc:
        unsupported = isinstance(exc, PasswordSetupUnsupportedError)
        if browser_stage_started and not browser_stage_finished and not unsupported:
            _report_account_setup_event(
                task_id,
                stage="browser" if task_id else str(task_run_log.current_context().get("stage") or "browser"),
                message="ChatGPT 重新登录与账号配置检查失败",
                level="ERROR",
                detail={"error": f"{type(exc).__name__}: {str(exc)[:220]}"},
                state="failed",
            )
        deactivated = bool(_account_deactivation_code(exc))
        deactivated_persisted = False
        error_code = str(
            getattr(exc, "code", "") or getattr(exc, "error_code", "") or ""
        ).strip() or None
        if deactivated:
            deactivated_persisted = _persist_account_deactivated(email, exc)
            error_code = error_code or "account_deactivated"
            _report_account_setup_event(
                task_id,
                stage="account_status",
                message=(
                    "已确认账号废号并写回账号状态"
                    if deactivated_persisted
                    else "已确认账号废号，但账号状态写回失败"
                ),
                level="INFO" if deactivated_persisted else "ERROR",
                detail={
                    "status": "deactivated",
                    "reason": error_code,
                    "persisted": deactivated_persisted,
                },
                state="success" if deactivated_persisted else "failed",
            )
        result = {
            "status": "deactivated" if deactivated else "unsupported" if unsupported else "failed",
            "ok": False,
            "message": f"{type(exc).__name__}: {exc}",
            "error_code": error_code,
            "account_status_persisted": deactivated_persisted if deactivated else None,
            "browser_retry_attempts": browser_retry_attempts,
        }
        boundary_code, component, boundary_stage = diagnostic_boundary
        if diagnostic := getattr(exc, "setup_diagnostic", None):
            result["diagnostic"] = diagnostic
        elif boundary_stage != "browser" or not any(
            outcome is not browser_attempt_outcomes.get(step) and outcome.get("diagnostic")
            for step, outcome in setup_step_results.items()
        ):
            result["diagnostic"] = setup_diagnostics.setup_exception(
                exc, code=error_code or boundary_code, component=component, stage=boundary_stage,
                operation="browser_navigation" if boundary_stage == "browser" else None,
            )
        if protocol_failure is not None:
            from core.operations.errors import classify_task_error

            fallback_projection = classify_task_error(
                f"{type(exc).__name__}: {exc}", task_type="account_setup_retry", stage="browser",
            ) or {}
            result["protocol_failure"] = protocol_failure
            result["fallback_failure"] = {
                "cause_code": error_code or fallback_projection.get("code") or "account_setup_browser_fallback_failed",
                "error_type": type(exc).__name__,
            }
            result["message"] = f"协议 2FA 失败：{protocol_failure['cause_code']}；浏览器兜底失败：{result['message']}"
        logger.exception("[账号配置重试] %s 异常", email)
        return result
    finally:
        action_route_context.close()
        if password_result is not None:
            setup_step_results["password"] = dict(password_result)
            result["password_driver"] = "protocol"
        if plan_result is not None:
            setup_step_results["plan_check"] = dict(plan_result)
        if "twofa" in requested_steps and "twofa" not in setup_step_results and not browser_stage_started:
            if result.get("twofa_driver") == "protocol":
                setup_step_results["twofa"] = {
                    key: result[key] for key in (
                        "ok", "status", "message", "error_code", "twofa_driver", "browser_opened",
                    ) if key in result
                }
        if result.get("diagnostic") and "twofa" in setup_step_results and not browser_stage_started:
            setup_step_results["twofa"].setdefault("diagnostic", result["diagnostic"])
        _finalize_account_setup_results(result, requested_steps, setup_step_results)
        diagnostic = setup_diagnostics.merge_step_diagnostics(result)
        if protocol_diagnostic and browser_stage_started and result.get("status") != "stopped":
            diagnostic = setup_diagnostics.with_protocol_failure(
                diagnostic, protocol_diagnostic, recovered=bool(result.get("twofa_setup", {}).get("ok")),
            )
        if diagnostic:
            result["diagnostic"] = diagnostic
        _attach_auth_projection(
            result,
            auth_method=str(
                result.get("auth_method")
                or result.get("twofa_driver")
                or ("roxy" if result.get("browser_opened") else "protocol")
            ),
        )
        if fh is not None:
            try:
                root_logger.removeHandler(fh)
                fh.close()
            except Exception:
                pass
        if account_route is not None:
            account_route.release(reason=f"twofa-retry-{email}",
                                  **({"fault": True} if password_proxy_fault else {}))
        if plan_route is not None:
            plan_route.release(reason=f"plan-check-{email}")
        # “补全账号”把多个独立步骤串在同一个父任务里；子步骤结束后
        # 仍需保留父任务的账号租约，避免 Codex 入队前被其它操作插入。
        if manage_task:
            release(email)
        with _RETRYING_LOCK:
            if key:
                _STOP_REQUESTED.discard(key)
        task_status = (
            "success" if result.get("ok")
            else "partial_success" if result.get("status") == "partial_success"
            else "unsupported" if result.get("status") == "unsupported"
            else "deactivated" if result.get("status") == "deactivated"
            else "cancelled" if result.get("status") == "stopped"
            else "failed"
        )
        try:
            if manage_task:
                from core.accounts.operation_results import safe_operation_result

                failure_summary = safe_operation_result(result).summary
                account_task_store.finish_task(
                    task_id,
                    status=task_status,
                    message=(
                        setup_message
                        if task_status == "success"
                        else "成功步骤已保存，仍有未完成步骤，可重跑补齐" if task_status == "partial_success"
                        else "账号已废号，已停止账号配置" if task_status == "deactivated"
                        else "账号配置重试已停止" if task_status == "cancelled" else "账号配置重试失败"
                    ),
                    error=None if task_status == "success" else str(result.get("message") or "账号配置重试失败"),
                    result_summary={
                        "ok": bool(result.get("ok")),
                        "status": result.get("status"),
                        "message": result.get("message"),
                        "plan_check": result.get("plan_check"),
                        "password_setup": result.get("password_setup"),
                        "password_driver": result.get("password_driver"),
                        "twofa_setup": result.get("twofa_setup"),
                        "step_results": result.get("step_results"),
                        "setup_step_results": result.get("setup_step_results"),
                        "requested_steps": result.get("requested_steps"),
                        "twofa_driver": result.get("twofa_driver"),
                        "auth_source": result.get("auth_source"),
                        "browser_opened": result.get("browser_opened"),
                        "protocol_failure": result.get("protocol_failure"),
                        "fallback_failure": result.get("fallback_failure"),
                        "browser_retry_attempts": result.get("browser_retry_attempts", browser_retry_attempts),
                        "account_status_persisted": result.get("account_status_persisted"),
                        "failure_stage": failure_summary.get("failure_stage"),
                        "cause_code": failure_summary.get("cause_code"),
                        "cause_diagnostics": failure_summary.get("cause_diagnostics"),
                    },
                    route={
                        "network_route": route_summary.get("network_route"),
                        "proxy_mode": result.get("proxy_mode") or getattr(account_route, "mode", None),
                        "proxy_provider": result.get("proxy_provider") or getattr(account_route, "provider", None),
                        "proxy_region": result.get("proxy_region") or getattr(account_route, "region", None),
                        "proxy_used": route_summary.get("proxy_used"),
                    },
                    validation_method="chatgpt_account_setup",
                    **({"diagnostic": result["diagnostic"]} if "diagnostic" in result else {}),
                )
        except Exception:
            logger.exception("[账号配置重试] 写入任务实例失败：task_id=%s email=%s", task_id or "-", email)


def _run_worker_legacy(
    email: str,
    *,
    batch_label: str | None = None,
    clear_log: bool = True,
    target_log_path: str | Path | None = None,
    task_id: int | None = None,
    task_trigger: str = "manual",
    workspace_target: dict | None = None,
    resolve_workspace: bool = False,
) -> dict:
    """执行一次 Codex 补跑，并把脱敏后的关键阶段写入统一任务实例。"""
    from core.operations.diagnostics.adapters import codex as diagnostics

    oauth_observer = diagnostics.OAuthObservation()
    fh: logging.Handler | None = None
    root_logger = logging.getLogger()
    result: dict = {"status": "failed", "ok": False, "message": "Codex 补跑未返回结果"}
    account_route = None
    plan_route = None
    route_summary: dict = {}
    oauth_driver = ""
    key = (email or "").strip().lower()
    sms_batch_bound = False
    if batch_label:
        from core.sms import provider as sms_provider

        # WebUI 会在同一批次标签后追加“#序号/总数”；去掉序号后共享一次选国结果。
        sms_provider.set_sms_batch_context(f"codex-retry:{batch_label.split(' #', 1)[0]}")
        sms_batch_bound = True
    try:
        if task_id is None:
            account = db.get_account_by_email(email) or {}
            task_id = account_task_store.create_task(
                task_type="codex_retry",
                account_id=int(account.get("id") or 0) or None,
                email=email,
                trigger=str(task_trigger or "manual"),
            )
        with _RETRYING_LOCK:
            _RUNNING_THREADS[key] = threading.get_ident()
            _RESERVED_AT[key] = time.time()
        check_stop_requested(email)

        account_task_store.start_task(task_id, message="开始补跑 Codex OAuth 授权")
        if resolve_workspace and workspace_target is None:
            from core.codex.workspace_target import resolve_workspace_target

            workspace_target = resolve_workspace_target(db.get_account_by_email(email) or {})

        from core.codex.oauth import run_codex_oauth

        path = prepare_retry_log(
            target_log_path, task_id, fallback=lambda: log_path(email), clear_log=clear_log,
        )

        thread_name = threading.current_thread().name
        fh = task_run_log.TaskRunLogHandler(str(path), task_id=task_id, stage="codex")
        fh.setLevel(logging.DEBUG)
        fh.addFilter(lambda record: record.threadName == thread_name)
        root_logger.addHandler(fh)

        try:
            import config as config_pkg
            config_pkg.reload_all()
            from config import codex as codex_cfg
            from config import roxybrowser as roxy_cfg
            logger.info(
                "[Codex 补跑] 已热加载配置：CODEX_OAUTH_DRIVER=%s ROXY_OPEN_HEADLESS=%s ROXY_KEEP_BROWSER_OPEN=%s",
                getattr(codex_cfg, "CODEX_OAUTH_DRIVER", ""),
                getattr(roxy_cfg, "ROXY_OPEN_HEADLESS", ""),
                getattr(roxy_cfg, "ROXY_KEEP_BROWSER_OPEN", ""),
            )
        except Exception as exc:
            logger.warning("[Codex 补跑] 配置热加载失败，将继续使用当前内存配置：%s: %s", type(exc).__name__, exc)

        if batch_label:
            logger.info("[Codex 补跑] 批量任务：%s", batch_label)
        logger.info("[Codex 补跑] 开始：%s", email)
        logger.info(
            "[Codex 补跑] 阶段说明：获取授权地址 → 登录邮箱 → 邮箱 OTP → "
            "缺失时先补账号密码/套餐/2FA → 手机验证 → 捕获 callback → 提交/保存凭证"
        )
        check_stop_requested(email)
        from config import codex as codex_cfg
        from config import roxybrowser as roxy_cfg
        oauth_driver = str(getattr(codex_cfg, "CODEX_OAUTH_DRIVER", "protocol") or "protocol").strip().lower()
        if oauth_driver == "same_as_registration":
            oauth_driver = str(getattr(roxy_cfg, "REGISTRATION_DRIVER", "protocol") or "protocol").strip().lower()
            oauth_driver = registration_codex_driver(oauth_driver)
        _report_account_setup_event(
            task_id,
            stage="driver",
            message=f"使用 {oauth_driver or 'protocol'} 驱动执行 Codex OAuth",
            detail={"oauth_driver": oauth_driver or "protocol"},
            state="success",
        )
        from core.proxy.account_routes import acquire_account_proxy
        account = db.get_account_by_email(email) or {}
        plan_route = acquire_account_proxy(
            account_id=int(account.get("id") or 0) or None,
            email=email,
            purpose="plan-check",
            cancel=lambda: check_stop_requested(email),
        )
        try:
            _run_retry_plan_check(
                email,
                account,
                plan_route,
                task_id,
                trigger=str(task_trigger or "manual") + "_plan_check",
            )
        finally:
            plan_route.release(reason=f"plan-check-{email}")
            plan_route = None
        account_route = acquire_account_proxy(
            account_id=int(account.get("id") or 0) or None,
            email=email,
            purpose="codex-oauth",
            cancel=lambda: check_stop_requested(email),
        )
        route_summary = account_route.public_dict()
        logger.info(
            "[Codex 补跑] 账号网络：provider=%s region=%s route=%s proxy=%s",
            account_route.provider,
            account_route.region or "-",
            account_route.public_dict().get("network_route"),
            account_route.public_dict().get("proxy_used") or "-",
        )
        _report_account_setup_event(
            task_id,
            stage="network",
            message="已分配账号补跑线路",
            detail={
                "network_route": route_summary.get("network_route"),
                "proxy_mode": account_route.mode,
                "proxy_provider": account_route.provider,
                "proxy_region": account_route.region,
                "proxy_used": route_summary.get("proxy_used"),
            },
            state="success",
        )
        account = db.get_account_by_email(email) or {}
        _run_retry_plan_check(
            email,
            account,
            account_route,
            task_id,
            trigger=str(task_trigger or "manual") + "_plan_check",
        )
        needs_twofa = (
            not bool(str(account.get("totp_secret") or "").strip())
            or _totp_setup_pending(account)
        )
        from core.accounts.password_evidence import password_is_confirmed

        needs_login_password = bool(str(account.get("access_token") or "").strip()) and not password_is_confirmed(account)
        needs_roxy_setup = needs_twofa or needs_login_password
        allow_password_reset = str(task_trigger or "").strip() == "manual_sub2api_repair"

        def _checkpoint_password_reset(value: str) -> None:
            with _ACCOUNT_SETUP_DB_LOCK:
                if not db.update_account_login_password(email, value, source="password_reset"):
                    raise RuntimeError("密码重置提交后写入账号检查点失败")
            _report_account_setup_event(
                task_id,
                stage="login_password",
                message="邮箱重置新密码提交后已写入本地检查点，等待页面确认",
                detail={"saved": True, "checkpoint": "password_reset_submitted"},
                state="running",
            )

        _report_account_setup_event(
            task_id,
            stage="oauth",
            message=(
                "账号缺少账号密码/2FA，将先补齐账号配置再完成 OAuth"
                if needs_roxy_setup and oauth_driver in {"roxy", "roxybrowser", "fingerprint", "browser"}
                else "开始获取授权地址并完成邮箱、短信与 callback 流程"
            ),
            state="running",
        )
        if needs_roxy_setup and oauth_driver in {"roxy", "roxybrowser", "fingerprint", "browser"}:
            from core.codex.roxy.oauth import run_roxy_codex_oauth

            result = diagnostics.observe_oauth(
                oauth_observer, run_roxy_codex_oauth,
                email,
                proxy=(account_route.proxy_url if account_route is not None else None),
                force=True,
                before_oauth_setup=_build_roxy_account_setup(
                    email,
                    task_id,
                    proxy=(account_route.proxy_url if account_route is not None else None),
                ),
                allow_password_reset=allow_password_reset,
                on_password_reset_submitted=(_checkpoint_password_reset if allow_password_reset else None),
                **({"workspace_target": workspace_target} if workspace_target is not None else {}),
            )
        else:
            result = diagnostics.observe_oauth(
                oauth_observer, run_codex_oauth,
                email,
                proxy=(account_route.proxy_url if account_route is not None else None),
                force=True,
                allow_password_reset=allow_password_reset,
                on_password_reset_submitted=(_checkpoint_password_reset if allow_password_reset else None),
                **({"workspace_target": workspace_target} if workspace_target is not None else {}),
            )
        if account_route is not None:
            # 标准任务页需要展示补跑实际使用的平台/地区；只写公开元数据，绝不落代理凭据。
            result["proxy_provider"] = account_route.provider
            result["proxy_region"] = account_route.region
            result["proxy_mode"] = account_route.mode
        check_stop_requested(email)
        logger.info(
            "[Codex 补跑] 结果：status=%s ok=%s credential_saved=%s callback_captured=%s",
            result.get("status"), result.get("ok"), bool(result.get("file_path")), bool(result.get("callback_url")),
        )
        _report_account_setup_event(
            task_id,
            stage="oauth_result",
            message="Codex OAuth 已返回成功结果" if result.get("ok") else "Codex OAuth 返回失败结果",
            level="INFO" if result.get("ok") else "ERROR",
            detail={
                "ok": bool(result.get("ok")),
                "status": result.get("status"),
                "message": result.get("message"),
                "credential_saved": bool(result.get("file_path")),
            },
            state="success" if result.get("ok") else "failed",
        )
        result_status = result.get("status", "failed")
        if result.get("ok"):
            db.update_account_codex_status(email, "success", None)
            logger.info("[Codex 补跑] %s 成功", email)
        elif result_status == "deactivated":
            persisted = _persist_account_deactivated_result(
                email,
                result,
                source="codex_retry",
            )
            db.update_account_codex_status(email, "deactivated", result.get("message"))
            logger.warning(
                "[Codex 补跑] %s 账号已废: persisted=%s message=%s",
                email,
                persisted,
                result.get("message"),
            )
        else:
            db.update_account_codex_status(email, result_status, result.get("message"))
            logger.warning("[Codex 补跑] %s 失败: %s", email, result.get("message"))
        return result
    except (CodexRetryStopped, OperationCancelled) as exc:
        result = {"status": "stopped", "ok": False, "message": str(exc) or "用户手动停止 Codex 补跑"}
        db.update_account_codex_status(email, "stopped", result["message"])
        logger.warning("[Codex 补跑] %s 已停止: %s", email, result["message"])
        return result
    except CodexWorkspaceError as exc:
        result = {
            "status": "failed", "ok": False, "message": str(exc),
            "cause_code": exc.code, "error_category": "auth",
        }
        db.update_account_codex_status(email, "failed", result["message"])
        logger.warning("[Codex 补跑] 授权工作区未确认：%s", exc.code)
        return result
    except Exception as exc:
        if is_stop_requested(email):
            result = {"status": "stopped", "ok": False, "message": "用户手动停止 Codex 补跑"}
            db.update_account_codex_status(email, "stopped", result["message"])
            logger.warning("[Codex 补跑] %s 已停止", email)
            return result
        oauth_observer.failure(exc)
        result = {"status": "failed", "ok": False, "message": f"{type(exc).__name__}: {exc}"}
        db.update_account_codex_status(email, "failed", result["message"])
        logger.exception("[Codex 补跑] %s 异常", email)
        logger.error("[Codex 补跑] 已结束：异常失败")
        return result
    finally:
        try:
            logger.info("[Codex 补跑] 结束：%s", email)
            if fh is not None:
                root_logger.removeHandler(fh)
                fh.close()
        finally:
            if account_route is not None:
                account_route.release(reason=f"codex-oauth-{email}")
            if plan_route is not None:
                plan_route.release(reason=f"plan-check-{email}")
            release(email)
            with _RETRYING_LOCK:
                if key:
                    _STOP_REQUESTED.discard(key)
            result_status = str(result.get("status") or "failed").lower()
            task_status = (
                "success" if result.get("ok")
                else "deactivated" if result_status == "deactivated"
                else "cancelled" if result_status in {"stopped", "cancelled"}
                else "failed"
            )
            route = {
                "network_route": route_summary.get("network_route"),
                "proxy_mode": result.get("proxy_mode") or getattr(account_route, "mode", None),
                "proxy_provider": result.get("proxy_provider") or getattr(account_route, "provider", None),
                "proxy_region": result.get("proxy_region") or getattr(account_route, "region", None),
                "proxy_used": route_summary.get("proxy_used"),
            }
            try:
                from core.codex.operation_service import _safe_codex_failure_details

                account_task_store.finish_task(
                    task_id,
                    status=task_status,
                    message=(
                        "Codex 补跑成功" if task_status == "success"
                        else "Codex 补跑已停止" if task_status == "cancelled"
                        else "账号已停用" if task_status == "deactivated"
                        else "Codex 补跑失败"
                    ),
                    error=None if task_status == "success" else str(result.get("message") or "Codex 补跑失败"),
                    result_summary={
                        "ok": bool(result.get("ok")),
                        "status": result_status,
                        "message": result.get("message"),
                        "credential_saved": bool(result.get("file_path")),
                        "oauth_driver": oauth_driver or None,
                        **_safe_codex_failure_details(result),
                        **({"workspace_target": workspace_target} if workspace_target is not None else {}),
                    },
                    route=route,
                    validation_method=f"codex_oauth:{oauth_driver or 'unknown'}",
                    diagnostic=oauth_observer.finish(result, status=task_status,
                                                     control="cancelled" if task_status == "cancelled" else None),
                )
            except Exception:
                logger.exception("[Codex 补跑] 写入任务实例失败：task_id=%s email=%s", task_id or "-", email)
            if sms_batch_bound:
                from core.sms import provider as sms_provider

                sms_provider.clear_sms_batch_context()


def run_worker(
    email: str,
    *,
    batch_label: str | None = None,
    clear_log: bool = True,
    target_log_path: str | Path | None = None,
    task_id: int | None = None,
    task_trigger: str = "manual",
) -> dict:
    """旧同步入口的兼容委托；业务执行统一由 Codex operation 协调器完成。"""
    from core.codex import operation_service as codex_operation_service
    from core import operation_task_store
    from core.operations import concurrency

    parent = concurrency.current_execution()
    if parent is not None:
        if not concurrency.validate_execution(parent):
            raise concurrency.ConcurrencyPolicyError("permit_owner_lost", "Codex 内联调用缺少有效父许可")
        # 原注册/Codex 同步步骤保持调用顺序，不能持父槽入队后再等子槽。
        current = parent.claimed_run
        expected_email = str(current.get("email_snapshot") or current.get("email") or "").strip().casefold()
        expected_account = int(current.get("account_id") or 0)
        account = db.get_account_by_email(email) or {}
        if ((expected_email and expected_email != str(email).strip().casefold())
                or (expected_account and expected_account != int(account.get("id") or 0))
                or (not expected_email and not expected_account)):
            raise concurrency.ConcurrencyPolicyError("concurrency_policy_invalid", "Codex 内联调用与父许可账号不一致")
        workspace_options = {}
        if parent.task_type in {"codex_retry", "account_setup_retry", "twofa_retry"}:
            # 工作区解析也须进入 worker 的异常收口，避免兼容任务永久排队。
            workspace_options["resolve_workspace"] = True
        return _run_worker_legacy(
            email, batch_label=batch_label, clear_log=clear_log, target_log_path=target_log_path,
            task_id=task_id, task_trigger=task_trigger,
            **workspace_options,
        )

    queued = codex_operation_service.submit(email, trigger=task_trigger)
    if not queued.get("accepted"):
        if queued.get("busy") and queued.get("run_id"):
            run_id = int(queued["run_id"])
        else:
            return {
                "status": "failed",
                "ok": False,
                "message": str(queued.get("error") or "Codex operation 入队失败"),
            }
    else:
        run_id = int(queued["run_id"])
    try:
        while True:
            run = operation_task_store.get_run(run_id) or {}
            status = str(run.get("status") or "")
            if status not in {"queued", "running", "cancelling", "settling"}:
                summary = run.get("result_summary") or {}
                return {
                    **summary,
                    "status": status or "failed",
                    "ok": status == "success",
                    "message": run.get("error_message") or summary.get("message") or status,
                }
            time.sleep(0.25)
    finally:
        # 兼容调用方可能在调用前执行过旧 reserve；它不再参与 Codex 并发事实。
        release(email)
