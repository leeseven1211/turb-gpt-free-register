"""从SQL参数到执行点的标准库AST索引；代理名不能隐藏新增调用。"""
from __future__ import annotations

import ast
from collections import defaultdict
from pathlib import Path

EXECUTE = {'execute', 'executemany', 'executescript', 'exec_driver_sql'}


class ProxyIndex:
    def __init__(self, root: Path, *, excluded_checkouts: set[Path] | None = None):
        children = excluded_checkouts or set()
        self.proxies = {}
        self.methods = defaultdict(set)
        self.families = defaultdict(set)
        self.definitions = []
        self.mapped_parameters = {}
        self.expressions = {}
        for path in sorted((root / 'core/storage').rglob('*.py')):
            if path.is_symlink() or any(child in path.parents for child in children):
                continue
            try:
                tree = ast.parse(path.read_text(encoding='utf-8'))
            except (SyntaxError, OSError, UnicodeError):
                continue
            module = path.relative_to(root).with_suffix('').as_posix().replace('/', '.')
            imports = imports_for(tree, module)
            from .sql_expressions import Expressions
            parents = {child: owner for owner in ast.walk(tree) for child in ast.iter_child_nodes(owner)}
            self.expressions[module] = Expressions(tree, parents, root, module=module)
            for owner in [tree, *(node for node in ast.walk(tree) if isinstance(node, ast.ClassDef))]:
                if isinstance(owner, ast.ClassDef):
                    identity = module + '.' + owner.name
                    self.families[identity].add(identity)
                    for base in owner.bases:
                        name = qualified(base, imports)
                        name = name if '.' in name else module + '.' + name
                        self.families[identity].add(name)
                        self.families[name].add(identity)
                for node in owner.body:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        method = isinstance(owner, ast.ClassDef)
                        self.definitions.append((module, node, imports, module + "." + owner.name if method else ""))
        for identity in self.families:
            related = set(self.families[identity])
            while set().union(*(self.families.get(name, set()) for name in related)) - related:
                related.update(set().union(*(self.families.get(name, set()) for name in related)))
            self.families[identity] = related
        # 单调固定点，经过多层转发的SQL/片段参数继续追到最终执行点。
        for _ in range(len(self.definitions) + 1):
            changed = False
            for module, node, imports, owner in self.definitions:
                parameters = [arg.arg for arg in (*node.args.posonlyargs, *node.args.args)]
                if owner:
                    parameters = parameters[1:]
                tainted = self._inputs(node, module, imports, owner)
                indices = {index for index, name in enumerate(parameters) if name in tainted}
                key = (owner or module) + '.' + node.name
                previous = self.proxies.get(key, set())
                if not indices.issubset(previous):
                    self.proxies[key] = previous | indices
                    if owner:
                        self.methods[(owner, node.name)].update(indices)
                    changed = True
            if not changed:
                break

    def prove_parameters(self):
        observations = defaultdict(list)
        for module, expressions in self.expressions.items():
            expressions.proxies = self
            for call in (node for node in ast.walk(expressions.tree) if isinstance(node, ast.Call)):
                name = qualified(call.func, expressions.imports)
                if "." not in name:
                    name = module + "." + name
                if name in self.proxies:
                    observations[name].append((expressions, call))
        for _ in range(len(observations) + 1):
            changed = False
            for module, function, imports, owner in self.definitions:
                key = (owner or module) + "." + function.name
                callers = observations.get(key, [])
                if not callers:
                    continue
                parameters = [arg.arg for arg in (*function.args.posonlyargs, *function.args.args)]
                if owner:
                    parameters = parameters[1:]
                proven = self.mapped_parameters.setdefault(key, set())
                for index in self.proxies.get(key, set()):
                    if index < len(parameters) and parameters[index] not in proven and all(
                            index < len(call.args) and expressions.mapped(call.args[index])
                            for expressions, call in callers):
                        proven.add(parameters[index])
                        changed = True
            if not changed:
                break

    def parameter_proven(self, node, module, parents):
        function = owner = None
        while node in parents:
            node = parents[node]
            if function is None and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                function = node
            elif isinstance(node, ast.ClassDef):
                owner = node.name
                break
        if function is None:
            return set()
        key = ".".join([module, *([owner] if owner else []), function.name])
        return self.mapped_parameters.get(key, set())

    def arguments(self, target, module, imports, owner=""):
        if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id in {'self', 'cls'}:
            return set().union(*(self.methods.get((name, target.attr), set())
                                 for name in self.families.get(owner, {owner})))
        name = qualified(target, imports)
        if '.' not in name:
            name = module + '.' + name
        return self.proxies.get(name, set())

    def _inputs(self, function, module, imports, owner):
        assignments = defaultdict(list)
        for node in ast.walk(function):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        assignments[target.id].append(node.value)
        names = set()
        for call in (node for node in ast.walk(function) if isinstance(node, ast.Call)):
            indices = self.arguments(call.func, module, imports, owner)
            if isinstance(call.func, ast.Attribute) and call.func.attr in EXECUTE:
                target = qualified(call.func, imports)
                indices = indices | {1 if target.startswith('core.storage.orm.') else 0}
            for index in indices:
                if index < len(call.args) and not self.expressions[module].mapped(call.args[index]):
                    names.update(_references(call.args[index]))
        visited = set()
        while names - visited:
            current = names - visited
            visited.update(current)
            for name in current:
                for value in assignments.get(name, []):
                    names.update(_references(value))
        return names


def imports_for(tree, module):
    imports = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            base = node.module or ''
            if node.level:
                package = module.split('.')[:-node.level]
                base = '.'.join([*package, *([base] if base else [])])
            for alias in node.names:
                imports[alias.asname or alias.name] = base + '.' + alias.name
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imports[alias.asname or alias.name.split('.')[0]] = alias.name if alias.asname else alias.name.split('.')[0]
    return imports


def qualified(node, imports):
    if isinstance(node, ast.Name):
        return imports.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        return qualified(node.value, imports) + '.' + node.attr
    return ''


def _references(node):
    # 代理仅传播SQL对象本身或字符串拼接；领域值传给查询构造函数并不是SQL参数。
    if isinstance(node, ast.Name):
        return {node.id}
    if isinstance(node, (ast.BinOp, ast.JoinedStr, ast.FormattedValue, ast.IfExp)):
        return set().union(*(_references(child) for child in ast.iter_child_nodes(node)))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        if node.func.attr in {'format', 'join', 'execution_options'}:
            return _references(node.func.value)
    return set()
