"""历史账号优惠事实到提升列的一次性回填。"""

from __future__ import annotations

from core.storage import records
from core.storage.record_tables.accounts import ACCOUNTS


def _backfill_account_promotion_columns(cur) -> int:
    """把历史套餐 JSONB 一次性归一化到可索引列；不会删除兼容字段。"""
    table = records._qualified(ACCOUNTS)
    percentage = """COALESCE(
        a.data->>'plus_promo_discount_percentage',
        a.plus_promo_discount_percentage::TEXT,
        a.data->>'plus_trial_discount_percentage',
        ''
    )"""
    campaign_id = """COALESCE(
        a.data->>'plus_promo_campaign_id',
        a.plus_promo_campaign_id,
        a.data->>'plus_trial_campaign_id',
        ''
    )"""
    title = """COALESCE(
        a.data->>'plus_promo_title',
        a.plus_promo_title,
        a.data->>'plus_trial_title',
        ''
    )"""
    promotion_type = """COALESCE(
        a.data->>'plus_promo_promotion_type',
        a.plus_promo_promotion_type,
        ''
    )"""
    promotion_type_label = """COALESCE(
        a.data->>'plus_promo_promotion_type_label',
        a.plus_promo_promotion_type_label,
        a.data->>'plus_trial_promotion_type_label',
        ''
    )"""
    searchable = (
        "LOWER(CONCAT_WS(' ', "
        f"{campaign_id}, {title}, {promotion_type}, {promotion_type_label}))"
    )
    kind = f"""CASE
        WHEN LOWER(COALESCE(a.data->>'plus_promo_kind', '')) IN
             ('free_trial', 'discount', 'other_promo', 'none', 'unknown')
          THEN LOWER(a.data->>'plus_promo_kind')
        WHEN ({percentage}) ~ '^[0-9]+([.][0-9]+)?$'
             AND ({percentage})::NUMERIC = 100
          THEN 'free_trial'
        WHEN ({percentage}) ~ '^[0-9]+([.][0-9]+)?$'
             AND ({percentage})::NUMERIC > 0
             AND ({percentage})::NUMERIC < 100
          THEN 'discount'
        WHEN POSITION('pct-off' IN ({searchable})) > 0
             OR POSITION('discount' IN ({searchable})) > 0
             OR POSITION(' off' IN ({searchable})) > 0
          THEN 'discount'
        WHEN POSITION('free trial' IN ({searchable})) > 0
             OR POSITION('-free' IN LOWER({campaign_id})) > 0
             OR POSITION('plus-trial' IN LOWER({campaign_id})) > 0
          THEN 'free_trial'
        WHEN NULLIF(BTRIM({campaign_id}), '') IS NOT NULL
          THEN 'other_promo'
        WHEN a.plus_discount_eligible IS TRUE
             OR LOWER(COALESCE(a.data->>'plus_discount_eligible', 'false')) IN ('true', '1', 'yes')
          THEN 'discount'
        WHEN a.plus_promo_eligible IS TRUE
             OR LOWER(COALESCE(a.data->>'plus_promo_eligible', 'false')) IN ('true', '1', 'yes')
             OR a.plus_trial_eligible IS TRUE
          THEN 'unknown'
        ELSE 'none'
    END"""
    cur.execute(
        f"""
        WITH classified AS MATERIALIZED (
            SELECT
                a.id,
                ({kind}) AS promo_kind,
                CASE WHEN ({percentage}) ~ '^[0-9]+([.][0-9]+)?$'
                     THEN ({percentage})::DOUBLE PRECISION END AS discount_percentage,
                NULLIF(BTRIM({campaign_id}), '') AS campaign_id,
                NULLIF(BTRIM({title}), '') AS title,
                NULLIF(BTRIM(COALESCE(
                    a.data->>'plus_promo_summary',
                    a.plus_promo_summary,
                    a.data->>'plus_trial_summary',
                    ''
                )), '') AS summary,
                CASE WHEN COALESCE(
                    a.data->>'plus_promo_duration_num_periods',
                    a.plus_promo_duration_num_periods::TEXT,
                    a.data->>'plus_trial_duration_num_periods',
                    ''
                ) ~ '^[0-9]+$' THEN COALESCE(
                    a.data->>'plus_promo_duration_num_periods',
                    a.plus_promo_duration_num_periods::TEXT,
                    a.data->>'plus_trial_duration_num_periods'
                )::INTEGER END AS duration_num_periods,
                NULLIF(BTRIM(COALESCE(
                    a.data->>'plus_promo_duration_period',
                    a.plus_promo_duration_period,
                    a.data->>'plus_trial_duration_period',
                    ''
                )), '') AS duration_period,
                NULLIF(BTRIM({promotion_type}), '') AS promotion_type,
                NULLIF(BTRIM({promotion_type_label}), '') AS promotion_type_label,
                CASE
                    WHEN LOWER(COALESCE(a.data->>'plan_check_ok', '')) IN ('true', '1', 'yes') THEN TRUE
                    WHEN LOWER(COALESCE(a.data->>'plan_check_ok', '')) IN ('false', '0', 'no') THEN FALSE
                    ELSE NULL
                END AS plan_check_ok,
                NULLIF(BTRIM(COALESCE(a.data->>'plan_last_success_at', '')), '') AS plan_last_success_at
              FROM {table} a
             WHERE a.plus_promo_kind IS NULL
                OR a.data ?| ARRAY[
                    'plus_promo_eligible', 'plus_promo_kind', 'plus_discount_eligible',
                    'plus_promo_campaign_id', 'plus_promo_title', 'plus_promo_summary',
                    'plus_promo_discount_percentage', 'plus_promo_duration_num_periods',
                    'plus_promo_duration_period', 'plus_promo_promotion_type',
                    'plus_promo_promotion_type_label', 'plan_check_ok', 'plan_last_success_at'
                ]
        )
        UPDATE {table} a
           SET plus_promo_kind = c.promo_kind,
               plus_promo_eligible = c.promo_kind IN ('free_trial', 'discount', 'other_promo'),
               plus_discount_eligible = c.promo_kind = 'discount',
               plus_promo_campaign_id = c.campaign_id,
               plus_promo_title = c.title,
               plus_promo_summary = c.summary,
               plus_promo_discount_percentage = c.discount_percentage,
               plus_promo_duration_num_periods = c.duration_num_periods,
               plus_promo_duration_period = c.duration_period,
               plus_promo_promotion_type = c.promotion_type,
               plus_promo_promotion_type_label = c.promotion_type_label,
               plan_check_ok = CASE
                   WHEN a.data ? 'plan_check_ok' THEN c.plan_check_ok
                   ELSE COALESCE(a.plan_check_ok, c.plan_check_ok)
               END,
               plan_last_success_at = CASE
                   WHEN a.data ? 'plan_last_success_at' THEN c.plan_last_success_at
                   ELSE COALESCE(a.plan_last_success_at, c.plan_last_success_at)
               END,
               data = a.data - ARRAY[
                   'plus_promo_eligible', 'plus_promo_kind', 'plus_discount_eligible',
                   'plus_promo_campaign_id', 'plus_promo_title', 'plus_promo_summary',
                   'plus_promo_discount_percentage', 'plus_promo_duration_num_periods',
                   'plus_promo_duration_period', 'plus_promo_promotion_type',
                   'plus_promo_promotion_type_label', 'plan_check_ok', 'plan_last_success_at'
               ]::TEXT[]
          FROM classified c
         WHERE a.id = c.id
        """
    )
    return max(0, int(cur.rowcount or 0))
