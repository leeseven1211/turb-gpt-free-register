"""统一任务迁移的只读数据库盘点。"""
from core.storage import postgres as postgres_store
from core.storage.operations import store as operation


def legacy_report() -> dict:
    from psycopg.rows import dict_row

    counts: dict[str, int] = {}
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        for table in (
            "registered_accounts", "registration_jobs", "account_action_batches",
            "account_action_tasks", "account_action_events",
        ):
            cur.execute(f'SELECT COUNT(*) AS n FROM {postgres_store.qualified(table)}')
            counts[table] = int(cur.fetchone()["n"])
        cur.execute(
            """
            SELECT COUNT(*) AS n
            FROM information_schema.tables
            WHERE table_schema=%s AND table_name IN (
                'registration_attempts', 'operation_batches', 'operation_tasks',
                'operation_runs', 'operation_events', 'operation_batch_items',
                'account_operation_leases', 'operation_resources'
            )
            """,
            (operation._schema_name(),),
        )
        unified_table_count = int(cur.fetchone()["n"])
    return {
        "mode": "dry_run",
        "database": postgres_store._database_name(postgres_store.database_url()),
        "legacy": counts,
        "unified_table_count": unified_table_count,
        "will_delete_legacy_data": False,
    }
