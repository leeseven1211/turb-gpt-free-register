"""识别具有来源证明的 ORM 表达式，文本包装始终保留专用登记。"""
from __future__ import annotations

import ast

BUILDERS = {"select", "update", "insert", "delete", "union", "union_all"}
TEXT = {"text", "literal_column"}
ORM_SINKS = {"execute", "one", "all_rows", "rows", "first", "change", "required", "execute_rows", "_read_one"}


class Expressions:
    def __init__(self, tree, parents, root=None):
        self.tree = tree
        self.root = root
        self.resolving = set()
        self.parents = parents
        self.imports = {}
        self.assignments = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    self.imports[alias.asname or alias.name] = (node.module or "") + "." + alias.name
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    self.imports[alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
            elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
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
                         if isinstance(value, (ast.Name, ast.Attribute))}
                return names.pop() if len(names) == 1 and len(values) == 1 else ""
            return self.imports.get(node.id, node.id)
        if isinstance(node, ast.Attribute):
            return self.qualified(node.value, seen) + "." + node.attr
        return ""

    def text_kind(self, node):
        name = self.qualified(node.func)
        if name.startswith("sqlalchemy.") and name.rsplit(".", 1)[-1] in TEXT:
            return "orm-text"
        return ""

    def values(self, node):
        return self.assignments.get((self.scope(node), node.id), [])

    def execution(self, node, methods, seen=frozenset()):
        target = node.func
        name = self.qualified(target)
        if (name.startswith("core.storage.orm.") and name.rsplit(".", 1)[-1] in ORM_SINKS
                and name != "core.storage.orm.operation_commands.change"):
            return True
        if (isinstance(target, ast.Call) and isinstance(target.func, ast.Name) and target.func.id == "getattr"
                and len(target.args) >= 2 and isinstance(target.args[1], ast.Constant)
                and target.args[1].value in methods):
            return True
        if isinstance(target, ast.Attribute) and target.attr in methods:
            return target.attr not in {"scalar", "scalars"} or bool(node.args or node.keywords)
        if isinstance(target, ast.Name) and target.id not in seen:
            for value in self.values(target):
                if isinstance(value, ast.Attribute) and value.attr in methods:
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
            initial = [value for value in values if not any(isinstance(child, ast.Name) and child.id == node.id
                       for child in ast.walk(value))]
            updates = [value for value in values if value not in initial]
            return (bool(initial) and all(self.mapped(value, seen | {node.id}) for value in initial)
                    and all(self.chain(value, node.id) for value in updates))
        if isinstance(node, ast.IfExp):
            return self.mapped(node.body, seen) and self.mapped(node.orelse, seen)
        if isinstance(node, ast.Call):
            name = self.qualified(node.func)
            if name.startswith("sqlalchemy.") and name.rsplit(".", 1)[-1] in BUILDERS:
                return True
            if isinstance(node.func, ast.Attribute) and self.mapped(node.func.value, seen):
                return True
            return self.helper(name)
        return False

    def chain(self, node, name):
        if isinstance(node, ast.Name):
            return node.id == name
        return isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and self.chain(node.func.value, name)

    def helper(self, name):
        if name in self.resolving:
            return False
        tree, expressions, symbol = self.tree, self, name
        if "." in name:
            if self.root is None or not name.startswith("core.storage."):
                return False
            module, symbol = name.rsplit(".", 1)
            file = self.root / (module.replace(".", "/") + ".py")
            if not file.is_file():
                return False
            tree = ast.parse(file.read_text(encoding="utf-8"))
            parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
            expressions = Expressions(tree, parents, self.root)
        definition = next((node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                           and node.name == symbol), None)
        if definition is None:
            return False
        expressions.resolving = self.resolving | {name}
        returns = [node.value for node in ast.walk(definition) if isinstance(node, ast.Return)]
        return bool(returns) and all(expressions.mapped(value) for value in returns)

    def mapped_execution(self, node):
        # core.storage.orm.* 的有限执行适配器以 cur 为首参、映射表达式为次参。
        name = self.qualified(node.func)
        index = 1 if name.startswith("core.storage.orm.") else 0
        if len(node.args) > index:
            statement = node.args[index]
        else:
            statement = next((keyword.value for keyword in node.keywords if keyword.arg == "statement"), None)
            if statement is None:
                return False
        if any(self.text_kind(child) for child in ast.walk(statement) if isinstance(child, ast.Call)):
            return False
        return self.mapped(statement)
