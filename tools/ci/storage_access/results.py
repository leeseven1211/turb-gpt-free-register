"""明确返回值与上下文包装函数的来源推导。"""
from __future__ import annotations

import ast
from functools import lru_cache

from .contracts import forbidden
from .offline import PURE
from .symbols import canonical, declarations, relative_module


@lru_cache(maxsize=8192)
def result_kind(root, full, public, visiting=()):
    if full in visiting or len(visiting) > 16:
        return "unknown"
    target, function = canonical(root, full)
    if public.public(target):
        return "unit"
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return "unknown"
    if len(function.body) > 8:
        return "unknown"
    module = target.rpartition('.')[0]
    # 只证明上下文透传或单一返回包装，不展开任意业务算法的调用图。
    bodies = [node for node in function.body if not isinstance(node, (ast.Import, ast.ImportFrom)) and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str))]
    has_context = any(isinstance(node, (ast.With, ast.AsyncWith)) for node in function.body)
    if not has_context and not (len(bodies) == 1 and isinstance(bodies[0], ast.Return)):
        return 'unknown'
    bindings = dict(declarations(root, module))
    types, found = {}, []

    def reference(expression):
        if isinstance(expression, ast.Name):
            value = bindings.get(expression.id)
            return value if isinstance(value, str) else module + '.' + expression.id
        if isinstance(expression, ast.Attribute):
            return reference(expression.value) + '.' + expression.attr
        return ''

    def kind(value):
        if isinstance(value, ast.Name):
            return types.get(value.id, 'unknown')
        if isinstance(value, (ast.Dict, ast.List, ast.Set, ast.Tuple, ast.Constant, ast.Compare)):
            return 'value'
        if isinstance(value, ast.Call):
            called = reference(value.func)
            if public.public(called):
                return 'unit'
            if isinstance(value.func, ast.Name) and value.func.id in PURE:
                return 'value'
            if forbidden(called):
                return 'raw'
            return result_kind(root, called, public, (*visiting, full))
        return 'unknown'

    def walk(nodes):
        for node in nodes:
            if isinstance(node, ast.ImportFrom):
                origin = relative_module(node.module or '', node.level, module.rpartition('.')[0])
                bindings.update({alias.asname or alias.name: origin + '.' + alias.name for alias in node.names})
            elif isinstance(node, ast.Import):
                bindings.update({alias.asname or alias.name.split('.')[0]: alias.name if alias.asname else alias.name.split('.')[0] for alias in node.names})
            elif isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for destination in targets:
                    if isinstance(destination, ast.Name):
                        types[destination.id] = kind(node.value)
            elif isinstance(node, (ast.With, ast.AsyncWith)):
                for context in node.items:
                    if isinstance(context.optional_vars, ast.Name):
                        types[context.optional_vars.id] = kind(context.context_expr)
                walk(node.body)
            elif isinstance(node, ast.Return) and node.value is not None:
                found.append(kind(node.value))
            elif isinstance(node, ast.Expr) and isinstance(node.value, (ast.Yield, ast.YieldFrom)):
                found.append(kind(node.value.value))
            elif isinstance(node, (ast.If, ast.Try, ast.For, ast.While)):
                before = types.copy()
                branches = [node.body, node.orelse]
                if isinstance(node, ast.Try):
                    branches.extend(handler.body for handler in node.handlers)
                outcomes = []
                for branch in branches:
                    types.clear()
                    types.update(before)
                    walk(branch)
                    outcomes.append(types.copy())
                for name in set().union(*outcomes):
                    alternatives = {branch.get(name, 'unknown') for branch in outcomes}
                    types[name] = next(iter(alternatives)) if len(alternatives) == 1 else 'unknown'
                if isinstance(node, ast.Try):
                    walk(node.finalbody)
    walk(function.body)
    return found[0] if found and all(value == found[0] for value in found) else 'unknown'
