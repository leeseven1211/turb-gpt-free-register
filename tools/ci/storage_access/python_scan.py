"""存储归属AST检查；证据保留在类型与符号来源，不依赖历史命中。"""
from __future__ import annotations

import ast
from pathlib import Path
import re

from .contracts import COMPAT, DRIVERS, GENERIC, RAW_METHODS, RAW_NAMES, SQL_NAMES, forbidden
from .flow import Flow
from .observations import driver_observation, finite_observation
from .callbacks import bound_callbacks
from .test_effects import call_is_offline
from .effects import pure_storage_symbol
from .choices import function_choices
from .catalog_flow import finite_annotations, finite_member, finite_parameter, unit_adapter
from .model import Finding, fingerprint
from .offline import MOCKS, deferred_patches, mutation_target, offline_class, patch_target
from .symbols import COMPAT_TARGETS, PublicSymbols, canonical, returned_module

SQL = re.compile(r"^\s*SELECT\s+(?:[0-9]|true\b|false\b|current_)|\b(?:SELECT\s+.+?\s+FROM|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM|CREATE\s+(?:TABLE|INDEX|SCHEMA)|ALTER\s+TABLE|DROP\s+(?:TABLE|SCHEMA)|pg_advisory_\w+|SAVEPOINT\s+\w+|ROLLBACK\s+TO)\b|\b[A-Za-z_]\w*\s+(?:=|<>|>=|<=|LIKE|ILIKE)\s*%s", re.I | re.S)


class Scanner(Flow, ast.NodeVisitor):
    def __init__(self, path: str, apis: dict, root=None, public=None):
        self.path, self.apis = path, apis
        self.root = Path.cwd() if root is None else root
        self.public = PublicSymbols(self.root, apis) if public is None else public
        self.testing = path.startswith("tests/")
        self.aliases, self.values, self.kinds = {}, {}, {}
        self.functions, self.parents, self.findings = [], [], []
        self.patched, self.seen = set(), set()
        self.deferred = {}
        self.callback_bindings = {}
        self.kind_cache, self.resolve_cache = {}, {}

    def visit(self, node):
        if isinstance(node, ast.stmt):
            self.kind_cache.clear()
            self.resolve_cache.clear()
        self.parents.append(node)
        try:
            return super().visit(node)
        finally:
            self.parents.pop()

    def add(self, node, rule):
        owner = next((item for item in reversed(self.parents) if isinstance(item, ast.stmt)), node)
        key = (id(owner), rule)
        if key not in self.seen:
            self.findings.append(Finding(self.path, node.lineno, ".".join(self.functions) or "<module>", rule, fingerprint(owner)))
            self.seen.add(key)

    def resolve(self, node):
        key = id(node)
        if key not in self.resolve_cache:
            self.resolve_cache[key] = self._resolve(node)
        return self.resolve_cache[key]

    def _resolve(self, node):
        if isinstance(node, ast.Name):
            return self.aliases.get(node.id, node.id)
        if isinstance(node, ast.Attribute):
            return self.resolve(node.value) + "." + node.attr
        if isinstance(node, ast.Call):
            name = self.resolve(node.func)
            if name in {"getattr", "builtins.getattr"} and len(node.args) > 1:
                if isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
                    return self.resolve(node.args[0]) + "." + node.args[1].value
                base = self.resolve(node.args[0])
                if self.database(base):
                    module = self.path.removesuffix(".py").replace("/", ".")
                    selector = node.args[1]
                    environment = function_choices(self.root, module).get(self.functions[-1] if self.functions else "", {})
                    choices = environment.get(selector.id, set()) if isinstance(selector, ast.Name) else set()
                    if choices and all(self.public.public(base + "." + choice) for choice in choices):
                        return "__public_choice__"
                    self.add(node, "dynamic-db-access")
            if name in {"__import__", "importlib.import_module"} and node.args:
                if isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    return node.args[0].value
                return "__dynamic_module__"
            module = self.path.removesuffix(".py").replace("/", ".")
            module_result = returned_module(self.root, module + "." + name if "." not in name else name)
            return module_result or name + "()"
        return ""

    def database(self, name):
        return name.startswith(("core.storage.", *COMPAT)) or forbidden(name.replace("()", ""))

    def check_symbol(self, node, name, *, call=False):
        if "()" in name:
            return
        startup = self.path == "tools/test_isolated.py" and name == "tests.storage_support.isolated_probe.probe_database"
        if not self.testing and not startup and (name.startswith("tests.storage_support") or name == "tools.test_isolated._probe_database"):
            self.add(node, "test-storage-in-production")
        if self.database(name) and name.split(".")[-1] in GENERIC and call:
            self.add(node, "generic-table-access")
        module = self.path.removesuffix(".py").replace("/", ".")
        if name == COMPAT_TARGETS.get(module) and isinstance(node, ast.ImportFrom):
            probe, _ = canonical(self.root, module + ".__gate_probe__")
            if probe == name + ".__gate_probe__":
                return
        if self.testing and pure_storage_symbol(self.root, name):
            return
        if self.public.public(name) or self.public.package(name):
            return
        if forbidden(name):
            if call or not self.testing:
                self.add(node, "database-internal")
        elif name.startswith("core.storage."):
            if call or not self.testing:
                self.add(node, "storage-private-api")
        elif any(name.startswith(item + ".") for item in COMPAT):
            self.add(node, "compatibility-api")

    def visit_Import(self, node):
        for alias in node.names:
            self.aliases[alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
            self.check_symbol(node, alias.name)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            name = self.absolute_module(node) + "." + alias.name
            self.aliases[alias.asname or alias.name] = name
            self.check_symbol(node, name)
            if alias.name == "*" and self.database(self.absolute_module(node)):
                self.add(node, "dynamic-db-access")

    def visit_ClassDef(self, node):
        self.functions.append(node.name)
        saved_self = self.kinds.get("self")
        module = self.path.removesuffix(".py").replace("/", ".")
        if self.testing and offline_class(self.root, module + "." + node.name):
            self.kinds["self"] = "offline"
        # setUp等方法建立的离线替身必须对同类测试方法可见。
        if self.testing:
            for item in ast.walk(node):
                if isinstance(item, ast.Assign):
                    for target in item.targets:
                        if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self":
                            self.assigned(target, item.value)
        self.generic_visit(node)
        if saved_self is None:
            self.kinds.pop("self", None)
        else:
            self.kinds["self"] = saved_self
        self.functions.pop()

    def visit_FunctionDef(self, node):
        self.functions.append(node.name)
        saved = (self.aliases.copy(), self.values.copy(), self.kinds.copy(), self.patched.copy())
        saved_deferred = self.deferred
        saved_bindings = self.callback_bindings
        bound = self.callback_bindings.get(node.name, {})
        self.callback_bindings = bound_callbacks(self, node)
        self.patched.update(self.deferred.get(node.name, set()))
        self.deferred = deferred_patches(self, node) if self.testing else {}
        positional = [*node.args.posonlyargs, *node.args.args]
        defaults = [None] * (len(positional) - len(node.args.defaults)) + list(node.args.defaults)
        module = self.path.removesuffix(".py").replace("/", ".")
        typed = finite_annotations(self.root, module, node)
        absent = {arg.arg for arg, default in [*zip(positional, defaults), *zip(node.args.kwonlyargs, node.args.kw_defaults)] if isinstance(default, ast.Constant) and default.value is None}
        for position, argument in enumerate((*positional, *node.args.kwonlyargs)):
            self.aliases.pop(argument.arg, None)
            if argument.arg != "self":
                self.kinds.pop(argument.arg, None)
            if argument.arg in absent:
                self.kinds[argument.arg] = "value"
            if argument.arg in typed or bound.get(argument.arg) == "unit" or bound.get(position) == "unit":
                self.kinds[argument.arg] = "unit"
            module = self.path.removesuffix(".py").replace("/", ".")
            if not self.testing and argument.arg in RAW_NAMES and finite_parameter(self.root, module + "." + node.name, argument.arg, self.public):
                self.kinds[argument.arg] = "unit"
            if argument.arg in RAW_NAMES:
                for call in ast.walk(node):
                    if isinstance(call, ast.Call) and self.public.public(self.resolve(call.func)) and unit_adapter(self.root, self.resolve(call.func)) and any(isinstance(value, ast.Name) and value.id == argument.arg for value in call.args):
                        self.kinds[argument.arg] = "unit"
            if argument.annotation and any(isinstance(item, ast.Name) and item.id in {"dict", "list", "str", "int", "bool"} for item in ast.walk(argument.annotation)):
                self.kinds[argument.arg] = "value"
            if argument.arg in SQL_NAMES and not self.testing:
                self.add(argument, "sql-capability")
        for decorator in node.decorator_list:
            target = patch_target(self, decorator) if self.testing else None
            if target:
                self.patched.add(target)
        self.generic_visit(node)
        self.aliases, self.values, self.kinds, self.patched = saved
        self.deferred = saved_deferred
        self.callback_bindings = saved_bindings
        self.functions.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node):
        body = ast.copy_location(ast.Return(value=node.body), node.body)
        synthetic = ast.copy_location(ast.FunctionDef(name="<lambda>", args=node.args, body=[body], decorator_list=[]), node)
        self.visit_FunctionDef(synthetic)


    def visit_With(self, node):
        saved = (self.aliases.copy(), self.kinds.copy(), self.patched.copy())
        for item in node.items:
            target = patch_target(self, item.context_expr) if self.testing else None
            if target:
                self.patched.add(target)
            if isinstance(item.optional_vars, ast.Name):
                kind = "mock" if target else self.kind(item.context_expr)
                self.kinds[item.optional_vars.id] = kind
                if kind == "raw":
                    self.aliases[item.optional_vars.id] = "psycopg.raw_handle"
                elif kind == "unit":
                    self.aliases[item.optional_vars.id] = self.resolve(item.context_expr)
        self.generic_visit(node)
        self.aliases, self.kinds, self.patched = saved

    visit_AsyncWith = visit_With

    def visit_Assign(self, node):
        for target in node.targets:
            self.assigned(target, node.value)
            if isinstance(target, ast.Name) and target.id in SQL_NAMES and not self.testing:
                self.add(node, "sql-capability")
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if node.value:
            self.assigned(node.target, node.value)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        name = self.resolve(node)
        kind = self.kind(node.value)
        if kind not in {"mock", "offline"}:
            self.check_symbol(node, name)
            if node.attr in RAW_METHODS and (kind == "raw" or kind == "unknown" and isinstance(node.value, ast.Name) and node.value.id in RAW_NAMES):
                self.add(node, "raw-db-handle")
            if kind == "unit" and (node.attr.startswith("_") or node.attr in RAW_METHODS | {"connection", "raw", "session"}):
                base = self.resolve(node.value).removesuffix("()")
                if node.attr.startswith("_") or not (finite_member(self.root, base, node.attr) or node.attr == "savepoint" and any(finite_member(self.root, cls, node.attr) for cls in self.public.unit_classes)):
                    self.add(node, "raw-db-handle")
        self.generic_visit(node)

    def visit_Call(self, node):
        if driver_observation(self, node):
            self.add(node, "raw-db-handle")
        name = self.resolve(node.func)
        if name in MOCKS and any(keyword.arg in {"side_effect", "wraps"} and self.database(self.resolve(keyword.value)) and not pure_storage_symbol(self.root, self.resolve(keyword.value).removesuffix("()")) for keyword in node.keywords):
            self.add(node, "raw-db-handle")
        receiver = self.kind(node.func.value) if isinstance(node.func, ast.Attribute) else "unknown"
        mocked = self.testing and isinstance(node.func, ast.Attribute) and name in self.patched
        patching = patch_target(self, node) if self.testing else None
        mutation = mutation_target(self, node) if self.testing else None
        if mutation:
            self.patched.add(mutation)
        assertion = self.testing and isinstance(node.func, ast.Attribute) and node.func.attr.startswith("assert")
        offline = receiver in {"mock", "offline"} or mocked or bool(patching) or bool(mutation) or assertion or call_is_offline(self, node, name)
        if not offline:
            self.check_symbol(node, name, call=True)
            for keyword in node.keywords:
                if keyword.arg in SQL_NAMES or keyword.arg in {"where", "order_by", "columns", "table"} and self.database(name):
                    self.add(keyword.value, "sql-capability")
                if keyword.arg in RAW_NAMES and self.is_raw(keyword.value):
                    self.add(keyword.value, "raw-db-handle")
            conversion = self.public.public(name) and unit_adapter(self.root, name)
            if conversion:
                for value in node.args:
                    if isinstance(value, ast.Name) and self.kind(value) == "unknown":
                        self.kinds[value.id] = "unit"
            if name not in {"dict", "list", "str", "int", "bool", "isinstance", "getattr", "hasattr", "len", "type", "repr"} and any(self.kind(value) == "raw" or self.database(name) and self.is_raw(value) for value in node.args):
                self.add(node, "raw-db-handle")
        if name in {"getattr", "builtins.getattr"} and node.args:
            self.check_symbol(node, self.resolve(node), call=True)
        if name in {"__import__", "importlib.import_module"}:
            self.check_symbol(node, self.resolve(node))
        if "__dynamic_module__" in name and name.split(".")[-1] in RAW_METHODS | {"connect", "Session", "Connection", "create_engine"}:
            self.add(node, "dynamic-db-access")
        from .processes import PROCESS_CALLS
        if name in PROCESS_CALLS or name.split(".")[-1] in {"run", "Popen", "check_output", "check_call", "exec", "eval", "run_python", "_remote_python"}:
            self.embed(node)
        self.generic_visit(node)

    def visit_Return(self, node):
        if node.value and self.is_raw(node.value) and not finite_observation(self, node.value):
            self.add(node, "raw-db-handle")
        self.generic_visit(node)

    def visit_JoinedStr(self, node):
        text = "".join(value.value if isinstance(value, ast.Constant) and isinstance(value.value, str) else "_identifier_" for value in node.values)
        if not self.testing and SQL.search(text):
            self.add(node, "sql-text")
        self.generic_visit(node)

    def visit_Constant(self, node):
        if not isinstance(node.value, str) or self.testing:
            return
        if re.search(r"(?:^|\n)\s*(?:import |from |def |class )", node.value):
            return
        if SQL.search(node.value):
            self.add(node, "sql-text")
