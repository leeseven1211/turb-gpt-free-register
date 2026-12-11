"""原接口的解析、公开投影与共享辅助函数。"""
from __future__ import annotations

import logging
from core import operation_task_store
from core.operations.stages import DIAGNOSTIC_CONTEXT_FIELDS, ERROR_FIELDS, EVENT_BASE_FIELDS, EVENT_TYPES, STAGE_EVENT_FIELDS, WAIT_REASONS

logger = logging.getLogger("webui.routes.jobs")


def _diagnostic_event_contract() -> dict:
    return {
        "event_types": sorted(EVENT_TYPES),
        "base_fields": sorted(EVENT_BASE_FIELDS),
        "context_fields": sorted(DIAGNOSTIC_CONTEXT_FIELDS),
        "stage_fields": sorted(STAGE_EVENT_FIELDS),
        "wait_reasons": sorted(WAIT_REASONS),
        "error_fields": sorted(ERROR_FIELDS),
    }


def _attach_projection_status(result: dict) -> dict:
    """把统一批次的异步投影状态附到旧 jobs 进度响应。

    统一投影表不可用时保留旧响应形状，避免迁移期间阻断注册任务列表。
    """
    try:
        batches = operation_task_store.list_batches(limit=50)
    except Exception:
        logger.debug("读取统一批次投影状态失败", exc_info=True)
        return result
    by_source_id = {
        str(item.get("source_id")): item
        for item in batches
        if str(item.get("source_system") or "") == "registration_batches"
    }
    fields = (
        "projection_status", "projection_delayed", "projection_lag_ms",
        "projection_queue_error", "projection_queue_next_retry_at",
    )

    def merge(batch: dict | None) -> None:
        if not batch:
            return
        projected = by_source_id.get(str(batch.get("batch_id") or ""))
        if projected:
            batch.update({key: projected.get(key) for key in fields})

    merge(result.get("progress_batch"))
    for batch in result.get("progress_batches") or []:
        merge(batch)
    return result
