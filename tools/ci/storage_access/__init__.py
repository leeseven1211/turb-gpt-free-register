"""全工作区存储访问扫描；标准库即可运行。"""
from __future__ import annotations

import ast
import gc
import os
from pathlib import Path
import re

from .contracts import internal, load_apis
from .model import Finding, fingerprint
from .python_scan import SQL, Scanner
from .symbols import PublicSymbols, clear_caches

# 仅排除生成物、运行数据和依赖；tools/tests/.github 均必须扫描。
EXCLUDED = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache",
            ".mypy_cache"}
RUNTIME_ROOTS = {"logs", "data", "backups", ".superpowers"}
GENERATED = {"frontend/dist", "native/sentinel-rs/target"}
SUFFIXES = {".py", ".sh", ".bash", ".sql", ".rs", ".yml", ".yaml"}
PYTHON_HINT = re.compile(r"\b(?:storage|storage_support|test_isolated|db|\w*_store|psycopg\w*|sqlite3|sqlalchemy|asyncpg|pg8000|conn|connection|cursor|cur|db_conn|where_sql|order_sql|column_sql|table_spec|table_name|__import__|importlib|subprocess|asyncio|os|psql|pg_dump|pg_dumpall|pg_restore|createdb|dropdb|createuser|dropuser|vacuumdb|reindexdb|clusterdb|SELECT|INSERT|UPDATE|DELETE|CREATE|ALTER|SAVEPOINT|ROLLBACK)\b|%s", re.I)
FOREIGN = re.compile(r"\b(?:psycopg\w*|psycopg_pool|sqlite3|sqlalchemy|rusqlite|tokio_postgres)\b|core\.(?:storage|storage_support|test_isolated|db|record_store|postgres)\b|\b(?:psql|pg_dump|pg_restore)\b")


def scan(root: Path, *, require_catalog: bool = False) -> list[Finding]:
    # 分析仅创建标准库AST/容器，不执行项目对象；避免已缓存的大语法树被逐次全代遍历。
    enabled = gc.isenabled()
    gc.disable()
    try:
        return _scan(root, require_catalog=require_catalog)
    finally:
        if enabled:
            gc.enable()


def _scan(root: Path, *, require_catalog: bool = False) -> list[Finding]:
    root = root.resolve()
    clear_caches()
    from .effects import pure_storage_symbol
    pure_storage_symbol.cache_clear()
    from .returns import raw_result
    raw_result.cache_clear()
    from .results import result_kind
    result_kind.cache_clear()
    from .test_effects import offline_effect
    offline_effect.cache_clear()
    from .choices import function_choices
    function_choices.cache_clear()
    from .catalog_flow import finite_member, finite_parameter, finite_type, unit_adapter, unit_factory
    from .offline import offline_class
    for cached in (finite_member, finite_parameter, finite_type, unit_adapter, unit_factory, offline_class):
        cached.cache_clear()
    apis = load_apis(root, require_catalog=require_catalog)
    public = PublicSymbols(root, apis)
    from .nested_checkouts import nested_checkouts
    children = nested_checkouts(root)
    from .special_sql import scan_special_sql
    findings = scan_special_sql(root, require_registry=require_catalog, excluded_checkouts=children)
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(name for name in dirs if name not in EXCLUDED
                         and not (Path(directory) == root and name in RUNTIME_ROOTS)
                         and (Path(directory) / name).relative_to(root).as_posix() not in GENERATED
                         and not (Path(directory) / name).is_symlink()
                         and Path(directory) / name not in children)
        for filename in sorted(files):
            file = Path(directory) / filename
            path = file.relative_to(root).as_posix()
            if file.suffix not in SUFFIXES or file.is_symlink() or internal(path):
                continue
            try:
                source = file.read_text(encoding="utf-8")
            except (UnicodeError, OSError):
                findings.append(Finding(path, 1, "<module>", "unreadable-source", fingerprint(path)))
                continue
            if file.suffix == ".py":
                if not PYTHON_HINT.search(source):
                    continue
                try:
                    visitor = Scanner(path, apis, root=root, public=public)
                    visitor.visit(ast.parse(source))
                    findings.extend(visitor.findings)
                except (SyntaxError, RecursionError) as exc:
                    findings.append(Finding(path, getattr(exc, "lineno", 1) or 1, "<module>", "invalid-python", fingerprint(source)))
            else:
                for line, text in enumerate(source.splitlines(), 1):
                    if text.lstrip().startswith(("#", "//", "--")):
                        continue
                    if FOREIGN.search(text) or SQL.search(text) or file.suffix == ".sql" and text.strip() and not text.lstrip().startswith("--"):
                        findings.append(Finding(path, line, "<script>", "external-database", fingerprint(text)))
    return sorted(findings)
