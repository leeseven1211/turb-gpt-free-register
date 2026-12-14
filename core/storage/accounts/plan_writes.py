"""套餐查询和优惠结果的账号回写。"""
from __future__ import annotations

import json
from typing import Any

from core.accounts.plans.promotion import DISCOUNT, ELIGIBLE_PROMO_KINDS, FREE_TRIAL, promotion_kind_from_record
from core.storage import records as record_store
from core.storage._common import (
    _now,
    _patch_account,
)
from core.storage.accounts.projection import _account_matches_plan_filter
from core.storage.accounts.credential_results import fence_result, record_result


def update_account_plan_check(
    acc_id: int | None = None,
    email: str | None = None,
    result: dict | None = None,
    *,
    conn=None,
) -> bool:
    """更新账号套餐、Go/Plus 优惠与额度查询结果。"""
    if conn is None:
        with record_store.transaction() as own:
            return update_account_plan_check(acc_id=acc_id, email=email, result=result, conn=own)
    result = result if result is not None else {}
    if acc_id is not None:
        fence_result(result, int(acc_id), conn=conn)
    row = (
        record_store.get_row(record_store.ACCOUNTS, int(acc_id), conn=conn, for_update=True)
        if acc_id is not None
        else record_store.get_row_by(record_store.ACCOUNTS, "email", email or "", lower=True, conn=conn, for_update=True)
    )
    if row is None:
        return False

    now = _now()
    ok = bool(result.get("ok"))
    checked_at = result.get("checked_at") or now
    changes: dict[str, Any] = {
        "plan_check_status": "success" if ok else "failed",
        "plan_check_ok": ok,
        "plan_checked_at": checked_at,
        "plan_check_completed_at": now,
        "plan_check_http_status": result.get("http_status"),
        "plan_check_error": None if ok else result.get("error"),
        "plan_check_deadline_at": None,
    }
    if "plan_check_country_results" in result:
        from core.accounts.plans.countries import public_country_results

        changes["plan_check_country_results"] = public_country_results(result["plan_check_country_results"])
    if "plan_check_countries" in result:
        changes["plan_check_countries"] = list(result.get("plan_check_countries") or [])
        changes["plan_check_partial"] = bool(result.get("plan_check_partial"))

    if result.get("account_id"):
        changes["account_id"] = result.get("account_id")
    # 查询失败只更新本次错误和网络信息，不覆盖上一次成功拿到的套餐、
    # Go/Plus 优惠及有效期，避免临时网络故障把真实权益清空。
    if ok:
        if result.get("current_plan_type"):
            changes["current_plan_type"] = result.get("current_plan_type")
            changes["plan_type"] = result.get("current_plan_type")
            if (row.get("archived") and _account_matches_plan_filter(changes, "plus")
                    and not _account_matches_plan_filter(row, "plus")):
                changes.update(archived=False, archived_at=None)
        for key in ("subscription_plan", "expires_at", "renews_at", "cancels_at",
                    "billing_period", "billing_currency"):
            if result.get(key) is not None:
                changes[f"plan_{key}" if key in {"expires_at", "renews_at", "cancels_at"} else key] = result.get(key)
        if result.get("has_active_subscription") is not None:
            changes["has_active_subscription"] = bool(result.get("has_active_subscription"))
        if result.get("is_delinquent") is not None:
            changes["is_delinquent"] = bool(result.get("is_delinquent"))
        for key in (
            "discount_type", "discount_amount", "discount_duration_num_periods",
            "discount_expires_at", "discount_cancellation_policy",
            "discount_promo_campaign_id", "last_purchase_origin_platform", "last_will_renew",
        ):
            if result.get(key) is not None:
                changes[key] = result.get(key)

        # 旧调用可能只更新套餐，只有实际提供优惠字段才替换 Plus 兼容字段。
        if "account_promotions" in result or "plus_discount_eligible" in result or any(
            key.startswith(("plus_promo_", "plus_trial_")) for key in result
        ):
            from core.storage.accounts.promotion_offers import LEGACY_OFFER_CHECKED_FIELD, LEGACY_OFFER_DURATION_FIELD

            promo_kind = promotion_kind_from_record(result)
            promo_eligible = promo_kind in ELIGIBLE_PROMO_KINDS
            raw_promo_periods = result.get("plus_promo_duration_num_periods")
            # 提升列仍使用原有整数。动态筛选另外保留新版字段的正小数。
            exact_periods = (
                raw_promo_periods
                if isinstance(raw_promo_periods, float) and raw_promo_periods > 0 and not raw_promo_periods.is_integer()
                else None
            )
            changes.update({
                LEGACY_OFFER_CHECKED_FIELD: checked_at,
                LEGACY_OFFER_DURATION_FIELD: exact_periods,
                "plus_promo_eligible": promo_eligible,
                "plus_promo_kind": promo_kind,
                "plus_discount_eligible": promo_kind == DISCOUNT,
                "plus_promo_campaign_id": result.get("plus_promo_campaign_id") or result.get("plus_trial_campaign_id"),
                "plus_promo_title": result.get("plus_promo_title") or result.get("plus_trial_title"),
                "plus_promo_summary": result.get("plus_promo_summary") or result.get("plus_trial_summary"),
                "plus_promo_discount_percentage": result.get("plus_promo_discount_percentage", result.get("plus_trial_discount_percentage")),
                "plus_promo_duration_num_periods": result.get("plus_promo_duration_num_periods", result.get("plus_trial_duration_num_periods")),
                "plus_promo_duration_period": result.get("plus_promo_duration_period") or result.get("plus_trial_duration_period"),
                "plus_promo_promotion_type": result.get("plus_promo_promotion_type"),
                "plus_promo_promotion_type_label": result.get("plus_promo_promotion_type_label") or result.get("plus_trial_promotion_type_label"),
                # 兼容旧字段；eligible 只保留真正免费试用语义。
                "plus_trial_eligible": promo_kind == FREE_TRIAL,
                "plus_trial_campaign_id": result.get("plus_trial_campaign_id"),
                "plus_trial_title": result.get("plus_trial_title"),
                "plus_trial_summary": result.get("plus_trial_summary"),
                "plus_trial_discount_percentage": result.get("plus_trial_discount_percentage"),
                "plus_trial_duration_num_periods": result.get("plus_trial_duration_num_periods"),
                "plus_trial_duration_period": result.get("plus_trial_duration_period"),
                "plus_trial_promotion_type_label": result.get("plus_trial_promotion_type_label"),
            })
        if "eligible_offer_ids" in result:
            changes["eligible_offer_ids"] = result["eligible_offer_ids"] or []
        changes.update({
            "plan_last_success_at": checked_at,
            "plan_last_success_result_json": json.dumps(result, ensure_ascii=False),
        })
        # 新调用显式返回空数组时可以清空过期优惠；未带新字段的旧调用
        # 则保留上次成功快照，避免兼容入口把已识别的 Go 优惠清掉。
        for key in ("account_promotions", "promotion_query_snapshot"):
            if key in result:
                changes[key] = result[key]
        # 额度是套餐查询的附带快照。额度接口偶发失败时保留上次成功的
        # 窗口和类型，只更新独立的失败状态，避免把真实额度清空。
        quota_status = result.get("quota_status")
        if quota_status:
            quota_checked_at = result.get("quota_checked_at") or checked_at
            changes.update({
                "quota_status": quota_status,
                "quota_checked_at": quota_checked_at,
                "quota_http_status": result.get("quota_http_status"),
            })
            if quota_status == "success":
                changes.update({
                    "quota_type": result.get("quota_type") or "未返回额度窗口",
                    "quota_windows": result.get("quota_windows") or [],
                    "quota_error": None,
                    "quota_last_success_at": quota_checked_at,
                })
            else:
                changes["quota_error"] = result.get("quota_error") or "额度查询失败"
    changes.update({
        "plan_check_proxy_mode": result.get("proxy_mode"),
        "plan_check_network_route": result.get("network_route"),
        "plan_check_proxy_used": result.get("proxy_used"),
        "plan_check_proxy_fallback_reason": result.get("proxy_fallback_reason"),
        "plan_check_result_json": json.dumps(result, ensure_ascii=False),
        "updated_at": now,
    })
    if not record_result(result, source="plan_check", account_id=int(row["id"]), conn=conn):
        # 旧请求仍保留任务历史，但不得覆盖账号当前凭据及套餐快照。
        return False
    return _patch_account(int(row["id"]), changes, conn=conn)
