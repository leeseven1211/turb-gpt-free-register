"""优惠分类、旧优惠筛选及动态分面 SQL。"""
from __future__ import annotations

from typing import Any

from contracts.account_filters import (
    PROMOTION_ALIASES,
    PROMOTION_OFFER_VALUES,
    is_promotion_offer_key,
)
from core.storage import postgres as postgres_store
from core.storage.accounts.query_fields import _filter_values


def _promotion_table() -> str:
    from core.storage.accounts import promotion_offers

    return postgres_store.qualified(promotion_offers.TABLE_NAME)


def _promotion_filter_values(filters: dict[str, str]) -> list[str]:
    raw = _filter_values(filters.get("promotion") or filters.get("trial"))
    return list(dict.fromkeys(item for value in raw for item in PROMOTION_ALIASES.get(value, (value,))))


def _promotion_offer_values(filters: dict[str, str]) -> list[str]:
    return [
        value for value in _promotion_filter_values(filters)
        if is_promotion_offer_key(value) or value in _offer_legacy_values()
    ]


def _dynamic_offer_filter_values(filters: dict[str, str]) -> list[str]:
    return [
        value for value in _promotion_filter_values(filters)
        if is_promotion_offer_key(value)
    ]


def _offer_legacy_values() -> frozenset[str]:
    return frozenset(PROMOTION_OFFER_VALUES)


def _promotion_offer_predicate(
    values: list[str], account_ref: str,
) -> tuple[str, list[Any]]:
    """按投影列匹配动态 key 和兼容的旧套餐细项。"""
    dynamic = [value for value in values if is_promotion_offer_key(value)]
    legacy = [value for value in values if value in _offer_legacy_values()]
    clauses: list[str] = []
    params: list[Any] = []
    if dynamic:
        clauses.append(
            "p.eligible IS TRUE AND p.kind IN ('free_trial', 'discount', 'other_promo') "
            "AND p.offer_key = ANY(%s)"
        )
        params.append(dynamic)
    if legacy:
        clauses.append("p.legacy_filter_values && %s::text[]")
        params.append(legacy)
    if not clauses:
        return "FALSE", []
    relation = _promotion_table()
    return (
        f"EXISTS (SELECT 1 FROM {relation} p "
        f"WHERE p.account_id = {account_ref} AND ({' OR '.join(clauses)}))",
        params,
    )

def _offer_filter_values(filters: dict[str, str]) -> list[str]:
    return _promotion_offer_values(filters)



def _promotion_dynamic_facet_sql(
    *,
    selected_values: list[str],
    selected_legacy_values: list[str],
    other_predicates: list[str],
    other_params: list[Any],
    include_latest: bool = False,
) -> tuple[str, list[Any]]:
    """生成动态优惠与全套餐无优惠分面，跨国家按账号和组合键去重。"""
    table = _promotion_table()
    eligible_kinds = "('free_trial', 'discount', 'other_promo')"
    where = ["p.eligible IS TRUE", f"p.kind IN {eligible_kinds}", *other_predicates]
    latest_column = ", NULL::text AS latest" if include_latest else ""
    sql = f"""
        UNION ALL
        SELECT 'promotion'::text AS facet,
               p.offer_key AS value,
               COUNT(DISTINCT b.__account_id) AS count{latest_column},
               MAX(p.plan) AS offer_plan,
               MAX(p.kind) AS offer_kind,
               MAX(p.discount_percentage) AS offer_percentage,
               MAX(p.duration_num_periods) AS offer_periods,
               MAX(p.duration_period) AS offer_period
          FROM base b
          JOIN {table} p ON p.account_id = b.__account_id
         WHERE {' AND '.join(where)}
         GROUP BY p.offer_key
        UNION ALL
        SELECT 'promotion'::text AS facet,
               'all_none'::text AS value,
               COUNT(*) AS count{latest_column},
               NULL::text AS offer_plan,
               NULL::text AS offer_kind,
               NULL::numeric AS offer_percentage,
               NULL::numeric AS offer_periods,
               NULL::text AS offer_period
          FROM base b
         WHERE b.__snapshot_presence = 'none'
           AND {' AND '.join(other_predicates) if other_predicates else 'TRUE'}
        HAVING COUNT(*) > 0
    """
    # 其他条件分别用于动态优惠和全套餐无优惠计数，选中旧细项时还会再次出现。
    # 返回参数必须严格按照 SQL 占位符出现的顺序排列。
    params: list[Any] = [*other_params, *other_params]
    if selected_values:
        sql += f"""
        UNION ALL
        SELECT 'promotion'::text AS facet,
               p.offer_key AS value,
               0::bigint AS count{latest_column},
               MAX(p.plan) AS offer_plan,
               MAX(p.kind) AS offer_kind,
               MAX(p.discount_percentage) AS offer_percentage,
               MAX(p.duration_num_periods) AS offer_periods,
               MAX(p.duration_period) AS offer_period
          FROM {table} p
         WHERE p.eligible IS TRUE
           AND p.kind IN {eligible_kinds}
           AND p.offer_key = ANY(%s)
         GROUP BY p.offer_key
        """
        params.append(selected_values)
    if selected_legacy_values:
        sql += f"""
        UNION ALL
        SELECT 'promotion'::text AS facet,
               legacy.value AS value,
               COUNT(DISTINCT b.__account_id) AS count{latest_column},
               NULL::text AS offer_plan,
               NULL::text AS offer_kind,
               NULL::numeric AS offer_percentage,
               NULL::numeric AS offer_periods,
               NULL::text AS offer_period
          FROM base b
          JOIN {table} p ON p.account_id = b.__account_id
          CROSS JOIN LATERAL unnest(p.legacy_filter_values) AS legacy(value)
         WHERE legacy.value = ANY(%s)
           AND {' AND '.join(other_predicates) if other_predicates else 'TRUE'}
         GROUP BY legacy.value
        UNION ALL
        SELECT 'promotion'::text, value, 0::bigint{latest_column},
               NULL::text, NULL::text, NULL::numeric, NULL::numeric, NULL::text
          FROM unnest(%s::text[]) AS selected(value)
        """
        params.extend((selected_legacy_values, *other_params, selected_legacy_values))
    return sql, params
