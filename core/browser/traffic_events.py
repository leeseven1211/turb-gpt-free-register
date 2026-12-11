"""浏览器的 HTTP 和 WebSocket 基础计量。"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

_HTTP_KINDS = {"http", "http_request", "network_request", "request"}
_WEBSOCKET_KINDS = {"websocket_frame", "websocket_message"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _int_value(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _event_bytes(event: Mapping[str, Any], *keys: str) -> int:
    for key in keys:
        value = event.get(key)
        if value is not None:
            if isinstance(value, (bytes, bytearray, memoryview)):
                return len(value)
            if key in {"payloadData", "payload", "body"} and isinstance(value, str):
                # Count the observation but never copy the payload into the
                # durable summary or any API response.
                return len(value.encode("utf-8"))
            return _int_value(value)
    return 0


def _event_kind(event: Mapping[str, Any]) -> str:
    return str(event.get("kind") or event.get("type") or "").strip().lower()


def summarize_cdp_events(
    events: Iterable[Mapping[str, Any]],
    *,
    source: str = "roxy_cdp",
    method: str = "cdp",
    started_at: str | None = None,
    ended_at: str | None = None,
) -> dict[str, Any]:
    """Reduce HTTP/WebSocket observations to counters without retaining content."""
    upload_bytes = 0
    download_bytes = 0
    request_count = 0
    failed_count = 0
    unfinished_count = 0
    unknown_count = 0

    for raw_event in events or ():
        event = raw_event if isinstance(raw_event, Mapping) else {}
        kind = _event_kind(event)
        if kind in _HTTP_KINDS:
            request_count += 1
            upload_bytes += _event_bytes(
                event,
                "request_bytes",
                "upload_bytes",
                "request_body_bytes",
            )
            download_bytes += _event_bytes(
                event,
                "response_bytes",
                "download_bytes",
                "response_body_bytes",
                "encoded_data_length",
            )
            status = _int_value(event.get("status") or event.get("response_status"))
            if not event.get("_data_saver_blocked") and (bool(event.get("failed")) or status >= 400):
                failed_count += 1
            if bool(event.get("unfinished")) or (
                "finished" in event and event.get("finished") is False and not event.get("failed")
            ):
                unfinished_count += 1
            continue
        if kind in _WEBSOCKET_KINDS:
            frame_bytes = _event_bytes(event, "bytes", "payload_bytes", "payloadData", "payload")
            direction = str(event.get("direction") or "").strip().lower()
            if direction in {"out", "outgoing", "send", "sent", "upload"}:
                upload_bytes += frame_bytes
            elif direction in {"in", "incoming", "receive", "received", "download"}:
                download_bytes += frame_bytes
            else:
                unknown_count += 1
            continue
        if kind or event:
            unknown_count += 1

    return {
        "source": str(source or "roxy_cdp").strip()[:80] or "roxy_cdp",
        "method": str(method or "cdp").strip()[:80] or "cdp",
        "availability": "available",
        "unavailable_reason": None,
        "started_at": started_at or _now_iso(),
        "ended_at": ended_at or _now_iso(),
        "upload_bytes": upload_bytes,
        "download_bytes": download_bytes,
        "total_bytes": upload_bytes + download_bytes,
        "request_count": request_count,
        "failed_count": failed_count,
        "unfinished_count": unfinished_count,
        "unknown_count": unknown_count,
    }
