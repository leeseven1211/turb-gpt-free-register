"""账号热筛选的独立列读取、旧 schema 与查询计划观测。"""
from contextlib import contextmanager

from psycopg.rows import dict_row

from core.storage import admin_repository as repository, postgres, records
from core.storage.accounts import query as compiler
from core.storage.accounts.query_scope import resolve_query_scope
from tests.storage_support.isolation import require_isolated


def generated_account_fields():
    return records.ACCOUNTS.generated


def matching_account_ids(spec):
    require_isolated()
    sql, params = compiler.compile_query(spec)
    with postgres.connect() as connection:
        return {row[0] for row in connection.execute(
            f"SELECT a.id FROM {postgres.qualified(records.ACCOUNTS.name)} a WHERE {sql}", params,
        )}


def facet_query_observation(request):
    require_isolated()
    where, params = repository._account_where("0", "", "", "", "", request.filters)
    sql, values, _ = repository._list_account_facet_query(
        postgres.qualified(records.ACCOUNTS.name), request, archived="0", plan="", q="",
        date_from="", date_to="", clause=" WHERE " + " AND ".join(where), params=params,
    )
    with postgres.connect() as connection:
        plan = connection.execute("EXPLAIN (VERBOSE, FORMAT JSON) " + sql, values).fetchone()[0]
    return sql, plan


class _ProjectionProbe:
    def __init__(self, connection):
        self._connection = connection

    def password_required(self, account_id):
        return self._connection.execute(
            f"SELECT account_password_change_required FROM {postgres.qualified(records.ACCOUNTS.name)} WHERE id=%s",
            (account_id,),
        ).fetchone()[0]

    def account_facts(self, account_id, *, include_projections=False):
        columns = "data,updated_at,account_password_change_required,account_quota_value" if include_projections else "data,updated_at"
        return self._connection.execute(
            f"SELECT {columns} FROM {postgres.qualified(records.ACCOUNTS.name)} WHERE id=%s", (account_id,),
        ).fetchone()

    def remove_projection_columns(self):
        self._connection.execute(
            f"ALTER TABLE {postgres.qualified(records.ACCOUNTS.name)} "
            "DROP COLUMN account_password_change_required, DROP COLUMN account_quota_value"
        )
        self._connection.execute(f"DELETE FROM {postgres.qualified(records._SCHEMA_MIGRATIONS)} WHERE version > 8")

    def ensure_schema(self):
        records.ensure_record_schema(self._connection)

    def resolve_scope(self, spec):
        return resolve_query_scope(spec, exclude_sales=True, conn=self._connection)

    def probe_matching_accounts(self, spec, scope):
        sql, _ = compiler.compile_query(spec, exclude_sales=True, scope=scope)
        self._connection.execute(
            f"SELECT a.id FROM {postgres.qualified(records.ACCOUNTS.name)} a WHERE {sql}"
        ).fetchall()


@contextmanager
def projection_probe(*, dictionaries=False):
    require_isolated()
    with postgres.connect(row_factory=dict_row if dictionaries else None) as connection:
        yield _ProjectionProbe(connection)


def compiled_query_observation(spec, *, exclude_sales=False, scope=None):
    """返回编译文本供独立断言；不接受原始 SQL 或会话。"""
    return compiler.compile_query(spec, exclude_sales=exclude_sales, scope=scope)


def empty_team_predicate_observation(*, scope=None):
    options = {"scope": scope} if scope is not None else {}
    return compiler.compile_account_predicates(
        "0", "", "", "", "", {}, team_scope="team", exclude_sales=True, **options)
