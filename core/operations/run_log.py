# -*- coding: utf-8 -*-
"""Per-run JSONL task logs with write-time redaction and bounded reads."""
from __future__ import annotations

import json
import logging
import os
import re
import sys
import tempfile
import threading
import contextvars
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from collections import deque
import uuid
from core.runtime.paths import legacy_log_roots, task_log_root


_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_LOG_ROOT = Path(tempfile.gettempdir()) / "turb-task-logs" if "unittest" in sys.modules else _PROJECT_ROOT / "logs"
_LOG_ROOT = task_log_root(legacy_default=_DEFAULT_LOG_ROOT)
_TASK_LOG_ROOT = _LOG_ROOT / "tasks"
_LEGACY_LOG_ROOT = _PROJECT_ROOT / "注册日志"
_ADDITIONAL_LEGACY_LOG_ROOTS = legacy_log_roots()
_LOCK = threading.RLock()
_SECRET_PARTS = ("password", "otp", "secret", "authorization", "cookie", "token")
_PRIVATE_IDENTIFIER_KEYS = frozenset({
    "device_id",
    "session_id",
    "session_identifiers",
    "sentinel_sid",
    "oai_session_id",
    "oai-client-auth-session",
    "auth_session_logging_id",
    "datadog_trace_id",
    "datadog_parent_id",
    "react_listening_key",
    "react_container_key",
    "react_resources_key",
    "proxy_lease_id",
    "profile_key",
    "roxy_profile_id",
    "roxy_debugger_address",
    "roxy_webdriver_url",
    "roxy_ws_endpoint",
    "roxy_browser_instance_id",
})
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}\b")
_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]{12,}")
_PROXY_RE = re.compile(r"(?P<scheme>https?://)[^/@\s]+@", re.IGNORECASE)
_TEXT_IDENTIFIER_RE = re.compile(
    r"(?i)\b(device[_ -]?id|session[_ -]?id|sentinel[_ -]?sid|"
    r"(?:oai|auth[_ -]?session|datadog)[_ -]?(?:session|parent|trace)[_ -]?id|"
    r"proxy[_ -]?lease[_ -]?id|profile[_ -]?key|roxy[_ -]?(?:profile|debugger|webdriver|ws)[_ -]?(?:id|address|url|endpoint))\b"
    r"\s*[:=]\s*([^\s,;]+)"
)
_TEXT_SECRET_RE = re.compile(
    r"(?i)\b(password|passcode|otp|one[-_ ]time[ -]code|secret|token|access[_ -]?token|refresh[_ -]?token|authorization|cookie)\b"
    r"\s*[:=]\s*([^\s,;]+)"
)
_CHINESE_OTP_RE = re.compile(r"(?:邮箱)?验证码\s*[:=：]\s*([^\s,;，；]+)")
_CLIENT_AUTH_SESSION_RE = re.compile(
    r"\"?oai[-_ ]client[-_ ]auth[-_ ]session\"?\s*[:=：]\s*.*$",
    re.IGNORECASE | re.DOTALL,
)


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


def redact_text(value: Any, limit: int | None = 4000) -> str:
    text = str(value or "")
    text = _JWT_RE.sub("[REDACTED_TOKEN]", text)
    text = _BEARER_RE.sub("Bearer [REDACTED]", text)
    text = _PROXY_RE.sub(r"\g<scheme>***@", text)
    text = _TEXT_IDENTIFIER_RE.sub(lambda match: f"{match.group(1)}=[REDACTED]", text)
    text = _TEXT_SECRET_RE.sub(lambda match: f"{match.group(1)}=[REDACTED]", text)
    text = _CHINESE_OTP_RE.sub("验证码=[REDACTED]", text)
    text = _CLIENT_AUTH_SESSION_RE.sub("oai-client-auth-session=[REDACTED]", text)
    return text if limit is None else text[: max(0, int(limit))]


def scrub(value: Any, depth: int = 0) -> Any:
    if depth > 5:
        return "[truncated]"
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for raw_key, raw_value in list(value.items())[:100]:
            key = str(raw_key)[:100]
            lowered = key.lower()
            if lowered in _PRIVATE_IDENTIFIER_KEYS or any(part in lowered for part in _SECRET_PARTS):
                continue
            if lowered in {"proxy", "proxy_url", "proxy_used"}:
                result[key] = redact_text(raw_value, 500)
            else:
                result[key] = scrub(raw_value, depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        return [scrub(item, depth + 1) for item in list(value)[:100]]
    if isinstance(value, (str, bytes)):
        return redact_text(value)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return redact_text(value, 1000)



def _scrub_complete(value: Any, *, truncations: list | None = None, path: str = "fields", depth: int = 0) -> Any:
    """日志专用完整脱敏；旧 scrub 的默认裁剪契约保持不变。

    新写字段受深度、条目数与文本大小限制，明确记录裁剪位置；读历史正文
    不重复应用写入限制，避免把已经保存的异常堆栈无声裁掉。
    """
    writing = truncations is not None
    def mark(reason):
        if writing:
            truncations.append({"path": path, "reason": reason})
    if writing and depth > 5:
        mark("field_depth_limit")
        return "[truncated]"
    if isinstance(value, dict):
        result = {}
        for index, (raw_key, raw_value) in enumerate(value.items()):
            if writing and index >= 100:
                mark("field_items_limit")
                break
            key = str(raw_key)
            lowered = key.lower()
            if lowered in _PRIVATE_IDENTIFIER_KEYS or any(part in lowered for part in _SECRET_PARTS):
                continue
            result[key] = _scrub_complete(raw_value, truncations=truncations, path=f"{path}.{key}", depth=depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        if writing and len(value) > 100:
            mark("field_items_limit")
        values = value[:100] if writing else value
        return [_scrub_complete(item, truncations=truncations, path=f"{path}[{index}]", depth=depth + 1)
                for index, item in enumerate(values)]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    text = redact_text(value, None)
    if writing and len(text) > 16000:
        mark("field_text_limit")
        return text[:16000]
    return text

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
    if not log_file:
        return False
    try:
        path = _validated_path(log_file, for_write=True)
        if isinstance(created_at, datetime):
            ts = created_at.astimezone(timezone.utc).isoformat()
        else:
            ts = str(created_at or datetime.now(timezone.utc).isoformat())
        context = current_context()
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
        with _LOCK:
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
        super().__init__(level=logging.DEBUG)
        self.log_file = str(log_file)
        self.task_id = int(task_id) if task_id is not None else None
        self.run_id = int(run_id) if run_id is not None else None
        self.stage = str(stage or "runtime")

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = record.getMessage()
            if record.exc_info:
                message = f"{message}\n{logging.Formatter().formatException(record.exc_info)}"
            context = current_context()
            if self.task_id is not None and context.get("task_id") not in (None, self.task_id):
                return
            if self.run_id is not None and context.get("run_id") not in (None, self.run_id):
                return
            append(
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



def _unavailable(reason: str) -> dict[str, Any]:
    return {"items": [], "next_cursor": 0, "start_cursor": 0, "end_cursor": 0,
            "has_more": False, "has_before": False, "has_after": False,
            "available": False, "size": 0, "unavailable_reason": reason}


def _complete_end(handle, size: int) -> int:
    """找到最后完整行末尾；只以固定字节块回扫，不解码 UTF-8 片段。"""
    position = size
    while position:
        start = max(0, position - 65536)
        handle.seek(start)
        block = handle.read(position - start)
        found = block.rfind(b"\n")
        if found >= 0:
            return start + found + 1
        position = start
    return 0


def _previous_start(handle, end: int) -> int:
    position = max(0, end - 1)
    while position:
        start = max(0, position - 65536)
        handle.seek(start)
        block = handle.read(position - start)
        found = block.rfind(b"\n")
        if found >= 0:
            return start + found + 1
        position = start
    return 0


def _record(raw: bytes) -> dict:
    text = raw.decode("utf-8", errors="replace").rstrip("\r\n")
    try:
        value = json.loads(text)
    except (TypeError, ValueError):
        value = None
    if not isinstance(value, dict):
        value = {"level": "INFO", "message": text, "event_type": "log.text"}
    return _scrub_complete(value)


def _matches(item: dict, stage: str, q: str, annotate: Callable | None) -> bool:
    if annotate:
        annotate(item)
    if stage and stage not in {str(item.get("stage") or ""), str(item.get("raw_stage") or ""),
                               str(item.get("main_step_id") or "")}:
        return False
    # 普通文本包含匹配，不把用户输入当正则。搜索已经脱敏后的完整记录。
    if not q:
        return True
    previous = str(item.get("capture_previous_tail") or "").casefold()
    message = str(item.get("message") or "").casefold()
    # 查询最长 1000 字，保留前段末尾即可定位跨段关键词，不加载整个捕获。
    if (previous + message).find(q, max(0, len(previous) - len(q) + 1)) >= 0:
        return True
    def contains(value):
        if isinstance(value, dict):
            return any(q in str(key).casefold() or contains(child)
                       for key, child in value.items())
        if isinstance(value, (list, tuple)):
            return any(contains(child) for child in value)
        return q in str(value).casefold()
    return contains({key: value for key, value in item.items() if key not in {"message", "capture_previous_tail"}})


def _line_rows(handle, start: int, end: int):
    handle.seek(start)
    while handle.tell() < end:
        offset = handle.tell()
        raw = handle.readline()
        stop = handle.tell()
        if not raw.endswith(b"\n") or stop > end:
            break
        yield offset, stop, _record(raw)


def _validate_boundary(handle, value: int, end: int) -> int:
    position = max(0, min(end, int(value)))
    if position:
        handle.seek(position - 1)
        if handle.read(1) != b"\n":
            raise ValueError("日志游标必须位于完整行边界")
    return position


def read_incremental(
    log_file: str | Path | None,
    *,
    cursor: int | None = None,
    before: int | None = None,
    stage: str = "",
    q: str = "",
    limit: int = 500,
    max_bytes: int = 256_000,
    annotate: Callable | None = None,
) -> dict[str, Any]:
    """完整行双向分页。筛选扫描全 Run；内存为一页加单条历史记录。

    无筛选从尾部回扫或从 cursor 向后，单条大于字节窗时仍完整返回，
    不按 64KB 切断 JSON 或 UTF-8；新捕获已分段，历史超长行只保留一条。
    """
    if len(str(q or "")) > 1000:
        raise ValueError("q 长度不能超过 1000 字")
    if cursor is not None and before is not None:
        raise ValueError("cursor 与 before 不能同时使用")
    if not log_file:
        return _unavailable("not_configured")
    try:
        path = _validated_path(log_file)
    except ValueError:
        return _unavailable("path_rejected")
    try:
        handle = path.open("rb")
    except (FileNotFoundError, IsADirectoryError):
        return _unavailable("file_missing")
    except OSError:
        return _unavailable("read_failed")
    line_limit = max(1, min(2000, int(limit or 500)))
    byte_limit = max(4096, min(2_000_000, int(max_bytes or 256_000)))
    stage, q = str(stage or "").strip(), str(q or "").casefold()
    filtered = bool(stage or q)
    try:
        with handle:
            size = os.fstat(handle.fileno()).st_size
            complete_end = _complete_end(handle, size)
            requested = _validate_boundary(handle, cursor, complete_end) if cursor is not None else None
            upper = _validate_boundary(handle, before, complete_end) if before is not None else complete_end
            selected = deque()
            selected_bytes = 0
            if requested is not None:
                for start, stop, item in _line_rows(handle, requested, complete_end):
                    if not _matches(item, stage, q, annotate):
                        continue
                    if selected and (len(selected) >= line_limit or selected_bytes + stop - start > byte_limit):
                        break
                    selected.append((start, stop, item))
                    selected_bytes += stop - start
                    if len(selected) >= line_limit:
                        break
            elif filtered:
                for start, stop, item in _line_rows(handle, 0, upper):
                    if not _matches(item, stage, q, annotate):
                        continue
                    selected.append((start, stop, item))
                    selected_bytes += stop - start
                    while len(selected) > 1 and (len(selected) > line_limit or selected_bytes > byte_limit):
                        dropped = selected.popleft()
                        selected_bytes -= dropped[1] - dropped[0]
            else:
                position = upper
                while position > 0 and len(selected) < line_limit:
                    start = _previous_start(handle, position)
                    if selected and selected_bytes + position - start > byte_limit:
                        break
                    handle.seek(start)
                    item = _record(handle.read(position - start))
                    _matches(item, "", "", annotate)
                    selected.appendleft((start, position, item))
                    selected_bytes += position - start
                    position = start
            # 空筛选页推进到搜索边界，避免调用方以相同游标无限请求。
            empty_boundary = complete_end if requested is not None else 0
            start_cursor = selected[0][0] if selected else empty_boundary
            end_cursor = selected[-1][1] if selected else empty_boundary
            if filtered:
                has_before = any(_matches(item, stage, q, annotate)
                                 for _, _, item in _line_rows(handle, 0, start_cursor))
                has_after = any(_matches(item, stage, q, annotate)
                                for _, _, item in _line_rows(handle, end_cursor, complete_end))
            else:
                has_before, has_after = start_cursor > 0, end_cursor < complete_end
            return {"items": [row[2] for row in selected], "next_cursor": end_cursor,
                    "start_cursor": start_cursor, "end_cursor": end_cursor,
                    "has_before": has_before, "has_after": has_after, "has_more": has_after,
                    "available": True, "size": size,
                    "unavailable_reason": "incomplete_last_line" if complete_end < size else None,
                    "search_scope": "full_run" if filtered else "byte_window"}
    except OSError:
        return _unavailable("read_failed")


def iter_export(log_file: str | Path | None, *, format: str = "text", stage: str = "", q: str = "",
                annotate: Callable | None = None):
    """在返回流前检查可读性；正文逐行生成，不把整个 Run 装入内存。"""
    if len(str(q or "")) > 1000:
        raise ValueError("q 长度不能超过 1000 字")
    if format not in {"text", "jsonl"}:
        raise ValueError("format 只能是 text 或 jsonl")
    if not log_file:
        raise FileNotFoundError("执行实例未配置日志文件")
    path = _validated_path(log_file)
    handle = path.open("rb")
    size = os.fstat(handle.fileno()).st_size
    end = _complete_end(handle, size)
    if end < size:
        handle.close()
        raise ValueError("日志末行尚未写完，请稍后重试下载")
    needle = str(q or "").casefold()
    selected_stage = str(stage or "").strip()
    def generate():
        with handle:
            for _, _, item in _line_rows(handle, 0, end):
                if not _matches(item, selected_stage, needle, annotate):
                    continue
                if format == "jsonl":
                    yield json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n"
                else:
                    context = " ".join(str(item.get(key) or "") for key in ("ts", "level", "stage")).strip()
                    message = str(item.get('message') or '')
                    yield (f"{context} " if context else "") + message + "\n"
    return generate()
