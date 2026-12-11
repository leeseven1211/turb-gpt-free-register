"""记录一次远端 refresh grant 的意图与响应。"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from core.codex.token_refresh_contracts import (
    REQUEST_UNKNOWN,
    TASK_TYPE,
    TokenRefreshError,
    TokenRefreshReauthRequiredError,
    TokenRefreshRejectedError,
    TokenRefreshRequestUnknownError,
    _attach_remote_request_id,
    _observed_refresh_error,
    _safe_error,
)
from core.operations.diagnostics.adapters import codex as diagnostics

def request_with_receipts(
    old_refresh_token: str,
    remote_request_id: str,
    *,
    request_refresh: Callable[..., dict[str, Any]],
    config_snapshot: Mapping[str, Any] | None,
    on_remote_dispatch: Callable[[str], Any] | None,
    on_remote_response: Callable[..., Any] | None,
    on_remote_receipt: Callable[..., Any] | None,
    diagnostic_actions: list | None,
) -> dict[str, Any]:
    if on_remote_dispatch is not None:
        try:
            on_remote_dispatch(remote_request_id)
        except Exception as exc:
            error = TokenRefreshRequestUnknownError(
                f"{REQUEST_UNKNOWN}: remote intent writeback failed: {_safe_error(exc)}",
                remote_response_received=False,
                remote_request_id=remote_request_id,
            )
            raise _observed_refresh_error(
                error, "codex_refresh_receipt_write_failed", operation="codex_refresh_receipt", submitted=False,
            ) from exc
    try:
        token_response = request_refresh(
            old_refresh_token,
            config_snapshot=dict(config_snapshot or {}),
        )
    except TokenRefreshRequestUnknownError as exc:
        _attach_remote_request_id(exc, remote_request_id)
        try:
            if on_remote_response is not None:
                on_remote_response(
                    request_id=remote_request_id,
                    outcome="unknown",
                    detail={
                        "remote_response_received": bool(exc.remote_response_received),
                        "receipt_state": "unknown",
                        "terminal": False,
                    },
                )
            if on_remote_receipt is not None:
                on_remote_receipt(
                    request_id=remote_request_id,
                    outcome="unknown",
                    detail={
                        "remote_response_received": bool(exc.remote_response_received),
                        "receipt_state": "unknown",
                        "credential_persisted": bool(getattr(exc, "credential_persisted", False)),
                        "readback_confirmed": False,
                        "terminal": False,
                    },
                )
        except Exception as receipt_exc:
            raise TokenRefreshRequestUnknownError(
                f"{REQUEST_UNKNOWN}: remote receipt writeback failed: {_safe_error(receipt_exc)}",
                remote_response_received=bool(exc.remote_response_received),
                remote_request_id=remote_request_id,
            ) from receipt_exc
        raise
    except TokenRefreshReauthRequiredError as exc:
        _attach_remote_request_id(exc, remote_request_id)
        try:
            if on_remote_response is not None:
                on_remote_response(
                    request_id=remote_request_id,
                    outcome="rejected",
                    detail={
                        "remote_response_received": True,
                        "receipt_state": "response_received",
                        "terminal": False,
                    },
                )
            if on_remote_receipt is not None:
                on_remote_receipt(
                    request_id=remote_request_id,
                    outcome="rejected",
                    detail={
                        "remote_response_received": True,
                        "receipt_state": "rejected",
                        "terminal": True,
                    },
                )
        except Exception as receipt_exc:
            raise TokenRefreshRequestUnknownError(
                f"{REQUEST_UNKNOWN}: remote receipt writeback failed: {_safe_error(receipt_exc)}",
                remote_response_received=True,
                remote_request_id=remote_request_id,
            ) from receipt_exc
        raise
    except TokenRefreshRejectedError as exc:
        _attach_remote_request_id(exc, remote_request_id)
        try:
            if on_remote_response is not None:
                on_remote_response(
                    request_id=remote_request_id,
                    outcome="rejected",
                    detail={
                        "remote_response_received": True,
                        "receipt_state": "response_received",
                        "terminal": False,
                    },
                )
            if on_remote_receipt is not None:
                on_remote_receipt(
                    request_id=remote_request_id,
                    outcome="rejected",
                    detail={
                        "remote_response_received": True,
                        "receipt_state": "rejected",
                        "terminal": True,
                    },
                )
        except Exception as receipt_exc:
            raise TokenRefreshRequestUnknownError(
                f"{REQUEST_UNKNOWN}: remote receipt writeback failed: {_safe_error(receipt_exc)}",
                remote_response_received=True,
                remote_request_id=remote_request_id,
            ) from receipt_exc
        raise
    except TokenRefreshError:
        raise
    except Exception as exc:
        # This boundary is deliberately catch-all: a custom transport may
        # throw a non-requests timeout after bytes were sent. It is unknown,
        # never an ordinary failed/retryable result.
        unknown = _observed_refresh_error(TokenRefreshRequestUnknownError(
            f"{REQUEST_UNKNOWN}: refresh transport {_safe_error(exc)}",
            remote_response_received=False,
            remote_request_id=remote_request_id,
        ), "codex_refresh_transport_error")
        try:
            if on_remote_response is not None:
                on_remote_response(
                    request_id=remote_request_id,
                    outcome="unknown",
                    detail={
                        "remote_response_received": False,
                        "receipt_state": "unknown",
                        "terminal": False,
                    },
                )
            if on_remote_receipt is not None:
                on_remote_receipt(
                    request_id=remote_request_id,
                    outcome="unknown",
                    detail={
                        "remote_response_received": False,
                        "receipt_state": "unknown",
                        "credential_persisted": False,
                        "readback_confirmed": False,
                        "terminal": False,
                    },
                )
        except Exception as receipt_exc:
            raise TokenRefreshRequestUnknownError(
                f"{REQUEST_UNKNOWN}: remote receipt writeback failed: {_safe_error(receipt_exc)}",
                remote_response_received=False,
                remote_request_id=remote_request_id,
            ) from receipt_exc
        raise unknown from exc

    if diagnostic_actions is not None:
        diagnostic_actions.append(diagnostics.action(
            TASK_TYPE, request_id=remote_request_id, submission="submitted", response="received",
            business="confirmed_success",
        ))
    # An HTTP response is only an observation. It does not prove that this
    # process persisted the replacement credential, so this callback must
    # never use the terminal ``confirmed`` outcome.
    if on_remote_response is not None:
        try:
            on_remote_response(
                request_id=remote_request_id,
                outcome="received",
                detail={
                    "remote_response_received": True,
                    "receipt_state": "response_received",
                    "terminal": False,
                },
            )
        except Exception as response_exc:
            error = TokenRefreshRequestUnknownError(
                f"{REQUEST_UNKNOWN}: remote response event writeback failed: {_safe_error(response_exc)}",
                remote_response_received=True,
                remote_request_id=remote_request_id,
            )
            raise _observed_refresh_error(
                error, "codex_refresh_receipt_write_failed", operation="codex_refresh_receipt",
            ) from response_exc
    return token_response
