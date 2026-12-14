"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import common
from core.storage import postgres
from psycopg.rows import dict_row
from tests.storage_support.isolation import require_isolated


def terminal_resources_keep_permit_until_exact_release_then_recover_database_9(ticket):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {common._table('operation_resources')} WHERE run_id=%s",
                    (ticket["run_id"],))
        resource_id = cur.fetchone()["id"]
    return resource_id


def terminal_without_authoritative_event_does_not_release_database_2(ticket):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_runs')} SET status='stopped' WHERE id=%s",
                    (ticket["run_id"],))
