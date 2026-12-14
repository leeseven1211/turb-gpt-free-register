"""注册调试的旧脱敏接口与标记。"""
from __future__ import annotations

from typing import Any

from core.registration.debug_bindings import api


def _now_iso() -> str:
    return api.datetime.now().astimezone().isoformat(timespec="milliseconds")


def _secret_key(value: object) -> bool:
    key = str(value or "").strip().lower().replace("_", "-")
    if key in api._SECRET_KEYS:
        return True
    return any(part in key for part in api._SECRET_KEY_PARTS)


def _marker(value: object) -> str:
    if value is None:
        return "<redacted>"
    if isinstance(value, (dict, list)):
        text = api.json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    else:
        text = str(value)
    digest = api.hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()[:12]
    return f"<redacted len={len(text)} sha256={digest}>"


def sanitize_url(value: object) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        parsed = api.urlsplit(text)
        if not parsed.scheme or not parsed.netloc:
            return api._redact_text(text)[:2000]
        # URL 中偶尔会出现 basic-auth；只保留主机和端口，不能把用户名/密码写进抓包。
        hostname = parsed.hostname or ""
        try:
            port = parsed.port
        except ValueError:
            port = None
        if ":" in hostname and not hostname.startswith("["):
            hostname = f"[{hostname}]"
        safe_netloc = f"{hostname}:{port}" if port else hostname
        safe_query = []
        for key, raw in api.parse_qsl(parsed.query, keep_blank_values=True):
            # Query 经常携带 OAuth code/state 或邮箱；所有值都保留哈希而不保存原文。
            safe_query.append((key, api._marker(raw)))
        return api.urlunsplit((parsed.scheme, safe_netloc, parsed.path, api.urlencode(safe_query), ""))
    except Exception:
        return api._redact_text(text)[:2000]


def sanitize_headers(headers: object) -> dict[str, str]:
    if not isinstance(headers, dict):
        return {}
    out: dict[str, str] = {}
    for key, value in headers.items():
        name = str(key or "")[:200]
        if not name:
            continue
        out[name] = api._marker(value) if api._secret_key(name) else api._redact_text(value)[:4000]
    return out


def _redact_value(value: Any, *, key: str = "") -> Any:
    if key and api._secret_key(key):
        return api._marker(value)
    if isinstance(value, dict):
        return {str(k): api._redact_value(v, key=str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [api._redact_value(item) for item in value]
    if isinstance(value, str):
        return api._redact_text(value)
    return value


def _redact_text(value: object) -> str:
    text = str(value or "")
    text = api._JWT_RE.sub(lambda m: api._marker(m.group(0)), text)
    text = api._BEARER_RE.sub(lambda m: f"Bearer {api._marker(m.group(0)[7:])}", text)
    text = api._JSON_SECRET_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}{api._marker(m.group(3))}{m.group(4)}", text)
    text = api._FORM_SECRET_RE.sub(lambda m: f"{m.group(1)}={api._marker(m.group(2))}", text)
    text = api._EMAIL_RE.sub(lambda m: api._marker(m.group(0)), text)
    return text


def sanitize_body(value: object, content_type: str = "") -> tuple[object | None, bool]:
    """返回（脱敏正文，是否截断）。"""
    if value is None:
        return None, False
    max_bytes = max(1, int(getattr(api._cfg, "REGISTRATION_DEBUG_BODY_MAX_KB", 1024) or 1024)) * 1024
    if isinstance(value, (dict, list)):
        safe_value = api._redact_value(value)
        try:
            safe_raw = api.json.dumps(safe_value, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
        except Exception:
            safe_raw = str(safe_value).encode("utf-8", errors="replace")
        if len(safe_raw) > max_bytes:
            return {
                "truncated": True,
                "size_bytes": len(safe_raw),
                "sha256": api.hashlib.sha256(safe_raw).hexdigest(),
            }, True
        return safe_value, False
    if isinstance(value, bytes):
        raw = value
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            return {"binary_size": len(raw), "sha256": api.hashlib.sha256(raw).hexdigest()}, False
    else:
        text = str(value)
    raw = text.encode("utf-8", errors="replace")
    lowered = str(content_type or "").lower()
    if "json" in lowered or text.lstrip().startswith(("{", "[")):
        try:
            safe_value = api._redact_value(api.json.loads(text))
            safe_raw = api.json.dumps(safe_value, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
            if len(safe_raw) > max_bytes:
                return {
                    "truncated": True,
                    "size_bytes": len(safe_raw),
                    "sha256": api.hashlib.sha256(safe_raw).hexdigest(),
                }, True
            return safe_value, False
        except (TypeError, ValueError):
            pass
    safe_text = api._redact_text(text)
    safe_raw = safe_text.encode("utf-8", errors="replace")
    if len(safe_raw) > max_bytes:
        return safe_raw[:max_bytes].decode("utf-8", errors="replace"), True
    return safe_text, False
