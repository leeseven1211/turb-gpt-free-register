"""账号接口的请求键与批量输入辅助函数。"""
from __future__ import annotations

import re
from functools import wraps
from flask import jsonify, request
from core.operations.account_receipts import normalize_request_key

_ACCOUNT_REQUEST_KEY_HEADER = "X-Account-Request-Key"


def _with_account_request_key(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        raw = request.headers.get(_ACCOUNT_REQUEST_KEY_HEADER)
        try:
            key = normalize_request_key(raw) if raw is not None else None
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return view(*args, account_request_key=key, **kwargs)

    return wrapped


def _strict_positive_account_id(value):
    """只接受 JSON 正整数或规范十进制字符串，避免 bool/浮点数误指向账号。"""
    if type(value) is int and value > 0:
        return value
    if isinstance(value, str) and re.fullmatch(r"[1-9][0-9]*", value):
        return int(value)
    raise ValueError("账号 ID 必须是正整数")
