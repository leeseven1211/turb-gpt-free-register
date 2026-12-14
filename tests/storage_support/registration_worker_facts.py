"""注册批量派发的旧投影与独立语句触发器观测。"""
import re
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def seed_unrelated_projection_attempts(schema):
    require_isolated()
    if not re.fullmatch(r'test_[a-zA-Z0-9_]+', schema):
        raise ValueError('仅允许独立 test_ 投影 schema')
    relation = f'{postgres.quote_identifier(schema)}."registration_attempts"'
    with postgres.connect() as conn:
        conn.execute(f"""INSERT INTO {relation} (attempt_uuid,source_root_job_id)
            SELECT 'unrelated-' || n, 10000 + n FROM generate_series(1,5) n""")


def install_statement_capture():
    require_isolated()
    jobs = postgres.qualified('registration_jobs')
    captured = postgres.qualified('registration_statement_sizes')
    fn = postgres.qualified('capture_registration_statement')
    with postgres.connect() as conn:
        conn.execute(f'CREATE TABLE {captured} (id bigserial,n int)')
        conn.execute(f"""CREATE FUNCTION {fn}() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN INSERT INTO {captured}(n) SELECT count(*) FROM inserted; RETURN NULL; END $$""")
        conn.execute(f"""CREATE TRIGGER capture_registration_statement AFTER INSERT ON {jobs}
            REFERENCING NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION {fn}()""")


def statement_sizes():
    require_isolated()
    with postgres.connect() as conn:
        return [row[0] for row in conn.execute(
            f"SELECT n FROM {postgres.qualified('registration_statement_sizes')} ORDER BY id").fetchall()]


def drop_statement_capture():
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"DROP TRIGGER capture_registration_statement ON {postgres.qualified('registration_jobs')}")
        conn.execute(f"DROP FUNCTION {postgres.qualified('capture_registration_statement')}()")
        conn.execute(f"DROP TABLE {postgres.qualified('registration_statement_sizes')}")
