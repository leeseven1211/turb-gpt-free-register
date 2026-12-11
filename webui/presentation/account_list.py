"""账号列表字段与安全指纹摘要。"""
from __future__ import annotations

from core.auth.fingerprint import clean_safe_fingerprint_summary
from core.accounts.plans.promotion import promotion_kind_from_record
from core.accounts.password_status import password_auth_status
from webui.presentation.account_values import _account_password


def _compact_fingerprint_summary(row: dict) -> dict:
    """把最近认证指纹压缩成详情抽屉需要的安全摘要。"""
    raw = row.get("last_auth_fingerprint")
    if isinstance(raw, str):
        try:
            import json

            raw = json.loads(raw)
        except (TypeError, ValueError, json.JSONDecodeError):
            return {}
    safe = clean_safe_fingerprint_summary(raw)
    if not safe:
        return {}

    browser = "/".join(
        str(item) for item in (
            safe.get("browser_family"),
            safe.get("browser_version"),
            safe.get("browser_os"),
        ) if item
    )
    width = safe.get("screen_width")
    height = safe.get("screen_height")
    screen = f"{width}x{height}" if width is not None and height is not None else ""
    hardware = " / ".join(
        str(item) for item in (
            f"{safe['hardware_concurrency']} 核" if safe.get("hardware_concurrency") is not None else "",
            f"{safe['device_memory']} GB" if safe.get("device_memory") is not None else "",
        ) if item
    )
    compact = {
        "source": safe.get("source"),
        "profile_ref": safe.get("profile_ref"),
        "browser": browser,
        "screen": screen,
        "device_pixel_ratio": safe.get("device_pixel_ratio"),
        "hardware": hardware,
        "language": safe.get("navigator_language"),
        "timezone": safe.get("timezone_iana"),
        "geo_country": safe.get("geo_country"),
        "proxy_mode": safe.get("proxy_mode"),
        "observed_at": safe.get("observed_at"),
    }
    return {key: value for key, value in compact.items() if value not in (None, "")}


def _compact_account_for_list(row: dict) -> dict:
    """账号列表轻量对象：只返回当前表格渲染和按钮判断必需字段。

    原则：
    - 不返回完整 Token / Token 预览 / TOTP Secret。
    - 时间戳、错误原因等只在前端确实要展示时返回；空值不返回。
    - 复制/下载敏感内容时再通过 /secret 接口按需读取。
    """
    out = {
        "id": row.get("id"),
        "email": row.get("email"),
        "has_access_token": bool(row.get("has_access_token")) or bool(str(row.get("access_token") or "").strip()),
        "has_account_password": bool(row.get("has_account_password")) or bool(_account_password(row)),
        "totp_enabled": bool(row.get("totp_enabled")) or bool(row.get("totp_secret")),
        "email_invalid": row.get("email_invalid") is True,
        "team_memberships": row.get("team_memberships") or [],
    }
    retry = row.get("registration_retry")
    if isinstance(retry, dict):
        out["registration_retry"] = {
            key: retry.get(key) for key in ("available", "source_job_id", "action", "label", "reason", "active")
        }
    for key in ("email_invalid_reason", "email_invalid_at", "email_invalid_source"):
        out[key] = row.get(key) if out["email_invalid"] else None
    # 仅展示已记录的远端密码结果，不从本地密码、Token 或认证方式反推。
    password_status = password_auth_status(row)
    if password_status:
        out["last_password_auth_status"] = password_status

    # 这些是列表固定列直接展示字段。
    for key in (
        "user_name", "email_source", "registration_driver", "note", "archived", "created_at", "updated_at",
        "manual_import_line", "manual_imported_at",
        "plan_type", "current_plan_type", "plus_trial_eligible",
        "plan_check_status", "codex_status", "codex_credential_state",
        "codex_execution_status", "codex_last_run_status", "codex_active_run_id", "account_status",
        "registration_proxy_provider", "registration_proxy_region",
        "deactivation_mail_detected", "deactivation_mail_scan_status",
    ):
        if key in row:
            out[key] = row.get(key)

    if row.get("plan_check_status") in ("queued", "running") or row.get("plan_check_ok") is False:
        out["plan_check_ok"] = row.get("plan_check_ok")

    # 下面字段仅在有值时返回，避免每行堆满 null/空字符串/内部状态。
    optional_keys = (
        # 套餐展示补充：付费到期/折扣/失败原因。
        "plan_check_error", "plan_check_trigger", "plan_check_queued_at", "plan_check_started_at",
        "plan_last_success_at", "plan_expires_at", "plan_renews_at", "renews_at",
        "billing_period", "billing_currency", "discount_amount", "discount_type",
        "discount_expires_at", "discount_promo_campaign_id",
        "plus_promo_eligible", "plus_promo_kind", "plus_discount_eligible",
        "plus_promo_campaign_id", "plus_promo_title", "plus_promo_summary",
        "plus_promo_discount_percentage", "plus_promo_duration_num_periods",
        "plus_promo_duration_period", "plus_promo_promotion_type",
        "plus_promo_promotion_type_label", "plus_trial_campaign_id", "plus_trial_title",
        "plus_trial_discount_percentage", "plus_trial_duration_num_periods",
        "plus_trial_duration_period", "plus_trial_promotion_type_label",
        "account_promotions", "promotion_query_snapshot", "plan_check_countries", "plan_check_partial",
        # 额度窗口快照（来自 ChatGPT /wham/usage，不返回原始响应）。
        "quota_status", "quota_checked_at", "quota_http_status", "quota_error",
        "quota_type", "quota_windows", "quota_last_success_at",
        "token_expired", "token_expires_at", "account_status_reason", "account_status_at",
        # 查活状态。
        "live_check_status", "live_check_error", "live_check_http_status", "live_checked_at",
        # 最近一次认证的低敏状态；完整认证上下文不进入列表。
        "last_auth_method", "last_auth_fallback_used",
        # Codex 状态提示。
        "codex_error",
        # 封号邮件信号缓存（不包含邮件正文和任何凭据）。
        "deactivation_mail_checked_at", "deactivation_mail_received_at",
        "deactivation_mail_subject", "deactivation_mail_sender", "deactivation_mail_error",
        "deactivation_mail_confidence", "deactivation_mail_scan_trigger",
    )
    for key in optional_keys:
        value = row.get(key)
        if value is not None and value != "":
            out[key] = value
    if "plan_check_country_results" in row:
        from core.accounts.plans.countries import public_country_results
        out["plan_check_country_results"] = public_country_results(row["plan_check_country_results"])
    from core.accounts.plans.countries import promotion_country_from_row
    promotion_country = promotion_country_from_row(row)
    if promotion_country:
        out["plan_promotion_country"] = promotion_country
    fingerprint_summary = _compact_fingerprint_summary(row)
    if fingerprint_summary:
        out["fingerprint_summary"] = fingerprint_summary
    promo_kind = promotion_kind_from_record(row)
    out["plus_promo_kind"] = promo_kind
    out["plus_promo_eligible"] = promo_kind in {"free_trial", "discount", "other_promo"}
    out["plus_trial_eligible"] = promo_kind == "free_trial"
    out["plus_discount_eligible"] = promo_kind == "discount"
    if out["has_access_token"] and not out.get("token_expires_at"):
        from core.accounts.plans.client import token_claims
        claims = token_claims(str(row.get("access_token") or ""))
        if claims.get("token_expires_at"):
            out["token_expires_at"] = claims.get("token_expires_at")
            out["token_expired"] = claims.get("token_expired")
    plan = str(row.get("current_plan_type") or row.get("plan_type") or "").lower()
    if any(x in plan for x in ("plus", "pro", "team", "go")):
        expire = row.get("expires_at")
        if expire:
            out["expires_at"] = expire
    return out
