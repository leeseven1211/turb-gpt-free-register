"""生成本次套餐运行与支付预检的结果摘要。"""
from __future__ import annotations


def _checkout_summary(result: dict) -> dict:
    """套餐成功与支付预检成功分别统计，半价不按零金额判断成功。"""
    items = [item for item in (result.get("account_promotions") or []) if isinstance(item, dict)
             and item.get("plan") == "plus" and item.get("checkout_status") in {"success", "failed", "skipped"}
             and not item.get("stale")]
    succeeded = sum(item.get("checkout_status") == "success" for item in items)
    failed = sum(item.get("checkout_status") != "success" for item in items)
    return {"checkout_check_count": len(items), "checkout_success_count": succeeded,
            "checkout_failed_count": failed}


def _checkout_message(owner, result: dict) -> str:
    counts = owner._checkout_summary(result)
    return (f"；支付预检 {counts['checkout_success_count']}/{counts['checkout_check_count']} 成功"
            if counts["checkout_check_count"] else "")


def _plan_result_summary(owner, result: dict) -> dict:
    """把套餐结果和活动证据写入每次任务，避免账号快照更新后丢失历史。"""
    keys = (
        "http_status", "current_plan_type", "plus_trial_eligible",
        "plus_discount_eligible", "plus_promo_kind", "plus_promo_discount_percentage",
        "plus_promo_duration_num_periods", "plus_promo_duration_period",
        "checked_at", "token_expires_at", "plan_check_countries", "plan_check_partial",
        "country_success_count", "country_total_count", "failed_countries", "auto_refresh_at",
    )
    summary = {
        "ok": bool(result.get("ok")),
        "cancelled": result.get("cancelled") is True,
        **{key: result.get(key) for key in keys},
    }
    from core.bulk_operations.plan_report_evidence import plan_report_snapshot
    summary["plan_report_evidence"] = plan_report_snapshot(result)
    if result.get("ok") is not True:
        from core.accounts.plans.errors import classify_plan_failure
        issue = classify_plan_failure(result, local_check_observed=True).get("code")
        if issue in {"token_missing", "token_local_expired", "token_http_401"}:
            summary["plan_at_issue"] = issue
    summary.update(owner._checkout_summary(result))
    from core.accounts.plans.errors import country_failures_from_summary
    summary["country_failures"] = country_failures_from_summary(result)
    for key in ("account_promotions", "promotion_query_snapshot"):
        if key in result:
            summary[key] = result[key]
    if isinstance(result.get("promotion_query_history"), list):
        # 完整证据按响应保存在独立任务事件中，摘要只保存查询索引。
        summary["promotion_query_history"] = [
            {key: record.get(key) for key in ("phase", "country", "ok", "http_status", "checked_at", "current_plan_type")}
            for record in result["promotion_query_history"]
        ]
    return summary
