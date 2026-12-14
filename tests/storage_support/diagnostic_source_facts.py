"""诊断来源 SQL 的独立观测，构建表达式与会话均留在夹具内部。"""

import json

from core.storage.operations import common
from core.storage.operations.diagnostics import diagnostic_basis_sql, diagnostic_source_join_sql
from tests.storage_support.isolation import require_isolated


def legacy_source_token_progress(identity):
    require_isolated()
    source = common._table("account_action_tasks")
    runs = common._table("operation_runs")
    join = diagnostic_source_join_sql(run_alias="r", source_alias="s")
    expression = diagnostic_basis_sql(run_alias="r", source_alias="s")
    with common._connect() as connection, connection.cursor() as cursor:

        def token():
            cursor.execute(
                f"SELECT {expression} AS token FROM {runs} r {join} "
                "WHERE r.source_system='account_action_tasks' AND r.source_id=%s",
                (str(identity),),
            )
            return cursor.fetchone()["token"]

        initial = token()
        cursor.execute(
            f"UPDATE {source} SET result_summary=result_summary || %s::jsonb WHERE id=%s",
            ('{"unrelated":"updated"}', identity),
        )
        same = token()
        cursor.execute(
            f"UPDATE {source} SET result_summary=result_summary || %s::jsonb WHERE id=%s",
            ('{"cause_code":"second"}', identity),
        )
        changed = token()
        cursor.execute(f"UPDATE {source} SET error='更新的原文' WHERE id=%s", (identity,))
        return initial, same, changed, token()


def native_joined_tokens(identity):
    require_isolated()
    native = diagnostic_basis_sql(run_alias="r")
    joined = diagnostic_basis_sql(run_alias="r", source_alias="s")
    join = diagnostic_source_join_sql(run_alias="r", source_alias="s")
    observed = []
    with common._connect() as connection, connection.cursor() as cursor:
        for zone in ("UTC", "Asia/Shanghai"):
            cursor.execute("SELECT set_config('TimeZone',%s,true)", (zone,))
            cursor.execute(
                f"SELECT {native} AS native, {joined} AS joined "
                f"FROM {common._table('operation_runs')} r {join} WHERE r.id=%s",
                (identity,),
            )
            observed.append(cursor.fetchone())
    return observed


def historical_source_values(values):
    require_isolated()
    from core.storage.operations.diagnostic_correction_source import historical_correction_source_sql

    expression = historical_correction_source_sql("source.value")
    observed = []
    with common._connect() as connection, connection.cursor() as cursor:
        for value in values:
            cursor.execute(
                f"SELECT {expression} AS value FROM (SELECT %s::jsonb AS value) source",
                (json.dumps(value),),
            )
            observed.append(cursor.fetchone()["value"])
    return observed
