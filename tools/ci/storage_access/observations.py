"""测试支撑返回的合成观察对象须证明无真实数据库能力。"""
from __future__ import annotations

import ast

from .offline import offline_class
from .symbols import canonical, declarations


def finite_observation(scanner, expression):
    if not scanner.testing or not isinstance(expression, ast.Call):
        return False
    full = scanner.resolve(expression.func)
    if not full.startswith('tests.storage_support.'):
        return False
    target, function = canonical(scanner.root, full)
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    module = target.rpartition('.')[0]
    bindings = declarations(scanner.root, module)
    values, returns = {}, []

    def reference(node):
        if isinstance(node, ast.Name):
            value = bindings.get(node.id)
            return value if isinstance(value, str) else module + '.' + node.id
        if isinstance(node, ast.Attribute):
            return reference(node.value) + '.' + node.attr
        return ''

    def kind(value):
        if isinstance(value, ast.Name):
            return values.get(value.id, False)
        if isinstance(value, ast.Call):
            called = reference(value.func)
            if scanner.public.public(called) or offline_class(scanner.root, called):
                return True
            _, definition = canonical(scanner.root, called)
            if called.startswith('core.storage.') and isinstance(definition, (ast.FunctionDef, ast.AsyncFunctionDef)):
                from .returns import raw_result
                return not raw_result(scanner.root, called)
            return False
        if isinstance(value, (ast.Tuple, ast.List)):
            return all(kind(item) for item in value.elts)
        if isinstance(value, ast.Dict):
            return all(kind(item) for item in value.values)
        return isinstance(value, ast.Constant)

    def walk(nodes):
        for node in nodes:
            if isinstance(node, ast.Assign):
                for destination in node.targets:
                    if isinstance(destination, ast.Name):
                        values[destination.id] = kind(node.value)
            if isinstance(node, ast.Return):
                returns.append(kind(node.value))
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                for field in ('body', 'orelse', 'finalbody'):
                    walk(getattr(node, field, []))
    walk(function.body)
    return bool(returns) and all(returns)


def driver_observation(scanner, call):
    from .contracts import DRIVERS
    from .symbols import assignment_reference
    name = scanner.resolve(call.func)
    if not scanner.testing or not name.startswith('tests.storage_support.'):
        return False
    target, function = canonical(scanner.root, name)
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    module = target.rpartition('.')[0]
    for value in ast.walk(function):
        if not isinstance(value, ast.Call):
            continue
        reference = assignment_reference(scanner.root, module, value.func)
        actual, model = canonical(scanner.root, reference)
        if not isinstance(model, ast.ClassDef):
            continue
        parent_module = actual.rpartition('.')[0]
        for base in model.bases:
            parent = assignment_reference(scanner.root, parent_module, base)
            if parent.split('.')[0] in DRIVERS:
                return True
    return False
