"""基于 AST 的别名、能力传递和 SQL 归属检查。"""
from __future__ import annotations

import ast
import re

from .contracts import COMPAT, GENERIC, RAW_METHODS, RAW_NAMES, SQL_NAMES, forbidden
from .model import Finding, fingerprint

SQL = re.compile(r"\b(?:SELECT\s+.+?\s+FROM|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM|CREATE\s+(?:TABLE|INDEX|SCHEMA)|ALTER\s+TABLE|DROP\s+(?:TABLE|SCHEMA)|pg_advisory_\w+|SAVEPOINT\s+\w+|ROLLBACK\s+TO)\b|\b[A-Za-z_]\w*\s+(?:=|<>|>=|<=|LIKE|ILIKE)\s*%s", re.I | re.S)


class Scanner(ast.NodeVisitor):
    def __init__(self, path: str, apis: dict):
        self.path, self.apis = path, apis
        self.aliases: dict[str, str] = {}
        self.functions: list[str] = []
        self.findings: list[Finding] = []
        self.seen: set[tuple] = set()
        self.statements: list[ast.stmt] = []
        self.safe_names: set[str] = set()

    def visit(self, node):
        statement = isinstance(node, ast.stmt)
        if statement:
            self.statements.append(node)
        try:
            return super().visit(node)
        finally:
            if statement:
                self.statements.pop()

    def add(self, node: ast.AST, rule: str):
        owner = self.statements[-1] if self.statements else node
        if isinstance(owner, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            owner = node
        item = Finding(self.path, node.lineno, ".".join(self.functions) or "<module>", rule, fingerprint(owner))
        key = (id(owner), item.function, item.rule, item.fingerprint)
        if key not in self.seen:
            self.findings.append(item)
            self.seen.add(key)

    def resolve(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return self.aliases.get(node.id, node.id)
        if isinstance(node, ast.Attribute):
            return self.resolve(node.value) + "." + node.attr
        if isinstance(node, ast.Call):
            name = self.resolve(node.func)
            if name in {"getattr", "builtins.getattr"} and len(node.args) > 1:
                if isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
                    return self.resolve(node.args[0]) + "." + node.args[1].value
                if self.database(self.resolve(node.args[0])):
                    self.add(node, "dynamic-db-access")
            if name in {"__import__", "importlib.import_module"} and node.args:
                if isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    return node.args[0].value
                self.add(node, "dynamic-db-access")
            return name + "()"
        return ""

    def database(self, name: str) -> bool:
        if "()" in name:
            return forbidden(name.replace("()", ""))
        return forbidden(name) or name.startswith("core.storage.") or any(
            name == item or name.startswith(item + ".") for item in COMPAT)

    def check_symbol(self, node: ast.AST, name: str):
        if "()" in name:
            return
        if forbidden(name):
            self.add(node, "database-internal")
        elif name.startswith("core.storage."):
            module, _, symbol = name.rpartition(".")
            if name not in self.apis and symbol not in self.apis.get(module, []):
                self.add(node, "storage-private-api")
        if self.database(name) and name.split(".")[-1] in GENERIC:
            self.add(node, "generic-table-access")

    def visit_Import(self, node):
        for alias in node.names:
            self.aliases[alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
            self.check_symbol(node, alias.name)

    def visit_ImportFrom(self, node):
        module = node.module or ""
        for alias in node.names:
            name = module + "." + alias.name
            self.aliases[alias.asname or alias.name] = name
            self.check_symbol(node, name)
            if alias.name == "*" and (self.database(module) or module in COMPAT):
                self.add(node, "dynamic-db-access")

    def visit_FunctionDef(self, node):
        self.functions.append(node.name)
        saved = self.aliases.copy()
        saved_safe = self.safe_names.copy()
        for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs):
            self.aliases.pop(arg.arg, None)
            if arg.annotation and any(isinstance(item, ast.Name) and item.id in {"dict", "list", "str", "int", "bool"}
                                      for item in ast.walk(arg.annotation)):
                self.safe_names.add(arg.arg)
            if arg.arg in SQL_NAMES:
                self.add(arg, "sql-capability")
        self.generic_visit(node)
        self.aliases = saved
        self.safe_names = saved_safe
        self.functions.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self.functions.append(node.name)
        self.generic_visit(node)
        self.functions.pop()

    def visit_With(self, node):
        saved = self.aliases.copy()
        for item in node.items:
            name = self.resolve(item.context_expr)
            raw = forbidden(name.replace("()", "")) or any(
                part in RAW_NAMES for part in name.replace("()", "").split("."))
            if isinstance(item.optional_vars, ast.Name) and raw:
                self.aliases[item.optional_vars.id] = "psycopg.raw_handle"
        self.generic_visit(node)
        self.aliases = saved

    visit_AsyncWith = visit_With

    def visit_Assign(self, node):
        resolved = self.resolve(node.value)
        for target in node.targets:
            if isinstance(target, ast.Name):
                plain = isinstance(node.value, (ast.Dict, ast.List, ast.Set, ast.Constant)) or resolved.rstrip("()") in {"dict", "list", "str", "int", "bool"}
                if plain:
                    self.safe_names.add(target.id)
                raw = any(part in RAW_NAMES for part in resolved.replace("()", "").split("."))
                self.aliases[target.id] = "psycopg.raw_handle" if raw else resolved
                if target.id in SQL_NAMES:
                    self.add(node, "sql-capability")
        self.generic_visit(node)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            name = self.resolve(node)
            if name != node.id:
                self.check_symbol(node, name)

    def visit_AnnAssign(self, node):
        if isinstance(node.target, ast.Name) and node.value is not None:
            self.aliases[node.target.id] = self.resolve(node.value)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        name = self.resolve(node)
        self.check_symbol(node, name)
        if node.attr in RAW_METHODS:
            base = self.resolve(node.value)
            if self.database(base) or any(part in RAW_NAMES for part in base.replace("()", "").split(".")):
                self.add(node, "raw-db-handle")
        self.generic_visit(node)

    def visit_Call(self, node):
        name = self.resolve(node.func)
        self.check_symbol(node, name)
        if name in {"__import__", "importlib.import_module"}:
            self.check_symbol(node, self.resolve(node))
        if name == "getattr" and node.args and self.database(self.resolve(node.args[0])):
            self.check_symbol(node, self.resolve(node))
        for keyword in node.keywords:
            if keyword.arg in SQL_NAMES or keyword.arg in {"where", "order_by", "columns", "table"} and self.database(name):
                self.add(keyword.value, "sql-capability")
            if keyword.arg in RAW_NAMES and not isinstance(keyword.value, (ast.Constant, ast.Dict, ast.List)) and not (
                    isinstance(keyword.value, ast.Name) and keyword.value.id in self.safe_names):
                self.add(keyword.value, "raw-db-handle")
        if name.split(".")[-1] in {"connect", "Connection", "Session", "create_engine", "sessionmaker"} and self.database(name):
            self.add(node, "raw-db-handle")
        if name not in {"dict", "list", "str", "int", "bool", "isinstance", "getattr", "hasattr", "len", "type"} and any(
                isinstance(arg, ast.Name) and arg.id in RAW_NAMES and arg.id not in self.safe_names for arg in node.args):
            self.add(node, "raw-db-handle")
        if name.split(".")[-1] in {"run", "Popen", "check_output", "check_call", "exec", "eval", "run_python", "_remote_python"}:
            for argument in node.args:
                for child_node in ast.walk(argument):
                    if not isinstance(child_node, ast.Constant) or not isinstance(child_node.value, str):
                        continue
                    if re.search(r"(?:from|import)\s+(?:psycopg\w*|sqlite3|sqlalchemy|core\.storage\.(?:records|postgres))\b", child_node.value):
                        self.add(child_node, "embedded-database")
                    try:
                        child = Scanner(self.path, self.apis)
                        child.functions = [*self.functions, "<embedded>"]
                        child.visit(ast.parse(child_node.value))
                    except (SyntaxError, RecursionError):
                        continue
                    self.findings.extend(Finding(self.path, child_node.lineno, f.function, f.rule, f.fingerprint) for f in child.findings)
        self.generic_visit(node)

    def visit_Return(self, node):
        if isinstance(node.value, ast.Name) and node.value.id in RAW_NAMES and node.value.id not in self.safe_names:
            self.add(node, "raw-db-handle")
        self.generic_visit(node)

    def visit_JoinedStr(self, node):
        text = "".join(value.value if isinstance(value, ast.Constant) and isinstance(value.value, str)
                       else "_identifier_" for value in node.values)
        if SQL.search(text):
            self.add(node, "sql-text")
        self.generic_visit(node)

    def visit_Constant(self, node):
        if not isinstance(node.value, str):
            return
        # 合成源码夹具是惰性数据；只有执行入口才递归检查源码字符串。
        looks_like_code = re.search(r"(?:^|\n)\s*(?:import |from |def |class )", node.value)
        if looks_like_code:
            return
        if SQL.search(node.value):
            self.add(node, "sql-text")
