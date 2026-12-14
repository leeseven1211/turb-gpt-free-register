"""识别具有来源证明的 ORM 表达式，文本包装始终保留专用登记。"""
from __future__ import annotations

import ast

from .sql_proxies import imports_for

BUILDERS = {"select", "update", "insert", "delete", "union", "union_all"}
TEXT = {"text", "literal_column"}
ORM_SINKS = {"execute", "one", "all_rows", "rows", "first", "required", "execute_rows", "_read_one"}


class Expressions:
    def __init__(self, tree, parents, root=None, *, module="", proxies=None):
        self.module = module
        self.proxies = proxies
        self.tree = tree
        self.root = root
        self.resolving = set()
        self.bindings = {}
        self.parents = parents
        self.imports = imports_for(tree, module)
        self.assignments = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.For) and isinstance(node.target, ast.Name):
                self.assignments.setdefault((self.scope(node), node.target.id), []).append(node.iter)
            if isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    if isinstance(target, (ast.Tuple, ast.List)):
                        for index, child in enumerate(target.elts):
                            if isinstance(child, ast.Name):
                                value = ast.Subscript(value=node.value, slice=ast.Constant(value=index), ctx=ast.Load())
                                self.parents[value] = node
                                self.assignments.setdefault((self.scope(node), child.id), []).append(value)
                    if isinstance(target, ast.Name):
                        self.assignments.setdefault((self.scope(node), target.id), []).append(node.value)

    def scope(self, node):
        while node in self.parents:
            node = self.parents[node]
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                return node
        return None

    def qualified(self, node, seen=frozenset()):
        if isinstance(node, ast.Name):
            if node.id in seen:
                return ""
            values = self.values(node)
            if not values:
                values = self.assignments.get((None, node.id), [])
            if values:
                names = {self.qualified(value, seen | {node.id}) for value in values
                         if isinstance(value, (ast.Name, ast.Attribute, ast.Call))}
                return names.pop() if len(names) == 1 and len(values) == 1 else ""
            return self.imports.get(node.id, node.id)
        if isinstance(node, ast.Attribute):
            return self.qualified(node.value, seen) + "." + node.attr
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr"
                and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant)
                and isinstance(node.args[1].value, str)):
            return self.qualified(node.args[0], seen) + "." + node.args[1].value
        return ""

    def text_kind(self, node):
        name = self.qualified(node.func)
        if name.startswith("sqlalchemy.") and name.rsplit(".", 1)[-1] in TEXT:
            return "orm-text"
        return ""

    def values(self, node):
        return self.assignments.get((self.scope(node), node.id), [])

    def class_scope(self, node):
        while node in self.parents:
            node = self.parents[node]
            if isinstance(node, ast.ClassDef):
                return self.module + "." + node.name
        return ""

    def execution(self, node, methods, seen=frozenset()):
        target = node.func
        name = self.qualified(target)
        if self.proxies and self.proxies.arguments(target, self.module, self.imports, self.class_scope(node)):
            return True
        if (name.startswith("core.storage.orm.") and name.rsplit(".", 1)[-1] in ORM_SINKS
                or name == "core.storage.orm.runtime_access.change"):
            return True
        if (isinstance(target, ast.Call) and isinstance(target.func, ast.Name) and target.func.id == "getattr"
                and len(target.args) >= 2 and isinstance(target.args[1], ast.Constant)
                and target.args[1].value in methods):
            return True
        if isinstance(target, ast.Attribute) and target.attr in methods:
            return target.attr not in {"scalar", "scalars"} or bool(node.args or node.keywords)
        if isinstance(target, ast.Name) and target.id not in seen:
            for value in self.values(target):
                if self.qualified(value).rsplit(".", 1)[-1] in methods:
                    return True
                if isinstance(value, ast.Name):
                    synthetic = ast.Call(func=value, args=[], keywords=[])
                    self.parents[synthetic] = self.scope(target)
                    if self.execution(synthetic, methods, seen | {target.id}):
                        return True
        return False

    def mapped(self, node, seen=frozenset()):
        if node is None:
            return False
        if isinstance(node, ast.Name):
            if node.id in seen:
                return False
            values = self.values(node)
            if not values and node.id in self.bindings:
                return self.bindings[node.id]
            if not values and self.proxies and node.id in self.proxies.parameter_proven(node, self.module, self.parents):
                return True
            initial = [value for value in values if not any(isinstance(child, ast.Name) and child.id == node.id
                       for child in ast.walk(value))]
            updates = [value for value in values if value not in initial]
            return (bool(initial) and all(self.mapped(value, seen | {node.id}) for value in initial)
                    and all(self.chain(value, node.id) for value in updates))
        if isinstance(node, (ast.Tuple, ast.List)):
            return bool(node.elts) and all(self.mapped(value, seen) for value in node.elts)
        if isinstance(node, ast.Subscript):
            if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, int):
                return self.element(node.value, node.slice.value, seen)
            return self.mapped(node.value, seen)
        if isinstance(node, ast.IfExp):
            return self.mapped(node.body, seen) and self.mapped(node.orelse, seen)
        if isinstance(node, ast.Call):
            name = self.qualified(node.func)
            if name.startswith("sqlalchemy.") and name.rsplit(".", 1)[-1] in BUILDERS:
                return True
            if isinstance(node.func, ast.Attribute) and self.mapped(node.func.value, seen):
                return True
            return self.helper(name, node.args)
        return False

    def element(self, node, index, seen):
        if isinstance(node, ast.Name):
            if node.id in seen:
                return False
            values = self.values(node)
            return bool(values) and all(self.element(value, index, seen | {node.id}) for value in values)
        if isinstance(node, (ast.Tuple, ast.List)):
            return -len(node.elts) <= index < len(node.elts) and self.mapped(node.elts[index], seen)
        if isinstance(node, ast.Call):
            return self.helper(self.qualified(node.func), node.args, projection=index)
        return False

    def chain(self, node, name):
        if isinstance(node, ast.Name):
            return node.id == name
        return isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and self.chain(node.func.value, name)

    def helper(self, name, arguments=(), *, projection=None):
        if name in self.resolving:
            return False
        tree, symbol = self.tree, name
        expressions = Expressions(tree, self.parents, self.root, module=self.module, proxies=self.proxies)
        if "." in name:
            if self.root is None or not name.startswith("core.storage."):
                return False
            module, symbol = name.rsplit(".", 1)
            file = self.root / (module.replace(".", "/") + ".py")
            if not file.is_file():
                return False
            tree = ast.parse(file.read_text(encoding="utf-8"))
            parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
            expressions = Expressions(tree, parents, self.root, module=module, proxies=self.proxies)
        definition = next((node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                           and node.name == symbol), None)
        if definition is None:
            imported = expressions.imports.get(symbol, "")
            if imported.startswith("sqlalchemy.") and imported.rsplit(".", 1)[-1] in BUILDERS:
                return True
            if imported.startswith("core.storage.") and imported != name:
                expressions.resolving = self.resolving | {name}
                return expressions.helper(imported)
            return False
        expressions.resolving = self.resolving | {name}
        parameters = [arg.arg for arg in (*definition.args.posonlyargs, *definition.args.args)]
        expressions.bindings = {parameter: self.mapped(value) for parameter, value in zip(parameters, arguments)}
        returns = [node.value for node in ast.walk(definition) if isinstance(node, ast.Return)]
        if projection is not None:
            return bool(returns) and all(expressions.element(value, projection, frozenset()) for value in returns)
        return bool(returns) and all(expressions.mapped(value) for value in returns)

    def mapped_execution(self, node):
        # core.storage.orm.* 的有限执行适配器以 cur 为首参、映射表达式为次参。
        name = self.qualified(node.func)
        index = 1 if name.startswith("core.storage.orm.") else 0
        if self.proxies:
            indices = self.proxies.arguments(node.func, self.module, self.imports, self.class_scope(node))
            if indices:
                return all(position < len(node.args) and self.mapped(node.args[position]) for position in indices)
        if len(node.args) > index:
            statement = node.args[index]
        else:
            statement = next((keyword.value for keyword in node.keywords if keyword.arg == "statement"), None)
            if statement is None:
                return False
        return self.mapped(statement)
