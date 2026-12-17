"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated



def one_insert_admits_distinct_roots_and_reuses_their_active_child_fixture():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        captures = postgres.qualified("retry_insert_capture")
        fn = postgres.qualified("record_retry_insert")
        cur.execute(f"CREATE TABLE {captures} (n int)")
        cur.execute(f"""CREATE FUNCTION {fn}() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN INSERT INTO {captures} SELECT count(*) FROM inserted; RETURN NULL; END $$""")
        cur.execute(f"""CREATE TRIGGER capture_retry_insert AFTER INSERT ON
            {postgres.qualified("registration_jobs")} REFERENCING NEW TABLE AS inserted
            FOR EACH STATEMENT EXECUTE FUNCTION {fn}()""")



def change_before_write_fixture(deleted):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified('email_pool_outlook')}
                        (email,status,created_at,updated_at) VALUES (%s,'tombstone',%s,%s)""",
                    ("deleted@example.test", deleted["created_at"], deleted["created_at"]))


def resume_uses_original_attempt_and_appends_to_resume_projection_fixture(root):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""UPDATE {postgres.qualified('registration_attempts')}
                        SET checkpoint='password_confirmed',private_context=%s
                        WHERE id=%s""",
                    ('{"password":"fixture-password"}', root["attempt_id"]))


def bulk_prefetch_preserves_existing_attempt_email_identity_fixture(root):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""UPDATE {postgres.qualified('registration_attempts')}
                        SET email=NULL WHERE id=%s""", (root["attempt_id"],))


def missing_projection_is_backfilled_without_single_item_fallback_fixture():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        # 模拟整套投影缺失，先移除引用任务的汇总请求，保留来源 Job 和 Attempt。
        cur.execute(f"DELETE FROM {postgres.qualified('operation_projection_requests')}")
        cur.execute(f"DELETE FROM {postgres.qualified('operation_tasks')}")
        cur.execute(f"DELETE FROM {postgres.qualified('operation_batches')}")


def historical_attempt_with_only_root_job_id_keeps_run_sequence_fixture(root):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""UPDATE {postgres.qualified('registration_attempts')}
            SET source_root_job_id=NULL WHERE id=%s""", (root["attempt_id"],))


def historical_root_id_only_attempt_with_active_run_is_not_retried_fixture(root):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""UPDATE {postgres.qualified('registration_attempts')}
            SET source_root_job_id=NULL WHERE id=%s""", (root["attempt_id"],))
        cur.execute(f"""UPDATE {postgres.qualified('registration_runs')}
            SET status='running',completed_at=NULL WHERE attempt_id=%s""", (root["attempt_id"],))



def inserted_retry_counts():
    require_isolated()
    with postgres.connect() as conn:
        return [row[0] for row in conn.execute(
            f"SELECT n FROM {postgres.qualified('retry_insert_capture')}").fetchall()]



def drop_retry_capture():
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"DROP TRIGGER capture_retry_insert ON {postgres.qualified('registration_jobs')}")
        conn.execute(f"DROP FUNCTION {postgres.qualified('record_retry_insert')}()")
        conn.execute(f"DROP TABLE {postgres.qualified('retry_insert_capture')}")



def legacy_retry_fact_counts():
    require_isolated()
    names = ('registration_attempts', 'registration_runs', 'operation_tasks', 'operation_batches')
    with postgres.connect() as conn:
        return {name: conn.execute(f"SELECT count(*) FROM {postgres.qualified(name)}").fetchone()[0]
                for name in names}
