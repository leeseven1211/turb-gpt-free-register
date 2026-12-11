"""注册事实与事件详情的序列化及敏感字段过滤。"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from core.storage import registration


def _json_value(value: Any, depth: int = 0) -> Any:
    """Keep event details useful without persisting credentials or OTP material."""
    if depth > 5:
        return "[truncated]"
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for raw_key, raw_value in list(value.items())[:120]:
            key = str(raw_key)[:100]
            if any(part in key.lower() for part in registration._SENSITIVE_PARTS):
                continue
            result[key] = registration._json_value(raw_value, depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        return [registration._json_value(item, depth + 1) for item in list(value)[:120]]
    if isinstance(value, (str, bytes)):
        return str(value)[:2000]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return str(value)[:500]



def _json(value: Any) -> str:
    return json.dumps(registration._json_value(value), ensure_ascii=False, separators=(",", ":"))



def _decode(value: Any) -> Any:
    if isinstance(value, (dict, list)) or value is None:
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return value



def _row(row: dict | None) -> dict | None:
    if row is None:
        return None
    result = dict(row)
    for key in ("data", "detail", "result_summary"):
        if key in result:
            result[key] = registration._decode(result[key])
    private_context = registration._decode(result.get("private_context"))
    if "private_context" in result and isinstance(result.get("data"), dict):
        data = dict(result["data"])
        password = private_context.get("password") if isinstance(private_context, dict) else None
        data["has_password"] = isinstance(password, str) and bool(password.strip())
        result["data"] = data
    # 私有恢复凭据只能通过专用入口读取，不能进入任务列表或详情投影。
    result.pop("private_context", None)
    for key, value in list(result.items()):
        if isinstance(value, datetime):
            result[key] = value.isoformat()
    return result
