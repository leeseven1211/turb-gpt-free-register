"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated


def rows_database_1(selection):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common.table('operation_selections')} WHERE id=%s", (selection["id"],))
        parent = dict(cur.fetchone())
        cur.execute(f"SELECT * FROM {common.table('operation_selection_targets')} WHERE selection_id=%s ORDER BY ordinal",
                    (selection["id"],))
        return parent, [dict(row) for row in cur.fetchall()]


def priority_minimum_blocker_and_real_target_receipts_database_15():
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT setval(pg_get_serial_sequence(%s,'id'),7000,true)",
                    (common.table('operation_selection_targets'),))


def deactivation_uses_all_original_fields_and_python_whitespace_rules_database_4(projected_only):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {records._qualified(records.ACCOUNTS)} SET deactivated=true WHERE id=%s", (projected_only,))


def stale_fence_cannot_freeze_and_successful_replay_preserves_evidence_database_3(selected):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common.table('operation_selections')} SET lease_until=now()-interval '1 second' WHERE id=%s",
                    (selected["id"],))


def registration_email_propagation_stays_inside_each_5000_target_chunk_database_2():
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {records._qualified(records.ACCOUNTS)}
            (email,created_at,updated_at,plan_type,current_plan_type,plan_check_status,plan_check_ok,plus_promo_kind,data)
            SELECT CASE WHEN number=2 THEN 'shared@example.test'
                        WHEN number=5001 THEN ' SHARED@EXAMPLE.TEST '
                        ELSE 'policy-chunk-' || number::text || '@example.test' END,
                '2026-10-15T10:00:00','2026-10-15T10:00:00','free','free','success',true,'none',
                '{{"access_token":"synthetic-token"}}'::jsonb
            FROM generate_series(1,5001) number ORDER BY number RETURNING id""")
        ids = [int(row["id"]) for row in cur.fetchall()]
    return ids
