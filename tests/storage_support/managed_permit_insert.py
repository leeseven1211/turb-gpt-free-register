"""许可映射 INSERT 及精确 RETURNING 的离线编译取证；不建立数据库连接。"""
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy.dialects.postgresql import dialect, insert as pg_insert
from sqlalchemy.sql.elements import BindParameter

from core.storage.operations import managed_admission_grants as grants


def captured(marker):
    statements = []
    request = {"execution_id": f"execution-{marker}", "execution_key": f"operation_run:{marker}",
               "run_id": marker, "task_type": "plan_check", "metadata": {"marker": marker}}
    claimed = {"id": marker, "run_uuid": f"run-{marker}", "task_id": marker, "task_uuid": f"task-{marker}"}
    domain = SimpleNamespace(domain_id="isolated-domain", operation_schema="test_ops", permit_schema="test_permit")
    scopes = [{"kind": "global", "key": "deployment", "limit": 50},
              {"kind": "account", "key": f"{marker}:openai_interactive", "limit": 1}]

    def written(connection, statement, **kwargs):
        statements.append((statement, kwargs))
        values = statement._multi_values[0] if statement._multi_values else [statement._values]
        rows = [{getattr(column, "key", column): value.value if isinstance(value, BindParameter) else value
                 for column, value in row.items()} for row in values]
        for row in rows:
            if "metadata" in row:
                row["metadata_payload"] = row.pop("metadata")
        return rows

    with patch.object(grants.entities, "rows", written):
        result = grants._permit(object(), request, claimed, scopes, 7, domain=domain, owner={"pid": marker})
    return result, statements


def compatibility(statement):
    """由被捕获映射和绑定值重建旧 PG INSERT，只比较原同一事实。"""
    if statement._multi_values:
        rows = [{column: value.value if isinstance(value, BindParameter) else value
                 for column, value in row.items()} for row in statement._multi_values[0]]
        old = pg_insert(statement.table).values(rows)
    else:
        values = {column: value.value if isinstance(value, BindParameter) else value
                  for column, value in statement._values.items()}
        old = pg_insert(statement.table).values(values)
    old = old.returning(*statement._returning)
    current, legacy = statement.compile(dialect=dialect()), old.compile(dialect=dialect())
    mapping = {"permit": "test_captured_permit"}
    translated = statement.compile(dialect=dialect(), schema_translate_map=mapping, render_schema_translate=True)
    old_translated = old.compile(dialect=dialect(), schema_translate_map=mapping, render_schema_translate=True)
    return {"sql": str(current), "old_sql": str(legacy), "params": current.params,
            "old_params": legacy.params, "cache_key": statement._generate_cache_key(),
            "translated_sql": str(translated), "old_translated_sql": str(old_translated)}
