"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def _account_json_reads_facts_1(counts):
    require_isolated()
    sequence = postgres.qualified("dashboard_json_reads")
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT CASE WHEN is_called THEN last_value ELSE 0 END FROM {sequence}")
        counts["reads"] = int(cur.fetchone()[0])
