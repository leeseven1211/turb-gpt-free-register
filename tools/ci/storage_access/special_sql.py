"""逐操作核对数据层的专用 SQL；未登记的文本执行一律失败。"""
from __future__ import annotations

import ast
from collections import Counter
from dataclasses import dataclass
import json
import re
from pathlib import Path

from .model import Finding, fingerprint
from .sql_expressions import Expressions
from .sql_proxies import ProxyIndex
from .sql_fingerprints import owner_fingerprint

REGISTRY = "special_sql_operations.json"
METHODS = {"execute", "executemany", "executescript", "exec_driver_sql", "scalar", "scalars"}


@dataclass(frozen=True)
class Operation:
    path: str
    function: str
    line: int
    kind: str
    site: str
    statement: str
    owner: str

    @property
    def key(self):
        return (self.path, self.function, self.kind, self.site, self.statement, self.owner)


def operations(path: str, source: str, root: Path | None = None, *, proxies=None, sources=None) -> list[Operation]:
    """只分析 AST，不导入生产模块，不执行 SQL 或数据库对象。"""
    tree = ast.parse(source)
    parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    expressions = Expressions(tree, parents, root, module=path[:-3].replace("/", "."), proxies=proxies)
    result = []
    owners = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        kind = expressions.text_kind(node)
        if not kind and expressions.execution(node, METHODS):
            # ORM 表达式有静态来源证明；名称叫 session/orm 不能成为豁免。
            if expressions.mapped_execution(node):
                continue
            kind = "raw-execution"
        if not kind:
            continue
        owner = node
        names = []
        while owner in parents:
            owner = parents[owner]
            if isinstance(owner, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.append(owner.name)
        scope = node
        while scope in parents and not isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)):
            scope = parents[scope]
        result.append((node, kind, scope, names))
    statements = {}
    for node, _, scope, _ in result:
        indices = proxies.arguments(node.func, expressions.module, expressions.imports,
                                     expressions.class_scope(node)) if proxies else set()
        if not indices:
            indices = {1 if expressions.qualified(node.func).startswith("core.storage.orm.") else 0}
        arguments = [node.args[index] for index in indices if index < len(node.args)]
        arguments.extend(keyword.value for keyword in node.keywords if keyword.arg == "statement")
        statements.setdefault(scope, []).extend(arguments)
    operations_found = []
    for node, kind, scope, names in result:
        if scope not in owners:
            owners[scope] = owner_fingerprint(scope, tree, root, path[:-3].replace("/", "."), sources,
                                               executions=statements[scope])
        operations_found.append(Operation(path, ".".join(reversed(names)) or "<module>", node.lineno,
                                kind, _site(node, parents, scope), fingerprint(node), owners[scope]))
    return operations_found


def _site(node, parents, scope):
    parts = []
    while node is not scope:
        parent = parents[node]
        for name, value in ast.iter_fields(parent):
            if value is node:
                parts.append(name)
                break
            if isinstance(value, list) and node in value:
                parts.append(f"{name}[{value.index(node)}]")
                break
        node = parent
    return ".".join(reversed(parts)) or "self"


def _registry(path: Path | None = None) -> list[dict]:
    # 可信入口必须使用可信检查器旁的登记，不能借待检工作树篡改登记放行。
    path = path or Path(__file__).with_name(REGISTRY)
    if not path.is_file():
        raise ValueError("缺少专用 SQL 操作登记")
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or set(data) != {"version", "operations"}
            or type(data.get("version")) is not int or data.get("version") != 1 or not isinstance(data.get("operations"), list)):
        raise ValueError("专用 SQL 登记格式无效")
    return data["operations"]


def scan_special_sql(root: Path, *, registry: list[dict] | None = None, require_registry: bool = False,
                     excluded_checkouts: set[Path] | None = None) -> list[Finding]:
    """每个登记绑定操作、调用和拥有函数；普通 SQL 不因文件位置放行。"""
    entries = _registry() if registry is None else registry
    local = root / "tools/ci/storage_access" / REGISTRY
    if registry is None and (require_registry or local.exists()):
        candidate = _registry(local)
        if candidate != entries:
            raise ValueError("工作树专用 SQL 登记与受信任检查器不一致")
    approved = Counter()
    for entry in entries:
        required = ("path", "function", "kind", "site", "statement", "owner", "reason", "tables", "transaction", "regression")
        if not isinstance(entry, dict) or set(entry) != {*required, "line", "category"}:
            raise ValueError("专用 SQL 操作字段无效")
        if type(entry["line"]) is not int or entry["line"] < 1 or entry["kind"] not in {"raw-execution", "orm-text"}:
            raise ValueError("专用 SQL 操作位置或种类无效")
        if any(not isinstance(entry.get(key), str) or not entry[key].strip() for key in required):
            raise ValueError("专用 SQL 登记缺少定位、理由、表、事务或回归")
        if entry.get("category") not in {"migration", "maintenance", "native", "ddl", "postgres-capability",
                                          "read-model", "atomic-projection", "atomic-collection", "orm-fragment",
                                          "orm-adapter", "connection-adapter"}:
            raise ValueError("专用 SQL 操作类别无效")
        if any(not re.fullmatch(r"[0-9a-f]{64}", entry[key]) for key in ("statement", "owner")):
            raise ValueError("专用 SQL 操作指纹无效")
        path = Path(entry["path"])
        if path.is_absolute() or ".." in path.parts or not entry["path"].startswith("core/storage/"):
            raise ValueError("专用 SQL 登记路径无效")
        key = tuple(entry[name] for name in required[:6])
        if approved[key]:
            raise ValueError("专用 SQL 操作重复登记")
        approved[key] = 1
    findings = []
    found = Counter()
    folder = root / "core/storage"
    children = excluded_checkouts or set()
    proxies = ProxyIndex(root, excluded_checkouts=children)
    proxies.prove_parameters()
    sources = {}
    for file in sorted(folder.rglob("*.py")):
        if file.is_symlink() or any(child in file.parents for child in children):
            continue
        path = file.relative_to(root).as_posix()
        try:
            rows = operations(path, file.read_text(encoding="utf-8"), root, proxies=proxies, sources=sources)
        except (SyntaxError, UnicodeError, OSError, RecursionError):
            findings.append(Finding(path, 1, "<module>", "invalid-storage-python", fingerprint(path)))
            continue
        for row in rows:
            found[row.key] += 1
            if found[row.key] > approved[row.key]:
                findings.append(Finding(path, row.line, row.function,
                                        "unregistered-special-sql", row.statement))
    # 已删除或改名操作的登记也须同步审阅，不能留下休眠的旧指纹。
    existing = {file.relative_to(root).as_posix() for file in folder.rglob("*.py")
                if not any(child in file.parents for child in children)}
    complete = require_registry or local.is_file()
    for key in approved:
        if (complete or key[0] in existing) and not found[key]:
            findings.append(Finding(key[0], 1, key[1], "stale-special-sql-registration", key[4]))
    return sorted(findings)
