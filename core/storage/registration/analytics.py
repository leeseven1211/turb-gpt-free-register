# -*- coding: utf-8 -*-
"""按账号首次入库日只读聚合最近成功查询的套餐优惠。"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from core.accounts.query import normalize_query
from core.storage import records as record_store
from core.storage.accounts import promotion_offers
from core.storage.accounts.query import _account_facet_expressions, _promotion_table
from core.storage.query_support import _connect, _q
from core.storage.registration.promotion_presence import (
    fresh_promotion_offers_from_snapshot,
    promotion_presence_from_snapshot,
)

TIMEZONE = ZoneInfo("Asia/Shanghai")
MAX_DAYS = 366


class RegistrationDailyAnalyticsError(ValueError):
    """账号日统计请求参数错误。"""

    def __init__(self, error_code: str, message: str):
        super().__init__(message)
        self.error_code = error_code


def _date_value(value: str | None, field: str) -> date | None:
    if value in (None, ""):
        return None
    if not isinstance(value, str):
        raise RegistrationDailyAnalyticsError("date_invalid", f"{field}必须使用 YYYY-MM-DD。")
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise RegistrationDailyAnalyticsError("date_invalid", f"{field}必须使用 YYYY-MM-DD。") from None
    if parsed.isoformat() != value:
        raise RegistrationDailyAnalyticsError("date_invalid", f"{field}必须使用 YYYY-MM-DD。")
    return parsed


def normalize_registration_date_range(
    date_from: str | None = None,
    date_to: str | None = None,
    *,
    now: datetime | None = None,
) -> tuple[str, str]:
    instant = now or datetime.now(TIMEZONE)
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=TIMEZONE)
    instant = instant.astimezone(TIMEZONE)
    start = _date_value(date_from, "开始日期")
    end = _date_value(date_to, "结束日期")
    try:
        if start is None and end is None:
            end = instant.date()
            start = end - timedelta(days=2)
        elif start is None:
            start = end - timedelta(days=2)
        elif end is None:
            end = start + timedelta(days=2)
    except OverflowError:
        raise RegistrationDailyAnalyticsError("date_invalid", "日期范围超出可处理的日期边界。") from None
    if start > end:
        raise RegistrationDailyAnalyticsError("date_range_reversed", "开始日期不能晚于结束日期。")
    if (end - start).days + 1 > MAX_DAYS:
        raise RegistrationDailyAnalyticsError("date_range_too_large", "日期范围不能超过 366 天。")
    return start.isoformat(), end.isoformat()


def _query_for_range(start: str, end: str) -> dict:
    return normalize_query({
        "schema_version": 1,
        "entity": "account",
        "archived": "0",
        "q": "",
        "date_from": start,
        "date_to": end,
        "filters": {"promotion": ["none"]},
        "order": [{"field": "id", "direction": "desc"}],
        "limit": None,
    })


def _empty_stats() -> dict:
    return {
        "total": 0, "counts": {}, "accounts_total": 0, "plans": {},
        "unpromoted_count": 0, "offers": [], "promoted_accounts_total": 0,
        "promotion_presence": {"eligible": 0, "none": 0, "unknown": 0},
    }


def _recent_data_days(value: str | int | None) -> int | None:
    if value is None:
        return None
    if type(value) not in (str, int) or str(value) not in {"3", "7", "30"}:
        raise RegistrationDailyAnalyticsError("recent_data_days_invalid", "有数据日数量只能为 3、7 或 30。")
    return int(value)


def _account_promotions_sql(*, recent_data_days: bool = False) -> str:
    """按账号入库日覆盖索引过滤，常规账号不再回表解压 plan_last_success_result_json。"""
    accounts = _q(record_store.ACCOUNTS)
    offers = _promotion_table()
    promotion = _account_facet_expressions()["promotion"]
    narrow_snapshot_sql = """CASE
        WHEN snapshot_row.snap IS NULL THEN NULL::jsonb
        WHEN jsonb_typeof(snapshot_row.snap) = 'object' THEN
            CASE WHEN snapshot_row.snap->'ok' IS DISTINCT FROM 'true'::jsonb THEN NULL::jsonb
                 ELSE jsonb_build_object(
                     'ok', snapshot_row.snap->'ok',
                     'account_promotions', snapshot_row.snap->'account_promotions',
                     'promotion_query_snapshot', snapshot_row.snap->'promotion_query_snapshot',
                     'plan_check_partial', snapshot_row.snap->'plan_check_partial',
                     'plan_check_countries', snapshot_row.snap->'plan_check_countries',
                     'plan_check_country_results', snapshot_row.snap->'plan_check_country_results'
                 )
            END
        ELSE snapshot_row.snap
    END"""
    # 先在同一语句快照中取日期集合，再读取这些日期的账号；稀疏数据不受自然日跨度限制。
    selected_dates = f"""selected_dates AS MATERIALIZED (
            SELECT DISTINCT a.account_created_date
              FROM {accounts} a
             WHERE a.account_created_date <= %s::date
             ORDER BY a.account_created_date DESC
             LIMIT %s
        ),""" if recent_data_days else ""
    cohort_filter = (
        "a.account_created_date IN (SELECT account_created_date FROM selected_dates)"
        if recent_data_days else "a.account_created_date >= %s::date AND a.account_created_date <= %s::date"
    )
    return f"""
        WITH {selected_dates} account_cohort AS MATERIALIZED (
            SELECT a.id, a.account_created_date AS account_date,
                   COALESCE(NULLIF(LOWER(BTRIM(a.current_plan_type)), ''),
                            NULLIF(LOWER(BTRIM(a.plan_type)), ''), 'unknown') AS plan,
                   (a.archived IS FALSE AND ({promotion}) = 'none') AS unpromoted,
                   COALESCE(a.account_snapshot_presence, 'unknown') AS snapshot_presence
              FROM {accounts} a
             WHERE {cohort_filter}
        ), cohort_offers AS MATERIALIZED (
            SELECT grouped.account_id,
                   jsonb_agg(jsonb_build_object(
                       'key', grouped.offer_key, 'plan', grouped.plan, 'kind', grouped.kind,
                       'discount_percentage', grouped.discount_percentage::text,
                       'duration_num_periods', grouped.duration_num_periods::text,
                       'duration_period', grouped.duration_period
                   ) ORDER BY grouped.offer_key) AS offers
              FROM (
                  SELECT offer.account_id, offer.offer_key, MAX(offer.plan) AS plan, MAX(offer.kind) AS kind,
                         MAX(offer.discount_percentage) AS discount_percentage,
                         MAX(offer.duration_num_periods) AS duration_num_periods,
                         MAX(offer.duration_period) AS duration_period
                    FROM {offers} offer
                    JOIN account_cohort cohort ON cohort.id = offer.account_id
                   WHERE offer.eligible IS TRUE
                     AND offer.stale IS FALSE
                     AND offer.kind IN ('free_trial', 'discount', 'other_promo')
                   GROUP BY offer.account_id, offer.offer_key
              ) grouped
             GROUP BY grouped.account_id
        )
        SELECT member.account_date::text AS day, member.plan, member.unpromoted,
               member.snapshot_presence,
               COALESCE(fresh.offers, '[]'::jsonb) AS offers,
               {narrow_snapshot_sql} AS promotion_snapshot
          FROM account_cohort member
          LEFT JOIN cohort_offers fresh ON fresh.account_id = member.id
          LEFT JOIN LATERAL (
              SELECT a.data->'plan_last_success_result_json' AS snap
                FROM {accounts} a
               WHERE fresh.offers IS NULL
                 AND member.snapshot_presence = 'eligible'
                 AND a.id = member.id
               OFFSET 0
          ) snapshot_row ON TRUE
    """


def _add_account(stats: dict, item: dict, presence: str, offers: list[dict], offer_counts: dict) -> None:
    stats["accounts_total"] += 1
    stats["total"] += 1
    plan = str(item.get("plan") or "unknown")
    stats["plans"][plan] = stats["plans"].get(plan, 0) + 1
    stats["unpromoted_count"] += int(bool(item.get("unpromoted")))
    stats["promotion_presence"][presence] += 1
    stats["promoted_accounts_total"] += int(presence == "eligible")
    for offer in offers:
        key = str(offer["key"])
        projected = offer_counts.get(key)
        if projected is None:
            projected = {
                "key": key, "plan": str(offer["plan"]),
                "label": promotion_offers.offer_label(offer), "count": 0, "stale_count": 0,
            }
            offer_counts[key] = projected
        projected["count"] += 1


def _snapshot_offers(snapshot: object) -> list[dict]:
    """成功快照旧数据没有轻量投影时，按相同组合键补齐优惠明细。"""
    offers = {}
    for item in fresh_promotion_offers_from_snapshot(snapshot):
        key = promotion_offers.offer_key(
            item.get("plan"), item.get("kind"), item.get("discount_percentage"),
            item.get("duration_num_periods"), item.get("duration_period"),
        )
        # 只留下标签需要的有限字段，不把快照中的其他证据带入响应。
        offers.setdefault(key, {
            "key": key,
            **{field: item.get(field) for field in (
                "plan", "kind", "discount_percentage", "duration_num_periods", "duration_period",
            )},
        })
    return list(offers.values())


def registration_daily_analytics(
    *,
    date_from: str | None = None,
    date_to: str | None = None,
    recent_data_days: str | int | None = None,
    now: datetime | None = None,
) -> dict:
    recent = _recent_data_days(recent_data_days)
    instant = now or datetime.now(TIMEZONE)
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=TIMEZONE)
    instant = instant.astimezone(TIMEZONE)
    if recent is not None:
        if date_from is not None or date_to is not None:
            raise RegistrationDailyAnalyticsError("date_mode_conflict", "有数据日模式不能同时指定开始或结束日期。")
        start_text = end_text = None
        query_params = (instant.date().isoformat(), recent)
    else:
        start_text, end_text = normalize_registration_date_range(date_from, date_to, now=instant)
        query_params = (start_text, end_text)
    by_date = {}
    day_offers = {}
    summary = _empty_stats()
    summary_offers = {}
    # 命名游标只保留一批账号；关闭本事务 JIT 并按全量结果规划游标，
    # 避免命名游标默认 cursor_tuple_fraction=0.1 退化为逐行 Nested Loop。
    with _connect() as conn:
        with conn.cursor() as setup_cur:
            setup_cur.execute("SET LOCAL jit = off")
            setup_cur.execute("SET LOCAL cursor_tuple_fraction = 1.0")
        with conn.cursor(name="daily_account_promotions") as cur:
            cur.execute(_account_promotions_sql(recent_data_days=recent is not None), query_params)
            while batch := cur.fetchmany(256):
                for item in batch:
                    day = item["day"]
                    if day not in by_date:
                        by_date[day] = {"date": day, **_empty_stats(), "query": _query_for_range(day, day)}
                        day_offers[day] = {}
                    offers = item.get("offers") or []
                    snapshot = item.get("promotion_snapshot")
                    if not offers and snapshot is not None:
                        if isinstance(snapshot, str):
                            try:
                                snapshot = json.loads(snapshot)
                            except (ValueError, RecursionError):
                                snapshot = None
                        offers = _snapshot_offers(snapshot)
                    if offers:
                        presence = "eligible"
                    elif snapshot is not None:
                        presence = promotion_presence_from_snapshot(snapshot)
                    else:
                        raw_presence = str(item.get("snapshot_presence") or "unknown")
                        presence = raw_presence if raw_presence in {"eligible", "none", "unknown"} else "unknown"
                    _add_account(by_date[day], item, presence, offers, day_offers[day])
                    _add_account(summary, item, presence, offers, summary_offers)
    rows = [by_date[day] for day in sorted(by_date)]
    for row in rows:
        row["offers"] = sorted(day_offers[row["date"]].values(), key=lambda offer: (offer["plan"], offer["key"]))
    if recent is not None and rows:
        start_text, end_text = rows[0]["date"], rows[-1]["date"]
    summary["offers"] = sorted(summary_offers.values(), key=lambda offer: (offer["plan"], offer["key"]))
    summary["query"] = _query_for_range(start_text, end_text) if start_text and end_text else None
    return {
        "ok": True,
        "timezone": "Asia/Shanghai",
        "cohort_basis": "account_created_at",
        "cohort_basis_label": "按账号首次入库日期统计",
        "date_from": start_text,
        "date_to": end_text,
        "recent_data_days": recent,
        "data_day_count": len(rows),
        "updated_at": instant.astimezone(TIMEZONE).isoformat(),
        "rows": rows,
        "summary": summary,
    }


daily_registration_analytics = registration_daily_analytics
