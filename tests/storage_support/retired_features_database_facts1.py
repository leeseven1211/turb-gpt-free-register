"""固定 SQL 场景，只回传已加载的观测值。"""

from contextlib import contextmanager
from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


@contextmanager
def hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_facts_1(case_root, case_schema, count):
    from core.storage import retired_features as _retirement_module

    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        _retirement_module.apply_retirement(conn)
        with conn.cursor() as cur:
            cur.execute(f'SELECT path FROM "{case_schema}".retired_feature_log_cleanup ORDER BY path')
            queued = {row["path"] for row in cur.fetchall()}
        yield queued


def new_schema_and_already_migrated_schema_initialize_normally_facts_2(case_schema):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f'SELECT version FROM "{case_schema}".record_store_schema_migrations ORDER BY version')
        observed_1 = [row["version"] for row in cur.fetchall()]
        cur.execute("SELECT to_regclass(%s) AS name", (f"{case_schema}.extract_link_provider_jobs",))
        observed_2 = cur.fetchone()["name"]
    return observed_1, observed_2
