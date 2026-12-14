"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def normalized_duplicates_and_nullable_legacy_emails_remain_insertable_facts_1():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"ALTER TABLE {rs._qualified(rs.ACCOUNTS)} ALTER COLUMN email DROP NOT NULL")
