"""任务中心控制范围；账号配置任务只开放独立执行类型。"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


_RUNTIME_SETUP_TASK_TYPES = frozenset({
    "account_setup_retry", "password_setup", "password_change", "password_reset_required", "twofa_setup", "twofa_change",
})
TERMINATION_UNAVAILABLE_MESSAGE = "该任务不支持终止或已不在执行中"


def supports_task_center_termination(task: Mapping[str, Any]) -> bool:
    """保留原生任务能力，并允许已有终止 handler 的独立账号配置任务。"""
    source = str(task.get("source_system") or "")
    return source == "native_operations" or (
        source == "webui_runtime" and task.get("task_type") in _RUNTIME_SETUP_TASK_TYPES
    )
