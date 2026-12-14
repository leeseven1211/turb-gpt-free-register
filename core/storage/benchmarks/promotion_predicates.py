"""优惠基准的旧查询和新查询谓词。"""
from __future__ import annotations

from typing import Any, Sequence


def _qualified(postgres: Any, name: str) -> str:
    return postgres.qualified(name)


def _old_offer_sql(alias: str = "a") -> str:
    """f298c9c8 的旧 JSON/legacy Plus 细分类等价表达式。"""
    offers = f"{alias}.data->'account_promotions'"
    percentage = "offer->'discount_percentage'"
    period = "lower(COALESCE(offer->>'duration_period', ''))"
    periods = "COALESCE(offer->>'duration_num_periods', '')"
    legacy_period = f"lower(COALESCE({alias}.plus_promo_duration_period, ''))"
    kind = f"""CASE
        WHEN LOWER(COALESCE({alias}.plus_promo_kind, '')) IN
             ('free_trial', 'discount', 'other_promo', 'none', 'unknown')
          THEN LOWER({alias}.plus_promo_kind)
        WHEN {alias}.plus_discount_eligible IS TRUE THEN 'discount'
        WHEN {alias}.plus_promo_eligible IS TRUE OR {alias}.plus_trial_eligible IS TRUE
          THEN 'unknown'
        ELSE 'none'
    END"""
    return f"""CASE WHEN jsonb_typeof({offers}) = 'array' THEN ARRAY(
        SELECT code FROM jsonb_array_elements({offers}) AS offer
        CROSS JOIN LATERAL (VALUES
            (CASE WHEN offer->>'plan' = 'team' THEN 'team_eligible'
                  ELSE (offer->>'plan') || '_' || CASE {percentage}
                    WHEN '100'::jsonb THEN '100'
                    WHEN '50'::jsonb THEN '50'
                    ELSE 'other' END END),
            (CASE WHEN offer->>'plan' = 'plus' AND {percentage} = '50'::jsonb
                   AND {period} IN ('month', 'months', '月')
                   AND {periods} ~ '^[123]$'
                  THEN 'plus_50_' || {periods} || 'm' END)
        ) AS v(code)
        WHERE offer->'eligible' = 'true'::jsonb
          AND ((offer->>'plan' IN ('plus', 'go')
                AND jsonb_typeof({percentage}) = 'number'
                AND {percentage} > '0'::jsonb AND {percentage} <= '100'::jsonb)
               OR (offer->>'plan' = 'team'
                   AND offer->>'kind' IN ('free_trial', 'discount', 'other_promo')))
          AND v.code IS NOT NULL
    ) WHEN {kind} IN ('free_trial', 'discount', 'other_promo')
         AND {alias}.plus_promo_discount_percentage > 0
         AND {alias}.plus_promo_discount_percentage <= 100
    THEN ARRAY_REMOVE(ARRAY[
        CASE {alias}.plus_promo_discount_percentage
            WHEN 100 THEN 'plus_100'
            WHEN 50 THEN 'plus_50'
            ELSE 'plus_other' END,
        CASE WHEN {alias}.plus_promo_discount_percentage = 50
               AND {legacy_period} IN ('month', 'months', '月')
               AND {alias}.plus_promo_duration_num_periods IN (1, 2, 3)
              THEN 'plus_50_' || {alias}.plus_promo_duration_num_periods::text || 'm' END
    ], NULL)
    ELSE ARRAY[]::text[] END"""


def _expanded_promotion_values(values: Sequence[str]) -> list[str]:
    aliases = {
        "eligible": ["free_trial"],
        "ineligible": ["none"],
        "discount": ["half_price", "other_discount"],
    }
    return list(
        dict.fromkeys(item for value in values for item in aliases.get(value, [value]))
    )


def _old_offer_filter_values(values: Sequence[str]) -> list[str]:
    category_values = {
        "free_trial",
        "half_price",
        "other_discount",
        "none",
        "unknown",
        "pending",
        "failed",
        "not_applicable",
    }
    return [
        value for value in _expanded_promotion_values(values)
        if value not in category_values
    ]


def _promotion_filter_sql(
    values: Sequence[str],
    *,
    alias: str = "a",
    offer_expression: str | None = None,
    promotion_expression: str | None = None,
) -> tuple[str, list[Any]]:
    if not values:
        return "TRUE", []
    expanded = _expanded_promotion_values(values)
    category_values = {
        "free_trial",
        "half_price",
        "other_discount",
        "none",
        "unknown",
        "pending",
        "failed",
        "not_applicable",
    }
    categories = [value for value in expanded if value in category_values]
    offer_codes = [value for value in expanded if value not in category_values]
    parts: list[str] = []
    params: list[Any] = []
    if categories:
        category_value = promotion_expression or f"""CASE
                WHEN LOWER(COALESCE({alias}.plan_check_status, '')) IN ('queued', 'running')
                  THEN 'pending'
                ELSE {alias}.account_promotion_value
            END"""
        parts.append(f"({category_value} = ANY(%s))")
        params.append(categories)
    if offer_codes:
        parts.append(
            f"({offer_expression or _old_offer_sql(alias)} && %s::text[])"
        )
        params.append(offer_codes)
    return f"({' OR '.join(parts)})", params


def _spec(values: Sequence[str]) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "entity": "account",
        "archived": "0",
        "plan": [],
        "q": "",
        "date_from": "",
        "date_to": "",
        "filters": {"promotion": list(values)},
        "order": [{"field": "id", "direction": "desc"}],
        "limit": 100000,
    }


def _new_query_sql(values: Sequence[str]) -> tuple[str, list[Any]]:
    from core.storage.accounts.query import compile_query

    return compile_query(_spec(values), strict=False)


def _old_facets_query(values: Sequence[str] = ()) -> tuple[str, list[Any]]:
    from core.storage import admin_repository, postgres, records

    table = _qualified(postgres, records.ACCOUNTS.name)
    expressions = admin_repository._account_facet_expressions()
    base_expressions = ", ".join(
        f"{expression} AS {key}" for key, expression in expressions.items()
    )
    facet_values = ", ".join(
        f"('{key}', b.{key})" for key in expressions
    )
    old_offer_values = _old_offer_filter_values(values)
    predicate, params = _promotion_filter_sql(
        values,
        alias="b",
        offer_expression="b.promotion_offers" if old_offer_values else None,
        promotion_expression="b.promotion",
    )
    offer_projection = (
        f", {_old_offer_sql('a')} AS promotion_offers"
        if old_offer_values
        else ""
    )
    # 复刻 f298c9c8 的 account_query_facets 形状：只有旧 offer 值筛选
    # 才物化 JSON 优惠数组；无筛选或纯 legacy 分类筛选不读取 JSON。
    return (
        f"""WITH base AS MATERIALIZED (
                SELECT {base_expressions}{offer_projection}
                  FROM {table} a
                 WHERE a.archived IS FALSE
            )
            SELECT f.facet, f.value, COUNT(*) AS count
              FROM base b
         CROSS JOIN LATERAL (VALUES {facet_values}) AS f(facet, value)
             WHERE NULLIF(f.value, '') IS NOT NULL
               AND (f.facet = 'promotion' OR ({predicate}))
          GROUP BY f.facet, f.value""",
        params,
    )
