"""运行时代码中的历史根文件引用检查。"""

from __future__ import annotations

import ast
import re
from pathlib import Path


_RETIRED_ACCOUNT_FILES = (
    "注册任务.json",
    "注册成功的邮箱.json",
    "注册成功的邮箱.txt",
    "注册成功的token.txt",
    "注册成功整行.txt",
    "注册成功账号.json",
    "用于注册的邮箱.json",
    "用于注册的邮箱.txt",
    "用于注册的iCloud隐藏邮箱.json",
)
_HISTORICAL_COLLECTION = "注册成功的邮箱.json"


def _is_self_attribute(node: ast.AST, attribute: str) -> bool:
    return (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "self"
        and node.attr == attribute
    )


def _is_collection_table_call(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and _is_self_attribute(node.func, "table")
        and not node.keywords
        and len(node.args) == 2
        and isinstance(node.args[0], ast.Constant)
        and node.args[0].value == "app_collections"
        and _is_self_attribute(node.args[1], "record_schema")
    )


def _collection_update_sql(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if not isinstance(node, ast.JoinedStr):
        return None
    parts = []
    for value in node.values:
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            parts.append(value.value)
        elif (
            isinstance(value, ast.FormattedValue)
            and value.conversion == -1
            and value.format_spec is None
            and _is_collection_table_call(value.value)
        ):
            parts.append("app_collections")
        else:
            return None
    return "".join(parts)


def _collection_where(sql: str) -> str | None:
    """只提取本条清理语句的外层 WHERE；注释和 dollar 字符串不在例外内。"""
    if any(fragment in sql for fragment in (";", "--", "/*", "$")):
        return None
    depth = 0
    tokens = r"'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"|[()]|\bWHERE\b"
    for match in re.finditer(tokens, sql, re.IGNORECASE):
        token = match.group()
        if token == "(":
            depth += 1
        elif token == ")":
            depth -= 1
            if depth < 0:
                return None
        elif token.upper() == "WHERE" and depth == 0:
            return sql[match.end():]
    return None


def _is_historical_collection_update(node: ast.AST) -> bool:
    sql = _collection_update_sql(node)
    if sql is None or sql.count(_HISTORICAL_COLLECTION) != 1:
        return False
    update = r"\A\s*UPDATE\s+app_collections\s+(?:c\s+)?SET\s+"
    where = _collection_where(sql)
    collection = rf"\s*(?:c\.)?name\s*=\s*'{re.escape(_HISTORICAL_COLLECTION)}'"
    collection += r"(?:\s+AND\s+jsonb_typeof\s*\(\s*payload\s*\)\s*=\s*'array')?\s*"
    return bool(
        re.search(update, sql, re.IGNORECASE)
        and where is not None
        and re.fullmatch(collection, where, re.IGNORECASE)
    )


def _method_calls(node: ast.AST):
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(child, ast.Call):
            yield child
        yield from _method_calls(child)


def _mask_collection_updates(text: str, *, class_name="_Cleanup") -> str:
    try:
        module = ast.parse(text)
    except SyntaxError:
        return text
    source = text.encode("utf-8")
    lines = source.splitlines(keepends=True)
    spans = []
    for definition in module.body:
        if not isinstance(definition, ast.ClassDef) or definition.name != class_name:
            continue
        for method in definition.body:
            if not isinstance(method, ast.FunctionDef) or method.name != "final":
                continue
            for call in _method_calls(method):
                if not _is_self_attribute(call.func, "run") or not call.args:
                    continue
                query = call.args[0]
                if not _is_historical_collection_update(query):
                    continue
                start = sum(map(len, lines[:query.lineno - 1])) + query.col_offset
                end = sum(map(len, lines[:query.end_lineno - 1])) + query.end_col_offset
                segment = source[start:end]
                if segment.count(_HISTORICAL_COLLECTION.encode("utf-8")) == 1:
                    spans.append((start, end))
    for start, end in sorted(spans, reverse=True):
        segment = source[start:end].replace(_HISTORICAL_COLLECTION.encode("utf-8"), b" ")
        source = source[:start] + segment + source[end:]
    return source.decode("utf-8")


def _retired_source_references(path: Path, text: str, project_root: Path) -> list[str]:
    """仅允许显式历史导入和精确数据库集合清理中的历史名称。"""
    references = []
    for filename in _RETIRED_ACCOUNT_FILES:
        checked = text
        if path == project_root / 'core/browser/roxy/profile_binding.py' and filename == "注册成功的邮箱.json":
            lines = text.splitlines(keepends=True)
            for node in ast.parse(text).body:
                if isinstance(node, ast.FunctionDef) and node.name == "load_historical_profile_bindings":
                    # 该显式导入经存储 API 写回展示信息，不作为日常账号事实来源。
                    lines[node.lineno - 1:node.end_lineno] = ["\n"] * (node.end_lineno - node.lineno + 1)
            checked = "".join(lines)
        historical_cleanup_sources = {
            project_root / "core/storage/retired_features.py": "_Cleanup",
            project_root / "core/storage/retired_relations.py": "_CleanupRelations",
        }
        if path in historical_cleanup_sources and filename == _HISTORICAL_COLLECTION:
            checked = _mask_collection_updates(text, class_name=historical_cleanup_sources[path])
        if filename in checked:
            references.append(f"{path}:{filename}")
    return references
