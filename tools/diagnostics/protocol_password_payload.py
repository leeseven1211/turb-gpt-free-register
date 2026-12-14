"""原诊断步骤的职责拆分；全部参数和替换点仍归原入口。"""
from __future__ import annotations
from tools.diagnostics import diagnose_protocol_password_interface as api

def _digest(value: api.Any) -> str:
    return api.hashlib.sha256(repr(value).encode("utf-8", "replace")).hexdigest()


def _safe_path(value: api.Any) -> str:
    try:
        path = api.urlparse(str(value or "")).path or "/"
        if "/mfa-challenge/" in path:
            prefix, _factor = path.split("/mfa-challenge/", 1)
            return f"{prefix}/mfa-challenge/<opaque>"
        return path
    except Exception:
        return ""


def _safe_scalar(value: api.Any) -> api.Any:
    if isinstance(value, (str, int, float, bool)) or value is None:
        text = str(value or "")
        if isinstance(value, str) and ("token" in text.lower() or len(text) > 180):
            return f"<redacted len={len(text)} sha256={api._digest(text)[:12]}>"
        return value
    return f"<redacted type={type(value).__name__}>"


def _safe_response_summary(payload: api.Any) -> dict[str, api.Any]:
    """保留响应形状和错误分类，绝不打印完整 JSON。"""
    if not isinstance(payload, dict):
        return {"json_type": type(payload).__name__}
    out: dict[str, api.Any] = {"top_level_keys": sorted(str(key) for key in payload)[:40]}
    for key in api._INTERESTING_KEYS:
        if key not in payload:
            continue
        value = payload.get(key)
        if key in {"continue_url", "external_url", "url"}:
            out[key] = api._safe_path(value)
        elif key == "page" and isinstance(value, dict):
            out["page"] = {
                "keys": sorted(str(item) for item in value)[:30],
                "type": api._safe_scalar(value.get("type")),
            }
        else:
            out[key] = api._safe_scalar(value)
    error = payload.get("error")
    if isinstance(error, dict):
        out["error"] = {
            "keys": sorted(str(item) for item in error)[:30],
            "code": api._safe_scalar(error.get("code")),
            "type": api._safe_scalar(error.get("type")),
        }
    return out


def _response_record(response: api.Any) -> dict[str, api.Any]:
    try:
        payload = response.json()
    except Exception:
        payload = None
    return {
        "http_status": int(response.status_code),
        "content_type": str(response.headers.get("content-type") or "").split(";", 1)[0],
        "response": api._safe_response_summary(payload),
    }
