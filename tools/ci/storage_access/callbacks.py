"""从已登记消费者的实际调用点证明回调收到有限工作单元。"""
from __future__ import annotations

import ast
from functools import lru_cache

from .catalog_flow import finite_type
from .contracts import forbidden
from .symbols import canonical, declarations, relative_module


@lru_cache(maxsize=4096)
def scope_kind(root, full, public, trail=()):
    if full in trail or len(trail) > 12:
        return 'unknown'
    target, function = canonical(root, full)
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return 'unknown'
    module = target.rpartition('.')[0]
    bindings = dict(declarations(root, module))
    values, results = {}, []

    def reference(expression):
        if isinstance(expression, ast.Name):
            binding = bindings.get(expression.id)
            return binding if isinstance(binding, str) else module + '.' + expression.id
        if isinstance(expression, ast.Attribute):
            return reference(expression.value) + '.' + expression.attr
        return ''

    def kind(value):
        if isinstance(value, ast.Name):
            return values.get(value.id, 'unknown')
        if isinstance(value, (ast.Constant, ast.List, ast.Tuple, ast.Dict, ast.Set)):
            return 'value'
        if isinstance(value, ast.Call):
            full = reference(value.func)
            if finite_type(root, full):
                return 'unit'
            if forbidden(full):
                return 'raw'
            return scope_kind(root, full, public, (*trail, target))
        return 'unknown'

    def walk(nodes):
        for node in nodes:
            if isinstance(node, ast.ImportFrom):
                origin = relative_module(node.module or '', node.level, module.rpartition('.')[0])
                bindings.update({alias.asname or alias.name: origin + '.' + alias.name for alias in node.names})
            elif isinstance(node, ast.Assign):
                for destination in node.targets:
                    if isinstance(destination, ast.Name):
                        values[destination.id] = kind(node.value)
            elif isinstance(node, (ast.With, ast.AsyncWith)):
                for context in node.items:
                    if isinstance(context.optional_vars, ast.Name):
                        values[context.optional_vars.id] = kind(context.context_expr)
            elif isinstance(node, ast.Return) and node.value is not None:
                results.append(kind(node.value))
            elif isinstance(node, ast.Expr) and isinstance(node.value, (ast.Yield, ast.YieldFrom)):
                results.append(kind(node.value.value))
            for field in ('body', 'orelse', 'finalbody'):
                if not isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                    walk(getattr(node, field, []))
    walk(function.body)
    return results[0] if results and all(value == results[0] for value in results) else 'unknown'


@lru_cache(maxsize=4096)
def callback_contract(root, full, callback, public, trail=()):
    if full in trail or len(trail) > 8:
        return {}
    target, function = canonical(root, full)
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return {}
    module = target.rpartition('.')[0]
    bindings = dict(declarations(root, module))
    kinds, invocations = {}, []
    for node in ast.walk(function):
        if isinstance(node, ast.ImportFrom):
            origin = relative_module(node.module or '', node.level, module.rpartition('.')[0])
            bindings.update({alias.asname or alias.name: origin + '.' + alias.name for alias in node.names})

    def reference(expression):
        if isinstance(expression, ast.Name):
            value = bindings.get(expression.id)
            return value if isinstance(value, str) else module + '.' + expression.id
        if isinstance(expression, ast.Attribute):
            return reference(expression.value) + '.' + expression.attr
        return ''

    def kind(expression):
        if isinstance(expression, ast.Name):
            return kinds.get(expression.id, 'unknown')
        if isinstance(expression, ast.Call):
            called = reference(expression.func)
            return 'unit' if finite_type(root, called) else scope_kind(root, called, public)
        return 'unknown'

    for node in ast.walk(function):
        if isinstance(node, ast.Assign):
            for destination in node.targets:
                if isinstance(destination, ast.Name):
                    candidate = kind(node.value)
                    previous = kinds.get(destination.id)
                    kinds[destination.id] = candidate if previous in {None, candidate} else 'unknown'
        elif isinstance(node, ast.withitem) and isinstance(node.optional_vars, ast.Name):
            candidate = kind(node.context_expr)
            previous = kinds.get(node.optional_vars.id)
            kinds[node.optional_vars.id] = candidate if previous in {None, candidate} else 'unknown'
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == callback:
                invocations.append({**{index: kind(value) for index, value in enumerate(node.args)},
                                    **{value.arg: kind(value.value) for value in node.keywords if value.arg}})
                continue
            callee = reference(node.func)
            _, definition = canonical(root, callee)
            if not isinstance(definition, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            pairs = [(parameter.arg, value) for parameter, value in zip([*definition.args.posonlyargs, *definition.args.args], node.args)]
            pairs.extend((value.arg, value.value) for value in node.keywords if value.arg)
            for parameter, actual in pairs:
                if isinstance(actual, ast.Name) and actual.id == callback:
                    forwarded = callback_contract(root, callee, parameter, public, (*trail, full))
                    if forwarded:
                        invocations.append(forwarded)
    keys = set.union(set(), *(set(value) for value in invocations)) if invocations else set()
    return {key: 'unit' for key in keys if all(value.get(key) == 'unit' for value in invocations)}


def bound_callbacks(scanner, function):
    result, aliases = {}, {}
    for node in ast.walk(function):
        if isinstance(node, ast.ImportFrom):
            module = scanner.absolute_module(node)
            aliases.update({alias.asname or alias.name: module + '.' + alias.name for alias in node.names})
    def reference(node):
        if isinstance(node, ast.Name) and node.id in aliases:
            return aliases[node.id]
        if isinstance(node, ast.Attribute):
            return reference(node.value) + '.' + node.attr
        return scanner.resolve(node)
    for call in ast.walk(function):
        if not isinstance(call, ast.Call):
            continue
        consumer = reference(call.func)
        if not scanner.public.public(consumer):
            continue
        _, definition = canonical(scanner.root, consumer)
        if not isinstance(definition, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        pairs = [(parameter.arg, value) for parameter, value in zip([*definition.args.posonlyargs, *definition.args.args], call.args)]
        pairs.extend((keyword.arg, keyword.value) for keyword in call.keywords if keyword.arg)
        for parameter, actual in pairs:
            if isinstance(actual, ast.Name):
                contract = callback_contract(scanner.root, consumer, parameter, scanner.public)
                if contract:
                    result[actual.id] = contract
    return result
