"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage.operations import common
from psycopg.types.json import Jsonb
from tests.storage_support.isolation import require_isolated


def adopted_summary_changes_token_without_changing_saved_snapshot_facts_1(baseline, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET result_summary=%s WHERE id=%s", (Jsonb(baseline), run_id)
        )
