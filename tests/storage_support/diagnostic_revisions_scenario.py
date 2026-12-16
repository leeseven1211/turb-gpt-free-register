"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def new_schema_has_audit_and_manifest_tables_before_any_revision_database_1():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) IS NOT NULL AS audit, to_regclass(%s) IS NOT NULL AS manifests",
            (common._table("operation_diagnostic_revisions"), common._table("operation_diagnostic_manifests")))
        observed_1 = dict(cur.fetchone())
    return observed_1


def archive_keeps_complete_revision_and_legacy_delete_keeps_uuid_database_8(run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {common._table('operation_runs')} WHERE id=%s", (run_id,))
        cur.execute(f"SELECT run_id,run_uuid,after_diagnostic FROM {common._table('operation_diagnostic_revisions')}")
        remaining = cur.fetchone()
    return remaining


def runtime_refuses_unmigrated_v5_and_explicit_migration_is_atomic_database_9():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT version FROM {common._table('operation_schema_migrations')} ORDER BY version")
        observed_1 = [row['version'] for row in cur.fetchall()]
    return observed_1


def revision_during_archive_forces_retry_and_partial_keeps_audit_database_8(run, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {common._table('operation_events')}
            (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message)
            SELECT 'extra-'||i,%s,%s,'test','extra-'||i,'note.info','network','合成事件'
            FROM generate_series(1,4) i""", (run["task_id"], run_id))


def unchanged_run_with_modified_adopted_event_is_conflict_database_7(event_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_events')} SET message='新正文' WHERE id=%s", (int(event_id),))


def revision_count_database_1():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_diagnostic_revisions')}")
        return cur.fetchone()["n"]


def archive_keeps_complete_revision_and_legacy_delete_keeps_uuid_database_3():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_diagnostic_revisions')}")
        expected = common._row(dict(cur.fetchone()))
    return expected


def runtime_refuses_unmigrated_v5_and_explicit_migration_is_atomic_database_3():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        for name in ("operation_diagnostic_revisions", "operation_diagnostic_manifests"):
            cur.execute(f"DROP TABLE {common._table(name)}")
        cur.execute(f"DELETE FROM {common._table('operation_schema_migrations')} WHERE version>=6")


def unchanged_run_with_modified_adopted_event_is_conflict_database_3(run, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {common._table('operation_events')}
            (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message,error_code,detail)
            VALUES ('evidence',%s,%s,'test','evidence','stage.failed','twofa','旧正文','internal.storage','{{}}')
            RETURNING id""", (run["task_id"], run_id))
        event_id = str(cur.fetchone()["id"])
    return event_id
