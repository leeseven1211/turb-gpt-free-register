# -*- coding: utf-8 -*-
"""Per-run JSONL task logs with write-time redaction and bounded reads."""
from __future__ import annotations

import contextvars
import json as json
import logging as logging
import os as os
import re
import sys
import tempfile
import threading
import uuid as uuid
from collections import deque as deque
from contextlib import contextmanager
from datetime import datetime as datetime
from datetime import timezone as timezone
from pathlib import Path
from typing import Any
from typing import Callable as Callable

# 保留原模块入口。拆分后的读写代码在运行时取这里的路径、上下文和锁。
from core.operations.run_log_reads import (  # noqa: F401
    _complete_end,
    _line_rows,
    _matches,
    _previous_start,
    _record,
    _unavailable,
    _validate_boundary,
    iter_export,
    read_incremental,
)
from core.operations.run_log_redaction import (  # noqa: F401
    _BEARER_RE,
    _CHINESE_OTP_RE,
    _CLIENT_AUTH_SESSION_RE,
    _JWT_RE,
    _PRIVATE_IDENTIFIER_KEYS,
    _PROXY_RE,
    _SECRET_PARTS,
    _TEXT_IDENTIFIER_RE,
    _TEXT_SECRET_RE,
    _scrub_complete,
    redact_text,
    scrub,
)
from core.operations.run_log_writes import (  # noqa: F401
    TaskRunLogHandler,
    append,
)
from core.runtime.paths import legacy_log_roots, task_log_root

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_LOG_ROOT = Path(tempfile.gettempdir()) / "turb-task-logs" if "unittest" in sys.modules else _PROJECT_ROOT / "logs"
_LOG_ROOT = task_log_root(legacy_default=_DEFAULT_LOG_ROOT)
_TASK_LOG_ROOT = _LOG_ROOT / "tasks"
_LEGACY_LOG_ROOT = _PROJECT_ROOT / "注册日志"
_ADDITIONAL_LEGACY_LOG_ROOTS = legacy_log_roots()
_LOCK = threading.RLock()


# ContextVar 按线程/异步上下文隔离。日志 handler 只把它作为当前执行边界的
# 覆盖值读取，因此线程池复用时不会把上一个任务的阶段带进下一个任务。
_CURRENT_CONTEXT: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
    "task_run_log_context", default=None
)


def current_context() -> dict[str, Any]:
    """返回当前任务日志上下文的副本，避免调用方修改 ContextVar 内部值。"""
    value = _CURRENT_CONTEXT.get()
    return dict(value) if isinstance(value, dict) else {}


def clear_current_context() -> None:
    """清理当前 worker 的日志上下文，在线程池任务收口时调用。"""
    _CURRENT_CONTEXT.set(None)


def set_current_stage(
    stage: str,
    task_id: int | None = None,
    run_id: int | None = None,
    **metadata: Any,
):
    """设置当前执行上下文的阶段及可选关联字段。

    返回 ContextVar token，调用方若建立了临时 scope 应在结束时 reset；长期任务
    worker 也可以直接连续调用本函数推进阶段。未传入的关联字段会沿用当前值，
    这样数据库阶段更新不会清掉 native Run 已建立的 ``run_id``。
    """
    value = current_context()
    next_stage = str(stage or "event")[:80]
    changed_task = task_id is not None and value.get("task_id") is not None and int(value["task_id"]) != int(task_id)
    changed_run = run_id is not None and value.get("run_id") is not None and int(value["run_id"]) != int(run_id)
    if changed_task or changed_run:
        value.pop("identifier_namespace", None)
    if value.get("stage") != next_stage or changed_task or changed_run:
        for key in ("event_id", "event_uuid", "source_event_id", "source_system", "main_step_id"):
            value.pop(key, None)
    if changed_task and run_id is None:
        value.pop("run_id", None)
    value["stage"] = next_stage
    if task_id is not None:
        value["task_id"] = int(task_id)
    if run_id is not None:
        value["run_id"] = int(run_id)
    for key in ("event_id", "event_uuid", "source_event_id", "source_system", "main_step_id", "identifier_namespace"):
        if metadata.get(key) is not None:
            value[key] = metadata[key]
    return _CURRENT_CONTEXT.set(value)


@contextmanager
def stage_context(
    stage: str,
    task_id: int | None = None,
    run_id: int | None = None,
    *,
    inherit: bool = True,
    **metadata: Any,
):
    """临时阶段默认继承外层；独立业务入口可禁用继承，退出仍恢复外层。"""
    outer_token = _CURRENT_CONTEXT.set(None) if not inherit else None
    try:
        token = set_current_stage(stage, task_id=task_id, run_id=run_id, **metadata)
        try:
            yield current_context()
        finally:
            _CURRENT_CONTEXT.reset(token)
    finally:
        if outer_token is not None:
            _CURRENT_CONTEXT.reset(outer_token)


def _safe_component(value: Any) -> str:
    text = re.sub(r"[^A-Za-z0-9_-]+", "-", str(value or "").strip()).strip("-")
    return text[:96] or "unknown"


def build_path(*, task_uuid: str, run_no: int, run_uuid: str) -> str:
    path = (
        _TASK_LOG_ROOT
        / _safe_component(task_uuid)
        / "runs"
        / f"{max(1, int(run_no or 1))}-{_safe_component(run_uuid)}"
        / "run.jsonl"
    )
    return str(path)


def resolve_path(log_file: str | Path, *, for_write: bool = False) -> Path:
    """Resolve a task log inside the shared log directory.

    Database rows created before the log-directory consolidation still point
    at ``注册日志/``.  Reads use that path as a fallback until the files are
    moved; writes always target the new shared ``logs/`` root.
    """
    path = Path(str(log_file or "")).expanduser()
    if not path.is_absolute():
        path = _PROJECT_ROOT / path
    resolved = path.resolve()
    root = _LOG_ROOT.resolve()
    if resolved == root or root in resolved.parents:
        return resolved

    for legacy in (_LEGACY_LOG_ROOT, *_ADDITIONAL_LEGACY_LOG_ROOTS):
        legacy_root = legacy.resolve()
        if resolved == legacy_root or legacy_root in resolved.parents:
            mapped = (root / resolved.relative_to(legacy_root)).resolve()
            if mapped != root and root not in mapped.parents:
                raise ValueError("任务日志路径不在受控目录内")
            if for_write or mapped.exists():
                return mapped
            return resolved

    raise ValueError("任务日志路径不在受控目录内")


def _validated_path(log_file: str | Path, *, for_write: bool = False) -> Path:
    """Backward-compatible internal alias for the controlled path resolver."""
    return resolve_path(log_file, for_write=for_write)
