"""注册 Run 的日志读取、记录和线程边界。"""

import logging
import threading

from core import db
from core.operations import run_log as task_run_log
from datetime import (
    datetime,
    timezone,
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _append_job_log(job_id: int, message: str) -> None:
    try:
        job = db.get_job(job_id)
        log_file = job.get("log_file") if job else None
        if not log_file:
            return
        task_run_log.append(
            log_file,
            level="WARNING",
            message=message,
            task_id=int(job_id),
            stage="cancelling",
            event_type="run.cancel_requested",
        )
    except Exception:
        pass


class _JobLogContext:
    """让本线程的根 logger 多一个脱敏 Run JSONL handler，结束后移除。"""

    def __init__(self, log_path: str, *, task_id: int | None = None):
        self.log_path = log_path
        self.task_id = task_id
        self.handler: logging.Handler | None = None
        self._stage_scope = None

    def __enter__(self):
        from core.registration import service

        task_run_log.resolve_path(self.log_path, for_write=True).parent.mkdir(parents=True, exist_ok=True)
        # 具体阶段由 report_job_progress/TaskReporter 推进；这里仅建立注册任务
        # 的初始边界，ContextVar 退出时恢复，避免线程池复用污染下一任务。
        self._stage_scope = task_run_log.stage_context(
            "registration",
            task_id=self.task_id,
            run_id=getattr(service._THREAD_CTX, "run_id", None),
            identifier_namespace="registration",
        )
        self._stage_scope.__enter__()
        self.handler = task_run_log.TaskRunLogHandler(
            self.log_path,
            task_id=self.task_id,
            stage="registration",
        )
        self.handler.setLevel(logging.INFO)
        # 按线程 ID 过滤，重名线程也不能串写任务日志。
        thread_id = threading.get_ident()
        self.handler.addFilter(lambda r: r.thread == thread_id)
        logging.getLogger().addHandler(self.handler)
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.handler is not None:
            self.handler.close()
            logging.getLogger().removeHandler(self.handler)
        if self._stage_scope is not None:
            self._stage_scope.__exit__(exc_type, exc, tb)
            self._stage_scope = None


def read_job_log(job_id: int, max_bytes: int = 50_000) -> str:
    """读取任务日志文件最后 max_bytes 字节，给 Web UI 显示。"""
    job = db.get_job(job_id)
    if not job or not job.get("log_file"):
        return ""
    p = task_run_log.resolve_path(job["log_file"])
    if not p.exists():
        return ""
    payload = task_run_log.read_incremental(job.get("log_file"), limit=1000, max_bytes=max_bytes)
    if payload.get("available"):
        lines = []
        for item in payload.get("items") or []:
            if item.get("event_type") == "log.text":
                lines.append(str(item.get("message") or ""))
                continue
            lines.append(
                f"{item.get('ts') or ''} [{item.get('level') or 'INFO'}] "
                f"{item.get('message') or ''}"
            )
        return "\n".join(lines)
    return ""
