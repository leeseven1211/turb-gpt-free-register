"""沿当前 Python 会话完成验证码与密码重置派发。"""

from __future__ import annotations


def execute_python_reset(state):
    from core.storage.accounts import password_recovery as recovery_store

    from config import email as email_cfg

    attempts = 1 + max(0, int(getattr(email_cfg, "OTP_RESEND_COUNT", 1) or 0))
    otp_code = None
    last_otp_error = None
    for attempt in range(1, attempts + 1):
        if callable(state.checkpoint):
            state.checkpoint()
        otp_after_ts = state.entry.time.time()
        try:
            state.entry._send_reset_otp(state.session, report=state.report)
        except (state.entry.CancellationRequested, state.entry.OperationCancelled, state.entry.OperationLeaseLost):
            raise
        except state.entry.ProtocolPasswordResetError:
            raise
        except Exception as exc:  # noqa: BLE001
            try:
                diagnostics = state.entry._capture_reset_request_error(exc)
            except Exception:
                diagnostics = None
            if (
                not isinstance(diagnostics, dict)
                or diagnostics.get("native_wreq_error") is not True
                or diagnostics.get("native_category") != "request"
            ):
                raise
            diagnostics = dict(diagnostics)
            diagnostics.update(operation="email_otp_send", response_observed=False)
            raise state.entry.ProtocolPasswordResetError(
                "password_reset_request_failed",
                "重置密码发码请求未完成，未收到远端响应",
                stage="email_otp",
                category="network",
                cause_code="password_reset_request_failed",
                retryable=True,
                detail=diagnostics,
            ) from None
        state.note("password_reset_otp", f"发码请求返回，开始等待重置验证码（{attempt}/{attempts}）")
        try:
            otp_code = state.entry._wait_reset_otp(state.email, otp_after_ts, check=state.checkpoint)
            break
        except (state.entry.CancellationRequested, state.entry.OperationCancelled, state.entry.OperationLeaseLost):
            raise
        except state.entry.ProtocolPasswordResetError as exc:
            last_otp_error = exc
            if exc.code != "password_reset_otp_timeout":
                raise
            if attempt >= attempts:
                break
            state.note("password_reset_otp", f"验证码未到，重新发送（{attempt}/{attempts}）")
    if not otp_code:
        if last_otp_error is not None:
            raise last_otp_error
        state.note(
            "password_reset_otp", "等待本轮重置验证码超时", state="failed", cause_code="password_reset_otp_timeout"
        )
        return state.entry._error(
            "password_reset_otp_timeout", "email", stage="wait_otp", message="等待本轮重置验证码超时", retryable=True
        )

    headers = state.session.get_auth_headers(referer=state.entry._AUTH + "/email-verification")
    response = state.session.post(
        state.entry._OTP_VALIDATE,
        headers=headers,
        data=state.entry.json.dumps({"code": otp_code}),
        allow_redirects=False,
    )
    payload = state.entry.check_reset_response(response, stage="validate_otp")
    observe_payload = getattr(state.session, "observe_payload", None)
    if callable(observe_payload):
        observe_payload(payload)
    continue_url = state.entry.password_protocol._continuation(payload)
    if continue_url:
        from core.accounts.credentials import get_account_totp_secret_candidate

        if state.entry.password_protocol._is_mfa_page(continue_url):
            continue_url = state.entry.password_protocol._verify_mfa(
                state.session,
                payload,
                continue_url,
                get_account_totp_secret_candidate(state.account),
                checkpoint=state.checkpoint,
            )
        state.entry.password_protocol._follow_password_page(
            state.session,
            continue_url,
            referer=state.entry._AUTH + "/email-verification",
            checkpoint=state.checkpoint,
        )
    elif (payload.get("page") or {}).get("type") not in {"new_password", "password_reset"}:
        raise state.entry.ProtocolPasswordResetError(
            "password_reset_page_unconfirmed",
            "验码后尚未确认进入新密码步骤",
            stage="validate_otp",
            category="auth",
            cause_code="reset_page_missing",
            retryable=True,
        )
    state.note("password_reset_otp", "重置验证码校验通过", state="success")
    state.note("password_reset", "验证码通过，准备提交新密码")

    try:
        password = state.prepare_candidate(
            lambda: str(state.new_password)
            if state.new_password is not None
            else state.entry.generate_reset_password(
                state.entry._saved_password(state.account),
            ),
        )
    except (state.entry.CancellationRequested, state.entry.OperationCancelled, state.entry.OperationLeaseLost):
        raise
    except recovery_store.PasswordRecoveryError as exc:
        return state.entry._error(
            "password_reset_checkpoint_failed",
            "runtime",
            message=f"新密码候选写入失败：{exc.code}",
        )
    state.note("login_password", "新密码候选已写入本地，正在提交重置", checkpoint="password_reset_submitted")

    sentinel = state.entry.request_sentinel_token(state.session, "password_reset")
    sentinel_header, so_header = state.entry.build_sentinel_header(state.session, sentinel, "password_reset")
    headers = state.session.get_auth_headers(referer=state.entry._AUTH + "/reset-password/new-password")
    headers["openai-sentinel-token"] = sentinel_header
    if so_header:
        headers["openai-sentinel-so-token"] = so_header
    if state.replay_snapshot:
        # 原设备检查必须先于 started/派发事实，避免本地拒绝被记为远端未知。
        state.session._check()
    try:
        # unknown 重跑仍沿用同一候选，但每次最终 POST 前重新校验 Run 与租约。
        password = state.prepare_candidate(lambda: password)
        if state.recovery.checkpoint is not None and state.recovery.checkpoint.state == "prepared":
            state.recovery.mark_started()
    except (state.entry.CancellationRequested, state.entry.OperationCancelled, state.entry.OperationLeaseLost):
        raise
    except recovery_store.PasswordRecoveryError as exc:
        return state.entry._error(
            "password_reset_checkpoint_failed",
            "runtime",
            message=f"最终提交前检查点校验失败：{exc.code}",
        )
    state.remote_dispatched = True
    response = state.session.post(
        state.entry._PASSWORD_RESET,
        headers=headers,
        data=state.entry.json.dumps({"password": password}),
        allow_redirects=False,
    )
    state.entry.check_reset_response(response, stage="reset", result_unknown=True)
    state.reset_response_accepted = True
    state.note("password_reset", "重置请求已接受，开始用新密码重新登录验证", state="success")

    verify = state.verify_candidate(password)
    if not state.entry._password_verification_accepted(verify):
        state.mark_unknown()
        return state.entry._error(
            "password_reset_unconfirmed",
            "auth",
            message="新密码已提交，但未取得明确的密码认证成功证据",
            retryable=True,
            request_unknown=True,
            stage="login_password",
            cause_code=str((verify or {}).get("error") or "password_auth_evidence_missing"),
            mutation_submitted=True,
        )
    return state.finish(verify)
