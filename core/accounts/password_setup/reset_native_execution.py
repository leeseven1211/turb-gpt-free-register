"""使用既定设备资料执行原生密码重置。"""

from __future__ import annotations


def execute_native_reset(state):
    from core.kernels.rust.sentinel_rs import run_native_password_reset
    from core.accounts.password_setup.transport_diagnostics import (
        native_password_reset_failure_diagnostics,
    )

    def prepare_native_candidate():
        return state.prepare_candidate(
            lambda: str(state.new_password)
            if state.new_password is not None
            else state.entry.generate_reset_password(
                state.entry._saved_password(state.account),
            ),
        )

    def dispatch_native_candidate():
        if callable(state.checkpoint):
            state.checkpoint()
        state.prepare_candidate(lambda: state.recovery.checkpoint.password)
        if state.recovery.checkpoint is not None and state.recovery.checkpoint.state == "prepared":
            state.recovery.mark_started()
        # ACK may reach native even if its pipe flush later fails.
        state.remote_dispatched = True

    native = run_native_password_reset(
        state.email,
        snapshot=state.replay_snapshot,
        account=state.account,
        cached_session=None,
        proxy=state.proxy,
        prepare_candidate=prepare_native_candidate,
        before_dispatch=dispatch_native_candidate,
        wait_for_otp=lambda after_ts: state.entry._wait_reset_otp(state.email, after_ts, check=state.checkpoint),
        checkpoint=state.checkpoint,
        report=lambda stage, state, detail=None: state.note(
            stage,
            detail or "正在执行原生改密",
            state=state,
        ),
    )
    state.persist_operation_evidence(native.get("device_snapshot"))
    state.remote_dispatched = state.remote_dispatched or native.get("mutation_submitted") is True
    if native.get("reset_accepted") is not True:
        if state.remote_dispatched:
            state.mark_unknown()
        return state.entry._error(
            str(native.get("error_code") or native.get("cause_code") or "native_password_reset_failed"),
            str(native.get("error_category") or "auth"),
            message="原生改密尚未取得明确成功回执",
            stage=str(native.get("stage") or "password_reset"),
            cause_code=str(native.get("cause_code") or native.get("error_code") or "native_reset_unconfirmed"),
            retryable=bool(native.get("retryable")),
            request_unknown=bool(native.get("request_unknown")),
            mutation_submitted=state.remote_dispatched,
            rejected=state.remote_dispatched and native.get("request_unknown") is not True,
            detail=native_password_reset_failure_diagnostics(native),
        )
    state.reset_response_accepted = True
    verify = state.verify_candidate(state.recovery.checkpoint.password)
    if not state.entry._password_verification_accepted(verify):
        state.mark_unknown()
        return state.entry._error(
            "password_reset_unconfirmed",
            "auth",
            message="新密码已提交，原内核密码认证尚未完成",
            retryable=True,
            request_unknown=True,
            stage="login_password",
            cause_code=str((verify or {}).get("error") or "password_auth_evidence_missing"),
            mutation_submitted=True,
        )
    return state.finish(verify)
