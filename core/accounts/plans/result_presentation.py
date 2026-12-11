"""格式化套餐优惠与逐国查询的本次展示证据。"""
from __future__ import annotations


def _plan_promotion_log_summary(owner, result: dict) -> str:
    """只概述本次响应，缺少套餐记录时不能推断为无优惠。"""
    raw = result.get("account_promotions")
    promotions = [item for item in raw if isinstance(item, dict)] if isinstance(raw, list) else []
    summaries = []
    for plan, label in (("team", "Team"), ("plus", "Plus"), ("go", "Go")):
        items = [item for item in promotions if item.get("plan") == plan]
        if not items:
            description = "未记录"
        else:
            selected = owner.primary_plan_promotion(items, plan)
            if selected.get("kind") not in {"free_trial", "discount", "other_promo", "none"}:
                description = "活动未识别"
            else:
                description = owner.promotion_label({f"plus_promo_{key}": selected.get(key) for key in (
                    "kind", "discount_percentage", "duration_num_periods", "duration_period",
                )})
                if selected.get("kind") == "other_promo":
                    periods = owner.normalize_duration_num_periods(selected.get("duration_num_periods"))
                    period = owner.normalize_duration_period(selected.get("duration_period"))
                    unit = {"day": "天", "week": "周", "month": "个月", "year": "年"}.get(
                        (period or "").lower(), period,
                    )
                    if periods is not None and unit:
                        description += f" {periods} {unit}"
        summaries.append(f"{label}：{description}")
    return "；".join(summaries)


def country_query_detail(record: dict) -> dict:
    query_detail = dict(record)
    snapshot = query_detail.pop("promotion_query_snapshot", None)
    if isinstance(snapshot, dict):
        query_detail.update(snapshot)
    return query_detail


def country_completion_message(owner, result: dict, countries: list[str], rows: list[dict]) -> str:
    count = result["country_success_count"]
    message = f"国家查询完成：{count}/{len(countries)} 成功"
    if result["failed_countries"]:
        message += "；失败国家：" + "、".join(result["failed_countries"])
    message += owner._checkout_message(result)
    message += "\n" + "\n".join(
        f"{row['country']}：{owner._plan_promotion_log_summary(row.get('result') or {})}"
        if row.get("status") == "success" else f"{row['country']}：本次查询失败"
        for row in rows
    )
    return message


def country_completion_detail(result: dict, rows: list[dict], task_status: str) -> dict:
    return {
        **{key: result.get(key) for key in (
            "current_plan_type", "checked_at", "plan_check_countries", "country_success_count",
            "country_total_count", "failed_countries", "account_promotions",
        )},
        "country_results": [{key: row.get(key) for key in (
            "country", "status", "checked_at", "http_status", "error",
        )} for row in rows],
        **({"partial_success": True} if task_status == "partial_success" else {}),
    }
