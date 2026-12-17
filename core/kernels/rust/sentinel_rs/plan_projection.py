"""将 Rust 内核返回的套餐与额度原始 JSON 投影为标准结果（零 HTTP）。"""
from __future__ import annotations

from core.accounts.plans import client as plan_client
from core.accounts.plans.promotion import sanitize_promotion_text

from .remote_error import plan_failure, valid_status


def _plan_history_record(result: dict, *, phase: str) -> dict:
    record = {
        "phase": phase,
        "ok": bool(result.get("ok")),
        "http_status": result.get("http_status"),
        "checked_at": result.get("checked_at"),
        "current_plan_type": result.get("current_plan_type"),
    }
    if not result.get("ok"):
        record["error"] = sanitize_promotion_text(result.get("error"))
    for key in ("account_promotions", "promotion_query_snapshot"):
        if key in result:
            record[key] = result[key]
    return record


def _project_quota(attempt: dict) -> dict:
    status = str(attempt.get("quota_status") or "skipped").strip().lower()
    http_status = valid_status(attempt.get("quota_http_status"))
    quota_json = attempt.get("quota_json")
    if status == "success" and isinstance(quota_json, dict):
        parsed = plan_client.parse_quota_usage(quota_json)
        parsed["quota_http_status"] = http_status
        return parsed
    if status == "failed":
        return {
            "quota_status": "failed",
            "quota_checked_at": plan_client.now_iso(),
            "quota_http_status": http_status,
            "quota_error": plan_failure(attempt.get("quota_error"), http_status, quota=True),
        }
    return {}


def _project_attempt(attempt: dict, *, token: str, claims: dict, route_meta: dict) -> dict:
    http_status = valid_status(attempt.get("http_status"))
    raw_attempt_count = attempt.get("attempt_count")
    try:
        attempt_count = 1 if raw_attempt_count is None else int(raw_attempt_count)
    except (TypeError, ValueError):
        attempt_count = 1
    raw_max_attempts = attempt.get("max_attempts")
    try:
        max_attempts = attempt_count if raw_max_attempts is None else int(raw_max_attempts)
    except (TypeError, ValueError):
        max_attempts = attempt_count
    request_timeout = float(attempt.get("timeout_secs") or 15.0)
    accounts_json = attempt.get("accounts_json")
    parse_error = None
    if attempt.get("ok") and isinstance(accounts_json, dict):
        try:
            parsed = plan_client.parse_accounts_check(accounts_json, token=token)
            parsed["http_status"] = http_status
            parsed["attempt_count"] = attempt_count
            parsed["max_attempts"] = max_attempts
            parsed["request_timeout"] = request_timeout
            parsed["retryable"] = False
            parsed.update(route_meta)
            parsed.update(_project_quota(attempt))
            return parsed
        except ValueError:
            parse_error = "套餐响应解析失败"

    is_auth_expired = http_status == 401
    error = parse_error or plan_failure(attempt.get("error"), http_status)
    return {
        "ok": False,
        "checked_at": plan_client.now_iso(),
        "http_status": http_status,
        "error": error,
        "retryable": bool(attempt.get("retryable", not is_auth_expired)),
        "attempt_count": attempt_count,
        "max_attempts": max_attempts,
        "request_timeout": request_timeout,
        **route_meta,
        **{k: v for k, v in claims.items() if k != "payload"},
        # 远端 401 优先于本地 JWT 中为空或仍在有效期内的时间信息。
        **({"token_expired": True, "needs_live_check": True} if is_auth_expired else {}),
    }


def attempt_has_request(attempt: dict | None) -> bool:
    """Return whether an attempt contains a credential-bearing HTTP observation.

    Rust can abort before dispatching the first request while waiting for the
    shared plan-check rate slot. Such an attempt has ``attempt_count=0`` and no
    status. It remains visible in the plan result, but must not verify or reject
    the access token.
    """
    if not isinstance(attempt, dict):
        return False
    try:
        attempt_count = int(attempt.get("attempt_count"))
    except (TypeError, ValueError):
        attempt_count = 1
    return attempt_count > 0 or attempt.get("http_status") is not None


def _projection_context(*, access_token: str, proxy: str) -> tuple[str, dict, dict]:
    token = plan_client.normalize_token(access_token)
    claims = plan_client.token_claims(token) if token else {}
    masked_proxy = plan_client._mask_proxy(proxy)
    route_meta = {
        "proxy_mode": "session",
        "network_route": "proxy" if masked_proxy else "direct",
        "proxy_used": masked_proxy or None,
    }
    return token, claims, route_meta


def project_native_plan_attempt(
    attempt: dict, *, access_token: str, proxy: str = "",
) -> dict:
    """投影 Rust 套餐查询的一次实际 HTTP 观察。

    注册复查会保留首查的套餐快照，同时需要把每次响应作为独立凭据证据
    写回。这个入口只投影单次观察，避免把复查的 401 隐藏在最终套餐结果里。
    """
    if not isinstance(attempt, dict):
        return {
            "ok": False,
            "checked_at": plan_client.now_iso(),
            "http_status": None,
            "error": "Rust 内核未返回本次套餐查询结果",
            "retryable": True,
        }
    token, claims, route_meta = _projection_context(access_token=access_token, proxy=proxy)
    return _project_attempt(attempt, token=token, claims=claims, route_meta=route_meta)


def project_native_plan_check(native_plan: dict | None, *, access_token: str, proxy: str = "") -> dict:
    """把 Rust 上报的 `plan_check` 事件结构化为与 Python 协议查询一致的结果字典。"""
    token, claims, route_meta = _projection_context(access_token=access_token, proxy=proxy)
    if not isinstance(native_plan, dict) or not native_plan.get("enabled") or not isinstance(native_plan.get("initial"), dict):
        return {
            "ok": False,
            "checked_at": plan_client.now_iso(),
            "http_status": None,
            "error": "Rust 内核未返回套餐查询结果",
            "retryable": True,
            **route_meta,
            **{k: v for k, v in claims.items() if k != "payload"},
        }

    initial_res = _project_attempt(native_plan["initial"], token=token, claims=claims, route_meta=route_meta)
    history = [_plan_history_record(initial_res, phase="initial")]
    result = initial_res
    if isinstance(native_plan.get("recheck"), dict):
        recheck_res = _project_attempt(native_plan["recheck"], token=token, claims=claims, route_meta=route_meta)
        history.append(_plan_history_record(recheck_res, phase="registration_recheck"))
        if recheck_res.get("ok"):
            result = recheck_res
    result["promotion_query_history"] = history
    return result
