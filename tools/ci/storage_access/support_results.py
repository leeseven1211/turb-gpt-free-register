"""测试数据层上下文返回形状；成员来源逐项保留。"""
from __future__ import annotations

import ast

from .catalog_flow import wrapper_error
from .contracts import DRIVERS
from .symbols import assignment_reference, canonical, declarations


def definition(root, full):
    target, node = canonical(root, full)
    if node is None:
        owner, _, name = full.rpartition('.')
        _, model = canonical(root, owner)
        if isinstance(model, ast.ClassDef):
            node = next((item for item in model.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == name), None)
    return target, node


def finite_model(root, full, trail=()):
    if full in trail or not full.startswith('tests.storage_support.'):
        return False
    target, model = canonical(root, full)
    if not isinstance(model, ast.ClassDef) or wrapper_error(model):
        return False
    from .returns import raw_result
    module = target.rpartition('.')[0]
    for method in model.body:
        if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) or method.name.startswith('_'):
            continue
        for returned in ast.walk(method):
            if not isinstance(returned, (ast.Return, ast.Yield)) or not isinstance(returned.value, ast.Call):
                continue
            origin = assignment_reference(root, module, returned.value.func)
            if origin.split('.')[0] in DRIVERS or raw_result(root, origin):
                return False
    for base in model.bases:
        if isinstance(base, ast.Name) and base.id == 'object':
            continue
        parent = assignment_reference(root, target.rpartition('.')[0], base)
        if parent.split('.')[0] in DRIVERS or not finite_model(root, parent, (*trail, full)):
            return False
    return True


def finite_support_member(root, full, member):
    if member.startswith('_') or not finite_model(root, full):
        return False
    _, model = canonical(root, full)
    return any(isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == member for item in model.body)


def context_shape(root, full, trail=()):
    if not full.startswith('tests.') or full in trail or len(trail) > 8:
        return None
    target, function = definition(root, full)
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    module = target.rpartition('.')[0]
    if not (root / (module.replace('.', '/') + '.py')).is_file():
        module = module.rpartition('.')[0]
    bindings = declarations(root, module)
    values, outputs = {}, []

    def reference(value):
        if isinstance(value, ast.Name):
            origin = bindings.get(value.id)
            return origin if isinstance(origin, str) else module + '.' + value.id
        if isinstance(value, ast.Attribute):
            return reference(value.value) + '.' + value.attr
        return ''

    def shape(value):
        if value is None or isinstance(value, ast.Constant):
            return ('value', '')
        if isinstance(value, ast.Name):
            return values.get(value.id)
        if isinstance(value, (ast.Tuple, ast.List)):
            parts = tuple(shape(part) for part in value.elts)
            return parts if all(part is not None for part in parts) else None
        if isinstance(value, ast.Call):
            if isinstance(value.func, ast.Attribute):
                owner = shape(value.func.value)
                if owner and owner[0] == 'unit' and finite_support_member(root, owner[1], value.func.attr):
                    return ('value', '')
            called = reference(value.func)
            if finite_model(root, called):
                return ('unit', called)
            if called.startswith('tests.storage_support.'):
                return context_shape(root, called, (*trail, full))
        if isinstance(value, ast.Subscript) and isinstance(value.slice, ast.Constant) and shape(value.value) == ('value', ''):
            return ('value', '')
        return None

    def walk(nodes):
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
                for destination in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    if isinstance(destination, ast.Name):
                        values[destination.id] = shape(node.value)
            if isinstance(node, (ast.With, ast.AsyncWith)):
                for item in node.items:
                    if isinstance(item.optional_vars, ast.Name) and isinstance(item.context_expr, ast.Call):
                        values[item.optional_vars.id] = context_shape(root, reference(item.context_expr.func), (*trail, full))
            if isinstance(node, ast.Expr) and isinstance(node.value, (ast.Yield, ast.YieldFrom)):
                outputs.append(shape(node.value.value))
            for field in ('body', 'orelse', 'finalbody'):
                walk(getattr(node, field, []))
            if isinstance(node, ast.Try):
                for handler in node.handlers:
                    walk(handler.body)
    walk(function.body)
    return outputs[0] if outputs and outputs[0] is not None and all(value == outputs[0] for value in outputs) else None


def context_reference(scanner, expression):
    if not isinstance(expression, ast.Call):
        return ''
    called = scanner.resolve(expression.func)
    if called.startswith('self.'):
        model = next((parent for parent in reversed(scanner.parents) if isinstance(parent, ast.ClassDef)), None)
        if model:
            return scanner.path.removesuffix('.py').replace('/', '.') + '.' + model.name + called[4:]
    return called


def bind_context(scanner, item, patched):
    target = item.optional_vars
    if isinstance(target, ast.Name):
        kind = 'mock' if patched else scanner.kind(item.context_expr)
        scanner.kinds[target.id] = kind
        if kind == 'raw':
            scanner.aliases[target.id] = 'psycopg.raw_handle'
        elif kind == 'unit':
            scanner.aliases[target.id] = scanner.resolve(item.context_expr)
        return
    if not scanner.testing or not isinstance(target, (ast.Tuple, ast.List)):
        return
    shape = context_shape(scanner.root, context_reference(scanner, item.context_expr))
    if not shape or len(shape) != len(target.elts) or not isinstance(shape[0], tuple):
        return
    for destination, part in zip(target.elts, shape):
        if isinstance(destination, ast.Name) and len(part) == 2 and isinstance(part[0], str):
            scanner.kinds[destination.id] = part[0]
            scanner.aliases[destination.id] = part[1]


def context_protocol(scanner, expression, member):
    if not scanner.testing or member not in {'__enter__', '__exit__', '__aenter__', '__aexit__'}:
        return False
    base = scanner.resolve(expression).removesuffix('()')
    if not base.startswith('tests.storage_support.'):
        return False
    _, function = canonical(scanner.root, base)
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    from .returns import raw_result
    decorators = {assignment_reference(scanner.root, base.rpartition('.')[0], value) for value in function.decorator_list}
    return bool(decorators & {'contextlib.contextmanager', 'contextlib.asynccontextmanager'}) and not raw_result(scanner.root, base)
