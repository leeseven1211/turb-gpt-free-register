# -*- coding: utf-8 -*-
"""优惠筛选仓储入口及投影迁移的事务内装配。"""
from __future__ import annotations

from core.storage import postgres as pg
from core.storage.accounts.promotion_offer_projection import _create_projection_function
from core.storage.accounts.promotion_offer_triggers import (
    _backfill_exact_legacy_duration,
    _create_clear_exact_legacy_duration_trigger,
    _create_remember_legacy_none_trigger,
    _create_sync_trigger,
)
from core.storage.accounts.promotion_offer_values import (
    LEGACY_OFFER_CHECKED_FIELD as LEGACY_OFFER_CHECKED_FIELD,
    LEGACY_OFFER_DURATION_FIELD as LEGACY_OFFER_DURATION_FIELD,
    TABLE_NAME as TABLE_NAME,
    _OFFER_COLUMNS,
    _OFFER_UPSERT,
    offer_key as offer_key,
    offer_label as offer_label,
)
from core.storage.records import ACCOUNTS


def ensure_schema(conn) -> None:
    """在版本迁移事务中建表、安装触发器并回填最终优惠。"""
    accounts = pg.qualified(ACCOUNTS.name)
    offers = pg.qualified(TABLE_NAME)
    project = pg.qualified("project_account_promotion_offers")
    with conn.cursor() as cur:
        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {offers} (
                account_id BIGINT NOT NULL REFERENCES {accounts}(id) ON DELETE CASCADE,
                country TEXT NOT NULL,
                offer_key TEXT NOT NULL,
                plan TEXT NOT NULL,
                kind TEXT NOT NULL,
                eligible BOOLEAN NOT NULL,
                discount_percentage NUMERIC,
                duration_num_periods NUMERIC,
                duration_period TEXT,
                stale BOOLEAN NOT NULL,
                legacy_filter_values TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
                PRIMARY KEY (account_id, country, offer_key)
            )
        """)
        cur.execute(f"""
            CREATE INDEX IF NOT EXISTS idx_account_promotion_offers_key_account
              ON {offers} (offer_key, account_id)
        """)
        _create_projection_function(cur, project, accounts)
        _create_clear_exact_legacy_duration_trigger(cur, accounts)
        _create_remember_legacy_none_trigger(cur, accounts)
        _backfill_exact_legacy_duration(cur, accounts)
        _create_sync_trigger(cur, accounts, offers, project)
        cur.execute(f"""
            INSERT INTO {offers} AS current_offer (account_id, {_OFFER_COLUMNS})
            SELECT account.id, projected.*
              FROM {accounts} AS account
             CROSS JOIN LATERAL {project}(account) AS projected
            {_OFFER_UPSERT}
        """)
        cur.execute(f"ANALYZE {offers}")
