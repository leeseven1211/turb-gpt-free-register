# -*- coding: utf-8 -*-
"""协议重置密码（忘记密码流程）。

协议步骤：
1. 账号 AT 过期时，先跑一次现有刷新 AT，建立可重置的登录状态
2. 新会话：登录预检 -> GET /reset-password
3. POST /api/accounts/password/send-otp（空 JSON，邮箱从会话取）
4. 邮箱取码 -> POST /api/accounts/email-otp/validate
5. 生成新密码，先写本地候选检查点
6. POST /api/accounts/password/reset（sentinel flow=password_reset）
7. 用新密码重新登录校验，确认检查点后保存完整凭据并核验业务接口
"""
from __future__ import annotations

import json as json
import logging
import sys
import time as time
from urllib.parse import urlparse as urlparse

from core.accounts.liveness.protocol.legacy import _network_preflight_with_retry
from core.auth.protocol.openai_auth import (
    build_sentinel_header as build_sentinel_header,
    request_sentinel_token as request_sentinel_token,
)
from core.auth.protocol.session import BrowserSession
from core.auth.state_machine import CancellationRequested
from core.email.provider import wait_for_otp as wait_for_otp
from core.operations.diagnostics.adapters.account_setup import reset_diagnostic
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost
from core.accounts.password_setup import protocol as password_protocol
from core.accounts.password_setup import reset_authentication, reset_execution, reset_execution_evidence, reset_otp
from core.accounts.password_setup.reset_completion import (
    complete_password_reset as _complete_reset,
    validate_password_session as _validate_reset_auth,
)
from core.accounts.password_setup.reset_execution_evidence import (
    _candidate_explicitly_rejected as _candidate_explicitly_rejected,
    _error as _error,
    _has_login_cookies as _has_login_cookies,
    _manual_recovery_owner as _manual_recovery_owner,
    _password_verification_accepted as _password_verification_accepted,
    _protocol_impersonate_supported as _protocol_impersonate_supported,
    _saved_password as _saved_password,
    _session_stale as _session_stale,
)
from core.accounts.password_setup.reset_otp import _capture_reset_request_error as _capture_reset_request_error
from core.accounts.password_setup.reset_support import (
    PasswordResetAuthPageSession as PasswordResetAuthPageSession,
    ProtocolPasswordResetError as ProtocolPasswordResetError,
    check_reset_mailbox as _check_reset_mailbox,
    check_reset_page_response as check_reset_page_response,
    check_reset_response as check_reset_response,
    classify_reset_mailbox_error as classify_reset_mailbox_error,
    generate_reset_password as generate_reset_password,
    reset_send_response_diagnostics as reset_send_response_diagnostics,
)

logger = logging.getLogger(__name__)
_RESET_ENTRY = sys.modules[__name__]

_AUTH = "https://auth.openai.com"
_RESET_PAGE = _AUTH + "/reset-password"
_SEND_OTP = _AUTH + "/api/accounts/password/send-otp"
_OTP_VALIDATE = _AUTH + "/api/accounts/email-otp/validate"
_PASSWORD_RESET = _AUTH + "/api/accounts/password/reset"


def _select_reset_identity(remembered: dict, cached: dict) -> dict | None:
    return reset_execution_evidence.select_reset_identity(_RESET_ENTRY, remembered, cached)


def _refresh_before_reset(
    email: str,
    *,
    proxy,
    proxy_supplier,
    account: dict | None = None,
    password_override: str | None = None,
    refresh_driver: str | None = None,
    authenticated_context: dict | None = None,
) -> dict | None:
    return reset_authentication.refresh_before_reset(
        _RESET_ENTRY, email, proxy=proxy, proxy_supplier=proxy_supplier, account=account,
        password_override=password_override, refresh_driver=refresh_driver, authenticated_context=authenticated_context,
    )


def _send_reset_otp(session: BrowserSession, *, report=None, check=None) -> None:
    reset_otp.send_reset_otp(_RESET_ENTRY, session, report=report, check=check)


def _wait_reset_otp(email: str, after_ts: float, *, check=None) -> str:
    return reset_otp.wait_reset_otp(_RESET_ENTRY, email, after_ts, check=check)


class _RetrySendOtp(RuntimeError):
    """保留兼容：调用方按重发次数重新发起 send-otp。"""


def _run_password_verification(
    email: str,
    password: str,
    *,
    account: dict,
    proxy,
    proxy_supplier,
    identity: dict | None = None,
    refresh_driver: str | None = None,
    checkpoint=None,
) -> dict:
    return reset_authentication.run_password_verification(
        _RESET_ENTRY, email, password, account=account, proxy=proxy, proxy_supplier=proxy_supplier,
        identity=identity, refresh_driver=refresh_driver, checkpoint=checkpoint,
    )


def _prime_login_required_reset(
    session, *, email: str, password: str, landing: str,
) -> None:
    reset_authentication.prime_login_required_reset(
        _RESET_ENTRY, session, email=email, password=password, landing=landing,
    )


def run_protocol_password_reset(
    email: str,
    *,
    proxy=None,
    proxy_supplier=None,
    execution_fence=None,
    checkpoint=None,
    report=None,
    refresh_before_reset: bool = True,
    new_password: str | None = None,
    refresh_config_snapshot: dict | None = None,
    replay_mode: str = "auto",
    prime_login: bool = False,
) -> dict:
    """按可用注册快照选择来源内核，保留没有历史快照的普通改密能力。

    ``prime_login`` 用于登录页直接要求改密（``password_reset_required``）
    的账号：先在同一个认证会话里提交已保存密码，拿到 OpenAI 的
    reset-required 状态，再继续 /reset-password 流程。
    """
    from core.accounts.password_setup.replay import public_replay_result

    # 登录后重置依赖同一认证会话中的 reset-required 状态，不能按注册快照
    # 切换到普通改密的来源内核；历史候选的来源约束仍由恢复选择器校验。
    if prime_login:
        replay_mode = "compatible"
    replay_context = {"mode": replay_mode, "status": "compatible", "driver": "",
                      "snapshot": None, "reason": ""}
    result = _run_password_reset(
        email, proxy=proxy, proxy_supplier=proxy_supplier, execution_fence=execution_fence,
        checkpoint=checkpoint, report=report, refresh_before_reset=refresh_before_reset,
        new_password=new_password, refresh_config_snapshot=refresh_config_snapshot,
        replay_context=replay_context, prime_login=prime_login,
    )
    if (not result.get("ok") and replay_context.get("prior_request_unknown")
            and result.get("password_confirmed") is not True):
        # 前次未知不能因本轮发码/预检失败被投影为已明确拒绝。
        result.update(request_unknown=True, outcome="request_unknown", remote_receipt_state="unknown")
        result.setdefault("mutation_submitted", False)
        result.setdefault("action_dispatched", False)
    if "diagnostic" not in result:
        result["diagnostic"] = reset_diagnostic(result)
    return {**result, **public_replay_result(replay_context)}


def _run_password_reset(
    email: str, *, proxy=None, proxy_supplier=None, execution_fence=None,
    checkpoint=None, report=None, refresh_before_reset=True, new_password=None,
    refresh_config_snapshot=None, replay_context: dict, prime_login: bool = False,
) -> dict:
    return reset_execution.run_password_reset(
        _RESET_ENTRY, email, proxy=proxy, proxy_supplier=proxy_supplier, execution_fence=execution_fence,
        checkpoint=checkpoint, report=report, refresh_before_reset=refresh_before_reset,
        new_password=new_password, refresh_config_snapshot=refresh_config_snapshot,
        replay_context=replay_context, prime_login=prime_login,
    )
