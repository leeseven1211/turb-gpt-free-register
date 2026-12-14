# -*- coding: utf-8 -*-
"""Daily, archive-first retention for unified task-center history."""
from __future__ import annotations

import gzip
import hashlib
import json
import logging
import os
import re
import stat
import tempfile
import threading
import time
import uuid
from collections.abc import Callable, Iterable, Mapping
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core.storage.operations.errors import RETRYABLE_ROLLBACKS as _RETRYABLE_ROLLBACKS
from core.storage.operations.identity import retention_domain

from core.storage.operations import store as operation_task_store
from core.runtime import scheduler_state
from core.runtime.periodic import PeriodicThread
from core.runtime.paths import task_log_root
from core.operations import run_log as task_run_log
from core.operations import log_archive


_ARCHIVE_ROOT = task_log_root() / "task-center-archives"
_ARCHIVE_METADATA_KEYS = ("version", "created_at", "cutoff", "retention_days")
_ARCHIVE_CHUNK_SIZE = 256 * 1024
_ARCHIVE_NAME = re.compile(r"task-center-\d{8}T\d{6}Z-(?:[0-9a-f]{8}|[0-9a-f]{32})\.json\.gz")
_DELETE_BATCH_SIZE = 500
_MAX_BATCHES_PER_RUN = 20
SCHEDULER_TASK = "task_center_retention"
_INTERVAL_SECONDS = 24 * 60 * 60
_INITIAL_DELAY_SECONDS = 60
logger = logging.getLogger('core.task_center_retention')
_SCHEDULER = PeriodicThread("task-center-retention")
# A busy prefix can span more than one wake-up. Never reuse its cursor for another database.
_scan = threading.local()


from core.operations.retention_archive import (
    _archive_scrub, _sync_directory, _prepare_archive_directory, _new_archive_path,
    _identity, _unlink_if_unchanged, _publish_archive, archive_snapshot,
    _read_archive_digest, archive_snapshot_stream, _write_archive,
)


def _cleanup_batch(days: int, check_cancel: Callable[[], None], after=None) -> dict[str, Any]:
    check_cancel()
    with ExitStack() as locks:
        published = []

        def hold(path: Path, fd: int) -> None:
            # Keep the publication's shared flock and inode alive until the store finishes committing.
            locks.callback(os.close, os.dup(fd))
            published.append((path, _identity(os.fstat(fd))))

        def archive_for_attempt(metadata, sections, *, check_cancel=None):
            return archive_snapshot_stream(metadata, sections, check_cancel=check_cancel, _hold=hold)

        try:
            result = operation_task_store.cleanup_terminal_history(
                retention_days=days,
                limit=_DELETE_BATCH_SIZE,
                archive_stream=archive_for_attempt,
                check_cancel=check_cancel,
                after=after,
            )
        except _RETRYABLE_ROLLBACKS as error:
            # The final database transaction rolled back. Unknown commit outcomes keep their archives.
            for path, identity in published:
                _unlink_if_unchanged(path, identity)
            check_cancel()
            raise scheduler_state.PeriodicCycleRetry() from error
        if result.get("retry") and not result.get("archive") and not any(
            result.get(key) for key in ("deleted_tasks", "deleted_batches", "deleted_events")
        ):
            # Final validation declined the snapshot and committed no deletes.
            for path, identity in published:
                _unlink_if_unchanged(path, identity)
        return result


def cleanup_once(*, stop: threading.Event | None = None) -> dict[str, Any]:
    """Drain a bounded number of archive-first retention batches."""
    from config import operations as operation_config

    days = int(getattr(operation_config, "TASK_CENTER_RETENTION_DAYS", 7) or 0)
    if days <= 0:
        return {"enabled": False, "deleted_tasks": 0, "deleted_batches": 0, "deleted_events": 0, "batches": 0}

    def check_cancel() -> None:
        if stop is None:
            return
        from core.runtime.periodic import execution_allowed

        if stop.is_set() or not execution_allowed():
            raise scheduler_state.PeriodicCycleCancelled()

    started = time.monotonic()
    totals: dict[str, Any] = {
        "enabled": True,
        "retention_days": days,
        "deleted_tasks": 0,
        "deleted_batches": 0,
        "deleted_events": 0,
        "removed_log_files": 0,
        "raw_bytes": 0,
        "busy_candidates": 0,
        "invalidated_pieces": 0,
        "inconsistent_candidates": 0,
        "batches": 0,
    }
    domain = retention_domain(days)
    same_domain = getattr(_scan, "domain", None) == domain
    after = _scan.after if same_domain else None
    revisit = getattr(_scan, "revisit", False) if same_domain else False
    deferred = False
    for _ in range(_MAX_BATCHES_PER_RUN):
        result = _cleanup_batch(days, check_cancel, after)
        totals["batches"] += 1
        totals["deleted_tasks"] += int(result.get("deleted_tasks") or 0)
        totals["deleted_batches"] += int(result.get("deleted_batches") or 0)
        totals["deleted_events"] += int(result.get("deleted_events") or 0)
        totals["raw_bytes"] += int(result.get("raw_bytes") or 0)
        totals["busy_candidates"] += int(result.get("busy_tasks") or 0)
        totals["invalidated_pieces"] += int(bool(result.get("retry")))
        totals["inconsistent_candidates"] += int(result.get("inconsistent_tasks") or 0)
        native_log_files = list(result.get("native_log_files") or [])
        if native_log_files:
            totals["removed_log_files"] += remove_native_task_logs(native_log_files, archive=result.get("archive"))
        if result.get("archive"):
            totals["last_archive"] = result["archive"]
        busy = bool(result.get("locked") or result.get("retry") or result.get("busy_tasks"))
        if busy and "next_cursor" not in result:
            # No page was read before its deadline. Retry at the same position.
            deferred = True
            break
        revisit |= busy or (after is not None and bool(result.get("deleted_tasks")))
        if result.get("has_more") and not busy and not result.get("inconsistent_tasks"):
            continue  # Drain the current page, including the remaining events of a large task.
        after = result.get("next_cursor")
        if after is None:
            # Busy rows, or earlier parents freed by a later deletion, need another pass.
            deferred, revisit = revisit, False
            break
    else:
        deferred = True
    _scan.domain, _scan.after, _scan.revisit = domain, after, revisit
    check_cancel()
    archive_days = int(
        getattr(operation_config, "TASK_CENTER_ARCHIVE_RETENTION_DAYS", 30) or 0
    )
    totals["removed_archives"] = remove_expired_archives(retention_days=archive_days)
    totals["elapsed_ms"] = round((time.monotonic() - started) * 1000)
    if deferred:
        logger.info(
            "[TaskCenterRetention] 本轮完成，等待续扫 tasks=%d events=%d batches=%d "
            "raw_bytes=%d busy_candidates=%d invalidated_pieces=%d inconsistent_candidates=%d elapsed_ms=%d",
            totals["deleted_tasks"], totals["deleted_events"], totals["deleted_batches"], totals["raw_bytes"],
            totals["busy_candidates"], totals["invalidated_pieces"], totals["inconsistent_candidates"], totals["elapsed_ms"],
        )
        raise scheduler_state.PeriodicCycleRetry()
    return totals


from core.operations.retention_files import remove_expired_archives, remove_native_task_logs


def scheduler_enabled() -> bool:
    from config import operations as operation_config

    return int(getattr(operation_config, "TASK_CENTER_RETENTION_DAYS", 7) or 0) > 0


def scheduler_interval_seconds() -> int:
    return _INTERVAL_SECONDS


def _scheduler_loop() -> None:
    scheduler_state.run_periodic(
        task=SCHEDULER_TASK,
        label="TaskCenterRetention",
        work=lambda: cleanup_once(stop=_SCHEDULER.stop_event),
        enabled=scheduler_enabled,
        interval_seconds=scheduler_interval_seconds,
        initial_delay_seconds=_INITIAL_DELAY_SECONDS,
        stop=_SCHEDULER.stop_event,
        lifecycle=_SCHEDULER,
    )


def start_periodic_cleanup() -> bool:
    """Start one observable producer; work remains behind runtime admission."""
    try:
        started = _SCHEDULER.start(_scheduler_loop)
    except Exception:
        logger.exception("Periodic scheduler start failed; it may be retried")
        return False

    return started


def stop_periodic_cleanup(timeout: float = 2.0) -> bool:
    return _SCHEDULER.stop(timeout)


def scheduler_status() -> dict:
    return _SCHEDULER.status(enabled=scheduler_enabled())


def reset_for_tests() -> None:
    if not stop_periodic_cleanup(timeout=2.0):
        raise RuntimeError("periodic_scheduler_still_running")


__all__ = [
    "SCHEDULER_TASK",
    "archive_snapshot",
    "archive_snapshot_stream",
    "cleanup_once",
    "remove_expired_archives",
    "remove_native_task_logs",
    "scheduler_enabled",
    "scheduler_interval_seconds",
    "start_periodic_cleanup",
    "stop_periodic_cleanup",
    "scheduler_status",
    "reset_for_tests",
]
