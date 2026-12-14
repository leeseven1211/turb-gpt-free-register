"""账号列表状态轮询与紧凑状态投影。"""
from __future__ import annotations

import hashlib
import json

from core.accounts.password_status import password_auth_status
from core.storage import postgres as postgres_store, records as record_store
from core.storage.accounts.listing_scope import (
    _ACCOUNT_MAIL_DETECTED,
    _account_page_sql,
    _account_password_page_result,
    _account_password_page_sql,
    _account_password_shared_page_eligible,
    _account_where,
    _read_account_memberships,
)
from core.storage.accounts.projection import decorate_account
from core.storage.accounts.credential_presentation import TOKEN_PUBLIC_FIELDS, public_token_projection
from core.storage.credential_fields import LIFECYCLE_COLUMNS
from core.storage.accounts.query import _ACCOUNT_ACCESS_TOKEN_PRESENT, _ACCOUNT_PASSWORD_PRESENT
from core.storage.query_support import PageRequest, _connect, _q, _revision, _text


def list_account_statuses(
    request: PageRequest,
    *,
    compact: bool = False,
    archived: str = "0",
    team_scope: str = "all",
    plus_scope: str = "all",
    plan: str = "",
    q: str = "",
    date_from: str = "",
    date_to: str = "",
) -> dict:
    accounts = _q(record_store.ACCOUNTS)
    where, params = _account_where(
        archived,
        plan,
        q,
        date_from,
        date_to,
        request.filters,
        team_scope=team_scope, plus_scope=plus_scope,
    )
    clause = f" WHERE {' AND '.join(where)}" if where else ""
    fields = (
        "id", "email", "archived", "email_invalid", "plan_type", "current_plan_type", "plus_trial_eligible",
        "plus_promo_eligible", "plus_promo_kind", "plus_discount_eligible",
        "plus_promo_campaign_id", "plus_promo_title", "plus_promo_summary",
        "plus_promo_discount_percentage", "plus_promo_duration_num_periods",
        "plus_promo_duration_period", "plus_promo_promotion_type",
        "plus_promo_promotion_type_label", "plan_check_ok", "plan_last_success_at",
        "codex_status", "codex_credential_state", "codex_execution_status",
        "codex_last_run_status", "codex_active_run_id",
        "plan_check_status", "deactivation_mail_scan_status", "updated_at", "token_expires_at", "live_check_status",
        *LIFECYCLE_COLUMNS,
    )
    selected = ", ".join(f"a.{postgres_store.quote_identifier(name)}" for name in fields)
    selected += (
        ", (a.data - ARRAY['access_token','id_token','refresh_token','password','login_password',"
        "'registration_password','totp_secret','extra_json']::text[] "
        "|| jsonb_build_object('has_access_token', "
        f"{_ACCOUNT_ACCESS_TOKEN_PRESENT}, 'has_account_password', {_ACCOUNT_PASSWORD_PRESENT}, "
        f"'deactivation_mail_detected', {_ACCOUNT_MAIL_DETECTED})) AS data"
    )
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL jit = off")
        if _account_password_shared_page_eligible(
            request, plan=plan, q=q, date_from=date_from, date_to=date_to,
        ):
            cur.execute(_account_password_page_sql(accounts, selected, clause),
                        (*params, request.limit, request.offset))
            aggregate, raw_rows = _account_password_page_result(cur.fetchall())
            total = int(aggregate["total"] or 0)
        else:
            cur.execute(f"SELECT COUNT(*) AS total, MAX(a.updated_at) AS latest FROM {accounts} a{clause}", params)
            aggregate = cur.fetchone()
            total = int(aggregate["total"] or 0)
            raw_rows = []
            if total:
                cur.execute(
                    _account_page_sql(
                        accounts, selected, clause, request,
                        total=total, plan=plan, q=q, date_from=date_from, date_to=date_to,
                    ),
                    (*params, request.limit, request.offset),
                )
                raw_rows = cur.fetchall()
        memberships = _read_account_memberships([row["id"] for row in raw_rows], conn=conn)
    wanted = {
        "plan_check_status", "plan_check_ok", "plan_check_error", "plan_check_trigger",
        "plan_check_queued_at", "plan_check_started_at", "plan_check_completed_at", "plan_checked_at",
        "plan_last_success_at", "plan_check_network_route", "plan_check_proxy_used",
        "plan_check_proxy_fallback_reason", "expires_at", "plan_expires_at", "plan_renews_at", "renews_at",
        "quota_status", "quota_checked_at", "quota_http_status", "quota_error",
        "quota_type", "quota_windows", "quota_last_success_at",
        "billing_period", "billing_currency", "discount_amount", "discount_type", "discount_expires_at",
        "discount_promo_campaign_id",
        "plus_promo_eligible", "plus_promo_kind", "plus_discount_eligible",
        "plus_promo_campaign_id", "plus_promo_title", "plus_promo_summary",
        "plus_promo_discount_percentage", "plus_promo_duration_num_periods",
        "plus_promo_duration_period", "plus_promo_promotion_type",
        "plus_promo_promotion_type_label", "plus_trial_campaign_id", "plus_trial_title",
        "plus_trial_discount_percentage", "plus_trial_duration_num_periods",
        "plus_trial_duration_period", "plus_trial_promotion_type_label",
        "account_promotions", "promotion_query_snapshot", "plan_check_countries", "plan_check_country_results", "plan_check_partial",
        "codex_status",
        "codex_credential_state", "codex_execution_status", "codex_last_run_status", "codex_active_run_id",
        "codex_error", "access_token", "account_status", "account_status_reason", "account_status_at",
        "updated_at", "deactivation_mail_scan_status", "deactivation_mail_detected",
        "deactivation_mail_checked_at", "deactivation_mail_received_at", "deactivation_mail_subject",
        "deactivation_mail_sender", "deactivation_mail_error",
        "last_password_auth_status", "last_auth_method", "live_checked_at",
        "live_check_status", "live_check_error", "live_check_http_status", *TOKEN_PUBLIC_FIELDS,
    }
    items = []
    for raw in raw_rows:
        row = decorate_account(record_store.merge_row(record_store.ACCOUNTS, raw))
        item = {key: value for key, value in row.items() if key in wanted | {"id", "email", "archived", "plan_type", "current_plan_type", "plus_trial_eligible"} and value not in (None, "")}
        item["team_memberships"] = memberships.get(int(row["id"]), [])
        item["has_access_token"] = bool(_text(row.get("has_access_token")))
        item["has_account_password"] = row.get("has_account_password") is True
        item["last_password_auth_status"] = password_auth_status(row)
        item["email_invalid"] = row.get("email_invalid") is True
        item.update(public_token_projection(row))
        # 状态读取同时提供封号扫描展示事实，显式空值清除上一轮标题和错误。
        for key in ("deactivation_mail_scan_status", "deactivation_mail_detected",
                    "deactivation_mail_checked_at", "deactivation_mail_received_at",
                    "deactivation_mail_subject", "deactivation_mail_sender", "deactivation_mail_error"):
            item[key] = row.get(key)
        # 显式清除值，确保轮询合并不会残留旧邮箱失效原因和时间。
        for key in ("email_invalid_reason", "email_invalid_at", "email_invalid_source"):
            item[key] = row.get(key) if item["email_invalid"] else None
        if "plan_check_country_results" in item:
            from core.accounts.plans.countries import public_country_results
            item["plan_check_country_results"] = public_country_results(item["plan_check_country_results"])
        from core.accounts.plans.countries import promotion_country_from_row
        promotion_country = promotion_country_from_row(row)
        # 轮询结果必须显式返回 null，前端 Object.assign 才能清除旧单国投影。
        item["plan_promotion_country"] = promotion_country
        if compact:
            details = {key: item.pop(key, None) for key in (
                "account_promotions", "promotion_query_snapshot", "plan_check_country_results",
            )}
            item["plan_details_revision"] = hashlib.sha256(
                json.dumps(details, sort_keys=True, default=str).encode()
            ).hexdigest()[:16]
            # 列表摘要保留三套餐身份，活动证据与结账信息继续按需读取。
            def promotions(rows):
                fields = {"plan", "kind", "country", "stale", "discount_percentage", "duration_num_periods", "duration_period"}
                return [{key: value for key, value in row.items() if key in fields}
                        for row in rows if isinstance(row, dict) and row.get("plan") in ("go", "plus", "team")] if isinstance(rows, list) else None
            countries = []
            for country in details["plan_check_country_results"] or []:
                summary = {key: value for key, value in country.items() if key in {
                    "country", "status", "checked_at", "last_success_at", "http_status", "error"}}
                result = country.get("result")
                if isinstance(result, dict):
                    summary["promotions"] = promotions(result.get("account_promotions"))
                    if summary["promotions"] is None:
                        # 历史快照可能仅有 plus_* 投影，不能将其误显示为未知优惠。
                        summary["result"] = {key: value for key, value in result.items()
                            if key.startswith("plus_") or key in {"plan_type", "current_plan_type"}}
                countries.append(summary)
            item["plan_summary"] = {"promotions": promotions(details["account_promotions"]), "countries": countries}
            # 可清空字段必须显式返回，不能让上一轮错误/状态留在页面。
            for key in ("plan_check_error", "codex_error"):
                item[key] = row.get(key)
        items.append(item)
    return {
        "ok": True,
        "items": items,
        "total": total,
        "page": max(1, int(request.page or 1)),
        "page_size": request.limit,
        "revision": _revision(total, aggregate["latest"], items),
        **({"status_fields": sorted((wanted | {"plan_type", "current_plan_type", "plus_trial_eligible", "team_memberships"}) - {"account_promotions", "promotion_query_snapshot", "plan_check_country_results"})} if compact else {}),
    }
