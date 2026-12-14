"""密码重置异常的回执事实与失败投影。"""

from __future__ import annotations


def protocol_failure(state, exc):
    state.persist_error_evidence(exc)
    confirmed = state.recovery.checkpoint is not None and state.recovery.checkpoint.state == "confirmed"
    if state.remote_dispatched and not confirmed:
        state.mark_unknown()
    unknown = (exc.request_unknown or state.reset_response_accepted or state.pending_unknown()) and not confirmed
    if not unknown and exc.stage:
        state.note(exc.stage, str(exc), state="failed", cause_code=exc.cause_code or exc.code)
    return state.entry._error(
        exc.code,
        exc.category,
        message=str(exc),
        retryable=exc.retryable,
        request_unknown=unknown,
        stage=exc.stage,
        cause_code=exc.cause_code,
        password_confirmed=confirmed,
        detail=exc.detail,
        mutation_submitted=state.dispatched_fact(),
        rejected=state.remote_dispatched
        and not state.reset_response_accepted
        and not exc.request_unknown
        and not confirmed,
    )


def recovery_failure(state, exc):
    state.persist_error_evidence(exc)
    confirmed = state.recovery.checkpoint is not None and state.recovery.checkpoint.state == "confirmed"
    unknown = (state.remote_dispatched or state.pending_unknown()) and not confirmed
    msg = f"改密检查点或收尾写回失败：{exc.code}"
    if not unknown and state.active_stage:
        state.note(state.active_stage, msg, state="failed", cause_code=exc.code)
    return state.entry._error(
        "password_reset_checkpoint_failed",
        "runtime",
        message=msg,
        retryable=True,
        request_unknown=unknown,
        stage=state.active_stage,
        cause_code=exc.code,
        password_confirmed=confirmed,
        mutation_submitted=state.dispatched_fact(),
    )


def unexpected_failure(state, exc):
    state.persist_error_evidence(exc)
    confirmed = state.recovery.checkpoint is not None and state.recovery.checkpoint.state == "confirmed"
    if state.remote_dispatched and not confirmed:
        try:
            state.mark_unknown()
        except (state.entry.CancellationRequested, state.entry.OperationCancelled, state.entry.OperationLeaseLost):
            raise
        except Exception:
            state.entry.logger.warning("[改密] 未知回执状态保存失败", exc_info=True)
    cause = str(getattr(exc, "code", "") or type(exc).__name__)
    unknown = (state.remote_dispatched or state.pending_unknown()) and not confirmed
    msg = f"{'密码已确认，收尾' if confirmed else '改密'}在 {state.active_stage} 阶段未完成：{cause}"
    if not unknown and state.active_stage:
        state.note(state.active_stage, msg, state="failed", cause_code=cause)
    return state.entry._error(
        "password_reset_completion_failed" if confirmed else "password_reset_stage_failed",
        str(getattr(exc, "category", "") or "runtime"),
        message=msg,
        retryable=cause != "auth_page_response_headers_invalid",
        request_unknown=unknown,
        password_confirmed=confirmed,
        stage=state.active_stage,
        cause_code=cause,
        mutation_submitted=state.dispatched_fact(),
    )
