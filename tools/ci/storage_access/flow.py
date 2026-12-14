"""别名、相对导入与惰性内嵌程序的数据流。"""
from __future__ import annotations

import ast

from .api_catalog import relative_module
from .contracts import COMPAT, RAW_NAMES, forbidden
from .model import Finding


class Flow:
    def absolute_module(self, node):
        parts = self.path.removesuffix(".py").split("/")
        package = ".".join(parts[:-1])
        return relative_module(node.module or "", node.level, package)

    def is_raw(self, node):
        if isinstance(node, ast.Name) and node.id in self.safe_names:
            return False
        name = self.resolve(node)
        if forbidden(name.replace("()", "")):
            return True
        return isinstance(node, ast.Name) and node.id in RAW_NAMES - {"cursor", "cur"}

    def assigned(self, target, value):
        if not isinstance(target, ast.Name):
            return
        self.values[target.id] = value
        self.safe_names.discard(target.id)
        if isinstance(value, (ast.Dict, ast.List, ast.Set, ast.Constant)):
            self.safe_names.add(target.id)
        self.aliases[target.id] = "psycopg.raw_handle" if self.is_raw(value) else self.resolve(value)

    def embed(self, node):
        visited = set()
        pending = [*node.args, *(item.value for item in node.keywords)]
        while pending:
            argument = pending.pop()
            for item in ast.walk(argument):
                if isinstance(item, ast.Name) and item.id in self.values and item.id not in visited:
                    visited.add(item.id)
                    pending.append(self.values[item.id])
                if not isinstance(item, ast.Constant) or not isinstance(item.value, str):
                    continue
                try:
                    from .python_scan import Scanner
                    child = Scanner(self.path, self.apis)
                    child.functions = [*self.functions, "<embedded>"]
                    child.visit(ast.parse(item.value))
                except (SyntaxError, RecursionError):
                    continue
                if child.findings:
                    self.add(node, "embedded-database")
                self.findings.extend(Finding(self.path, node.lineno, f.function, f.rule, f.fingerprint) for f in child.findings)

    def raw_factory(self, name):
        plain = name.removesuffix("()")
        module, _, symbol = plain.rpartition(".")
        return forbidden(plain) or any(plain.startswith(item + ".") for item in COMPAT) or (
            plain.startswith("core.storage.") and symbol not in self.apis.get(module, []))
