"""邮箱换绑的 Recent Login 与开始换绑请求回执。"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Mapping

from core.accounts.email_change.protocol import EmailChangeProtocol
from core.accounts.email_change.remote_errors import RemoteRequestRejected, RemoteRequestUnknown
from core.operations import task_gateway
from core.operations.runtime import OperationCancelled

if TYPE_CHECKING:
    from core.auth.protocol.session import BrowserSession


@dataclass(frozen=True)
class BeginChangeResult:
    session: BrowserSession
    access_token: str
    after_ts: float
    reauthenticated: bool = False


def _is_reauth_required(exc: BaseException) -> bool:
    # The change-email begin endpoint uses a bare 401 for an expired or stale
    # authenticated session.  It is safe to recover here because this helper
    # is only called for the initial begin request, before a new-email write
    # has been accepted; the verify request never enters this branch.
    if isinstance(exc, RemoteRequestRejected) and int(getattr(exc, "http_status", 0) or 0) == 401:
        return True
    error_code = str(getattr(exc, "remote_error_code", "") or "").strip().lower()
    normalized_code = error_code.replace("-", "_").replace(" ", "_")
    if normalized_code in {"reauth_required", "recent_login_required", "step_up_required"}:
        return True
    text = str(exc or "").strip().lower()
    normalized_text = text.replace("-", "_")
    return any(marker in normalized_text for marker in (
        "reauth_required",
        "recent_login_required",
        "recent login required",
        "step_up_required",
    ))


def _safe_remote_error_detail(exc: BaseException) -> dict[str, Any]:
    detail: dict[str, Any] = {}
    http_status = getattr(exc, "http_status", None)
    if http_status is not None:
        detail["http_status"] = int(http_status)
    error_code = str(getattr(exc, "remote_error_code", "") or "").strip()
    if error_code:
        detail["remote_error_code"] = error_code[:120]
    content_type = str(getattr(exc, "response_content_type", "") or "").strip()
    if content_type:
        detail["response_content_type"] = content_type[:80]
    server = str(getattr(exc, "response_server", "") or "").strip()
    if server:
        detail["response_server"] = server[:80]
    response_error_shape = str(getattr(exc, "response_error_shape", "") or "").strip()
    if response_error_shape:
        detail["response_error_shape"] = response_error_shape[:80]
    response_error_hints = tuple(getattr(exc, "response_error_hints", ()) or ())
    if response_error_hints:
        detail["response_error_hints"] = list(response_error_hints[:12])
    if bool(getattr(exc, "cf_mitigated", False)):
        detail["cf_mitigated"] = True
    if bool(getattr(exc, "cf_ray_present", False)):
        detail["cf_ray_present"] = True
    return detail


def _access_token(value: Mapping[str, Any] | None) -> str:
    data = value if isinstance(value, Mapping) else {}
    return str(data.get("access_token") or data.get("accessToken") or "").strip()


def _remote_request_id(context, phase: str) -> str:
    return f"email-change:{int(context.run_id)}:{phase}:{uuid.uuid4().hex}"


def _record_begin_success_receipt(context, *, request_id: str | None) -> None:
    """Persist a successful begin response without downgrading it to failure.

    Once ``begin`` returned successfully, losing the lease or failing the local
    receipt write makes the remote state unknown.  The caller must retain the
    allocated mailbox for reconciliation instead of releasing it for reuse.
    """
    if context is None:
        return
    try:
        context.remote_request_receipt(
            outcome="response_received",
            action="change_email.begin",
            request_id=request_id,
            detail={
                "response_observed": True,
                "remote_result_confirmed": True,
                "phase_complete": True,
            },
        )
    except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
        raise
    except Exception as exc:
        raise RemoteRequestUnknown("begin 已成功但本地回执未确认") from exc


def begin_change_with_optional_reauth(
    session: BrowserSession,
    *,
    account_id: int,
    current_email: str,
    current_source: str,
    new_email: str,
    access_token: str,
    context=None,
    session_observer=None,
) -> BeginChangeResult:
    """Try begin once, then perform one explicit Recent Login if required."""
    protocol = EmailChangeProtocol()
    token = str(access_token or "").strip()
    after_ts = time.time()
    first_prepared = protocol.prepare_begin(session, token, new_email)
    first_request_id = _remote_request_id(context, "begin") if context is not None else None
    if context is not None:
        context.remote_request_started(
            "change_email.begin",
            request_id=first_request_id,
            detail={"account_id": int(account_id), "phase": "initial"},
        )
    try:
        protocol.begin(session, token, new_email, prepared=first_prepared)
    except task_gateway.OperationLeaseLost:
        raise
    except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
        raise
    except Exception as exc:
        if not _is_reauth_required(exc):
            if context is not None:
                context.remote_request_receipt(
                    outcome="rejected" if isinstance(exc, RemoteRequestRejected) else "unknown",
                    action="change_email.begin",
                    request_id=first_request_id,
                    detail={
                        "response_observed": isinstance(exc, RemoteRequestRejected),
                        "reauth_required": False,
                        "exception_type": type(exc).__name__,
                        **_safe_remote_error_detail(exc),
                    },
                )
                if not isinstance(exc, RemoteRequestRejected):
                    raise RemoteRequestUnknown("begin 请求结果待确认") from exc
            raise

        if context is not None:
            context.remote_request_receipt(
                outcome="rejected",
                action="change_email.begin",
                request_id=first_request_id,
                detail={
                    "response_observed": True,
                    "reauth_required": True,
                    **_safe_remote_error_detail(exc),
                },
            )
            context.report(
                stage="login_password",
                state="running",
                message="服务端要求 Recent Login，验证当前邮箱",
            )
        try:
            recent = perform_recent_login(
                session,
                email=current_email,
                email_source=current_source,
                access_token=token,
            )
        except (task_gateway.OperationLeaseLost, OperationCancelled):
            raise
        except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
            raise
        except Exception as recent_exc:
            if context is not None:
                context.report(stage="login_password", state="failed", message="Recent Login 验证失败")
            # The first begin was explicitly rejected; Recent Login has not
            # crossed the email-change write boundary.
            raise RemoteRequestRejected(
                f"Recent Login 失败: {type(recent_exc).__name__}"
            ) from recent_exc
        recent_session = recent.get("protocol_session") if isinstance(recent, Mapping) else None
        if recent_session is not None and callable(session_observer):
            session_observer(recent_session)
        token = _access_token(recent)
        if not token:
            if context is not None:
                context.report(stage="login_password", state="failed", message="Recent Login 未返回新的 access_token")
            raise RemoteRequestRejected("Recent Login 未返回新的 access_token")
        if recent_session is None:
            if context is not None:
                context.report(stage="login_password", state="failed", message="Recent Login 未返回新的协议会话")
            raise RemoteRequestRejected("Recent Login 未返回新的协议会话")
        if context is not None:
            context.report(stage="login_password", state="success", message="已完成 Recent Login 重认证")
        session = recent_session
        after_ts = time.time()
        second_prepared = protocol.prepare_begin(session, token, new_email)
        second_request_id = _remote_request_id(context, "begin-reauth") if context is not None else None
        if context is not None:
            context.remote_request_started(
                "change_email.begin",
                request_id=second_request_id,
                detail={"account_id": int(account_id), "phase": "recent_login"},
            )
        try:
            protocol.begin(session, token, new_email, prepared=second_prepared)
        except task_gateway.OperationLeaseLost:
            raise
        except RemoteRequestRejected as second_exc:
            if context is not None:
                context.remote_request_receipt(
                    outcome="rejected",
                    action="change_email.begin",
                    request_id=second_request_id,
                    detail={
                        "response_observed": True,
                        "phase": "recent_login",
                        **_safe_remote_error_detail(second_exc),
                    },
                )
            raise
        except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
            raise
        except Exception as second_exc:
            if context is not None:
                context.remote_request_receipt(
                    outcome="unknown",
                    action="change_email.begin",
                    request_id=second_request_id,
                    detail={
                        "response_observed": False,
                        "phase": "recent_login",
                        **_safe_remote_error_detail(second_exc),
                    },
                )
                raise RemoteRequestUnknown("begin 重认证后请求结果待确认") from second_exc
            raise
        _record_begin_success_receipt(context, request_id=second_request_id)
        return BeginChangeResult(session, token, after_ts, True)
    _record_begin_success_receipt(context, request_id=first_request_id)
    return BeginChangeResult(session, token, after_ts, False)


def perform_recent_login(*args, **kwargs):
    """Lazy adapter to keep protocol imports patchable and cycle-free."""
    from core.accounts.liveness.protocol.legacy import perform_recent_login as _perform_recent_login

    return _perform_recent_login(*args, **kwargs)
