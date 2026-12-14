"""围绕同一候选检查点协调密码重置与资源收尾。"""

from __future__ import annotations

from core.accounts.password_setup.reset_execution_failures import protocol_failure, recovery_failure, unexpected_failure
from core.accounts.password_setup.reset_execution_state import ResetExecutionState
from core.accounts.password_setup.reset_native_execution import execute_native_reset
from core.accounts.password_setup.reset_python_execution import execute_python_reset
from core.accounts.password_setup.reset_session import prepare_reset_session


def run_password_reset(
    entry,
    email: str,
    *,
    proxy=None,
    proxy_supplier=None,
    execution_fence=None,
    checkpoint=None,
    report=None,
    refresh_before_reset=True,
    new_password=None,
    refresh_config_snapshot=None,
    replay_context: dict,
    prime_login: bool = False,
) -> dict:
    from core import db

    email = str(email or "").strip()
    account = db.get_account_by_email(email) or {}
    if not account:
        return entry._error("account_not_found", "configuration", message="账号不存在", mutation_submitted=False)
    owner = entry._manual_recovery_owner(email, account, execution_fence)
    if owner is None:
        return entry._error(
            "password_reset_execution_fence_missing",
            "runtime",
            message="改密需要有效的账号任务执行租约",
            mutation_submitted=False,
        )
    from core.auth.browser.password_recovery import PasswordRecoverySession
    from core.storage.accounts import password_recovery as recovery_store

    recovery = PasswordRecoverySession(**owner)
    try:
        # 当前 durable Task 已确认的密码归属优先，不能被后来任务的候选接管。
        recovery.resume_manual_password_change()
        if recovery.checkpoint is None:
            recovery.resume(allow_prepared_password_add=True)
    except (entry.CancellationRequested, entry.OperationCancelled, entry.OperationLeaseLost):
        raise
    except recovery_store.PasswordRecoveryError as exc:
        from core.operations.errors import classify_task_error

        cause = classify_task_error("", error_code=f"password_recovery_{exc.code}") or {}
        return entry._error(
            "password_reset_checkpoint_failed",
            "runtime",
            message=f"改密检查点不可用：{cause.get('cause_summary') or exc.code}",
            stage="password_checkpoint",
            cause_code=exc.code,
            mutation_submitted=False,
        )
    prior_request_unknown = getattr(recovery.checkpoint, "state", "") in {"started", "unknown"}
    replay_context["prior_request_unknown"] = prior_request_unknown

    state = ResetExecutionState(
        entry,
        email=email,
        account=account,
        owner=owner,
        recovery=recovery,
        prior_request_unknown=prior_request_unknown,
        proxy=proxy,
        proxy_supplier=proxy_supplier,
        checkpoint=checkpoint,
        report=report,
        replay_context=replay_context,
        prime_login=prime_login,
        new_password=new_password,
        refresh_before_reset=refresh_before_reset,
        refresh_config_snapshot=refresh_config_snapshot,
    )
    state.load_materials()
    try:
        if callable(state.checkpoint):
            state.checkpoint()
        recovered = state.recovery.checkpoint
        if (
            recovered is not None
            and recovered.state == "confirmed"
            and getattr(recovered, "completion_pending", None) is False
        ):
            state.replay_context.update(status="completed_recheck")
            return state.entry._complete_reset(
                recovery=state.recovery,
                owner=state.owner,
                account=state.account,
                email=state.email,
                auth=None,
                proxy=state.proxy,
                checkpoint=state.checkpoint,
                report=state.report,
            )
        from core.accounts.password_setup.replay import ReplaySelectionError, select_recovery_replay_context

        try:
            state.replay_context.update(
                select_recovery_replay_context(
                    state.account,
                    recovered,
                    mode=state.replay_context["mode"],
                )
            )
        except ReplaySelectionError as exc:
            state.replay_context.update(status="unavailable", reason=exc.code)
            if isinstance(exc.detail.get("source_metadata"), dict):
                state.replay_context["source_metadata"] = exc.detail["source_metadata"]
            unknown = getattr(recovered, "state", "") in {"started", "unknown"}
            if not unknown:
                state.note(
                    "device_replay",
                    "缺少严格重放所需的注册设备证据",
                    state="failed",
                    replay_status="unavailable",
                    cause_code=exc.code,
                )
            return state.entry._error(
                exc.code,
                "device",
                message="缺少严格重放所需的注册设备证据",
                stage="device_replay",
                cause_code=exc.code,
                mutation_submitted=False,
                request_unknown=unknown,
                password_confirmed=getattr(recovered, "state", "") == "confirmed",
                detail=exc.detail,
            )
        state.replay_snapshot = state.replay_context.get("snapshot")
        state.replay_provenance = state.replay_context.get("recovery_provenance")
        if state.replay_context.get("reason"):
            state.note(
                "device_replay",
                "注册设备证据不足，本次按普通改密执行",
                state="skipped",
                replay_status=state.replay_context["status"],
                cause_code=state.replay_context["reason"],
            )
        elif state.replay_snapshot:
            state.note(
                "device_replay",
                f"已绑定注册设备证据（{state.replay_context['driver']}）",
                state="success",
                replay_status=state.replay_context["status"],
                driver=state.replay_context["driver"],
            )
        if recovered is not None and recovered.state in {"started", "unknown", "confirmed"}:
            verification = state.verify_candidate(recovered.password)
            if state.entry._password_verification_accepted(verification):
                return state.finish(verification)
            # 只有远端明确拒绝候选密码时，才以同一候选重置；不把网络、MFA 或
            # Cookie 复用等未确认结果当成密码未生效。confirmed 永远只补收尾。
            code = str((verification or {}).get("error") or "")
            if recovered.state == "confirmed" or not state.entry._candidate_explicitly_rejected(verification or {}):
                return state.entry._error(
                    "password_reset_completion_auth_failed"
                    if recovered.state == "confirmed"
                    else "password_reset_unconfirmed",
                    str((verification or {}).get("error_category") or "auth"),
                    message="密码已确认，重新登录收尾未完成"
                    if recovered.state == "confirmed"
                    else "候选密码尚未取得明确认证结果，可重跑继续核验",
                    retryable=True,
                    request_unknown=recovered.state != "confirmed",
                    password_confirmed=recovered.state == "confirmed",
                    stage="login_password",
                    cause_code=code or "password_auth_evidence_missing",
                    mutation_submitted=False,
                )

        entry._check_reset_mailbox(email)
        if state.replay_snapshot and replay_context["driver"] == "sentinel_rs" and not prime_login:
            return execute_native_reset(state)
        failure = prepare_reset_session(state)
        if failure is not None:
            return failure
        return execute_python_reset(state)
    except (entry.CancellationRequested, entry.OperationCancelled, entry.OperationLeaseLost) as exc:
        state.persist_error_evidence(exc)
        if state.remote_dispatched:
            try:
                state.mark_unknown()
            except (state.entry.CancellationRequested, state.entry.OperationCancelled, state.entry.OperationLeaseLost):
                raise
            except Exception:
                state.entry.logger.warning("[改密] 取消后未知回执状态保存失败", exc_info=True)
        raise

    except entry.ProtocolPasswordResetError as exc:
        return protocol_failure(state, exc)
    except recovery_store.PasswordRecoveryError as exc:
        return recovery_failure(state, exc)
    except Exception as exc:
        return unexpected_failure(state, exc)
    finally:
        state.close()
