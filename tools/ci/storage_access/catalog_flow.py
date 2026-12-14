"""公开工厂与包装器的原始能力核验。"""
from __future__ import annotations

import ast
from functools import lru_cache


def raw_expression(node, aliases):
    if isinstance(node, ast.Name):
        return node.id in aliases
    if isinstance(node, ast.Attribute):
        return node.attr in {"_connection", "connection", "conn", "_conn", "session", "cursor"}
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        return node.func.attr in {"connect", "_connect", "cursor", "transaction", "Session", "session_scope"}
    return False


def wrapper_error(node, tainted=None):
    tainted = set() if tainted is None else tainted
    fields = set()
    for member in node.body:
        if isinstance(member, ast.FunctionDef) and member.name == "__init__":
            for item in ast.walk(member):
                if isinstance(item, ast.Assign) and isinstance(item.value, ast.Name) and item.value.id in tainted:
                    fields.update(target.attr for target in item.targets if isinstance(target, ast.Attribute))
    for member in node.body:
        if not isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if member.name in {"__getattr__", "__getattribute__"}:
            return "通用动态属性代理"
        if member.name.startswith("_"):
            continue
        parameters = (*member.args.posonlyargs, *member.args.args, *member.args.kwonlyargs)
        if member.name in {"execute", "executemany", "query", "scalars"} and any(item.arg in {"sql", "statement", "query", "params"} for item in parameters):
            return "通用数据库执行"
        for item in ast.walk(member):
            if isinstance(item, ast.Return) and isinstance(item.value, ast.Attribute) and item.value.attr in fields | {"_connection", "connection", "conn", "_conn", "session", "cursor"}:
                return "原始句柄属性"
            if isinstance(item, ast.Call) and isinstance(item.func, ast.Name) and item.func.id == "getattr" and item.args and isinstance(item.args[0], ast.Attribute) and item.args[0].attr in fields:
                return "原始句柄动态代理"
    return None


def constructor_taint(node, call, aliases):
    constructor = next((item for item in node.body if isinstance(item, ast.FunctionDef) and item.name == "__init__"), None)
    if constructor is None:
        return set()
    positional = [*constructor.args.posonlyargs, *constructor.args.args][1:]
    result = {parameter.arg for parameter, argument in zip(positional, call.args) if raw_expression(argument, aliases)}
    result.update(keyword.arg for keyword in call.keywords if keyword.arg and raw_expression(keyword.value, aliases))
    return result


@lru_cache(maxsize=4096)
def unit_factory(root, full, seen=None):
    from .symbols import canonical, declarations
    seen = set() if seen is None else seen
    if full in seen:
        return False
    seen.add(full)
    target, node = canonical(root, full)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    module = target.rpartition(".")[0]
    bindings = declarations(root, module)
    results = [item.value for item in ast.walk(node) if isinstance(item, (ast.Return, ast.Yield)) and item.value is not None]
    if not results:
        return False
    for result in results:
        if not isinstance(result, ast.Call) or not isinstance(result.func, ast.Name):
            return False
        origin = bindings.get(result.func.id)
        reference = origin if isinstance(origin, str) else module + "." + result.func.id
        _, returned = canonical(root, reference)
        if not isinstance(returned, ast.ClassDef) or wrapper_error(returned):
            return False
    return True


@lru_cache(maxsize=4096)
def unit_adapter(root, full):
    from .symbols import canonical, declarations
    target, node = canonical(root, full)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or len(node.body) != 2 and len(node.body) != 1:
        return False
    returns = [item for item in node.body if isinstance(item, ast.Return)]
    if len(returns) != 1 or not isinstance(returns[0].value, ast.IfExp):
        return False
    expression = returns[0].value
    test = expression.test
    if not isinstance(test, ast.Call) or not isinstance(test.func, ast.Name) or test.func.id != "isinstance" or len(test.args) != 2:
        return False
    if not isinstance(expression.body, ast.Name) or not isinstance(test.args[0], ast.Name) or expression.body.id != test.args[0].id:
        return False
    if not isinstance(expression.orelse, ast.Call) or not isinstance(expression.orelse.func, ast.Name):
        return False
    bindings = declarations(root, target.rpartition(".")[0])
    candidate = bindings.get(expression.orelse.func.id)
    if isinstance(candidate, str):
        _, candidate = canonical(root, candidate)
    return isinstance(candidate, ast.ClassDef) and wrapper_error(candidate) is None


@lru_cache(maxsize=4096)
def finite_parameter(root, full, parameter, public, depth=0):
    from .symbols import canonical, declarations
    if depth > 4:
        return False
    target, function = canonical(root, full)
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    module = target.rpartition(".")[0]
    bindings = declarations(root, module)
    for node in ast.walk(function):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            continue
        arguments = node.args
        reference = bindings.get(node.func.id)
        reference = reference if isinstance(reference, str) else module + "." + node.func.id
        if public.public(reference) and unit_adapter(root, reference) and any(isinstance(arg, ast.Name) and arg.id == parameter for arg in arguments):
            return True
        _, callee = canonical(root, reference)
        if isinstance(callee, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for arg, expected in zip(arguments, [*callee.args.posonlyargs, *callee.args.args]):
                if isinstance(arg, ast.Name) and arg.id == parameter and finite_parameter(root, reference, expected.arg, public, depth + 1):
                    return True
    return False


def finite_guard_names(root, module, declaration):
    from .symbols import canonical, declarations
    bindings = declarations(root, module)
    result = {}
    for node in ast.walk(declaration):
        if not isinstance(node, ast.If) or not isinstance(node.test, ast.Call):
            continue
        test = node.test
        if not isinstance(test.func, ast.Name) or test.func.id != "isinstance" or len(test.args) != 2 or not isinstance(test.args[0], ast.Name) or not isinstance(test.args[1], ast.Name):
            continue
        binding = bindings.get(test.args[1].id)
        _, type_node = canonical(root, binding if isinstance(binding, str) else module + "." + test.args[1].id)
        if not isinstance(type_node, ast.ClassDef) or wrapper_error(type_node):
            continue
        name = test.args[0].id
        for branch in node.body:
            for value in ast.walk(branch):
                result.setdefault(id(value), set()).add(name)
    return result
