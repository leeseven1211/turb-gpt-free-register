# -*- coding: utf-8 -*-
"""将最终活动快照与历史 Plus 证据投影为数据库筛选行。"""
from __future__ import annotations

from collections.abc import Iterable

from core.accounts.plans.promotion import ELIGIBLE_PROMO_KINDS, PROMOTION_PLANS, PROMO_KINDS
from core.storage.accounts.promotion_offer_values import (
    LEGACY_OFFER_CHECKED_FIELD,
    LEGACY_OFFER_DURATION_FIELD,
    _DECIMAL_SYNTAX,
    _KEY_PREFIX,
    _LEGACY_OFFER_COLUMNS,
    _PERIOD_ALIASES,
)
from core.storage.records import _ACCOUNT_PROMOTION_KIND_SQL


def _sql_text(expression: str) -> str:
    return rf'''LOWER(BTRIM({expression}, E' \t\n\r\f\013') COLLATE "C")'''


def _sql_json_number(expression: str) -> str:
    value = _sql_text(expression)
    return (
        f"CASE WHEN {value} ~ '{_DECIMAL_SYNTAX}' AND pg_input_is_valid({value}, 'numeric') "
        f"THEN {value}::NUMERIC END"
    )


def _sql_json_object(expression: str) -> str:
    return (f"CASE WHEN ({expression}) IS JSON OBJECT AND pg_input_is_valid(({expression}), 'jsonb') "
            f"THEN ({expression})::JSONB END")


def _sql_rounds_to_promoted_periods(original: str, promoted: str) -> str:
    return f"""CASE WHEN {original} > 0 AND {original} <= 2147483647.5
                      AND pg_input_is_valid({original}::TEXT, 'double precision')
                    THEN ROUND({original}::DOUBLE PRECISION) = {promoted} ELSE FALSE END"""


def _sql_members(values: Iterable[str]) -> str:
    return ", ".join(f"'{value}'" for value in sorted(values))


def _sql_legacy_confirmed(row: str) -> str:
    return (
        f"(COALESCE({row}.plan_check_status = 'success', FALSE) OR {row}.plan_check_ok IS TRUE "
        f"OR NULLIF({row}.plan_last_success_at, '') IS NOT NULL)"
    )


def _sql_legacy_snapshot_status(row: str) -> str:
    """旧结果只有保存了优惠字段时才能证明当前活动状态。"""
    snapshot = _sql_json_object(f"{row}.data->>'plan_last_success_result_json'")
    return f"""(
        SELECT CASE WHEN payload IS NOT NULL THEN EXISTS (
            SELECT 1 FROM jsonb_object_keys(payload) AS fields(name)
             WHERE name = 'plus_discount_eligible' OR name LIKE 'plus!_promo!_%' ESCAPE '!'
                   OR name LIKE 'plus!_trial!_%' ESCAPE '!'
        ) END
          FROM (SELECT {snapshot} AS payload) AS history
    )"""


def _sql_legacy_none_confirmed(row: str) -> str:
    kind = _sql_text(f"{row}.plus_promo_kind")
    return f"""CASE
        WHEN {kind} IS DISTINCT FROM 'none' THEN FALSE
        WHEN {row}.data ? '{LEGACY_OFFER_CHECKED_FIELD}' THEN TRUE
        WHEN {_sql_legacy_confirmed(row)} THEN ({_sql_legacy_snapshot_status(row)}) IS DISTINCT FROM FALSE
        ELSE FALSE
    END"""


def _sql_legacy_evidence(row: str) -> str:
    return f"ROW({_sql_legacy_confirmed(row)}, {row}.data->'plan_last_success_result_json')"


def _sql_legacy_activity_codes() -> str:
    """按原始活动字段生成旧筛选代码，保持旧端点对字符串和数字的区分。"""
    percentage = "offer->'discount_percentage'"
    period = "LOWER(COALESCE(offer->>'duration_period', ''))"
    periods = "offer->>'duration_num_periods'"
    return f"""CASE WHEN offer->'eligible' = 'true'::jsonb AND (
        (offer->>'plan' IN ('plus', 'go') AND jsonb_typeof({percentage}) = 'number'
          AND {percentage} > '0'::jsonb AND {percentage} <= '100'::jsonb)
        OR (offer->>'plan' = 'team' AND offer->>'kind' IN ({_sql_members(ELIGIBLE_PROMO_KINDS)}))
    ) THEN ARRAY_REMOVE(ARRAY[
        CASE WHEN offer->>'plan' = 'team' THEN 'team_eligible'
             ELSE (offer->>'plan') || '_' || CASE {percentage}
                 WHEN '100'::jsonb THEN '100' WHEN '50'::jsonb THEN '50' ELSE 'other' END END,
        CASE WHEN offer->>'plan' = 'plus' AND {percentage} = '50'::jsonb
                  AND {period} IN ('month', 'months', '月') AND ({periods}) ~ '^[123]$'
             THEN 'plus_50_' || ({periods}) || 'm' END
    ], NULL) ELSE ARRAY[]::TEXT[] END"""


def _sql_legacy_promoted_codes() -> str:
    """旧 Plus 完全基于原有提升列分类，独立于具体优惠的历史字段补全。"""
    percentage = "source_account.plus_promo_discount_percentage"
    period = "LOWER(COALESCE(source_account.plus_promo_duration_period, ''))"
    periods = "source_account.plus_promo_duration_num_periods"
    return f"""CASE WHEN legacy.promoted_kind IN ({_sql_members(ELIGIBLE_PROMO_KINDS)})
                          AND {percentage} > 0 AND {percentage} <= 100
    THEN ARRAY_REMOVE(ARRAY[
        CASE {percentage} WHEN 100 THEN 'plus_100' WHEN 50 THEN 'plus_50' ELSE 'plus_other' END,
        CASE WHEN {percentage} = 50 AND {period} IN ('month', 'months', '月') AND {periods} IN (1, 2, 3)
             THEN 'plus_50_' || {periods}::TEXT || 'm' END
    ], NULL) ELSE ARRAY[]::TEXT[] END"""


def _create_projection_function(cur, function: str, accounts: str) -> None:
    period = _sql_text("raw.period")
    period_aliases = " ".join(f"WHEN '{alias}' THEN '{unit}'" for alias, unit in _PERIOD_ALIASES.items())
    country_text = _sql_text("offer->>'country'")
    country = f'UPPER({country_text} COLLATE "C")'
    legacy_kind_columns = ", ".join(f"source_account.{field}" for field in _LEGACY_OFFER_COLUMNS[:4])
    exact_periods = _sql_json_number(f"source_account.data->>'{LEGACY_OFFER_DURATION_FIELD}'")
    trial_periods = _sql_json_number("source_account.data->>'plus_trial_duration_num_periods'")
    # 顶层数组存在时以它为准，空数组也不能回退到历史 Plus。
    # 历史迁移曾默认写入 none，因此旧记录需要成功证据才能确认无优惠。
    # 原期限和提升整数能互相对应时，动态项保留未舍入的原始期限。
    cur.execute(f"""
        CREATE OR REPLACE FUNCTION {function}(source_account {accounts})
        RETURNS TABLE (
            country TEXT, offer_key TEXT, plan TEXT, kind TEXT, eligible BOOLEAN,
            discount_percentage NUMERIC, duration_num_periods NUMERIC, duration_period TEXT, stale BOOLEAN,
            legacy_filter_values TEXT[]
        ) LANGUAGE SQL IMMUTABLE PARALLEL SAFE SET extra_float_digits TO 3 AS $$
            WITH source AS (
                SELECT CASE WHEN jsonb_typeof(source_account.data->'account_promotions') = 'array'
                       THEN source_account.data->'account_promotions' END AS snapshot
            ), legacy_inputs AS (
                SELECT NULLIF({_sql_text("source_account.plus_promo_kind")}, '') AS kind,
                       ({_ACCOUNT_PROMOTION_KIND_SQL}) AS promoted_kind,
                       {_sql_legacy_none_confirmed('source_account')} AS confirmed_none,
                       source_account.plus_promo_duration_num_periods AS promoted_periods,
                       COALESCE({exact_periods}, {trial_periods}) AS original_periods,
                       COALESCE(source_account.plus_promo_discount_percentage::TEXT,
                                source_account.data->>'plus_trial_discount_percentage') AS percentage,
                       COALESCE(NULLIF({_sql_text("source_account.plus_promo_duration_period")}, ''),
                                source_account.data->>'plus_trial_duration_period') AS period,
                       COALESCE(NULLIF({_sql_text("source_account.plus_promo_campaign_id")}, ''),
                                {_sql_text("source_account.data->>'plus_trial_campaign_id'")}, '') AS campaign,
                       COALESCE(NULLIF({_sql_text("source_account.plus_promo_title")}, ''),
                                {_sql_text("source_account.data->>'plus_trial_title'")}, '') AS title,
                       COALESCE({_sql_text("source_account.plus_promo_promotion_type")}, '') AS promo_type,
                       COALESCE(NULLIF({_sql_text("source_account.plus_promo_promotion_type_label")}, ''),
                                {_sql_text("source_account.data->>'plus_trial_promotion_type_label'")}, '') AS promo_label
                  FROM source
                 CROSS JOIN LATERAL (SELECT {legacy_kind_columns}) AS compatibility
                 WHERE source.snapshot IS NULL
            ), legacy AS (
                SELECT kind, promoted_kind, confirmed_none,
                       percentage IS NOT NULL AS has_percentage,
                       CASE WHEN pg_input_is_valid(percentage, 'numeric') THEN percentage::NUMERIC END AS percentage,
                       CASE
                            WHEN promoted_periods IS NULL
                              OR ({_sql_rounds_to_promoted_periods('original_periods', 'promoted_periods')})
                              THEN original_periods
                            ELSE promoted_periods::NUMERIC
                       END AS periods,
                       period, campaign, promo_type,
                       concat_ws(' ', campaign, title, promo_type, promo_label) AS description
                  FROM legacy_inputs
            ), raw AS (
                SELECT {country} AS country,
                       {_sql_text("offer->>'plan'")} AS plan,
                       {_sql_text("offer->>'kind'")} AS kind,
                       COALESCE(offer->'eligible' = 'true'::jsonb, FALSE) AS eligible,
                       {_sql_json_number("offer->>'discount_percentage'")} AS percentage,
                       {_sql_json_number("offer->>'duration_num_periods'")} AS periods,
                       CASE WHEN jsonb_typeof(offer->'duration_period') = 'string'
                            THEN offer->>'duration_period' END AS period,
                       COALESCE(offer->'stale' = 'true'::jsonb, FALSE) AS stale,
                       {_sql_legacy_activity_codes()} AS legacy_filter_values
                  FROM source, LATERAL jsonb_array_elements(source.snapshot) AS element(offer)
                UNION ALL
                SELECT '', 'plus', classified.kind, classified.kind IN ({_sql_members(ELIGIBLE_PROMO_KINDS)}),
                       legacy.percentage, legacy.periods, legacy.period, FALSE, compat.filter_values
                  FROM legacy
                 CROSS JOIN LATERAL (SELECT CASE
                       WHEN legacy.kind IN ({_sql_members(PROMO_KINDS)}) THEN legacy.kind
                       WHEN legacy.percentage = 100 THEN 'free_trial'
                       WHEN legacy.percentage > 0 AND legacy.percentage < 100 THEN 'discount'
                       WHEN legacy.percentage = 0 THEN 'none'
                       WHEN legacy.has_percentage THEN 'unknown'
                       WHEN legacy.description LIKE '%free trial%' OR legacy.campaign LIKE '%-free%'
                            OR legacy.campaign LIKE '%trial%' OR legacy.promo_type IN ('free_trial', 'free')
                         THEN 'free_trial'
                       WHEN legacy.campaign LIKE '%pct-off%' OR legacy.description LIKE '%discount%'
                            OR legacy.description LIKE '%% off%' THEN 'discount'
                       WHEN BTRIM(legacy.description) <> '' THEN 'other_promo'
                       WHEN source_account.plus_discount_eligible IS TRUE THEN 'discount'
                       WHEN source_account.plus_promo_eligible IS TRUE OR source_account.plus_trial_eligible IS TRUE
                         THEN 'unknown'
                       ELSE 'none'
                 END AS kind) AS classified
                 CROSS JOIN LATERAL (SELECT {_sql_legacy_promoted_codes()} AS filter_values) AS compat
                 WHERE classified.kind <> 'none' OR legacy.percentage = 0
                    OR cardinality(compat.filter_values) > 0 OR legacy.confirmed_none
            ), normalized AS (
                SELECT CASE WHEN raw.country ~ '^[A-Z]{{2}}$' THEN raw.country ELSE '' END AS country,
                       raw.plan,
                       CASE WHEN raw.kind IN ({_sql_members(PROMO_KINDS)}) THEN raw.kind ELSE 'unknown' END AS kind,
                       raw.eligible,
                       CASE WHEN raw.percentage BETWEEN 0 AND 100 THEN trim_scale(raw.percentage) END AS percentage,
                       CASE WHEN raw.periods > 0 AND raw.periods < 'Infinity'::NUMERIC
                            THEN trim_scale(raw.periods) END AS periods,
                       CASE {period} {period_aliases} ELSE NULLIF({period}, '') END AS period,
                       raw.stale, raw.legacy_filter_values
                  FROM raw
                 WHERE raw.plan IN ({_sql_members(PROMOTION_PLANS)})
            ), keyed AS (
                SELECT normalized.*, '{_KEY_PREFIX}' || md5(convert_to(concat_ws('|',
                       normalized.plan, normalized.kind, COALESCE(normalized.percentage::TEXT, ''),
                       COALESCE(normalized.periods::TEXT, ''), COALESCE(normalized.period, '')
                ), 'UTF8')) AS offer_key
                  FROM normalized
            )
            SELECT keyed.country, keyed.offer_key, keyed.plan, keyed.kind, bool_or(keyed.eligible),
                   keyed.percentage, keyed.periods, keyed.period,
                   COALESCE(bool_and(keyed.stale) FILTER (WHERE keyed.eligible), bool_and(keyed.stale)),
                   COALESCE(array_agg(DISTINCT code ORDER BY code) FILTER (WHERE code IS NOT NULL), ARRAY[]::TEXT[])
              FROM keyed
              LEFT JOIN LATERAL unnest(keyed.legacy_filter_values) AS codes(code) ON TRUE
             GROUP BY keyed.country, keyed.offer_key, keyed.plan, keyed.kind, keyed.percentage, keyed.periods, keyed.period
        $$
    """)
