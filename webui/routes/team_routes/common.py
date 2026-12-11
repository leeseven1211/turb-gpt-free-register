"""Team Flask 请求校验、响应封装与错误收口。"""
from __future__ import annotations

import functools
import logging
import uuid

from flask import jsonify, request

from core.teams.errors import TeamError
from core.teams.validation import idempotency_key, local_id, validate_payload, validate_query
from webui.routes.team_routes.projection import _LOCAL_IDS, _fields, _project


logger = logging.getLogger("webui.routes.teams")
_DETAIL_FIELDS = {
    "existing_team_id", "existing_join_request_id", "revision", "team_id", "account_id", "probe_id",
    "invitation_id", "join_request_id", "selection_id", "workspace_id", "expected_revision",
    "probe_revision", "selection_revision", "fields", "unsupported_fields", "allowed_fields", "minimum", "maximum",
}


def _request_id():
    if not getattr(request, "team_request_id", None):
        request.team_request_id = uuid.uuid4().hex
    return request.team_request_id


def _json(data, shape, status=200):
    return jsonify({"ok": True, "request_id": _request_id(), "data": _project(data, shape)}), status


def _error(code, message, status, *, field=None, retryable=False, details=None):
    safe_details = {}
    for key, value in (details or {}).items():
        if key not in _DETAIL_FIELDS:
            continue
        if key in {"fields", "unsupported_fields", "allowed_fields"}:
            if isinstance(value, (list, tuple)) and all(isinstance(item, str) for item in value):
                safe_details[key] = list(value)
        elif key in _LOCAL_IDS:
            if (isinstance(value, str) and value.isascii() and value.isdecimal()) or type(value) is int:
                safe_details[key] = str(value)
        elif key == "workspace_id":
            if isinstance(value, str):
                safe_details[key] = value
        elif type(value) is int:
            safe_details[key] = value
    return jsonify({
        "ok": False, "request_id": _request_id(),
        "error": {"code": code, "message": message, "field": field, "retryable": retryable, "details": safe_details},
    }), status


def _endpoint(fn):
    @functools.wraps(fn)
    def wrapped(*args, **kwargs):
        _request_id()
        try:
            for field, value in kwargs.items():
                local_id(value, field)
            return fn(*args, **kwargs)
        except TeamError as exc:
            return _error(exc.code, exc.message, exc.status, field=exc.field,
                          retryable=exc.retryable, details=exc.details)
        except Exception as exc:
            logger.error("Team 接口暂不可用：request_id=%s exception=%s", _request_id(), type(exc).__name__)
            return _error("team_store_unavailable", "Team 存储暂不可用，请稍后重试。", 503, retryable=True)
    return wrapped


def _query(kind):
    return validate_query(kind, request.args.to_dict(flat=False))


def _payload(kind, *, write=True):
    _query("empty")
    empty_body = not request.get_data(cache=True)
    body = {} if empty_body and kind in {"sync", "reverify", "invitation"} else request.get_json(silent=True)
    payload = validate_payload(kind, body)
    if write:
        return payload, idempotency_key(request.headers.get("Idempotency-Key"), body)
    return payload


def _page(data, item_shape, *, facets=()):
    shape = {
        **_fields("total page page_size revision"),
        "items": [item_shape],
    }
    if request.args.get("include_facets") == "1":
        shape["facets"] = {field: [_fields("value count")] for field in facets}
        data = {**data, "facets": data.get("facets") or {}}
    if data.get("revision") is not None:
        data = {**data, "revision": str(data["revision"])}
    return _json(data, shape)


def register_auth_error_normalization(bp):
    @bp.after_request
    def normalize_auth_error(response):
        if response.status_code in {401, 403}:
            value = response.get_json(silent=True)
            if not isinstance(value, dict) or not isinstance(value.get("error"), dict):
                code = "authentication_required" if response.status_code == 401 else "access_denied"
                message = "请先登录或提供有效授权码。" if response.status_code == 401 else "没有访问此接口的权限。"
                normalized, status = _error(code, message, response.status_code)
                normalized.status_code = status
                return normalized
        return response
