"""JSONL 追加及日志 handler。"""
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from core.operations.run_log_redaction import _scrub_complete, redact_text


def append(
    log_file: str | Path | None,
    *,
    level: str,
    message: str,
    task_id: int | None = None,
    run_id: int | None = None,
    stage: str | None = None,
    event_type: str = "note.info",
    fields: dict | None = None,
    created_at: datetime | str | None = None,
    event_id: int | str | None = None,
    event_uuid: str | None = None,
    source_event_id: int | str | None = None,
    source_system: str | None = None,
    main_step_id: int | str | None = None,
) -> bool:
    """Append one redacted JSONL record; logging failure never changes task result."""
    from core.operations import run_log

    if not log_file:
        return False
    try:
        path = run_log._validated_path(log_file, for_write=True)
        if isinstance(created_at, datetime):
            ts = created_at.astimezone(timezone.utc).isoformat()
        else:
            ts = str(created_at or datetime.now(timezone.utc).isoformat())
        context = run_log.current_context()
        effective_task_id = task_id if task_id is not None else context.get("task_id")
        effective_run_id = run_id if run_id is not None else context.get("run_id")
        effective_stage = stage if stage is not None else context.get("stage")
        inherit_event = (
            effective_stage == context.get("stage")
            and effective_task_id == context.get("task_id")
            and effective_run_id == context.get("run_id")
            and (event_uuid is None or event_uuid == context.get("event_uuid"))
        )
        event_context = context if inherit_event else {}
        record = {
            "ts": ts,
            "level": str(level or "INFO").upper()[:16],
            "task_id": int(effective_task_id) if effective_task_id is not None else None,
            "run_id": int(effective_run_id) if effective_run_id is not None else None,
            "stage": str(effective_stage or "event")[:80],
            "event_type": str(event_type or "note.info")[:120],
            "message": redact_text(message, None),
            "fields": {},
        }
        truncations: list[dict] = []
        for key, value in (
            ("event_id", event_id if event_id is not None else event_context.get("event_id")),
            ("event_uuid", event_uuid if event_uuid is not None else event_context.get("event_uuid")),
            ("source_event_id", source_event_id if source_event_id is not None else event_context.get("source_event_id")),
            ("source_system", source_system if source_system is not None else event_context.get("source_system")),
            ("main_step_id", main_step_id if main_step_id is not None else event_context.get("main_step_id")),
        ):
            if value is not None:
                record[key] = _scrub_complete(value, truncations=truncations, path=key)
        for key, original, cap in (("level", str(level or "INFO"), 16),
                                   ("stage", str(effective_stage or "event"), 80),
                                   ("event_type", str(event_type or "note.info"), 120)):
            if len(original) > cap:
                truncations.append({"path": key, "reason": "metadata_text_limit"})
        record["fields"] = _scrub_complete(fields or {}, truncations=truncations)
        if truncations:
            record["truncations"] = truncations
        # 先完整脱敏再分段，跨边界凭据不会落盘；同一捕获在锁内连续写入。
        message_text = record["message"]
        spans = []
        start = 0
        while start < len(message_text):
            end = min(len(message_text), start + 8000)
            # 读历史数据仍会脱敏，不能把 [REDACTED] 切成半个标记后再次匹配。
            marker = message_text.rfind("[", max(start, end - 32), end)
            if marker >= 0 and message_text.startswith("[REDACTED", marker):
                close = message_text.find("]", marker)
                if close >= end:
                    end = close + 1
            spans.append((start, end))
            start = end
        if not spans:
            spans.append((0, 0))
        parts = len(spans)
        capture_id = uuid.uuid4().hex if parts > 1 else None
        with run_log._LOCK:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                for index, (start, end) in enumerate(spans):
                    part = dict(record)
                    part["message"] = message_text[start:end]
                    if capture_id:
                        part.update(capture_id=capture_id, part=index + 1, parts=parts)
                        if index:
                            part["capture_previous_tail"] = message_text[max(0, start - 1000):start]
                    handle.write(json.dumps(part, ensure_ascii=False, separators=(",", ":")) + "\n")
        return True
    except Exception:
        return False


class TaskRunLogHandler(logging.Handler):
    """Logging handler that writes redacted JSONL into one Run log."""

    def __init__(
        self,
        log_file: str | Path,
        *,
        task_id: int | None = None,
        run_id: int | None = None,
        stage: str = "runtime",
    ):
        from core.operations import run_log

        super().__init__(level=run_log.logging.DEBUG)
        self.log_file = str(log_file)
        self.task_id = int(task_id) if task_id is not None else None
        self.run_id = int(run_id) if run_id is not None else None
        self.stage = str(stage or "runtime")

    def emit(self, record: logging.LogRecord) -> None:
        from core.operations import run_log

        try:
            message = record.getMessage()
            if record.exc_info:
                message = f"{message}\n{run_log.logging.Formatter().formatException(record.exc_info)}"
            context = run_log.current_context()
            if self.task_id is not None and context.get("task_id") not in (None, self.task_id):
                return
            if self.run_id is not None and context.get("run_id") not in (None, self.run_id):
                return
            run_log.append(
                self.log_file,
                level=record.levelname,
                message=message,
                task_id=context.get("task_id", self.task_id),
                run_id=context.get("run_id", self.run_id),
                stage=context.get("stage") or self.stage,
                event_type="log.record",
                fields={"logger": record.name, "thread": record.threadName},
                created_at=datetime.fromtimestamp(record.created, tz=timezone.utc),
            )
        except Exception:
            self.handleError(record)
