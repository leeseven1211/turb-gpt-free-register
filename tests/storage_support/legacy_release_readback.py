"""原执行代次的独立数据库观测，保留历史断言和事务边界。"""
from __future__ import annotations


from core.storage import postgres
from core.storage.database_identity import resolve_database
from core.storage.operations import permits
from tests.storage_support.isolation import require_isolated


class LegacyReleaseReadback:
    def _permit_row(self, context, deadline):
        require_isolated()
        from psycopg.rows import dict_row
        url, schema = self._domains[(context.permit_id, context.execution_id)]
        from tools.test_isolated import validate_test_database_url, _validate_schema
        validate_test_database_url(resolve_database(url))
        _validate_schema(schema)
        assert (context._domain_url, context.domain_schema) == (url, schema), "legacy domain changed"
        with postgres.connect(url, row_factory=dict_row, deadline=deadline) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            return conn.execute(
                f"SELECT permit_id,execution_id,execution_key,run_id,released_at "
                f"FROM {permits._permit_table(schema)} "
                "WHERE permit_id=%s AND execution_id=%s",
                (context.permit_id, context.execution_id),
            ).fetchone()

    def _run_row(self, record, deadline):
        require_isolated()
        from psycopg.rows import dict_row
        url, schema = self._domains[record["_context_key"]]
        from tools.test_isolated import validate_test_database_url, _validate_schema
        validate_test_database_url(resolve_database(url))
        _validate_schema(schema)
        table = f"{postgres.quote_identifier(schema)}.registration_runs"
        with postgres.connect(url, row_factory=dict_row, deadline=deadline) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            return conn.execute(
                f"SELECT id,attempt_id,job_id,execution_id FROM {table} WHERE id=%s AND execution_id=%s",
                (record["id"], record["execution_id"]),
            ).fetchone()
