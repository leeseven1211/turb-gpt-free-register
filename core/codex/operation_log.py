"""Codex 历史授权日志路径及文本兼容写入。"""
from __future__ import annotations

from pathlib import Path

from core.runtime.paths import task_log_root

_LOG_DIR = task_log_root()


def log_path(email: str) -> Path:
    safe = str(email or "").replace("/", "_").replace("\\", "_").replace(":", "_")
    return _LOG_DIR / f"codex-retry-{safe}.log"


def _append_log(email: str, message: str, *, clear: bool = False) -> None:
    path = log_path(email)
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = "w" if clear else "a"
    with path.open(mode, encoding="utf-8") as handle:
        handle.write(str(message).rstrip() + "\n")
