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


def load_apis(root: Path | None = None, *, require_catalog: bool = False) -> dict[str, list[str]]:
    local = root / "tools/ci/storage_access/public_api.json" if root else None
    reviewed = local.with_name("reviewed_api.json") if local else None
    project = root and any((root / name).exists() for name in (
        ".git", "AGENTS.md", "pyproject.toml", "tools/ci/check_storage_access.py"))
    strict = require_catalog or project or reviewed and reviewed.is_file()
    if strict:
        from .api_catalog import CatalogError, generate
        for candidate in (reviewed, local):
            if candidate is None or not candidate.is_file():
                name = candidate.name if candidate else "reviewed_api.json/public_api.json"
                raise CatalogError(f"工作树缺少公开 API 目录：{name}")
        modules = json.loads(local.read_text())["modules"]
        expected, _ = generate(root, json.loads(reviewed.read_text())["modules"])
        if modules != expected:
            raise CatalogError("公开 API 产物与已审查目录不一致，请重新生成")
        return modules
    # 仅无项目标识的离线 AST 夹具可省略审查目录；CLI 始终显式要求双目录。
    if local and local.is_file():
        modules = json.loads(local.read_text())["modules"]
        validate_apis(root, modules)
        return modules
    return json.loads(Path(__file__).with_name("public_api.json").read_text())["modules"]


def validate_apis(root: Path, modules: dict):
    from .api_catalog import generate
    generate(root, modules)


def internal(path: str) -> bool:
    return path.startswith(("core/storage/", "tests/storage_support/")) or path == "native/sentinel-rs/src/flow/store.rs"
