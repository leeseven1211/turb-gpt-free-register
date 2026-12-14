"""公开 API 的正向登记；内部实现不是可复制的文件豁免。"""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path

DRIVERS = {"psycopg", "psycopg2", "psycopg_pool", "sqlite3", "sqlalchemy", "asyncpg", "pg8000"}
LOW_PARTS = {"records", "record_store", "record_rows", "record_schema", "record_tables", "postgres",
             "orm", "models", "query_support", "account_filter_projections", "task_query_context"}
GENERIC = {"list_rows", "get_row", "get_row_by", "count_rows", "insert_row", "patch_row",
           "patch_rows_where", "patch_rows_where_returning", "delete_rows", "upsert_row_by",
           "claim_row", "claim_next_row", "transaction", "advisory_xact_lock", "_connect",
           "qualified", "quote_identifier", "TableSpec", "ensure_schema", "execute_sql"}
RAW_NAMES = {"conn", "connection", "cur", "cursor", "db_conn", "_conn", "_connection"}
RAW_METHODS = {"execute", "executemany", "executescript", "cursor", "commit", "rollback",
               "fetchone", "fetchall", "fetchmany", "savepoint", "begin", "query", "scalars"}
SQL_NAMES = {"where_sql", "order_sql", "column_sql", "sql_fragment", "table_name", "table_spec"}
COMPAT = {"core.db", "core.operation_task_store", "core.account_task_store", "core.jobs_store",
          "core.record_store", "core.postgres"}


@lru_cache(maxsize=16384)
def forbidden(module: str) -> bool:
    parts = module.split(".")
    nested_compat = any(module.startswith(name + ".") for name in COMPAT)
    return module.startswith(("core.record_store", "core.postgres")) or parts[0] in DRIVERS or (
        (module.startswith("core.storage.") or nested_compat) and bool(set(parts[2:]) & LOW_PARTS))


def load_apis(root: Path | None = None) -> dict[str, list[str]]:
    local = root / "tools/ci/storage_access/public_api.json" if root else None
    path = local if local and local.is_file() else Path(__file__).with_name("public_api.json")
    modules = json.loads(path.read_text())["modules"]
    if local and path == local:
        reviewed = local.with_name("reviewed_api.json")
        if reviewed.is_file():
            from .api_catalog import CatalogError, generate
            expected, _ = generate(root, json.loads(reviewed.read_text())["modules"])
            if modules != expected:
                raise CatalogError("公开 API 产物与已审查目录不一致，请重新生成")
        else:
            validate_apis(root, modules)
    return modules


def validate_apis(root: Path, modules: dict):
    from .api_catalog import generate
    generate(root, modules)


def internal(path: str) -> bool:
    return path.startswith(("core/storage/", "tests/storage_support/")) or path == "native/sentinel-rs/src/flow/store.rs"
