"""跨工厂的返回能力分析；有限领域对象不等同于裸连接包装。"""
from __future__ import annotations

import ast
from functools import lru_cache

from .catalog_flow import constructor_taint, finite_annotations, finite_guard_names, raw_expression, wrapper_error
from .contracts import DRIVERS, RAW_NAMES
from .capabilities import orm_kind
from .symbols import canonical, declarations


@lru_cache(maxsize=8192)
def raw_result(root, full, depth=0):
    if depth > 12:
        return True
    target, node = canonical(root, full)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    module = target.rpartition(".")[0]
    bindings = dict(declarations(root, module))
    bindings.update({item.name: item for item in node.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))})
    for item in ast.walk(node):
        if isinstance(item, ast.ImportFrom):
            from .symbols import relative_module
            package = module.rpartition(".")[0]
            origin = relative_module(item.module or "", item.level, package)
            bindings.update({alias.asname or alias.name: origin + "." + alias.name for alias in item.names})
        elif isinstance(item, ast.Import):
            bindings.update({alias.asname or alias.name.split(".")[0]: alias.name if alias.asname else alias.name.split(".")[0] for alias in item.names})
    raw = set(RAW_NAMES) - finite_annotations(root, module, node)
    guarded = finite_guard_names(root, module, node)

    def reference(expression):
        if isinstance(expression, ast.Name):
            binding = bindings.get(expression.id)
            return binding if isinstance(binding, str) else module + "." + expression.id
        if isinstance(expression, ast.Attribute) and isinstance(expression.value, ast.Name):
            binding = bindings.get(expression.value.id)
            return (binding + "." + expression.attr) if isinstance(binding, str) else ""
        if isinstance(expression, ast.Attribute):
            parent = reference(expression.value)
            return parent + "." + expression.attr if parent else ""
        return ""

    def capability(expression):
        if raw_expression(expression, raw - guarded.get(id(expression), set())):
            return True
        if isinstance(expression, (ast.Tuple, ast.List, ast.Set)):
            return any(capability(item) for item in expression.elts)
        if isinstance(expression, ast.Dict):
            return any(capability(item) for item in expression.values)
        if isinstance(expression, ast.IfExp):
            return capability(expression.body) or capability(expression.orelse)
        if isinstance(expression, ast.BoolOp):
            return any(capability(item) for item in expression.values)
        if isinstance(expression, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
            return capability(expression.elt)
        if isinstance(expression, ast.DictComp):
            return capability(expression.value) or capability(expression.key)
        if not isinstance(expression, ast.Call):
            return False
        origin = reference(expression.func)
        if origin.split(".")[0] in DRIVERS:
            return origin.rsplit(".", 1)[-1] in {"connect", "Connection", "Session", "sessionmaker", "create_engine"} or ".orm.models." in origin
        if orm_kind(root, origin):
            return True
        if isinstance(expression.func, ast.Attribute) and capability(expression.func.value) and expression.func.attr in {"get", "get_one", "query", "scalars", "execute"}:
            return True
        actual, factory = canonical(root, origin)
        if isinstance(factory, ast.ClassDef):
            return wrapper_error(factory, constructor_taint(factory, expression, raw)) is not None
        if isinstance(factory, (ast.FunctionDef, ast.AsyncFunctionDef)) and actual != target:
            return raw_result(root, actual, depth + 1)
        if isinstance(expression.func, ast.Name) and isinstance(bindings.get(expression.func.id), (ast.FunctionDef, ast.AsyncFunctionDef)):
            return False
        return False

    def owned(tree):
        yield tree
        for child in ast.iter_child_nodes(tree):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            yield from owned(child)

    for item in owned(node):
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and item is not node:
            continue
        if isinstance(item, (ast.Assign, ast.AnnAssign)) and item.value is not None:
            targets = item.targets if isinstance(item, ast.Assign) else [item.target]
            names = {value.id for value in targets if isinstance(value, ast.Name)}
            if capability(item.value):
                raw.update(names)
            else:
                raw.difference_update(names)
        if isinstance(item, ast.withitem) and isinstance(item.optional_vars, ast.Name):
            if capability(item.context_expr):
                raw.add(item.optional_vars.id)
            else:
                raw.discard(item.optional_vars.id)
        if isinstance(item, (ast.Return, ast.Yield, ast.YieldFrom)) and item.value is not None and capability(item.value):
            return True
    return False
