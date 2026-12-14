"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def refuses_wrong_domain_or_bad_column_definition_facts_1():
    case_version_table = common._table("operation_schema_migrations")
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {case_version_table} SET domain_id='another-domain'")


def runtime_requires_marker_and_rejects_damaged_v5_facts_2():
    case_version_table = common._table("operation_schema_migrations")
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {case_version_table} WHERE version=5")


def marker_write_failure_rolls_back_columns_facts_3():
    case_version_table = common._table("operation_schema_migrations")
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"ALTER TABLE {case_version_table} DROP CONSTRAINT operation_schema_migrations_version_check")


def event_token_uses_only_owned_event_and_changes_when_message_changes_facts_4(event):
    from core.storage.operations.diagnostics import diagnostic_event_token_sql

    expression = diagnostic_event_token_sql(event_alias="e")
    require_isolated()
    events = common._table("operation_events")
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT {expression} AS token FROM {events} e WHERE e.id=%s", (event["id"],))
        observed_1 = cur.fetchone()["token"]
        cur.execute(f"UPDATE {events} SET message='更新已有事件正文' WHERE id=%s", (event["id"],))
        cur.execute(f"SELECT {expression} AS token FROM {events} e WHERE e.id=%s", (event["id"],))
        observed_2 = cur.fetchone()["token"]
    return observed_1, observed_2


def legacy_error_info_execution_is_verified_and_changes_basis_facts_5(run_id):
    from core.storage.operations.diagnostics import diagnostic_basis_sql

    expr = diagnostic_basis_sql(run_alias="r")
    require_isolated()
    runs = common._table("operation_runs")
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {runs} SET result_summary=jsonb_set(result_summary,'{{error_info,execution_id}}',\n                     to_jsonb(execution_id)) WHERE id=%s",
            (run_id,),
        )
        cur.execute(f"SELECT {expr} AS token FROM {runs} r WHERE r.id=%s", (run_id,))
        observed_1 = cur.fetchone()["token"]
    return observed_1
