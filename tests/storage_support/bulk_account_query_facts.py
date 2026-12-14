"""账号名单编译与列表 API 的独立 SQL 集合对照。"""
from core.storage import postgres
from core.storage.accounts import query as query_compiler
from tests.storage_support.isolation import require_isolated


def compiled_account_ids(spec):
    require_isolated()
    where, params = query_compiler.compile_query(spec)
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT a.id FROM {postgres.qualified('registered_accounts')} a WHERE {where} ORDER BY a.id DESC", params)
        return [row[0] for row in cur.fetchall()]
