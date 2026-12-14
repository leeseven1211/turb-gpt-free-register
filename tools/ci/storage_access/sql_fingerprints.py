"""专用执行的函数与静态SQL依赖指纹，跨模块构造变化也需重审。"""
from __future__ import annotations

import ast
from pathlib import Path

from .model import fingerprint
from .sql_proxies import imports_for, qualified


def owner_fingerprint(scope, tree, root: Path | None, module: str, sources=None, executions=None):
    sources = {} if sources is None else sources
    dependencies = []
    visited = set()
    queue = [(module, tree, scope, True)]
    while queue:
        current, source, node, entry = queue.pop(0)
        key = (current, fingerprint(node))
        if key in visited:
            continue
        visited.add(key)
        dependencies.append(ast.Tuple(elts=[ast.Constant(value=current), node], ctx=ast.Load()))
        imports = imports_for(source, current)
        # 拥有函数全文固定；依赖闭包只跟执行实参及其赋值来源，不引入无关连接/实体类型。
        seeds = (executions if executions is not None else _execution_inputs(node)) if entry else [node]
        names, targets = _references(seeds, node, imports)
        for candidate in source.body:
            if candidate is not node and names.intersection(_names(candidate)):
                queue.append((current, source, candidate, False))
        if root is None:
            continue
        for target in sorted(targets):
            if not target.startswith('core.storage.'):
                continue
            package, _, symbol = target.rpartition('.')
            path = root / (package.replace('.', '/') + '.py')
            if not path.is_file():
                path = root / package.replace('.', '/') / '__init__.py'
            if not path.is_file():
                continue
            try:
                if path not in sources:
                    sources[path] = ast.parse(path.read_text(encoding='utf-8'))
                other = sources[path]
            except (OSError, UnicodeError, SyntaxError):
                continue
            for candidate in other.body:
                if symbol in _names(candidate) and not isinstance(candidate, ast.ClassDef):
                    queue.append((package, other, candidate, False))
    normalized = sorted(dependencies, key=lambda node: ast.dump(node, include_attributes=False))
    return fingerprint(ast.Module(body=normalized, type_ignores=[]))


def _execution_inputs(scope):
    values = []
    for call in (node for node in ast.walk(scope) if isinstance(node, ast.Call)):
        tail = ast.unparse(call.func).rsplit('.', 1)[-1]
        if tail in {'execute', 'executemany', 'executescript', 'exec_driver_sql', 'scalar', 'scalars',
                    'text', 'literal_column', 'run', '_one', '_all', '_rows', '_query', 'capture', 'delete'}:
            values.extend(call.args)
    return values


def _references(seeds, scope, imports):
    queue, names, targets, seen = list(seeds), set(), set(), set()
    assignments = {}
    for node in ast.walk(scope):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    assignments.setdefault(target.id, []).append(node.value)
    while queue:
        node = queue.pop()
        if id(node) in seen:
            continue
        seen.add(id(node))
        for child in ast.walk(node):
            if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load):
                names.add(child.id)
                targets.add(qualified(child, imports))
                queue.extend(assignments.get(child.id, []))
            elif isinstance(child, ast.Attribute):
                targets.add(qualified(child, imports))
    # 验证器可能只检查SQL参数而不返回新对象；它同样属于被执行文本的依赖。
    for call in (child for child in ast.walk(scope) if isinstance(child, ast.Call)):
        arguments = {child.id for argument in call.args for child in ast.walk(argument) if isinstance(child, ast.Name)}
        if names.intersection(arguments):
            targets.add(qualified(call.func, imports))
    return names, targets


def _names(node):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return {node.name}
    if isinstance(node, (ast.Assign, ast.AnnAssign)):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        return {target.id for target in targets if isinstance(target, ast.Name)}
    return set()
