"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import postgres as pg
from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def drop_test_index_facts_1():
    INDEX_NAME = "idx_registered_accounts_normalized_email"
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP INDEX IF EXISTS {pg.qualified(INDEX_NAME)}")


def legacy_rows_are_preserved_and_expression_statistics_are_created_facts_2():
    EXPRESSION = "LOWER(BTRIM(COALESCE(email, '')))"
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {rs._qualified(rs.ACCOUNTS)} ORDER BY id")
        observed_1 = [row["id"] for row in cur.fetchall()]
        cur.execute(
            f"SELECT {EXPRESSION} AS normalized, COUNT(*) AS count FROM {rs._qualified(rs.ACCOUNTS)} GROUP BY 1 ORDER BY 1"
        )
        observed_2 = cur.fetchall()
    return observed_1, observed_2


def correct_precreated_index_is_reused_without_analyze_facts_3():
    EXPRESSION = "LOWER(BTRIM(COALESCE(email, '')))"
    INDEX_NAME = "idx_registered_accounts_normalized_email"
    require_isolated()
    with pg.connect(autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            f"CREATE INDEX CONCURRENTLY {pg.quote_identifier(INDEX_NAME)} ON {rs._qualified(rs.ACCOUNTS)} ({EXPRESSION})"
        )
        cur.execute(f"ANALYZE {rs._qualified(rs.ACCOUNTS)}")


def normalized_duplicates_and_nullable_legacy_emails_remain_insertable_facts_4(values):
    EXPRESSION = "LOWER(BTRIM(COALESCE(email, '')))"
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        for email in values:
            cur.execute(
                f"INSERT INTO {rs._qualified(rs.ACCOUNTS)} (email, created_at, updated_at) VALUES (%s, '', '')",
                (email,),
            )
        cur.execute(
            f"SELECT {EXPRESSION} AS normalized, COUNT(*) AS count FROM {rs._qualified(rs.ACCOUNTS)} GROUP BY 1 ORDER BY 1"
        )
        observed_1 = cur.fetchall()
    return observed_1


def same_named_unique_index_is_rejected_without_replacement_facts_6():
    EXPRESSION = "LOWER(BTRIM(COALESCE(email, '')))"
    INDEX_NAME = "idx_registered_accounts_normalized_email"
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"CREATE UNIQUE INDEX {pg.quote_identifier(INDEX_NAME)} ON {rs._qualified(rs.ACCOUNTS)} ({EXPRESSION})"
        )
