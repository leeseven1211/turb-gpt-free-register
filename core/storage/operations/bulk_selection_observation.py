"""账号名单冻结、同语句证据快照及预检写入。"""

from __future__ import annotations


import time
from contextlib import contextmanager

from core.storage.operations.bulk_common import BulkError


@contextmanager
def _observe_freeze(selection_id: int, fence: int | None):
    """在连接上下文退出后记录耗时，包含提交或回滚。"""
    from core.storage.operations import bulk_selections as selections

    started = time.monotonic()
    timing = {}
    outcome = "interrupted"
    try:
        yield timing
        outcome = timing.get("outcome", "completed")
    except Exception as exc:
        outcome = (
            exc.code if isinstance(exc, BulkError) else getattr(exc, "sqlstate", None) or type(exc).__name__
        )
        raise
    finally:
        finished = time.monotonic()
        query_started = timing.get("query_started")
        query_finished = timing.get("query_finished")
        query_end = finished if query_finished is None else query_finished
        prepare_ms = f"{(query_started - started) * 1000:.1f}" if query_started is not None else "-"
        query_ms = f"{(query_end - query_started) * 1000:.1f}" if query_started is not None else "-"
        finalize_ms = f"{(finished - query_finished) * 1000:.1f}" if query_finished is not None else "-"
        selections.logger.info(
            "批次名单固定结束 selection_id=%s fence=%s target_count=%s outcome=%s "
            "prepare_ms=%s query_ms=%s finalize_ms=%s freeze_ms=%.1f",
            selection_id,
            fence,
            timing.get("target_count"),
            outcome,
            prepare_ms,
            query_ms,
            finalize_ms,
            (finished - started) * 1000,
        )
