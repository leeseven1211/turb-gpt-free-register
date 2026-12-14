"""测试对存储实现的纯计算/异常断言，与数据库执行能力区分。"""
from __future__ import annotations

import ast
from functools import lru_cache

from .contracts import DRIVERS, RAW_METHODS, RAW_NAMES, SQL_NAMES
from .symbols import canonical, declarations

ERRORS = {"Error", "DatabaseError", "InterfaceError", "OperationalError", "IntegrityError", "ProgrammingError",
          "InternalError", "DataError", "NotSupportedError", "Warning", "PoolTimeout", "TooManyRequests",
          "InvalidPassword", "DivisionByZero", "UndefinedObject", "UniqueViolation", "SerializationFailure", "DeadlockDetected", "LockNotAvailable", "QueryCanceled",
          "UndefinedTable", "UndefinedColumn", "DuplicateTable", "DuplicateColumn", "InvalidSchemaName",
          "InsufficientPrivilege", "ConnectionException", "ConnectionFailure", "AdminShutdown",
          "ForeignKeyViolation", "CheckViolation", "NotNullViolation", "InvalidTextRepresentation"}


def exception_symbol(name):
    return name.split(".")[0] in DRIVERS and name.rsplit(".", 1)[-1] in ERRORS


@lru_cache(maxsize=8192)
def pure_storage_symbol(root, name, depth=0):
    if exception_symbol(name):
        return True
    if depth > 12 or not name.startswith("core.storage."):
        return False
    full, node = canonical(root, name)
    if isinstance(node, ast.ClassDef):
        return any(isinstance(base, ast.Name) and base.id.endswith(("Error", "Exception")) for base in node.bases)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        from .api_catalog import pure_constant
        return node is not None and pure_constant(node)
    if any(arg.arg in RAW_NAMES | SQL_NAMES for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)):
        return False
    module = full.rpartition(".")[0]
    bindings = declarations(root, module)
    for item in ast.walk(node):
        if isinstance(item, (ast.Yield, ast.YieldFrom)):
            return False
        if isinstance(item, ast.Constant) and isinstance(item.value, str):
            from .python_scan import SQL
            if SQL.search(item.value):
                return False
        if not isinstance(item, ast.Call):
            continue
        if isinstance(item.func, ast.Attribute):
            if item.func.attr in RAW_METHODS | {"connect", "_connect", "Session", "create_engine"}:
                return False
            if isinstance(item.func.value, ast.Name):
                if item.func.value.id in {"conn", "connection", "cur", "cursor", "_conn", "session"}:
                    return False
                base = bindings.get(item.func.value.id)
                target = base + "." + item.func.attr if isinstance(base, str) else ""
                if target.startswith("core.storage.") and not pure_storage_symbol(root, target, depth + 1):
                    return False
        if isinstance(item.func, ast.Name):
            target = bindings.get(item.func.id)
            if isinstance(target, str) and target.startswith("core.storage.") and not pure_storage_symbol(root, target, depth + 1):
                return False
            if isinstance(target, ast.ClassDef):
                return False
            if isinstance(target, (ast.FunctionDef, ast.AsyncFunctionDef)) and not pure_storage_symbol(root, module + "." + item.func.id, depth + 1):
                return False
    return True
