"""测试中的离线替身与mock证据，不豁免真实数据库能力。"""
from __future__ import annotations

import ast
from functools import lru_cache

from .contracts import DRIVERS, RAW_METHODS
from .symbols import assignment_reference, canonical, source_tree
from .effects import pure_storage_symbol

MOCKS = {"unittest.mock.Mock", "unittest.mock.MagicMock", "unittest.mock.AsyncMock",
         "unittest.mock.NonCallableMock", "unittest.mock.NonCallableMagicMock"}
PURE = {"object", "dict", "list", "set", "tuple", "str", "int", "bool", "float", "len", "type", "isinstance",
        "types.SimpleNamespace", "datetime.datetime", "datetime.timedelta", "collections.Counter"}


@lru_cache(maxsize=4096)
def offline_class(root, full: str) -> bool:
    if not full.startswith("tests."):
        return False
    module, _, name = full.rpartition(".")
    _, node = canonical(root, full)
    if not isinstance(node, ast.ClassDef):
        return False
    tree = source_tree(root, module)
    database_import = any(isinstance(item, ast.Import) and any(alias.name.split(".")[0] in DRIVERS for alias in item.names)
                          or isinstance(item, ast.ImportFrom) and (item.module or "").split(".")[0] in DRIVERS for item in ast.walk(node))
    if database_import:
        return False
    imports = {}
    for item in tree.body:
        if isinstance(item, ast.ImportFrom):
            imports.update({alias.asname or alias.name: (item.module or "") + "." + alias.name for alias in item.names})
        elif isinstance(item, ast.Import):
            imports.update({alias.asname or alias.name: alias.name for alias in item.names})
    if any(isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name in {"__getattr__", "__getattribute__"} for item in node.body):
        return False
    if any(isinstance(item, ast.Name) and imports.get(item.id, "").startswith(("core.storage", "core.db", "psycopg", "sqlite3", "sqlalchemy")) for item in ast.walk(node)):
        return False
    for base in node.bases:
        if isinstance(base, ast.Name) and base.id == 'object':
            continue
        reference = assignment_reference(root, module, base)
        if reference in {'types.ModuleType', 'unittest.TestCase'}:
            continue
        if not reference or not offline_class(root, reference):
            return False
    methods = {item.name for item in node.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for item in ast.walk(node):
        if isinstance(item, ast.Call):
            if isinstance(item.func, ast.Attribute):
                own = isinstance(item.func.value, ast.Name) and item.func.value.id == "self" and item.func.attr in methods
                inherited = isinstance(item.func.value, ast.Call) and isinstance(item.func.value.func, ast.Name) and item.func.value.func.id == 'super' and bool(node.bases)
                if item.func.attr in RAW_METHODS | {"connect", "list_rows", "patch_row", "insert_row"} and not own and not inherited:
                    return False
                if isinstance(item.func.value, ast.Name) and imports.get(item.func.value.id, "").startswith(("core.storage", "core.db", "psycopg", "sqlite3", "sqlalchemy")):
                    return False
            if isinstance(item.func, ast.Name) and imports.get(item.func.id, "").startswith(("core.storage", "core.db", "psycopg", "sqlite3", "sqlalchemy")):
                return False
    return True


def patch_target(scanner, expression):
    if not isinstance(expression, ast.Call):
        return None
    name = scanner.resolve(expression.func)
    if name not in {"unittest.mock.patch", "unittest.mock.patch.object", "mock.patch", "mock.patch.object"}:
        return None
    if any(item.arg == "wraps" for item in expression.keywords):
        return None
    for item in expression.keywords:
        if item.arg == "side_effect" and scanner.database(scanner.resolve(item.value)) and not pure_storage_symbol(scanner.root, scanner.resolve(item.value).removesuffix("()")):
            scanner.add(item.value, "raw-db-handle")
            return None
    arguments = expression.args
    if name.endswith(".object") and len(arguments) > 1 and isinstance(arguments[1], ast.Constant):
        return scanner.resolve(arguments[0]) + "." + str(arguments[1].value)
    if arguments and isinstance(arguments[0], ast.Constant) and isinstance(arguments[0].value, str):
        return arguments[0].value
    return None


def mutation_target(scanner, call):
    if not isinstance(call, ast.Call) or scanner.resolve(call.func) != "monkeypatch.setattr" or len(call.args) < 3:
        return None
    if not isinstance(call.args[1], ast.Constant) or not isinstance(call.args[1].value, str):
        return None
    replacement = scanner.resolve(call.args[2])
    if scanner.database(replacement):
        scanner.add(call.args[2], "raw-db-handle")
        return None
    return scanner.resolve(call.args[0]) + "." + call.args[1].value


def deferred_patches(scanner, function):
    """仅把已证实在替换之后才被引用的本地回调按替身环境检查。"""
    mutations = [(node.lineno, mutation_target(scanner, node)) for node in ast.walk(function) if isinstance(node, ast.Call)]
    mutations = [(line, target) for line, target in mutations if target]
    result = {}
    for nested in function.body:
        if not isinstance(nested, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for line, target in mutations:
            early = any(isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id == nested.name
                        and node.lineno < line and not nested.lineno <= node.lineno <= nested.end_lineno for node in ast.walk(function))
            if not early:
                result.setdefault(nested.name, set()).add(target)
    return result
