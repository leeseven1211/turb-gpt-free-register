"""任务结果、历史结果归一和执行回执投影。"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any

from core.operations.diagnostics.contracts import serialize_observation
from core.operations.operation_config_snapshot import _thaw
from core.operations.settlement_contracts import _freeze as freeze_settlement_json, thaw as settlement_thaw

if TYPE_CHECKING:
    from core.operations.task_gateway import OperationHandlerContext


@dataclass(frozen=True)
class OperationResult:
    """显式 handler 结果；旧回执标记保留原 Run 供后续核验。"""

    status: str
    summary: Mapping[str, Any] = field(default_factory=dict)
    message: str = ""
    error: str | None = None
    diagnostic: Mapping[str, Any] | None = field(default=None, kw_only=True, repr=False)
    diagnostic_revision: int | None = field(default=None, init=False, kw_only=True, repr=False)

    def __post_init__(self) -> None:
        if self.diagnostic is not None:
            object.__setattr__(self, "diagnostic", freeze_settlement_json(serialize_observation(self.diagnostic)))

    @classmethod
    def success(cls, summary: Mapping[str, Any] | None = None, *, message: str = "",
                diagnostic: Mapping[str, Any] | None = None) -> "OperationResult":
        return cls("success", dict(summary or {}), message, diagnostic=diagnostic)

    @classmethod
    def failed(cls, message: str, summary: Mapping[str, Any] | None = None, *,
               diagnostic: Mapping[str, Any] | None = None) -> "OperationResult":
        return cls("failed", dict(summary or {}), message, message, diagnostic=diagnostic)

    @classmethod
    def cancelled(cls, message: str = "任务已在安全检查点取消", *,
                  diagnostic: Mapping[str, Any] | None = None) -> "OperationResult":
        return cls("cancelled", {"cancelled": True}, message, message, diagnostic=diagnostic)

    @classmethod
    def request_unknown(
        cls,
        message: str = "当前步骤未保存完整回执",
        summary: Mapping[str, Any] | None = None,
        *,
        error: str | None = None,
        diagnostic: Mapping[str, Any] | None = None,
    ) -> "OperationResult":
        values = dict(summary or {})
        values.update({"outcome": "request_unknown", "reconcile_required": True})
        return cls("request_unknown", values, message, error or message, diagnostic=diagnostic)

    @classmethod
    def _from_receipt(
        cls, status: str, summary: Mapping[str, Any], message: str, error: str | None, *, receipt: Mapping[str, Any],
    ) -> "OperationResult":
        result = (cls.request_unknown(message, summary, error=error) if summary.get("outcome") == "request_unknown"
                  else cls(status, summary, message, error))
        if receipt.get("diagnostic") is not None:
            # 使用已校验的原回执快照，回执确认时不重新生成诊断。
            object.__setattr__(result, "diagnostic", freeze_settlement_json(receipt["diagnostic"]))
            object.__setattr__(result, "diagnostic_revision", receipt.get("diagnostic_revision"))
        return result

    def as_dict(self) -> dict[str, Any]:
        result = {
            "status": self.status,
            "ok": self.status == "success",
            "message": self.message,
            "error": self.error,
            "result_summary": _thaw(dict(self.summary)),
        }
        if self.diagnostic is not None:
            result["diagnostic"] = settlement_thaw(self.diagnostic)
        if self.diagnostic_revision is not None:
            result["diagnostic_revision"] = self.diagnostic_revision
        return result


def _coerce_operation_result(
    result: OperationResult | Mapping[str, Any] | None,
    *,
    status: str | None = None,
    message: str = "",
    result_summary: Mapping[str, Any] | None = None,
    error: str | None = None,
    diagnostic: Mapping[str, Any] | None = None,
) -> OperationResult:
    if isinstance(result, OperationResult):
        return replace(result, diagnostic=diagnostic) if result.diagnostic is None and diagnostic is not None else result
    if isinstance(result, Mapping):
        result_status = str(result.get("status") or status or "").strip().lower()
        summary = result.get("result_summary")
        if not isinstance(summary, Mapping):
            summary = result.get("summary") if isinstance(result.get("summary"), Mapping) else {}
        if not summary:
            summary = {
                str(key): _thaw(value) for key, value in result.items()
                if key not in {"status", "ok", "message", "error", "result_summary", "summary",
                               "diagnostic", "diagnostic_revision"}
            }
        result_message = str(result.get("message") or message or "")
        result_error = str(result.get("error") or error) if (result.get("error") or error) else None
        result_diagnostic = result.get("diagnostic", diagnostic)
        if result_status in {"unknown", "request_unknown"}:
            return OperationResult.request_unknown(
                result_message or result_error or "当前步骤未保存完整回执", dict(summary),
                error=result_error, diagnostic=result_diagnostic,
            )
        return OperationResult(result_status or "failed", dict(summary), result_message, result_error,
                               diagnostic=result_diagnostic)
    result_status = str(status or "").strip().lower()
    if not result_status:
        raise ValueError("handler 必须返回 OperationResult 或显式 status")
    if result_status in {"unknown", "request_unknown"}:
        return OperationResult.request_unknown(
            message or error or "当前步骤未保存完整回执", result_summary, error=error, diagnostic=diagnostic,
        )
    return OperationResult(result_status, dict(result_summary or {}), message, error, diagnostic=diagnostic)


def _operation_handler_result_payload(
    context: OperationHandlerContext,
    result: OperationResult,
    *,
    database_status: str | None = None,
) -> dict[str, Any]:
    if context.finished and context.last_result is not None:
        result = context.last_result
        database_status = "attention_required" if result.status == "request_unknown" else result.status
    payload = result.as_dict()
    payload.update({
        "task_id": context.task_id,
        "run_id": context.run_id,
        "source_system": context.source_system,
        "database_status": database_status or (
            "attention_required" if result.status == "request_unknown" else result.status
        ),
    })
    if result.status in {"request_unknown", "attention_required"}:
        # 业务调用方接收具体失败；数据库的待核验状态继续保护原始请求。
        payload.update({
            "status": "failed", "ok": False, "reconcile_required": True,
            "manual_reconcile": True, "next_action": "manual_reconcile",
        })
    return payload
