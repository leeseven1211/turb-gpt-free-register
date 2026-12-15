"""账号长期档案的只读完整性判定。结果可用于诊断，不包含档案内容。"""
from __future__ import annotations

import math
from typing import Literal

_REQUIRED_FIELDS = (
    "screen_width", "screen_height", "device_pixel_ratio",
    "hardware_concurrency", "device_memory", "js_heap_size_limit",
)


def profile_status(profile: dict | None) -> Literal["unavailable", "incomplete", "complete"]:
    """只看同份主档案。不可读取也可能是绑定或密钥异常，不能据此推断无行。"""
    if not isinstance(profile, dict):
        return "unavailable"
    device_id = profile.get("device_id")
    fields = profile.get("browser_profile")
    if not isinstance(device_id, str) or not device_id.strip() or not isinstance(fields, dict):
        return "incomplete"
    for key in _REQUIRED_FIELDS:
        value = fields.get(key)
        try:
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                return "incomplete"
        except OverflowError:
            return "incomplete"
    return "complete"
