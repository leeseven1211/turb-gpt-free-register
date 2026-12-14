"""注册调试的认证失败与邮件证据归类。"""
from __future__ import annotations

from typing import Any

from core.registration.debug_bindings import api


def _is_expected_data_saver_failure(item: dict[str, Any] | None) -> bool:
    """只忽略主动阻断的可选资源，保留明确传输故障与 HTTP 错误。"""
    record = item if isinstance(item, dict) else {}
    try:
        status = int(record.get("status") or 0)
    except (TypeError, ValueError, OverflowError):
        status = 0
    if status >= 400:
        return False
    if api.re.fullmatch(
        r"net::ERR_(?:(?:HTTP2|TUNNEL|PROXY_CONNECTION|SSL|TLS[0-9]*|CERT|CONNECTION|CONN)_[A-Z0-9_]+"
        r"|TIMED_OUT|NAME_NOT_RESOLVED|INTERNET_DISCONNECTED)",
        str(record.get("failure") or ""),
    ):
        return False
    if bool(record.get("_data_saver_blocked")):
        return True
    url = str(record.get("url") or "")
    resource_type = str(record.get("resource_type") or "").strip().lower()
    if not url and not resource_type:
        return False
    try:
        from fnmatch import fnmatchcase
        from core.browser.data_saver import configured_resource_types, configured_url_patterns

        parsed = api.urlsplit(url)
        host = str(parsed.hostname or "").lower()
        path = str(parsed.path or "").lower()
        if (
            (host == "chatgpt.com" and path.startswith("/cdn/assets/"))
            or path.endswith(("/favicon.ico", "/favicon.svg", ".ico", ".svg"))
        ):
            return True
        if resource_type in set(configured_resource_types()):
            return True
        return any(fnmatchcase(url, pattern) for pattern in configured_url_patterns())
    except Exception:
        return False


def _failure_network_evidence(item: dict, stage: str = "") -> dict:
    """内存归因仅保留固定认证类别、状态与布尔事实，不复制头、URL 或正文。"""
    status = int(item.get("status") or 0)
    endpoint = api._submission_endpoint_kind(item.get("url"))
    method = str(item.get("method") or "").upper()
    allowed_methods = {"POST"}
    if endpoint == "nextauth_csrf":
        allowed_methods = {"GET"}
    elif endpoint == "otp_resend":
        allowed_methods = {"GET", "POST"}
    if method not in allowed_methods:
        endpoint = ""
    evidence = {"status": status, "failure": bool(item.get("failure"))}
    if endpoint:
        evidence.update({
            "auth_endpoint": endpoint,
            "stage": api.normalize_stage(item.get("stage") or stage),
            "auth_challenge": status == 403 and (
                api.safe_response_headers(item.get("response_headers")).get("cf-mitigated") == "challenge"
            ),
        })
        auth_error = api.safe_auth_error(item.get("auth_error")) if 400 <= status < 600 else {}
        if auth_error:
            evidence["auth_error"] = auth_error
        failure = item.get("failure")
        if isinstance(failure, str) and failure in {"net::ERR_TUNNEL_CONNECTION_FAILED", "net::ERR_PROXY_CONNECTION_FAILED"}:
            evidence["transport_cause"] = "roxy_proxy_tunnel_failed"
    return evidence


def _pending_auth_failure_cause(network: list[dict], failure_stage: str = "") -> str:
    """只用最后一条认证结果；后续认证成功或明确进度成功会终止旧失败证据。"""
    for item in reversed(network):
        if item.get("auth_progress_confirmed"):
            return ""
        evidence = item if "auth_endpoint" in item else api._failure_network_evidence(item)
        if evidence.get("auth_endpoint"):
            final_stage = api.normalize_stage(failure_stage) if failure_stage else ""
            entry_predecessor = (
                evidence.get("auth_endpoint") in {"nextauth_csrf", "nextauth_signin"}
                and evidence.get("stage") in {"preflight", "browser", "page"}
                and final_stage in {"submit_email", "auth_redirect"}
            )
            if final_stage and evidence.get("stage") != final_stage and not entry_predecessor:
                return ""
            if evidence.get("auth_challenge"):
                return "auth_cloudflare_challenge"
            if (final_stage == "email_otp" and evidence.get("stage") == final_stage
                    and evidence.get("auth_endpoint") == "otp_submit" and evidence.get("status") == 401
                    and not evidence.get("failure")
                    and api.safe_auth_error(evidence.get("auth_error")).get("code") == "wrong_email_otp_code"):
                return "email_otp_code_rejected"
            if (final_stage == "login_password" and evidence.get("stage") == final_stage
                    and evidence.get("auth_endpoint") == "password_submit" and evidence.get("status") == 401
                    and not evidence.get("failure")
                    and api.safe_auth_error(evidence.get("auth_error")).get("code") == "password_reset_required"):
                return "password_change_required"
            return "roxy_proxy_tunnel_failed" if evidence.get("transport_cause") == "roxy_proxy_tunnel_failed" else ""
    return ""


def _challenge_explains_error(info: dict | None) -> bool:
    """直接挑战证据可以细化等待症状，不覆盖最终明确的密码、配置或网络错误。"""
    code = str((info or {}).get("code") or "")
    return code in {
        "", "unknown.unclassified", "email_entry_not_ready", "browser_stage_timeout", "email_transition_timeout",
    } or code.endswith("_receipt_missing")


def _raw_url(value: object) -> str:
    """Return the URL exactly as observed by the local diagnostic collector."""
    return str(value or "")


def _submission_endpoint_kind(url: object) -> str:
    """把认证请求归为白名单类别，不把 URL 查询参数交给提交事实。"""
    return api.auth_submission_endpoint(url)


def _raw_headers(headers: object) -> dict[str, Any]:
    return dict(headers) if isinstance(headers, dict) else {}


def _raw_body(value: object, content_type: str = "") -> tuple[object | None, bool]:
    """Return the original body, applying only the size limit (never redaction)."""
    if value is None:
        return None, False
    max_bytes = max(1, int(getattr(api._cfg, "REGISTRATION_DEBUG_BODY_MAX_KB", 1024) or 1024)) * 1024
    if isinstance(value, bytes):
        raw = value
        try:
            value = raw.decode("utf-8")
        except UnicodeDecodeError:
            if len(raw) > max_bytes:
                return {"truncated": True, "size_bytes": len(raw), "raw_bytes": raw[:max_bytes]}, True
            return raw, False
    if isinstance(value, (dict, list)):
        try:
            encoded = api.json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
        except Exception:
            encoded = str(value).encode("utf-8", errors="replace")
        if len(encoded) > max_bytes:
            return {"truncated": True, "size_bytes": len(encoded), "raw_text": encoded[:max_bytes].decode("utf-8", errors="replace")}, True
        return value, False
    text = str(value)
    encoded = text.encode("utf-8", errors="replace")
    if len(encoded) > max_bytes:
        return encoded[:max_bytes].decode("utf-8", errors="replace"), True
    return value, False


def _email_evidence_from_job(job: dict, context: dict) -> Any:
    supplied = job.get("email_evidence") if job.get("email_evidence") is not None else context.get("email_evidence")
    if not isinstance(supplied, dict):
        return supplied if supplied is not None else {
            "email": job.get("email"),
            "source": job.get("email_source"),
            "pool_record": job.get("email_pool_record"),
            "remote_alias_status": job.get("remote_alias_status"),
            "otp_received": job.get("otp_received"),
            "email_verified": job.get("email_verified"),
            "account_created": job.get("account_created"),
            "persisted": job.get("account_id") is not None,
            "release_result": job.get("email_release_result"),
        }
    defaults = {
        "email": job.get("email"),
        "source": job.get("email_source"),
        "pool_record": job.get("email_pool_record"),
        "remote_alias_status": job.get("remote_alias_status"),
        "otp_received": job.get("otp_received"),
        "email_verified": job.get("email_verified"),
        "account_created": job.get("account_created"),
        "persisted": job.get("account_id") is not None,
        "release_result": job.get("email_release_result"),
    }
    return {**defaults, **supplied}
