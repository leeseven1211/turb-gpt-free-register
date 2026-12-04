# -*- coding: utf-8 -*-
"""Shared, side-effect-free helpers used by WebUI route groups."""
from __future__ import annotations

import re
from copy import deepcopy

from flask import jsonify, request

from core import db
from core.auth.fingerprint import clean_safe_fingerprint_summary
from core.accounts.plans.promotion import promotion_kind_from_record
from core.operations.errors import classify_task_error
from core.operations.presentation import public_progress_snapshot, public_result_status
from core.operations.progress import registration_progress_summary

def _feature_unavailable(name: str, *, driver: str | None = None):
    """配置不完整时返回统一 503；页面禁用之外再做后端兜底。"""
    from core.runtime.capabilities import require_feature
    enabled, reason = require_feature(name, driver=driver) if driver is not None else require_feature(name)
    if enabled:
        return None
    from config.deployment import BROWSER_UNAVAILABLE_CODE, browser_unavailable_reason

    deployment_reason = browser_unavailable_reason()
    code = {"error_code": BROWSER_UNAVAILABLE_CODE} if deployment_reason and reason.startswith(deployment_reason) else {}
    return jsonify({"ok": False, "feature": name, "error": reason, **code}), 503

def _pool_source_arg(default: str = "outlook") -> str:
    src = (request.args.get("source") or "").strip()
    if not src and request.method == "POST":
        data = request.get_json(silent=True) or {}
        src = (data.get("source") or data.get("type") or "").strip()
    return src if src in ("all", "outlook", "generic_api", "cloudflare_domain", "icloud_hide", "email_butler") else default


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
    - 时间戳、错误原因、提链详情等只在前端确实要展示时返回；空值不返回。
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
    password_auth_status = row.get("last_password_auth_status")
    if isinstance(password_auth_status, str) and password_auth_status in {
        "verified", "accepted", "rejected", "unknown", "skipped",
    }:
        out["last_password_auth_status"] = password_auth_status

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
        # 提链成功/失败时才需要。
        "extract_link_status", "extract_link_ok", "extract_link_type", "extract_link_message", "extract_link_error",
        "extract_link_failed_types", "extract_link_last_failed_type", "extract_link_last_failed_at",
        "extract_link_long_url", "extract_link_copy_paste", "extract_link_image_url_png",
        "extract_link_image_url_svg", "extract_link_expires_at",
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


def _account_secret_value(row: dict, field: str) -> str:
    field = (field or "").strip()
    if field == "email":
        return str(row.get("email") or "").strip()
    if field == "extract_link":
        if str(row.get("extract_link_status") or "").lower() != "success" and row.get("extract_link_ok") is not True:
            return ""
        return str(row.get("extract_link_long_url") or row.get("extract_link_copy_paste") or "").strip()
    if field == "access_token":
        return str(row.get("access_token") or "")
    if field == "copy_line":
        return str(row.get("copy_line") or "")
    if field == "account_credentials_line":
        return "----".join((str(row.get("email") or ""), _account_password(row), str(row.get("totp_secret") or "")))
    if field in {"account_password", "registration_password", "login_password"}:
        return _account_password(row)
    if field in {"account_password_line", "registration_password_line", "login_password_line"}:
        password = _account_password(row)
        return f"{row.get('email') or ''}----{password}" if password else ""
    if field == "totp_secret":
        return str(row.get("totp_secret") or "")
    raise ValueError("field 仅支持 email/extract_link/access_token/copy_line/account_credentials_line/account_password/account_password_line/totp_secret/chatgpt_session")


def _account_password(row: dict) -> str:
    extra = row.get("extra_json") or {}
    if isinstance(extra, str):
        try:
            import json
            extra = json.loads(extra)
        except (TypeError, ValueError):
            extra = {}
    if not isinstance(extra, dict):
        return ""
    return str(
        extra.get("account_password")
        or extra.get("login_password")
        or extra.get("registration_password")
        or ""
    )


def _account_registration_password(row: dict) -> str:
    """旧字段兼容别名；新账号统一使用 account_password。"""
    return _account_password(row)


def _job_error_info(row: dict, *, public_status: bool = False) -> dict | None:
    """只用同一 Roxy 任务保存的明确诊断细化展示，不改写任务结果。"""
    progress = row.get('progress') if isinstance(row.get('progress'), dict) else {}
    state = progress.get('diagnostic_state', row.get('diagnostic_state'))
    if state == 'stale':
        return None
    if state == 'ready':
        from core.operations.presentation import diagnostic_failure

        failure = diagnostic_failure(progress if progress.get('diagnostic_state') else row) or {}
        return failure.get('error_info')
    message = row.get("error_message")
    kwargs = {
        "stage": str(row.get("progress_stage") or ""),
        "task_type": str(row.get("job_type") or "registration"),
    }
    if public_status:
        summary = row.get("result_summary")
        kwargs.update({
            "error_code": str(row.get("error_code") or ""),
            "result_summary": summary if isinstance(summary, dict) else row,
            "task_status": str(row.get("status") or ""),
        })
    info = classify_task_error(message, **kwargs)
    snapshot = row.get("config_snapshot")
    if not isinstance(snapshot, dict):
        data = row.get("data")
        snapshot = data.get("config_snapshot") if isinstance(data, dict) else {}
    snapshot = snapshot if isinstance(snapshot, dict) else {}
    if (
        ((info or {}).get("code") in {"unknown.unclassified", "password_page_error"}
         or str((info or {}).get("code") or "").endswith("_failure_diagnostics_missing"))
        and row.get("job_type") in {"registration", "registration_resume"}
        and row.get("status") in {"failed", "request_unknown"}
        and (snapshot.get("registration_driver") or row.get("registration_driver")) == "roxy"
        and kwargs["stage"] in {"login_password", "complete"}
        and type(row.get("id")) is int
    ):
        for key in ("debug_capture_summary", "failure_diagnostics_summary"):
            capture = row.get(key)
            capture = capture if isinstance(capture, dict) else {}
            saved_error = capture.get("error_info")
            saved_error = saved_error if isinstance(saved_error, dict) else {}
            if (
                type(capture.get("job_id")) is int and capture["job_id"] == row["id"]
                and capture.get("capture_mode") in {"full", "failure_only"}
                and capture.get("failure_stage") == "login_password"
                and saved_error.get("code") == saved_error.get("cause_code") == "password_change_required"
            ):
                return classify_task_error(
                    message, stage="login_password", task_type=kwargs["task_type"],
                    result_summary={"cause_code": "password_change_required"},
                )
    summary = row.get("debug_capture_summary")
    summary = summary if isinstance(summary, dict) else {}
    saved = summary.get("error_info")
    saved = saved if isinstance(saved, dict) else {}
    if (
        (info or {}).get("code") == "external.email"
        and re.search(r"(?<![\w])otp_request_unconfirmed:\s*验证码请求缺少页面或网络确认", str(message))
        and row.get("job_type") in {"registration", "registration_resume"}
        and row.get("status") in {"failed", "request_unknown"} and row.get("debug_enabled") is True
        and (snapshot.get("registration_driver") or row.get("registration_driver")) == "roxy"
        and kwargs["stage"] in {"email_otp", "complete"} and summary.get("failure_stage") == "email_otp"
        and type(row.get("id")) is int and type(summary.get("job_id")) is int
        and summary["job_id"] == row["id"] and summary.get("capture_mode") == "full"
        and type(summary.get("run_id")) is int and summary["run_id"] > 0
        and bool(summary.get("execution_id"))
        and (row.get("run_id") is None or row["run_id"] == summary["run_id"])
        and (not row.get("execution_id") or row["execution_id"] == summary["execution_id"])
        and saved.get("code") == saved.get("cause_code") == "email_otp_no_mail"
        and saved.get("otp_request_accepted") is True
    ):
        refined = classify_task_error(
            message, stage="email_otp", task_type=kwargs["task_type"],
            result_summary={"cause_code": "email_otp_no_mail"},
        )
        if refined is not None:
            return {**refined, "otp_request_accepted": True}
    # 不信任任意保存的展示字段；固定原因码重新交给统一分类器，沿用原未知语义。
    if (
        (info or {}).get("code") == "email_submit_unconfirmed"
        and row.get("job_type") in {"registration", "registration_resume"}
        and row.get("status") in {"failed", "request_unknown"}
        and row.get("debug_enabled") is True
        and (snapshot.get("registration_driver") or row.get("registration_driver")) == "roxy"
        and kwargs["stage"] in {"submit_email", "auth_redirect", "complete"}
        and type(row.get("id")) is int and type(summary.get("job_id")) is int
        and summary["job_id"] == row["id"]
        and summary.get("capture_mode") == "full"
        and summary.get("failure_stage") in {"submit_email", "auth_redirect"}
        and kwargs["stage"] in {summary["failure_stage"], "complete"}
        and saved.get("code") == saved.get("cause_code") == "auth_cloudflare_challenge"
    ):
        return classify_task_error(
            message, stage=summary["failure_stage"], task_type=kwargs["task_type"],
            result_summary={"cause_code": "auth_cloudflare_challenge"},
        )
    return info


def _refined_job_error_info(row: dict, *, public_status: bool = False) -> dict | None:
    """历史 ready 诊断仍显示通用内核码时，用原始错误重算具体原因；不改库。"""
    info = _job_error_info(row, public_status=public_status)
    if not isinstance(info, dict) or info.get("code") not in {
            "sentinel_rs_registration_failed", "sentinel_rs_result_invalid"}:
        return info
    message = row.get("error_message")
    if not message:
        return info
    kwargs = {
        "stage": str(row.get("progress_stage") or ""),
        "task_type": str(row.get("job_type") or "registration"),
    }
    if public_status:
        summary = row.get("result_summary")
        kwargs.update({
            # 通用内核码会压过原文细化；这里必须让内核原文决定具体原因。
            "error_code": "",
            "result_summary": summary if isinstance(summary, dict) else row,
            "task_status": str(row.get("status") or ""),
        })
    refined = classify_task_error(message, **kwargs)
    if not isinstance(refined, dict):
        return info
    if refined.get("code") in {
            "", "unknown.unclassified", "registration_failure_diagnostics_missing",
            "sentinel_rs_registration_failed", "sentinel_rs_result_invalid"}:
        return info
    return refined


def _refine_stored_diagnostic(row: dict, diagnostic, *, public_status: bool = False):
    """只修正显示层的通用内核主因；保存的诊断修订保持不变。"""
    if not isinstance(diagnostic, dict):
        return diagnostic
    primary = diagnostic.get("primary")
    if not isinstance(primary, dict):
        return diagnostic
    reason_code = str(primary.get("reason_code") or "")
    if reason_code in {"email_otp_no_mail", "protocol_session_incomplete"}:
        try:
            from core.operations.diagnostics.catalog import get_reason

            category = get_reason(reason_code).category
        except Exception:
            return diagnostic
        if category == primary.get("category"):
            return diagnostic
        refined = deepcopy(diagnostic)
        refined["primary"] = {**primary, "category": category}
        return refined
    if reason_code != "sentinel_rs_registration_failed":
        return diagnostic
    info = _refined_job_error_info(row, public_status=public_status)
    if not isinstance(info, dict):
        return diagnostic
    code = str(info.get("code") or "")
    if not code or code == "sentinel_rs_registration_failed":
        return diagnostic
    try:
        from core.operations.diagnostics.catalog import get_reason

        category = get_reason(code).category
    except Exception:
        return diagnostic
    refined = deepcopy(diagnostic)
    refined["primary"] = {**primary, "reason_code": code, "category": category}
    return refined


def _compact_job_for_list(row: dict, *, include_progress: bool = True, summarize_routes: bool = False,
                          public_status: bool = False) -> dict:
    """注册任务列表轻量对象：只返回表格展示和按钮判断需要的字段。"""
    out = {
        "id": row.get("id"),
        "status": public_result_status(row.get("status"), row) if public_status else row.get("status"),
    }
    source = row.get('progress') if isinstance(row.get('progress'), dict) and 'diagnostic_state' in row['progress'] else row
    if 'diagnostic_state' in source:
        out.update({key: source.get(key) for key in ('diagnostic_state','diagnostic_revision','diagnostic')})
    config_snapshot = row.get("config_snapshot")
    if not isinstance(config_snapshot, dict):
        row_data = row.get("data")
        config_snapshot = row_data.get("config_snapshot") if isinstance(row_data, dict) else None
    registration_driver = (
        config_snapshot.get("registration_driver")
        if isinstance(config_snapshot, dict)
        else row.get("registration_driver")
    )
    if registration_driver:
        out["registration_driver"] = str(registration_driver)
    for key in (
        "parent_job_id", "root_job_id", "retry_attempt", "email", "started_at", "completed_at",
        "email_source",
        "display_status", "retryable", "retry_action", "retry_label",
        "manual_otp_required", "proxy_provider", "proxy_status", "proxy_endpoint",
        "proxy_exit_ip", "proxy_region", "proxy_acquired_at", "proxy_expires_at",
        "batch_id", "batch_index", "batch_size", "batch_workers",
        "progress_stage", "progress_updated_at", "progress_steps",
        "operation_task_id", "operation_run_id", "progress",
        "route_attempt_no", "route_attempts", "internal_retry_count",
        "internal_retry_kind", "internal_retry_last_reason",
        "legacy_retry_timing",
        "otp_evidence", "otp_request_count", "otp_failure_code",
        "debug_enabled", "debug_state", "debug_hold_until", "debug_pause_reason",
        "debug_capture_summary",
        "failure_diagnostics_state", "failure_diagnostics_category",
        "failure_diagnostics_failure_reason", "failure_diagnostics_summary",
    ):
        if not include_progress and key in {"progress", "progress_steps", "route_attempts"}:
            continue
        value = row.get(key)
        if public_status and key == "display_status":
            value = public_result_status(value, row)
        if value is not None and value != "" and value is not False:
            out[key] = value
    err = str(row.get("error_message") or "").strip()
    if err:
        # 列表只需要摘要；完整错误和堆栈看“任务日志”。
        out["error_message"] = err[:240] + ("…" if len(err) > 240 else "")
        out["error_info"] = _refined_job_error_info(row, public_status=public_status)
    elif public_status and out["status"] == "failed":
        out["error_info"] = _refined_job_error_info(row, public_status=True)
    if out.get("diagnostic") is not None:
        out["diagnostic"] = _refine_stored_diagnostic(
            row, out["diagnostic"], public_status=public_status,
        )
    if (
        str(row.get("status") or "") == "success"
        and "代理线路瞬时失败，准备换线重试" in err
        and not int(row.get("internal_retry_count") or 0)
    ):
        # 兼容结构化自动重试字段上线前的成功任务（例如 #749）。
        out["internal_retry_count"] = 1
        out["internal_retry_kind"] = "proxy_rotation"
        out["internal_retry_last_reason"] = err[:300]
        out["warning_summary"] = err[:300]
        # Older rows only kept one timestamp per stage and overwrote the end
        # after route retry.  Those durations cannot be repaired reliably.
        out["legacy_retry_timing"] = True
        out.pop("error_message", None)
        out.pop("error_info", None)
    # 未加载完整快照时沿用已绑定的执行身份；尚无映射的旧 Job 沿用原编号。
    if include_progress and not out.get("progress"):
        from core.operations.progress import build_progress_snapshot

        task_id, run_id = 0, int(row.get('id') or 0)
        if row.get('operation_task_id') and row.get('operation_run_id'):
            task_id, run_id = int(row['operation_task_id']), int(row['operation_run_id'])
        out["progress"] = build_progress_snapshot(task_id, run_id, str(row.get("job_type") or "registration"),
                                                  {**row, 'id': run_id, "error_message": err}, [])
    if summarize_routes and isinstance(out.get("progress"), dict):
        # 已有统一主步骤时不再重复发送旧步骤；旧来源的 fallback 仍保留原始证据。
        source_progress = row.get("progress")
        if isinstance(source_progress, dict) and source_progress.get("main_steps"):
            out.pop("progress_steps", None)
        progress = out["progress"]
        out["progress"] = {
            **progress,
            "routes": [{key: value for key, value in route.items() if key != "steps"}
                       for route in progress.get("routes") or []],
        }
    if public_status and isinstance(out.get("progress"), dict):
        out["progress"] = public_progress_snapshot(out["progress"])
    return out


def _job_status_counts(rows: list[dict], *, public_status: bool = False) -> dict:
    counts: dict[str, int] = {}
    for row in rows:
        status = str(row.get("status") or "unknown")
        if public_status:
            status = public_result_status(status, row)
        counts[status] = counts.get(status, 0) + 1
    counts["active"] = sum(int(counts.get(s, 0) or 0) for s in ("pending", "running", "stopping"))
    return counts


def _progress_batch_slots(rows: list[dict]) -> tuple[str, dict[int, dict], dict[int, list[dict]]]:
    """按根任务归并重试，并确定实际展示的尝试；查询快照和渲染共用同一规则。"""
    roots = {
        int(row.get("id") or 0): row
        for row in rows
        if not row.get("root_job_id")
    }

    def effective_batch_id(row: dict) -> str:
        if row.get("effective_batch_id"):
            return str(row.get("effective_batch_id") or "")
        root = roots.get(int(row.get("root_job_id") or row.get("id") or 0), row)
        return str(root.get("batch_id") or row.get("batch_id") or "")

    latest = next((row for row in rows if effective_batch_id(row)), None)
    if latest is None:
        return "", roots, {}
    batch_id = effective_batch_id(latest)
    batch_rows = [row for row in rows if effective_batch_id(row) == batch_id]

    slot_rows: dict[int, list[dict]] = {}
    for row in batch_rows:
        root_id = int(row.get("root_job_id") or row.get("id") or 0)
        slot_rows.setdefault(root_id, []).append(row)
    for attempts in slot_rows.values():
        attempts.sort(key=lambda row: (int(row.get("retry_attempt") or 0), int(row.get("id") or 0)))
    return batch_id, roots, slot_rows


def _current_slot_attempt(attempts: list[dict]) -> dict:
    return max(attempts, key=lambda row: (int(row.get('retry_attempt') or 0), int(row.get('id') or 0)))


def _current_progress_jobs(rows: list[dict]) -> list[dict]:
    return [_current_slot_attempt(attempts) for attempts in _progress_batch_slots(rows)[2].values()]


def _job_attempts_summary(attempts: list[dict], current: dict, compact: dict, *, public_status: bool) -> list[dict]:
    items = []
    for row in attempts:
        attempt = compact if row is current else _compact_job_for_list(row, include_progress=False, public_status=public_status)
        items.append({
            "id": int(row.get("id") or 0),
            "retry_attempt": int(row.get("retry_attempt") or 0),
            "job_type": str(row.get("job_type") or "registration"),
            "status": str(attempt.get("status") or "pending"),
            "started_at": row.get("started_at"),
            "completed_at": row.get("completed_at"),
            "error_message": str(attempt.get("error_message") or "")[:240] or None,
            "error_info": attempt.get("error_info") or {},
            "warning_summary": str(attempt.get("warning_summary") or "")[:240] or None,
            "internal_retry_count": int(attempt.get("internal_retry_count") or 0),
        })
    return items


def _latest_progress_batch(rows: list[dict], *, summarize_routes: bool = False, public_status: bool = False,
                           progress_detail: bool = True) -> dict | None:
    """构造批次 TaskSlot 进度；人工重试不重复增加批次任务数。"""
    batch_id, roots, slot_rows = _progress_batch_slots(rows)
    if not batch_id:
        return None
    batch_rows = [row for attempts in slot_rows.values() for row in attempts]
    latest = batch_rows[0]
    selected_rows: list[dict] = []
    items: list[dict] = []
    for root_id, attempts in slot_rows.items():
        current = _current_slot_attempt(attempts)
        root = roots.get(root_id) or attempts[0]
        selected_rows.append(current)
        compact = _compact_job_for_list(
            current, include_progress=progress_detail, summarize_routes=summarize_routes, public_status=public_status,
        )
        if progress_detail:
            compact["attempts"] = _job_attempts_summary(attempts, current, compact, public_status=public_status)
        else:
            compact["progress"] = registration_progress_summary(
                str(current.get("job_type") or "registration"), compact["status"], current,
            )
            if compact.get('diagnostic_state') in {'ready', 'stale'}:
                from core.operations.presentation import diagnostic_failure

                compact['progress']['failure'] = diagnostic_failure(current)
            for key in ("otp_evidence", "debug_capture_summary", "failure_diagnostics_summary"):
                compact.pop(key, None)
            if str(compact.get("status") or "").lower() == "success":
                for key in ("diagnostic", "diagnostic_state", "diagnostic_revision"):
                    compact.pop(key, None)
        compact.update({
            "root_job_id": root_id,
            "batch_id": batch_id,
            "batch_index": int(
                (root.get("batch_index") if root is not current else None)
                or current.get("slot_batch_index")
                or root.get("batch_index")
                or current.get("batch_index")
                or 1
            ),
            "batch_size": int(root.get("batch_size") or len(slot_rows)),
            "retry_count": max(
                int(current.get("slot_retry_count") or 0),
                max(int(row.get("retry_attempt") or 0) for row in attempts),
            ),
        })
        items.append(compact)

    items.sort(key=lambda row: (int(row.get("batch_index") or 0), int(row.get("root_job_id") or 0)))
    selected_rows.sort(key=lambda row: int(
        (roots.get(int(row.get("root_job_id") or row.get("id") or 0)) or {}).get("batch_index")
        or row.get("slot_batch_index")
        or row.get("batch_index")
        or 0
    ))
    counts = _job_status_counts(selected_rows, public_status=public_status)
    stage_counts: dict[str, dict] = {}
    failure_counts: dict[str, dict] = {}
    for item in items:
        progress = item.get("progress") or {}
        for location, target in ((progress.get("current"), stage_counts), (progress.get("failure"), failure_counts)):
            if not location:
                continue
            key = str(location.get("step_id") or "unknown")
            bucket = target.setdefault(key, {"step_id": key, "label": location.get("label") or "失败位置未记录", "count": 0})
            bucket["count"] += 1
    all_terminal = all(str(row.get("status") or "") not in {"pending", "running", "stopping"} for row in selected_rows)
    return {
        "batch_id": batch_id,
        "total": len(slot_rows),
        "workers": int(latest.get("batch_workers") or 1),
        "created_at": min(
            (str(row.get("slot_min_created_at") or row.get("created_at") or "")
             for row in batch_rows if (row.get("slot_min_created_at") or row.get("created_at"))),
            default="",
        ),
        "started_at": min((str(row.get("started_at") or "") for row in batch_rows if row.get("started_at")), default=""),
        "completed_at": max((str(row.get("completed_at") or "") for row in selected_rows if row.get("completed_at")), default="") if all_terminal else "",
        "status_counts": counts,
        "current_stage_counts": list(stage_counts.values()),
        "failure_stage_counts": list(failure_counts.values()),
        "stages": [
            {"key": key, "label": "本次总耗时" if key == "complete" else label}
            for key, label in db.JOB_PROGRESS_STAGES
        ],
        "items": items,
    }
