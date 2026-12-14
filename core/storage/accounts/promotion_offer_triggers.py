# -*- coding: utf-8 -*-
"""安装旧优惠证据保留及最终优惠投影同步所需的触发器。"""
from __future__ import annotations

from core.storage import postgres as pg
from core.storage.accounts.promotion_offer_projection import (
    _sql_json_number,
    _sql_json_object,
    _sql_legacy_evidence,
    _sql_legacy_none_confirmed,
    _sql_rounds_to_promoted_periods,
    _sql_text,
)
from core.storage.accounts.promotion_offer_values import (
    LEGACY_OFFER_CHECKED_FIELD,
    LEGACY_OFFER_DURATION_FIELD,
    _LEGACY_JSON_FIELDS,
    _LEGACY_OFFER_COLUMNS,
    _OFFER_COLUMNS,
    _OFFER_UPSERT,
)


def _backfill_exact_legacy_duration(cur, accounts: str) -> None:
    """只从可与当前提升列核对的历史成功快照提取新版小数期限。"""
    result = "account.data->>'plan_last_success_result_json'"
    snapshot = _sql_json_object(result)
    duration = _sql_json_number("saved.result->>'plus_promo_duration_num_periods'")
    result_unit = _sql_text("COALESCE(NULLIF(saved.result->>'plus_promo_duration_period', ''), "
                            "saved.result->>'plus_trial_duration_period')")
    cur.execute(f"""
        WITH saved AS MATERIALIZED (
            SELECT account.id, account.plus_promo_duration_num_periods AS promoted,
                   account.plus_promo_duration_period AS unit, account.plan_last_success_at AS succeeded_at,
                   {snapshot} AS result
              FROM {accounts} AS account
             WHERE NULLIF(account.plan_last_success_at, '') IS NOT NULL
               AND account.plus_promo_duration_num_periods IS NOT NULL
               AND ({result}) LIKE '%"plus_promo_duration_num_periods"%'
               AND jsonb_typeof(account.data->'account_promotions') IS DISTINCT FROM 'array'
               AND NOT account.data ? '{LEGACY_OFFER_DURATION_FIELD}'
               AND COALESCE(account.data->>'{LEGACY_OFFER_CHECKED_FIELD}', account.plan_last_success_at)
                   = account.plan_last_success_at
        ), matching AS (
            SELECT saved.id, saved.promoted, {duration} AS duration
              FROM saved
             WHERE saved.result->'ok' = 'true'::JSONB
               AND COALESCE(NULLIF(saved.result->>'checked_at', ''), saved.succeeded_at) = saved.succeeded_at
               AND ({result_unit}) IS NOT DISTINCT FROM ({_sql_text('saved.unit')})
        )
        UPDATE {accounts} AS account
           SET data = jsonb_set(account.data, ARRAY['{LEGACY_OFFER_DURATION_FIELD}'], to_jsonb(matching.duration))
          FROM matching
         WHERE account.id = matching.id AND matching.duration <> matching.promoted
           AND ({_sql_rounds_to_promoted_periods('matching.duration', 'matching.promoted')})
    """)


def _create_clear_exact_legacy_duration_trigger(cur, accounts: str) -> None:
    """改写提升期限时，移除随旧期限保存的精确值。"""
    name = "clear_account_legacy_promotion_duration"
    function = pg.qualified(name)
    trigger = pg.quote_identifier(name)
    old_exact = f"OLD.data->'{LEGACY_OFFER_DURATION_FIELD}'"
    new_exact = f"NEW.data->'{LEGACY_OFFER_DURATION_FIELD}'"
    cur.execute(f"""
        CREATE OR REPLACE FUNCTION {function}() RETURNS TRIGGER LANGUAGE plpgsql AS $$
        BEGIN
            NEW.data := NEW.data - '{LEGACY_OFFER_DURATION_FIELD}';
            RETURN NEW;
        END
        $$
    """)
    cur.execute(f"""
        CREATE OR REPLACE TRIGGER {trigger}
        BEFORE UPDATE OF data, plus_promo_duration_num_periods ON {accounts}
        FOR EACH ROW WHEN (
            {new_exact} = 'null'::JSONB OR (
                {new_exact} IS NOT NULL AND {new_exact} IS NOT DISTINCT FROM {old_exact}
                AND NEW.plus_promo_duration_num_periods IS DISTINCT FROM OLD.plus_promo_duration_num_periods
            )
        ) EXECUTE FUNCTION {function}()
    """)


def _create_remember_legacy_none_trigger(cur, accounts: str) -> None:
    name = "remember_account_legacy_no_promotion"
    function = pg.qualified(name)
    trigger = pg.quote_identifier(name)
    old_kind = _sql_text("OLD.plus_promo_kind")
    new_kind = _sql_text("NEW.plus_promo_kind")
    # 旧无优惠证据可能只存在于通用套餐状态或上次成功结果。
    # 覆盖该证据时先把已确认的优惠事实保存到账号，重建无需读取旧投影。
    cur.execute(f"""
        CREATE OR REPLACE FUNCTION {function}() RETURNS TRIGGER LANGUAGE plpgsql AS $$
        BEGIN
            IF ({_sql_legacy_none_confirmed('OLD')}) AND NOT ({_sql_legacy_none_confirmed('NEW')}) THEN
                NEW.data := jsonb_set(
                    NEW.data, ARRAY['{LEGACY_OFFER_CHECKED_FIELD}'],
                    COALESCE(to_jsonb(NULLIF(OLD.plan_last_success_at, '')), 'null'::JSONB)
                );
            END IF;
            RETURN NEW;
        END
        $$
    """)
    cur.execute(f"""
        CREATE OR REPLACE TRIGGER {trigger}
        BEFORE UPDATE OF data, plan_check_status, plan_check_ok, plan_last_success_at ON {accounts}
        FOR EACH ROW WHEN (
            {old_kind} = 'none' AND {new_kind} = 'none'
            AND jsonb_typeof(OLD.data->'account_promotions') IS DISTINCT FROM 'array'
            AND jsonb_typeof(NEW.data->'account_promotions') IS DISTINCT FROM 'array'
            AND NOT OLD.data ? '{LEGACY_OFFER_CHECKED_FIELD}'
            AND NOT NEW.data ? '{LEGACY_OFFER_CHECKED_FIELD}'
            AND {_sql_legacy_evidence('OLD')} IS DISTINCT FROM {_sql_legacy_evidence('NEW')}
        ) EXECUTE FUNCTION {function}()
    """)


def _create_sync_trigger(cur, accounts: str, offers: str, project: str) -> None:
    name = "sync_account_promotion_offers"
    function = pg.qualified(name)
    trigger = pg.quote_identifier(name)

    def legacy_values(row: str) -> str:
        columns = [f"{row}.{column}" for column in _LEGACY_OFFER_COLUMNS]
        json_fields = [
            f"{row}.data->'{key}'" for key in (
                *_LEGACY_JSON_FIELDS, LEGACY_OFFER_CHECKED_FIELD, LEGACY_OFFER_DURATION_FIELD,
            )
        ]
        return ", ".join([*columns, *json_fields])

    changes = ", ".join((
        "data", *_LEGACY_OFFER_COLUMNS, "plan_check_status", "plan_check_ok", "plan_last_success_at",
    ))
    cur.execute(f"""
        CREATE OR REPLACE FUNCTION {function}() RETURNS TRIGGER LANGUAGE plpgsql AS $$
        DECLARE
            snapshot JSONB := NEW.data->'account_promotions';
        BEGIN
            IF TG_OP = 'UPDATE' THEN
                -- JSONB 数值 1 和 1.0 相等，旧期限筛选仍区分其文本表示。
                -- 旧结果证据新增时应与历史回填得到同一投影。
                IF snapshot::TEXT IS NOT DISTINCT FROM (OLD.data->'account_promotions')::TEXT
                   AND (
                       jsonb_typeof(snapshot) = 'array'
                       OR (
                           ROW({legacy_values('OLD')}) IS NOT DISTINCT FROM ROW({legacy_values('NEW')})
                           AND CASE WHEN {_sql_legacy_evidence('OLD')} IS NOT DISTINCT FROM {_sql_legacy_evidence('NEW')}
                                THEN TRUE ELSE ({_sql_legacy_none_confirmed('OLD')}) = ({_sql_legacy_none_confirmed('NEW')}) END
                       )
                   )
                THEN
                    RETURN NEW;
                END IF;

                WITH expected AS MATERIALIZED (SELECT * FROM {project}(NEW)), removed AS (
                    DELETE FROM {offers} AS previous
                     WHERE previous.account_id = NEW.id
                       AND NOT EXISTS (
                           SELECT 1 FROM expected
                            WHERE expected.country = previous.country AND expected.offer_key = previous.offer_key
                       )
                )
                INSERT INTO {offers} AS current_offer (account_id, {_OFFER_COLUMNS})
                SELECT NEW.id, expected.* FROM expected
                {_OFFER_UPSERT};
            ELSE
                INSERT INTO {offers} (account_id, {_OFFER_COLUMNS})
                SELECT NEW.id, projected.* FROM {project}(NEW) AS projected;
            END IF;
            RETURN NEW;
        END
        $$
    """)
    cur.execute(f"""
        CREATE OR REPLACE TRIGGER {trigger}
        AFTER INSERT OR UPDATE OF {changes} ON {accounts}
        FOR EACH ROW EXECUTE FUNCTION {function}()
    """)
