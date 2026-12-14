"""按符号来源与离线证据传播类型，不以变量名决定连接身份。"""
from __future__ import annotations

import ast

from .contracts import RAW_NAMES, forbidden
from .model import Finding
from .effects import pure_storage_symbol
from .offline import MOCKS, PURE, offline_class
from .symbols import relative_module
from .results import result_kind


class Flow:
    def absolute_module(self, node):
        package = ".".join(self.path.removesuffix(".py").split("/")[:-1])
        return relative_module(node.module or "", node.level, package)

    def kind(self, node):
        key = id(node)
        if key not in self.kind_cache:
            self.kind_cache[key] = self._kind(node)
        return self.kind_cache[key]

    def _kind(self, node):
        name = self.resolve(node)
        if name in self.kinds:
            return self.kinds[name]
        if isinstance(node, ast.Name) and node.id in self.kinds:
            return self.kinds[node.id]
        if isinstance(node, (ast.Constant, ast.Dict, ast.List, ast.Set, ast.Tuple, ast.Compare, ast.BoolOp)):
            return "value"
        if isinstance(node, ast.Call):
            called = self.resolve(node.func)
            if isinstance(node.func, ast.Attribute):
                owner_kind = self.kind(node.func.value)
                if owner_kind in {"mock", "offline"}:
                    return owner_kind
                if owner_kind == "unit" and node.func.attr not in {"execute", "executemany", "cursor", "connection", "session", "raw", "_db", "_connection"}:
                    return "unit"
            if self.testing and called in MOCKS:
                return "mock"
            if called in PURE or self.testing and pure_storage_symbol(self.root, called):
                return "value"
            if self.testing and isinstance(node.func, ast.Attribute) and called in self.patched:
                return "mock"
            if called == "__public_choice__" or self.public.public(called):
                return "unit"
            if self.testing and called.startswith("tests.storage_support."):
                from .returns import raw_result
                return "raw" if raw_result(self.root, called) else "unit"
            module = self.path.removesuffix(".py").replace("/", ".")
            if self.testing and (offline_class(self.root, called) or isinstance(node.func, ast.Name) and offline_class(self.root, module + "." + node.func.id)):
                return "offline"
            local_reference = module + "." + called if isinstance(node.func, ast.Name) and "." not in called else called
            result = result_kind(self.root, local_reference, self.public)
            if result != "unknown":
                return result
            if forbidden(called) or called.startswith("core.storage."):
                return "raw"
        if self.testing and pure_storage_symbol(self.root, name):
            return "value"
        if isinstance(node, ast.Attribute) and self.kind(node.value) in {"offline", "mock"}:
            return self.kind(node.value)
        if forbidden(name.replace("()", "")):
            return "raw"
        return "unknown"

    def is_raw(self, node):
        kind = self.kind(node)
        if kind != "unknown":
            return kind == "raw"
        return isinstance(node, ast.Name) and node.id in RAW_NAMES - {"cursor", "cur"}

    def assigned(self, target, value):
        if isinstance(target, (ast.Tuple, ast.List)) and isinstance(value, (ast.Tuple, ast.List)) and len(target.elts) == len(value.elts):
            for destination, source in zip(target.elts, value.elts):
                self.assigned(destination, source)
            return
        if not isinstance(target, (ast.Name, ast.Attribute)):
            return
        key = target.id if isinstance(target, ast.Name) else self.resolve(target)
        self.kind_cache.clear()
        self.resolve_cache.clear()
        self.values[key] = value
        self.kinds[key] = "raw" if self.is_raw(value) else self.kind(value)
        if isinstance(target, ast.Name):
            self.aliases[target.id] = self.resolve(value)

    def embed(self, node):
        from .processes import database_process
        if database_process(self, node):
            self.add(node, "external-database")
        visited, pending = set(), [*node.args, *(item.value for item in node.keywords)]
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
                    child = Scanner(self.path, self.apis, root=self.root, public=self.public)
                    child.functions = [*self.functions, "<embedded>"]
                    child.visit(ast.parse(item.value))
                except (SyntaxError, RecursionError):
                    continue
                if child.findings:
                    self.add(node, "embedded-database")
                self.findings.extend(Finding(self.path, node.lineno, f.function, f.rule, f.fingerprint) for f in child.findings)
