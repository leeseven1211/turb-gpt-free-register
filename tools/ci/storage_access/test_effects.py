"""仅测试调用可使用的源码效果证明，不提供路径豁免。"""
from __future__ import annotations

import ast
from functools import lru_cache

from .contracts import DRIVERS, RAW_METHODS
from .effects import exception_symbol
from .symbols import canonical, declarations, relative_module

PURE_CALLS = {"dict", "list", "tuple", "set", "frozenset", "str", "int", "bool", "float", "len", "repr",
              "type", "isinstance", "getattr", "hasattr", "min", "max", "any", "all", "sum", "zip", "sorted",
              "enumerate", "iter", "next", "round", "range", "object", "ValueError", "TypeError", "RuntimeError",
              "AssertionError", "TimeoutError", "LookupError", "KeyError", "IndexError", "OSError", "SystemExit",
              "PermissionError", "NotImplementedError", "ImportError", "Exception"}


@lru_cache(maxsize=8192)
def offline_effect(root, full, patched=(), actuals=(), trail=()):
    target, function = canonical(root, full)
    if target in trail:
        return True
    if len(trail) > 12:
        return False
    if exception_symbol(target):
        return True
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        module, _, method = full.rpartition('.')
        _, value = canonical(root, module)
        memory = isinstance(value, (ast.Dict, ast.Set, ast.List)) or isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id in {'dict', 'set', 'list'} and not value.args and not value.keywords
        return method == 'clear' and memory
    module = target.rpartition('.')[0]
    bindings = dict(declarations(root, module))
    parameters = [*function.args.posonlyargs, *function.args.args, *function.args.kwonlyargs]
    kinds = dict(actuals)
    known = {parameter.arg for parameter in parameters}
    unsafe = False

    def reference(expression):
        if isinstance(expression, ast.Name):
            value = bindings.get(expression.id)
            return value if isinstance(value, str) else module + '.' + expression.id
        if isinstance(expression, ast.Attribute):
            return reference(expression.value) + '.' + expression.attr
        return ''

    def mocked(reference):
        resolved = canonical(root, reference)[0]
        return reference in patched or any(canonical(root, patch)[0] == resolved for patch in patched)

    def value_kind(expression):
        if isinstance(expression, ast.Name):
            return kinds.get(expression.id, 'unknown')
        if isinstance(expression, ast.Attribute):
            return value_kind(expression.value)
        if isinstance(expression, ast.Call):
            called = reference(expression.func)
            if mocked(called):
                return 'mock'
            if isinstance(expression.func, ast.Attribute) and value_kind(expression.func.value) == 'mock':
                return 'mock'
        return 'unknown'

    def check_call(call):
        nonlocal unsafe
        if unsafe:
            return
        called = reference(call.func)
        if isinstance(call.func, ast.Name) and call.func.id in known:
            if kinds.get(call.func.id) != 'mock':
                unsafe = True
            return
        if mocked(called) or exception_symbol(called):
            return
        if isinstance(call.func, ast.Name) and call.func.id in PURE_CALLS:
            return
        if isinstance(call.func, ast.Attribute):
            receiver = call.func.value
            if value_kind(receiver) == 'mock':
                return
            if call.func.attr in RAW_METHODS | {'connect', '_connect', 'ConnectionPool', 'Session', 'create_engine', 'sessionmaker'}:
                if call.func.attr not in {'get', 'clear'}:
                    unsafe = True
                    return
        if called.split('.')[0] in DRIVERS and not exception_symbol(called):
            # sql.SQL/Identifier等仅构造离线表达式，模型/驱动会话构造不属于值。
            if called not in {'psycopg.sql.SQL', 'psycopg.sql.Identifier', 'psycopg.sql.Literal', 'psycopg.sql.Placeholder'}:
                unsafe = True
            return
        actual, callee = canonical(root, called)
        if isinstance(callee, (ast.FunctionDef, ast.AsyncFunctionDef)) and actual.startswith('core.storage.'):
            arguments = [*callee.args.posonlyargs, *callee.args.args]
            effects = [(parameter.arg, value_kind(value)) for parameter, value in zip(arguments, call.args)]
            effects.extend((keyword.arg, value_kind(keyword.value)) for keyword in call.keywords if keyword.arg)
            if not offline_effect(root, actual, patched, tuple(effects), (*trail, target)):
                unsafe = True
        elif isinstance(callee, ast.ClassDef):
            # 未建模构造器不能借离线测试执行初始化数据库写入。
            initializers = [member for member in callee.body if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)) and member.name in {'__init__', '__new__'}]
            if any(any(isinstance(value, ast.Call) for value in ast.walk(member)) for member in initializers):
                unsafe = True
            if any(isinstance(base, ast.Name) and base.id != 'object' for base in callee.bases):
                unsafe = True
        elif isinstance(call.func, ast.Name) and call.func.id not in PURE_CALLS and called.startswith(module + '.') and call.func.id not in bindings:
            unsafe = True
        elif any(isinstance(value, ast.Name) and value.id in known for value in [*call.args, *(keyword.value for keyword in call.keywords)]):
            # 将Mock传入普通值构造可离线；将未知原始参数转交未知函数不能证实。
            if any(value_kind(value) not in {'mock', 'value', 'offline'} for value in call.args if isinstance(value, ast.Name) and value.id in known):
                unsafe = True

    def walk(nodes):
        for node in nodes:
            if unsafe:
                return
            if isinstance(node, ast.ImportFrom):
                origin = relative_module(node.module or '', node.level, module.rpartition('.')[0])
                bindings.update({alias.asname or alias.name: origin + '.' + alias.name for alias in node.names})
            elif isinstance(node, ast.Import):
                bindings.update({alias.asname or alias.name.split('.')[0]: alias.name if alias.asname else alias.name.split('.')[0] for alias in node.names})
            elif isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
                for destination in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    if isinstance(destination, ast.Name):
                        kinds[destination.id] = value_kind(node.value)
            elif isinstance(node, (ast.With, ast.AsyncWith)):
                for item in node.items:
                    if isinstance(item.optional_vars, ast.Name):
                        kinds[item.optional_vars.id] = value_kind(item.context_expr)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            for child in ast.iter_child_nodes(node):
                if isinstance(child, ast.Call):
                    check_call(child)
                elif not isinstance(child, ast.stmt):
                    for descendant in ast.walk(child):
                        if isinstance(descendant, ast.Call):
                            check_call(descendant)
            for field in ('body', 'orelse', 'finalbody'):
                walk(getattr(node, field, []))
            if isinstance(node, ast.Try):
                for handler in node.handlers:
                    walk(handler.body)
    walk(function.body)
    return not unsafe


def call_is_offline(scanner, call, name):
    if not scanner.testing or scanner.public.public(name):
        return False
    if any(scanner.kind(value) == 'raw' for value in [*call.args, *(keyword.value for keyword in call.keywords)]):
        return False
    resolved, function = canonical(scanner.root, name)
    if not resolved.startswith('core.storage.') and not name.startswith(('core.db.', 'core.operation_task_store.', 'core.account_task_store.')):
        return False
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return offline_effect(scanner.root, name)
    actuals = [(parameter.arg, scanner.kind(value)) for parameter, value in zip([*function.args.posonlyargs, *function.args.args], call.args)]
    actuals.extend((keyword.arg, scanner.kind(keyword.value)) for keyword in call.keywords if keyword.arg)
    safe = offline_effect(scanner.root, name, tuple(sorted(scanner.patched)), tuple(actuals))
    if not safe:
        return False
    from .python_scan import SQL
    contains_sql = any(isinstance(value, ast.Constant) and isinstance(value.value, str) and SQL.search(value.value) for value in ast.walk(function))
    if contains_sql and not any(kind in {'mock', 'offline'} for _, kind in actuals) and not scanner.patched:
        assertion = any(isinstance(parent, ast.Assert) or isinstance(parent, ast.Call) and isinstance(parent.func, ast.Attribute) and parent.func.attr.startswith('assert') for parent in scanner.parents)
        assigned = next((parent for parent in reversed(scanner.parents) if isinstance(parent, ast.Assign)), None)
        if not assertion and assigned is None:
            return False
    return True
