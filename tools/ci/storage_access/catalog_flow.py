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
    if tainted is None:
        from .contracts import RAW_NAMES
        tainted = set(RAW_NAMES) | {"session"}
    fields = set()
    for member in node.body:
        if isinstance(member, ast.FunctionDef) and member.name == "__init__":
            for item in ast.walk(member):
                if isinstance(item, ast.Assign) and raw_expression(item.value, tainted):
                    fields.update(target.attr for target in item.targets if isinstance(target, ast.Attribute))
    for _ in range(4):
        for member in node.body:
            if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(isinstance(decorator, ast.Name) and decorator.id == "property" for decorator in member.decorator_list):
                if any(isinstance(item, ast.Return) and isinstance(item.value, ast.Attribute) and item.value.attr in fields for item in ast.walk(member)):
                    fields.add(member.name)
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
        from .capabilities import caller_escape
        if caller_escape(member, tainted, fields):
            return "调用方回调接收原始句柄"
        parameter_names = {parameter.arg for parameter in parameters}
        for item in ast.walk(member):
            if isinstance(item, ast.Call) and isinstance(item.func, ast.Attribute) and item.func.attr in {"execute", "executemany", "query", "scalars"} and item.args:
                if isinstance(item.func.value, ast.Attribute) and item.func.value.attr in fields and isinstance(item.args[0], ast.Name) and item.args[0].id in parameter_names:
                    return "调用方SQL透传"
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
    from .symbols import canonical, declarations, relative_module
    target, node = canonical(root, full)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    active = [item for item in node.body if not isinstance(item, (ast.ImportFrom, ast.Import)) and not (isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant) and isinstance(item.value.value, str))]
    if not active or not isinstance(active[-1], ast.Return):
        return False
    module = target.rpartition(".")[0]
    bindings = dict(declarations(root, module))
    for declaration in node.body:
        if isinstance(declaration, ast.ImportFrom):
            origin = relative_module(declaration.module or '', declaration.level, module.rpartition('.')[0])
            bindings.update({alias.asname or alias.name: origin + '.' + alias.name for alias in declaration.names})
    for prefix in active[:-1]:
        if not isinstance(prefix, ast.If) or prefix.orelse or not isinstance(prefix.test, ast.Call) or not isinstance(prefix.test.func, ast.Name) or prefix.test.func.id != "isinstance" or len(prefix.test.args) != 2:
            return False
        value, model = prefix.test.args
        if not isinstance(value, ast.Name) or not isinstance(model, ast.Name) or len(prefix.body) != 1 or not isinstance(prefix.body[0], ast.Return):
            return False
        reference = bindings.get(model.id)
        reference = reference if isinstance(reference, str) else target.rpartition(".")[0] + "." + model.id
        returned = prefix.body[0].value
        if not finite_type(root, reference) or not isinstance(returned, ast.Attribute) or not isinstance(returned.value, ast.Name) or returned.value.id != value.id or not finite_member(root, reference, returned.attr):
            return False
    returns = [active[-1]]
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
    candidate = bindings.get(expression.orelse.func.id)
    if isinstance(candidate, str):
        _, candidate = canonical(root, candidate)
    reference = bindings.get(expression.orelse.func.id)
    reference = reference if isinstance(reference, str) else target.rpartition(".")[0] + "." + expression.orelse.func.id
    return isinstance(candidate, ast.ClassDef) and finite_type(root, reference)


@lru_cache(maxsize=4096)
def finite_parameter(root, full, parameter, public, depth=0):
    from .symbols import assignment_reference, canonical, declarations, relative_module
    if depth > 4:
        return False
    target, function = canonical(root, full)
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    module = target.rpartition(".")[0]
    bindings = dict(declarations(root, module))
    for declaration in function.body:
        if isinstance(declaration, ast.ImportFrom):
            origin = relative_module(declaration.module or '', declaration.level, module.rpartition('.')[0])
            bindings.update({alias.asname or alias.name: origin + '.' + alias.name for alias in declaration.names})
    def reference(expression):
        if isinstance(expression, ast.Name):
            value = bindings.get(expression.id)
            return value if isinstance(value, str) else assignment_reference(root, module, expression)
        if isinstance(expression, ast.Attribute):
            return reference(expression.value) + '.' + expression.attr
        return ''
    for node in ast.walk(function):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and (
                isinstance(node.func.value, ast.Name) and node.func.value.id == parameter or
                isinstance(node.func.value, ast.BoolOp) and any(isinstance(value, ast.Name) and value.id == parameter for value in node.func.value.values)):
            if any(finite_member(root, cls, node.func.attr) for cls in public.unit_classes):
                return True
        if not isinstance(node, ast.Call) or not isinstance(node.func, (ast.Name, ast.Attribute)):
            continue
        arguments = node.args
        callee_reference = reference(node.func)
        if public.public(callee_reference) and unit_adapter(root, callee_reference) and any(isinstance(arg, ast.Name) and arg.id == parameter for arg in arguments):
            return True
        _, callee = canonical(root, callee_reference)
        if isinstance(callee, (ast.FunctionDef, ast.AsyncFunctionDef)):
            positional = [*callee.args.posonlyargs, *callee.args.args]
            expected_keywords = {arg.arg: arg for arg in [*positional, *callee.args.kwonlyargs]}
            pairs = [*zip(arguments, positional), *((keyword.value, expected_keywords[keyword.arg]) for keyword in node.keywords if keyword.arg in expected_keywords)]
            for arg, expected in pairs:
                if isinstance(arg, ast.Name) and arg.id == parameter and finite_parameter(root, callee_reference, expected.arg, public, depth + 1):
                    return True
    return False


def finite_guard_names(root, module, declaration):
    from .symbols import canonical, declarations
    bindings = declarations(root, module)
    result = {}
    for node in ast.walk(declaration):
        if not isinstance(node, (ast.If, ast.IfExp)) or not isinstance(node.test, ast.Call):
            continue
        test = node.test
        if not isinstance(test.func, ast.Name) or test.func.id != "isinstance" or len(test.args) != 2 or not isinstance(test.args[0], ast.Name) or not isinstance(test.args[1], ast.Name):
            continue
        binding = bindings.get(test.args[1].id)
        _, type_node = canonical(root, binding if isinstance(binding, str) else module + "." + test.args[1].id)
        reference = binding if isinstance(binding, str) else module + "." + test.args[1].id
        if not isinstance(type_node, ast.ClassDef) or not finite_type(root, reference):
            continue
        name = test.args[0].id
        branches = node.body if isinstance(node, ast.If) else [node.body]
        for branch in branches:
            for value in ast.walk(branch):
                result.setdefault(id(value), set()).add(name)
    return result


@lru_cache(maxsize=4096)
def finite_member(root, full, member):
    from .symbols import canonical, declarations
    if member.startswith('_'):
        return False
    target, function = canonical(root, full)
    module = target.rpartition('.')[0]
    bindings = declarations(root, module)
    candidates = [function] if isinstance(function, ast.ClassDef) else []
    if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        for value in ast.walk(function):
            if isinstance(value, ast.Call) and isinstance(value.func, ast.Name):
                origin = bindings.get(value.func.id)
                _, node = canonical(root, origin if isinstance(origin, str) else module + '.' + value.func.id)
                if isinstance(node, ast.ClassDef):
                    candidates.append(node)
    return bool(candidates) and all(wrapper_error(node) is None for node in candidates) and any(
        isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == member
        for node in candidates for item in node.body)


@lru_cache(maxsize=4096)
def finite_type(root, full, visiting=()):
    from .symbols import canonical, declarations
    if full in visiting:
        return False
    target, node = canonical(root, full)
    if not target.startswith("core.storage.") or not isinstance(node, ast.ClassDef) or wrapper_error(node):
        return False
    bindings = declarations(root, target.rpartition('.')[0])
    for base in node.bases:
        if isinstance(base, ast.Name) and base.id == 'object':
            continue
        if not isinstance(base, ast.Name):
            return False
        value = bindings.get(base.id)
        reference = value if isinstance(value, str) else target.rpartition('.')[0] + '.' + base.id
        if not finite_type(root, reference, (*visiting, full)):
            return False
    return True


def finite_annotations(root, module, function):
    from .symbols import assignment_reference
    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return set()
    result = set()
    for argument in (*function.args.posonlyargs, *function.args.args, *function.args.kwonlyargs):
        annotation = argument.annotation
        if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
            try:
                annotation = ast.parse(annotation.value, mode='eval').body
            except SyntaxError:
                continue
        if isinstance(annotation, (ast.Name, ast.Attribute)):
            reference = assignment_reference(root, module, annotation)
            if reference and finite_type(root, reference):
                result.add(argument.arg)
    return result
