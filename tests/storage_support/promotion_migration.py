"""优惠旧 schema 夹具和独立迁移观测；预期与替身仍由测试持有。"""
import json
from core.storage import records as rs
from core.storage.accounts import promotion_offers
from tests.storage_support.isolation import require_isolated


def prepare_prior_offer_rows(plus_offer):
    require_isolated()
    rs.init()
    accounts = rs.postgres_store.qualified(rs.ACCOUNTS.name)
    migrations = rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)
    offers = rs.postgres_store.qualified(promotion_offers.TABLE_NAME)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TRIGGER sync_account_promotion_offers ON {accounts}")
        cur.execute(f"DROP TABLE {offers}")
        cur.execute(
            f"DELETE FROM {migrations} WHERE version >= %s",
            (rs._PROMOTION_OFFERS_SCHEMA_VERSION,),
        )
        for account_id, periods, snapshot in [
            (10, 2, {}),
            (20, 2, {"account_promotions": []}),
            (30, 2, {"account_promotions": [
                {**plus_offer, "duration_num_periods": 3, "country": "VN", "stale": True},
            ]}),
            (40, None, {"plus_trial_duration_num_periods": 1.5}),
            (50, None, {"plus_trial_duration_num_periods": "不是数字"}),
        ]:
            cur.execute(
                f"""INSERT INTO {accounts} (
                    id, email, created_at, updated_at, plus_promo_kind,
                    plus_promo_discount_percentage, plus_promo_duration_num_periods,
                    plus_promo_duration_period, data
                ) VALUES (%s, %s, '', '', 'discount', 50, %s, 'months', %s::jsonb)""",
                (account_id, f"fixture-{account_id}@example.test", periods, json.dumps(snapshot)),
            )
        cur.execute(f"""INSERT INTO {accounts} (
                id, email, created_at, updated_at, plan_check_status, plus_promo_kind
            ) VALUES (60, 'legacy-none-backfill@example.test', '', '', 'success', 'none')""")
        checked_at = "2026-11-20T02:00:00+00:00"
        for account_id, periods, raw_periods, result_checked_at in (
            (70, 2, 1.5, checked_at),
            (80, 1, 1.5, checked_at),
            (90, 2, 1.5, "2026-11-19T02:00:00+00:00"),
            (100, 0, 0.25, None),
        ):
            result = {
                "ok": True, "plus_promo_kind": "discount", "plus_promo_discount_percentage": 50,
                "plus_promo_duration_num_periods": raw_periods, "plus_promo_duration_period": "month",
            }
            if result_checked_at is not None:
                result["checked_at"] = result_checked_at
            cur.execute(
                f"""INSERT INTO {accounts} (
                    id, email, created_at, updated_at, plan_check_status, plan_last_success_at,
                    plus_promo_kind, plus_promo_discount_percentage, plus_promo_duration_num_periods,
                    plus_promo_duration_period, data
                ) VALUES (%s, %s, '', '', 'success', %s, 'discount', 50, %s, 'month', %s::jsonb)""",
                (account_id, f"fixture-{account_id}@example.test", checked_at, periods, json.dumps({
                    "plan_last_success_result_json": json.dumps(result),
                })),
            )


def prepare_prior_escaped_result():
    require_isolated()
    rs.init()
    accounts = rs.postgres_store.qualified(rs.ACCOUNTS.name)
    migrations = rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)
    offers = rs.postgres_store.qualified(promotion_offers.TABLE_NAME)
    prior_result = json.dumps({"details": chr(0)})
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TRIGGER sync_account_promotion_offers ON {accounts}")
        cur.execute(f"DROP TABLE {offers}")
        cur.execute(
            f"DELETE FROM {migrations} WHERE version >= %s",
            (rs._PROMOTION_OFFERS_SCHEMA_VERSION,),
        )
        cur.execute(
            f"""INSERT INTO {accounts} (
                email, created_at, updated_at, plan_check_status, plus_promo_kind, data
            ) VALUES ('legacy-escaped-result@example.test', '', '', 'success', 'none', %s::JSONB)
            RETURNING id""",
            (json.dumps({"plan_last_success_result_json": prior_result}),),
        )
        account_id = cur.fetchone()["id"]
    return account_id


def prepare_prior_snapshot_presence():
    require_isolated()
    rs.init()
    function = rs.postgres_store.qualified("project_account_snapshot_presence")
    accounts = rs.postgres_store.qualified(rs.ACCOUNTS.name)
    migrations = rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_get_functiondef(%s::regprocedure) AS ddl", (f"{function}(jsonb)",))
        old_ddl = cur.fetchone()["ddl"].replace(" OR untranslatable_character", "")
        cur.execute(old_ddl)
        cur.execute(
            f"DELETE FROM {migrations} WHERE version > %s",
            (rs._RETIRED_FEATURES_SCHEMA_VERSION,),
        )


def observe_escaped_snapshot_presence():
    require_isolated()
    prior_result = json.dumps({"ok": True, "details": chr(0)})
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {rs.postgres_store.qualified(rs.ACCOUNTS.name)} (email, created_at, updated_at, data)
                VALUES ('legacy-nul-upgrade@example.test', '', '', %s::jsonb)
                RETURNING account_snapshot_presence""",
            (json.dumps({"plan_last_success_result_json": prior_result}),),
        )
        presence = cur.fetchone()["account_snapshot_presence"]
        completed = rs._migration_completed(conn, rs._SNAPSHOT_PRESENCE_ENCODING_SCHEMA_VERSION)
    return presence, completed



def migration_completed(*, rebuild=False):
    require_isolated()
    with rs._connect() as conn:
        completed = rs._migration_completed(conn, rs._PROMOTION_OFFERS_SCHEMA_VERSION)
        if rebuild:
            promotion_offers.ensure_schema(conn)
        return completed
