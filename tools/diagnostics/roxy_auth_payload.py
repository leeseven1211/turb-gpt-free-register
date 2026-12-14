"""原诊断步骤的职责拆分；全部参数和替换点仍归原入口。"""
from __future__ import annotations
from tools.diagnostics import diagnose_roxy_auth_interface as api

def _digest(value: api.Any) -> str:
    return api.hashlib.sha256(repr(value).encode("utf-8", "replace")).hexdigest()


def _account_snapshot(account: dict[str, api.Any]) -> dict[str, str]:
    raw_extra = account.get("extra_json") or {}
    if isinstance(raw_extra, str):
        try:
            raw_extra = api.json.loads(raw_extra)
        except (TypeError, ValueError, api.json.JSONDecodeError):
            raw_extra = {}
    if not isinstance(raw_extra, dict):
        raw_extra = {}
    password = (
        raw_extra.get("account_password")
        or raw_extra.get("login_password")
        or raw_extra.get("registration_password")
        or ""
    )
    return {
        "email": api._digest(account.get("email")),
        "password": api._digest(password),
        "access_token": api._digest(account.get("access_token")),
        "totp": api._digest(account.get("totp_secret")),
        "extra_json": api._digest(account.get("extra_json")),
        "updated_at": str(account.get("updated_at") or ""),
    }


def _path(value: api.Any) -> str:
    try:
        return api.urlparse(str(value or "")).path or "/"
    except Exception:
        return ""


def _clean(value: api.Any, limit: int = 120) -> str:
    text = api.re.sub(
        r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b",
        "<email>",
        str(value or ""),
    )
    return api.re.sub(r"\s+", " ", text).strip()[:limit]


def _saved_credentials(account: dict[str, api.Any]) -> tuple[str, str, str]:
    email = str(account.get("email") or "").strip()
    raw_extra = account.get("extra_json") or {}
    if isinstance(raw_extra, str):
        try:
            raw_extra = api.json.loads(raw_extra)
        except (TypeError, ValueError, api.json.JSONDecodeError):
            raw_extra = {}
    if not isinstance(raw_extra, dict):
        raw_extra = {}
    password = str(
        raw_extra.get("account_password")
        or raw_extra.get("login_password")
        or raw_extra.get("registration_password")
        or ""
    ).strip()
    totp_secret = str(account.get("totp_secret") or "").strip()
    return email, password, totp_secret
