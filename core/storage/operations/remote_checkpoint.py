"""持久化远端请求意图、回执与审计事件。"""

from __future__ import annotations

import uuid
from typing import Any

from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations import common as _common
from core.storage.operations.remote_checkpoint_fence import (
    _is_accountless_manual_upload,
    _remote_checkpoint_fence,
)
from sqlalchemy import func, insert, update
from core.storage.orm.operation_entities import OperationEvent, OperationRun
from core.storage.orm.operation_commands import columns, first, operation_session


_REMOTE_INTENT_KINDS = frozenset({"remote_write", "read"})


_REMOTE_RECEIPT_OUTCOMES = frozenset({
    "confirmed", "rejected", "unknown", "response_received",
    "local_commit_required", "not_submitted",
})


def _remote_write_checkpoint(data: Any) -> dict:
    payload = _common._decode(data)
    intent = payload.get("remote_intent") if isinstance(payload, dict) else None
    if isinstance(intent, dict) and intent.get("kind") == "remote_write":
        return intent
    return {}


def _remote_checkpoint_event(
    cur,
    run: dict,
    *,
    event_type: str,
    message: str,
    detail: dict[str, Any],
) -> None:
    event_uuid = uuid.uuid4().hex
    with operation_session(cur.connection) as session:
        session.execute(insert(OperationEvent).values(
            event_uuid=event_uuid, task_id=int(run["task_id"]), run_id=int(run["id"]),
            source_system=str(run.get("source_system") or "native_operations"), source_id=event_uuid,
            level="WARNING" if "unknown" in event_type else "INFO",
            stage="reconcile" if "unknown" in event_type else "remote_request",
            event_type=event_type, message=_common._text(message, 1400), detail=_common._decode(_common._json(detail)),
        ))


def record_remote_intent(
    run_id: int,
    *,
    execution_id: str,
    lease_token: str | None = None,
    action: str,
    intent_kind: str = "remote_write",
    request_id: str | None = None,
    detail: dict | None = None,
) -> dict:
    """调用远端前先持久化动作、请求标识与脱敏的元数据。

    远端写检查点校验所属账号租约；无账号手动上传校验当前任务代际。
    凭证和远端响应正文不进入检查点。
    """
    kind = str(intent_kind or "remote_write").strip().lower()
    if kind not in _REMOTE_INTENT_KINDS:
        raise ValueError(f"不支持的 remote intent 类型: {kind!r}")
    action_value = _common._text(action, 160).strip() or "remote_operation"
    request_value = _common._text(request_id, 240).strip() if request_id else ""
    safe_detail = _common._scrub(detail or {})
    with _common._connect() as conn, conn.cursor() as cur, bulk_execution.fact_update(bulk_fact_work(conn), int(run_id)):
        run = _remote_checkpoint_fence(
            cur, int(run_id), execution_id=execution_id, lease_token=lease_token,
            require_lease=kind == "remote_write",
            allow_accountless_upload=action_value == "sub2api_manual_upload",
        )
        previous_intent = _remote_write_checkpoint(run.get("data"))
        previous_receipt = str(
            previous_intent.get("receipt_state") or previous_intent.get("state") or "started"
        )
        previous_data = _common._decode(run.get("data"))
        previous_receipt_row = (
            previous_data.get("remote_receipt")
            if isinstance(previous_data, dict) else None
        )
        previous_receipt_detail = (
            previous_receipt_row.get("detail")
            if isinstance(previous_receipt_row, dict) else None
        )
        phase_complete = isinstance(previous_receipt_detail, dict) and any(
            value is True or str(value).strip().lower() in {"1", "true", "yes", "confirmed"}
            for key, value in previous_receipt_detail.items()
            if key in {"phase_complete", "allow_next_intent"}
        )
        if previous_intent and previous_receipt not in {"confirmed", "rejected", "not_submitted"} and not (
            previous_receipt == "response_received" and phase_complete
        ):
            raise ValueError("前一个远端写请求尚未核验，不能覆盖其 checkpoint")
        intent = {
            "action": action_value,
            "kind": kind,
            "state": "started",
            "receipt_state": "started",
            "started_at": _common._now().isoformat(),
        }
        if request_value:
            intent["request_id"] = request_value
        if safe_detail:
            intent["detail"] = safe_detail
        updated = first(conn, update(OperationRun).values(
            data=OperationRun.data.op("||")(_common._decode(_common._json({"remote_intent": intent}))), heartbeat_at=func.now(),
        ).where(OperationRun.id == int(run_id), OperationRun.execution_id == str(execution_id)).returning(*columns(OperationRun)))
        _remote_checkpoint_event(
            cur, updated,
            event_type="remote.request_started",
            message=f"远端请求边界已记录：{action_value}",
            detail={
                "action": action_value,
                "intent_kind": kind,
                "request_id": request_value or None,
                "execution_id": str(execution_id),
            },
        )
    return _common._row(updated) or {}


def record_remote_receipt(
    run_id: int,
    *,
    execution_id: str,
    lease_token: str | None = None,
    outcome: str | None = None,
    receipt_state: str | None = None,
    action: str | None = None,
    request_id: str | None = None,
    detail: dict | None = None,
) -> dict:
    """Persist a remote response without closing the Run.

    ``response_received`` (with ``received``/``response_observed``/``accepted``
    aliases) means only that an HTTP response was observed.  A positive
    response whose local writeback has not completed is represented by
    ``local_commit_required``.  ``confirmed`` is accepted only when the caller
    explicitly proves remote confirmation, local business writeback, and a
    local readback.  A crash before :func:`finish_run` still requires
    reconciliation for every non-rejected write checkpoint, including
    ``confirmed``; the receipt never makes a Run terminal by itself.

    ``not_submitted`` 只接受明确的未派发、未提交证据，允许前置失败结束当前
    认证边界；已有响应或未确认结果不能被改写成未提交。
    """
    outcome_value = str(receipt_state or outcome or "unknown").strip().lower()
    outcome_value = {
        "received": "response_received",
        "response_observed": "response_received",
        "accepted": "response_received",
    }.get(outcome_value, outcome_value)
    if outcome_value not in _REMOTE_RECEIPT_OUTCOMES:
        raise ValueError(f"不支持的 remote receipt outcome: {outcome_value!r}")
    action_value = _common._text(action, 160).strip() if action else ""
    request_value = _common._text(request_id, 240).strip() if request_id else ""
    raw_detail = dict(detail or {})
    if outcome_value == "not_submitted" and not (
        raw_detail.get("mutation_submitted") is False
        and raw_detail.get("action_dispatched") is False
    ):
        raise ValueError("未提交回执必须明确证明 mutation_submitted=false 和 action_dispatched=false")
    if outcome_value == "confirmed":
        def _confirmed_marker(*names: str) -> bool:
            for name in names:
                value = raw_detail.get(name)
                if value is True:
                    return True
                if isinstance(value, str) and value.strip().lower() in {
                    "1", "true", "yes", "confirmed",
                }:
                    return True
            return False

        if not _confirmed_marker(
            "remote_result_confirmed", "remote_response_confirmed", "remote_confirmed",
        ):
            raise ValueError(
                "confirmed receipt 必须明确 remote_result_confirmed=true"
            )
        if not _confirmed_marker(
            "local_business_writeback_confirmed", "local_writeback_confirmed",
            "local_commit_confirmed",
        ):
            raise ValueError(
                "confirmed receipt 必须明确 local_business_writeback_confirmed=true"
            )
        if not _confirmed_marker("local_readback_confirmed", "local_readback"):
            raise ValueError(
                "confirmed receipt 必须明确 local_readback_confirmed=true"
            )
    safe_detail = _common._scrub(raw_detail)
    with _common._connect() as conn, conn.cursor() as cur, bulk_execution.fact_update(bulk_fact_work(conn), int(run_id)):
        run = _remote_checkpoint_fence(
            cur, int(run_id), execution_id=execution_id, lease_token=lease_token,
            require_lease=False,
        )
        data = _common._decode(run.get("data"))
        data = dict(data) if isinstance(data, dict) else {}
        intent = data.get("remote_intent")
        if not isinstance(intent, dict):
            raise ValueError("remote receipt 缺少对应的 remote_request_started")
        intent = dict(intent)
        intent_action = str(intent.get("action") or "")
        if intent.get("kind") == "remote_write" and not str(lease_token or "").strip() and not (
            intent_action == "sub2api_manual_upload" and _is_accountless_manual_upload(cur, run)
        ):
            raise PermissionError("remote write receipt 必须持有账号 lease")
        if action_value and intent_action and action_value != intent_action:
            raise ValueError("remote receipt action 与 intent 不匹配")
        action_value = action_value or intent_action or "remote_operation"
        if request_value and intent.get("request_id") and request_value != str(intent["request_id"]):
            raise ValueError("remote receipt request_id 与 intent 不匹配")
        if not request_value:
            request_value = str(intent.get("request_id") or "")
        previous_receipt = str(intent.get("receipt_state") or intent.get("state") or "started")
        if previous_receipt == "confirmed" and outcome_value != "confirmed":
            raise ValueError("已确认的远端写回执不能降级或改为 rejected")
        if outcome_value == "not_submitted" and previous_receipt not in {
            "started", "not_submitted",
        }:
            raise ValueError("已记录响应或未确认结果的请求不能改成未提交回执")
        intent["state"] = outcome_value
        intent["receipt_state"] = outcome_value
        intent["receipt_at"] = _common._now().isoformat()
        receipt = {
            "action": action_value,
            "outcome": outcome_value,
            "receipt_state": outcome_value,
            "received_at": _common._now().isoformat(),
        }
        if request_value:
            receipt["request_id"] = request_value
        if safe_detail:
            receipt["detail"] = safe_detail
        updated = first(conn, update(OperationRun).values(
            data=OperationRun.data.op("||")(_common._decode(_common._json({"remote_intent": intent, "remote_receipt": receipt}))),
            heartbeat_at=func.now(),
        ).where(OperationRun.id == int(run_id), OperationRun.execution_id == str(execution_id)).returning(*columns(OperationRun)))
        _remote_checkpoint_event(
            cur, updated,
            event_type=(
                "remote.receipt_unknown"
                if outcome_value == "unknown" else "remote.receipt_received"
            ),
            message=(
                f"远端请求回执待核验：{action_value}"
                if outcome_value == "unknown"
                else f"已记录远端请求回执：{action_value}/{outcome_value}"
            ),
            detail={
                "action": action_value,
                "outcome": outcome_value,
                "request_id": request_value or None,
                "execution_id": str(execution_id),
            },
        )
    return _common._row(updated) or {}
