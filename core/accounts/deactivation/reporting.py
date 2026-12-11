"""封号邮件扫描的操作回执和取消检查。"""
from __future__ import annotations

import logging

from core.operations.reporter import TaskReporter
from core.operations.runtime import OperationCancelled

logger = logging.getLogger("core.deactivation_mail_service")


class _ReporterAdapter:
    """Route mailbox scan progress through the shared operation context."""

    def __init__(self, task_id: int | None, context=None):
        self._legacy = TaskReporter(task_id) if context is None else None
        self._context = context

    def start(self, message: str = "开始执行") -> None:
        if self._context is None:
            self._legacy.start(message)
            self._legacy.stage("preflight", "running", message)
        else:
            self._context.report(stage="preflight", state="running", message=message)

    def stage(self, stage: str, state: str, message: str, **kwargs) -> None:
        if self._context is None:
            self._legacy.stage(stage, state, message, **kwargs)
        else:
            self._context.report(stage=stage, state=state, message=message, **kwargs)

    def note(self, message: str, *, stage: str = "event", **kwargs) -> None:
        if self._context is None:
            self._legacy.note(message, stage=stage, **kwargs)
        else:
            self._context.report(stage=stage, message=message, **kwargs)

    def finish(self, *, status: str, message: str, **kwargs) -> None:
        if self._context is None:
            self._legacy.finish(status=status, message=message, **kwargs)
            return
        summary = dict(kwargs.get("result_summary") or {})
        for key in ("route", "validation_method"):
            if kwargs.get(key) is not None:
                summary[key] = kwargs[key]
        self._context.finish(
            status=status,
            message=message,
            error=kwargs.get("error"),
            result_summary=summary,
            diagnostic=kwargs.get("diagnostic"),
        )


def _checkpoint(context, message: str = "用户手动停止封号邮件扫描") -> None:
    if context is not None:
        context.checkpoint(message)
        # ``CancellationToken`` deliberately rate-limits ordinary polls. A
        # maintenance checkpoint immediately after the shared IMAP call must
        # force a fresh read before fanout, otherwise a cancellation arriving
        # during that call could be silently missed by the cached result.
        if context.is_cancel_requested(force=True):
            raise OperationCancelled(message)


_SCAN_PROVIDER_REASONS = {
    "signal_scan_unsupported": "mailbox_scan_unsupported",
    "api_version_retired": "mailbox_scan_unsupported",
    "signal_receipt_invalid": "mailbox_scan_response_invalid",
    "signal_scan_failed": "mailbox_scan_failed",
    "butler_transport_connection": "butler_transport_connection",
    "butler_transport_timeout": "butler_transport_timeout",
    "butler_transport_failed": "butler_transport_failed",
    "butler_response_not_json": "butler_response_not_json",
    "butler_response_invalid": "butler_response_invalid",
    "invalid_api_key": "invalid_api_key",
    "permission_denied": "permission_denied",
    "rate_limited": "http_rate_limited",
}


def _provider_failure_code(code):
    return _SCAN_PROVIDER_REASONS.get(code, "mailbox_scan_failed") if isinstance(code, str) else "mailbox_scan_failed"
