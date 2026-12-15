"""换绑执行中的账号占用、远端确认及本地账号写回。"""
from __future__ import annotations

from core.accounts.email_change.mailbox import _acquire_email_change_target, _finalize_consumed_email
from core.accounts.email_change.protocol import EmailChangeProtocol
from core.accounts.email_change.reauth import begin_change_with_optional_reauth, _remote_request_id, _safe_remote_error_detail
from core.accounts.email_change.remote_errors import RemoteRequestRejected, _safe_local_failure_message
from core.accounts.email_change.settings import _captured_proxy_source
from core.email import provider as email_provider
from core.operations import task_gateway
from core.operations.diagnostics.adapters.account_setup import email_change_diagnostic
from core.operations.runtime import OperationCancelled
from core.proxy.account_routes import acquire_account_proxy
from core.storage import accounts as db


class _DeviceIdentityAdapter:
    def __init__(self, payload: dict):
        self._payload = payload
        self.device_id = payload.get("device_id")

    def session_payload(self) -> dict:
        return self._payload


def _account_stable_identity(account_id: int):
    try:
        account = db.get_account(int(account_id)) or {}
        email = str(account.get("email") or "").strip().lower()
        if email:
            from core.accounts.device_profile_service import resolve_account_device_identity

            resolved = resolve_account_device_identity(
                int(account_id), email, target_kernel="protocol", allow_backfill=True, touch=True,
            )
            if resolved is not None:
                return _DeviceIdentityAdapter(resolved)
    except Exception:
        pass
    from core.storage.accounts.auth import ensure_account_protocol_identity

    return ensure_account_protocol_identity(int(account_id))


def _safe_readback(account_id: int, email: str, source: str, access_token: str) -> bool:
    account = db.get_account(int(account_id)) or {}
    return bool(
        str(account.get("email") or "").strip().lower() == str(email or "").strip().lower()
        and str(account.get("email_source") or "").strip().lower() == str(source or "").strip().lower()
        and str(account.get("access_token") or "").strip() == str(access_token or "").strip()
    )


def execute_change(
    context, state, *, actor_cleanup, target_auth_stack, account_id, account,
    current_email, token, source, snapshot, data,
) -> task_gateway.OperationResult | None:
    context.checkpoint()
    state.verify_request_id = _remote_request_id(context, "verify")
    if not db.claim_account_email_change(
        account_id, source, str(context.run.get("trigger") or "manual"), **state.ownership(context),
    ):
        context.report(stage="email", state="failed", message="账号已有邮箱换绑状态")
        return task_gateway.OperationResult.failed("账号已有邮箱换绑状态")
    state.account_claimed = True
    state.new_email, acquisition_failure = _acquire_email_change_target(
        context,
        account_id=account_id,
        source=source,
        current_email=current_email,
    )
    if acquisition_failure is not None:
        reason = acquisition_failure.message
        if not state.finish_failure(context, source, reason):
            return task_gateway.OperationResult.request_unknown("领取结果写回待核验")
        context.report(
            stage="email", state="failed", message=reason,
            detail=dict(acquisition_failure.summary),
        )
        return acquisition_failure
    state.target_acquired = True
    from core.auth.email_guard import checkpoint as email_auth_checkpoint, email_auth_session

    state.target_auth = target_auth_stack.enter_context(email_auth_session(state.new_email))
    if not db.mark_account_email_change_running(
        account_id, state.new_email, source=source, **state.ownership(context),
    ):
        message = "邮箱换绑准备未通过，未提交远端请求"
        context.report(stage="email", state="failed", message=message)
        if not state.finish_failure(context, source, message, release=True):
            return task_gateway.OperationResult.request_unknown("邮箱换绑占用归属待核验")
        return task_gateway.OperationResult.failed(message)
    context.report(stage="email", state="success", message="新邮箱已领取")
    state.active_stage = "network"
    context.report(stage="network", state="running", message="分配邮箱换绑线路")
    state.route = acquire_account_proxy(
        account_id=account_id,
        email=current_email,
        purpose="email-change",
        source=str(
            data.get("proxy_source")
            or _captured_proxy_source(snapshot)
            or ""
        ).strip() or None,
    )
    from core.accounts.operation_results import own_account_route
    state.route = own_account_route(context, state.route, purpose="email-change", actor_scope="owner_process")
    identity = _account_stable_identity(account_id)
    from core.auth.protocol.session import BrowserSession

    state.session = BrowserSession(
        proxy=state.route.proxy_url,
        identity=identity.session_payload(),
    )
    actor_cleanup.observe_session(state.session)
    context.report(stage="network", state="success", message="邮箱换绑线路已就绪", detail=state.route.public_dict())
    context.checkpoint()
    state.active_stage = "submit_email"
    context.report(stage="submit_email", state="running", message="发送新邮箱验证码")
    email_auth_checkpoint()
    begin = begin_change_with_optional_reauth(
        state.session,
        account_id=account_id,
        current_email=current_email,
        current_source=str(account.get("email_source") or "").strip().lower(),
        new_email=state.new_email,
        access_token=token,
        context=context,
        session_observer=actor_cleanup.observe_session,
    )
    state.session = begin.session
    actor_cleanup.observe_session(state.session)
    token = begin.access_token
    state.remote_accepted = True
    if not begin.reauthenticated:
        context.report(stage="login_password", state="skipped", message="现有 AT 满足重认证要求")
    context.checkpoint()
    state.active_stage = "email_otp"
    context.report(stage="email_otp", state="running", message="等待新邮箱验证码")
    try:
        otp = email_provider.wait_for_otp(
            state.new_email,
            after_ts=begin.after_ts,
            email_source=source,
            force_service=True,
        )
    except (task_gateway.OperationLeaseLost, OperationCancelled):
        raise
    except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
        raise
    except Exception as exc:
        context.report(
            stage="email_otp", state="failed",
            message=_safe_local_failure_message("新邮箱验证码获取失败", exc),
        )
        state.finish_failure(context, source, _safe_local_failure_message("验证码获取失败", exc), pending=True)
        return task_gateway.OperationResult.request_unknown(
            "begin 已发送验证码，但新邮箱结果待核验",
            diagnostic=email_change_diagnostic("otp", exc=exc),
        )
    context.checkpoint()
    context.report(stage="email_otp", state="success", message="新邮箱验证码已获取")
    state.active_stage = "submit_email"
    protocol = EmailChangeProtocol()
    prepared_verify = protocol.prepare_verify(state.session, token, state.new_email, otp)
    context.remote_request_started(
        "change_email.verify",
        request_id=state.verify_request_id,
        detail={"account_id": account_id},
    )
    verify_entered = False
    try:
        email_auth_checkpoint()
        verify_entered = True
        protocol.verify(state.session, token, state.new_email, otp, prepared=prepared_verify)
    except task_gateway.OperationLeaseLost:
        raise
    except OperationCancelled:
        raise
    except RemoteRequestRejected as exc:
        context.remote_request_receipt(
            outcome="rejected",
            action="change_email.verify",
            request_id=state.verify_request_id,
            detail={
                "response_observed": True,
                **_safe_remote_error_detail(exc),
            },
        )
        if not state.finish_failure(context, source, str(exc), release=True):
            return task_gateway.OperationResult.request_unknown("邮箱换绑拒绝回执待核验")
        context.report(stage="submit_email", state="failed", message="新邮箱验证码未通过", detail=_safe_remote_error_detail(exc))
        return task_gateway.OperationResult.failed(
            "新邮箱验证码未通过", {"error_code": "email_otp_rejected"},
            diagnostic=email_change_diagnostic("verify_reject", request_id=state.verify_request_id, exc=exc),
        )
    except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
        raise
    except Exception as exc:
        context.remote_request_receipt(
            outcome="unknown",
            action="change_email.verify",
            request_id=state.verify_request_id,
            detail={
                "response_observed": False,
                "exception_type": type(exc).__name__,
                **_safe_remote_error_detail(exc),
            },
        )
        state.finish_failure(context, source, _safe_local_failure_message("换绑结果待核验", exc), pending=True)
        return task_gateway.OperationResult.request_unknown(
            "verify 请求结果待核验",
            diagnostic=email_change_diagnostic(
                "verify_unknown" if verify_entered else "verify_prepare",
                request_id=state.verify_request_id, exc=exc,
            ),
        )
    context.remote_request_receipt(
        outcome="response_received",
        action="change_email.verify",
        request_id=state.verify_request_id,
        detail={"response_observed": True, "remote_result_confirmed": True},
    )
    context.report(stage="submit_email", state="success", message="新邮箱验证码验证成功")
    state.active_stage = "complete"
    state.closeout_boundary = "writeback_prepare"
    context.report(stage="complete", state="running", message="确认邮箱换绑本地写回与资源收口")
    state.closeout_boundary = "material_prepare"
    material_line = email_provider.email_material_line(state.new_email, source)
    state.closeout_boundary = "writeback_prepare"
    email_auth_checkpoint()
    state.closeout_boundary = "writeback"
    writeback_saved = db.finish_account_email_change(
        account_id,
        ok=True,
        new_email=state.new_email,
        source=source,
        material_line=material_line,
        access_token=token,
        **state.ownership(context),
    )
    if writeback_saved:
        state.closeout_boundary = "readback"
    if not writeback_saved or not _safe_readback(account_id, state.new_email, source, token):
        context.remote_request_receipt(
            outcome="local_commit_required",
            action="change_email.verify",
            request_id=state.verify_request_id,
            detail={
                "response_observed": True,
                "remote_result_confirmed": True,
                "local_business_writeback_confirmed": False,
                "local_readback_confirmed": False,
            },
        )
        return task_gateway.OperationResult.request_unknown(
            "远端换绑成功但本地写回未确认",
            diagnostic=email_change_diagnostic(state.closeout_boundary, request_id=state.verify_request_id),
        )
    state.writeback_confirmed = True
    state.email_closeout = _finalize_consumed_email(state.new_email, account_id, source)
    context.remote_request_receipt(
        outcome="confirmed",
        action="change_email.verify",
        request_id=state.verify_request_id,
        detail={
            "response_observed": True,
            "remote_result_confirmed": True,
            "local_business_writeback_confirmed": True,
            "local_readback_confirmed": True,
            "email_closeout_status": state.email_closeout["status"],
        },
    )
    context.report(
        stage="complete",
        state="success",
        message=(
            "邮箱换绑本地写回已确认，邮箱已收口"
            if state.email_closeout["status"] == "success"
            else "邮箱换绑本地写回已确认，但邮箱服务收口失败"
        ),
        detail={"email_closeout": state.email_closeout},
    )
    if state.email_closeout["status"] != "success":
        context.report(
            stage="complete", level="warning",
            message="邮箱服务收口失败，邮箱换绑本地写回已确认",
            detail={"email_closeout": state.email_closeout},
        )
