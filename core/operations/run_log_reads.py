"""完整行字节游标、历史日志检索与流式下载。"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable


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
    from core.operations import run_log

    text = raw.decode("utf-8", errors="replace").rstrip("\r\n")
    try:
        value = run_log.json.loads(text)
    except (TypeError, ValueError):
        value = None
    if not isinstance(value, dict):
        value = {"level": "INFO", "message": text, "event_type": "log.text"}
    return run_log._scrub_complete(value)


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
    from core.operations import run_log

    handle.seek(start)
    while handle.tell() < end:
        offset = handle.tell()
        raw = handle.readline()
        stop = handle.tell()
        if not raw.endswith(b"\n") or stop > end:
            break
        yield offset, stop, run_log._record(raw)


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
    from core.operations import run_log

    if len(str(q or "")) > 1000:
        raise ValueError("q 长度不能超过 1000 字")
    if cursor is not None and before is not None:
        raise ValueError("cursor 与 before 不能同时使用")
    if not log_file:
        return run_log._unavailable("not_configured")
    try:
        path = run_log._validated_path(log_file)
    except ValueError:
        return run_log._unavailable("path_rejected")
    try:
        handle = path.open("rb")
    except (FileNotFoundError, IsADirectoryError):
        return run_log._unavailable("file_missing")
    except OSError:
        return run_log._unavailable("read_failed")
    line_limit = max(1, min(2000, int(limit or 500)))
    byte_limit = max(4096, min(2_000_000, int(max_bytes or 256_000)))
    stage, q = str(stage or "").strip(), str(q or "").casefold()
    filtered = bool(stage or q)
    try:
        with handle:
            size = run_log.os.fstat(handle.fileno()).st_size
            complete_end = run_log._complete_end(handle, size)
            requested = run_log._validate_boundary(handle, cursor, complete_end) if cursor is not None else None
            upper = run_log._validate_boundary(handle, before, complete_end) if before is not None else complete_end
            selected = run_log.deque()
            selected_bytes = 0
            if requested is not None:
                for start, stop, item in run_log._line_rows(handle, requested, complete_end):
                    if not run_log._matches(item, stage, q, annotate):
                        continue
                    if selected and (len(selected) >= line_limit or selected_bytes + stop - start > byte_limit):
                        break
                    selected.append((start, stop, item))
                    selected_bytes += stop - start
                    if len(selected) >= line_limit:
                        break
            elif filtered:
                for start, stop, item in run_log._line_rows(handle, 0, upper):
                    if not run_log._matches(item, stage, q, annotate):
                        continue
                    selected.append((start, stop, item))
                    selected_bytes += stop - start
                    while len(selected) > 1 and (len(selected) > line_limit or selected_bytes > byte_limit):
                        dropped = selected.popleft()
                        selected_bytes -= dropped[1] - dropped[0]
            else:
                position = upper
                while position > 0 and len(selected) < line_limit:
                    start = run_log._previous_start(handle, position)
                    if selected and selected_bytes + position - start > byte_limit:
                        break
                    handle.seek(start)
                    item = run_log._record(handle.read(position - start))
                    run_log._matches(item, "", "", annotate)
                    selected.appendleft((start, position, item))
                    selected_bytes += position - start
                    position = start
            # 空筛选页推进到搜索边界，避免调用方以相同游标无限请求。
            empty_boundary = complete_end if requested is not None else 0
            start_cursor = selected[0][0] if selected else empty_boundary
            end_cursor = selected[-1][1] if selected else empty_boundary
            if filtered:
                has_before = any(run_log._matches(item, stage, q, annotate)
                                 for _, _, item in run_log._line_rows(handle, 0, start_cursor))
                has_after = any(run_log._matches(item, stage, q, annotate)
                                for _, _, item in run_log._line_rows(handle, end_cursor, complete_end))
            else:
                has_before, has_after = start_cursor > 0, end_cursor < complete_end
            return {"items": [row[2] for row in selected], "next_cursor": end_cursor,
                    "start_cursor": start_cursor, "end_cursor": end_cursor,
                    "has_before": has_before, "has_after": has_after, "has_more": has_after,
                    "available": True, "size": size,
                    "unavailable_reason": "incomplete_last_line" if complete_end < size else None,
                    "search_scope": "full_run" if filtered else "byte_window"}
    except OSError:
        return run_log._unavailable("read_failed")


def iter_export(log_file: str | Path | None, *, format: str = "text", stage: str = "", q: str = "",
                annotate: Callable | None = None):
    """在返回流前检查可读性；正文逐行生成，不把整个 Run 装入内存。"""
    from core.operations import run_log

    if len(str(q or "")) > 1000:
        raise ValueError("q 长度不能超过 1000 字")
    if format not in {"text", "jsonl"}:
        raise ValueError("format 只能是 text 或 jsonl")
    if not log_file:
        raise FileNotFoundError("执行实例未配置日志文件")
    path = run_log._validated_path(log_file)
    handle = path.open("rb")
    size = run_log.os.fstat(handle.fileno()).st_size
    end = run_log._complete_end(handle, size)
    if end < size:
        handle.close()
        raise ValueError("日志末行尚未写完，请稍后重试下载")
    needle = str(q or "").casefold()
    selected_stage = str(stage or "").strip()
    def generate():
        with handle:
            for _, _, item in run_log._line_rows(handle, 0, end):
                if not run_log._matches(item, selected_stage, needle, annotate):
                    continue
                if format == "jsonl":
                    yield run_log.json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n"
                else:
                    context = " ".join(str(item.get(key) or "") for key in ("ts", "level", "stage")).strip()
                    message = str(item.get('message') or '')
                    yield (f"{context} " if context else "") + message + "\n"
    return generate()
