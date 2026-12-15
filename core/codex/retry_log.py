"""账号配置与 Codex 补跑共用的日志路径选择和文件准备。"""
from collections.abc import Callable
from pathlib import Path

from core.operations import run_log, task_gateway


def prepare_retry_log(
    target_log_path: str | Path | None,
    task_id: int | None,
    *,
    fallback: Callable[[], Path],
    clear_log: bool,
) -> Path:
    """已有日志目标时跳过历史任务及事件读取。"""
    raw_path = target_log_path
    if not raw_path and task_id:
        raw_path = task_gateway.get_task_log_file(task_id)
    raw_path = raw_path or fallback()
    try:
        path = run_log.resolve_path(raw_path, for_write=True)
    except ValueError:
        path = Path(raw_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if clear_log:
        path.write_text("", encoding="utf-8")
    return path
