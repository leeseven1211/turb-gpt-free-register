"""从静态参数表与本文件调用追踪有限的公开API分派。"""
from __future__ import annotations

import ast
from functools import lru_cache

from .symbols import declarations, source_tree


@lru_cache(maxsize=2048)
def function_choices(root, module):
    tree = source_tree(root, module)
    if tree is None:
        return {}
    bindings = declarations(root, module)
    functions = {node.name: node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    result = {name: {} for name in functions}

    def values(expression, environment, seen=None):
        seen = set() if seen is None else seen
        if isinstance(expression, ast.Constant) and isinstance(expression.value, str):
            return {expression.value}
        if isinstance(expression, (ast.Tuple, ast.List, ast.Set)):
            parts = [values(item, environment, seen) for item in expression.elts]
            return set.union(set(), *parts) if all(parts) else set()
        if isinstance(expression, ast.Name):
            if expression.id in environment:
                return environment[expression.id]
            if expression.id not in seen and isinstance(bindings.get(expression.id), ast.AST):
                return values(bindings[expression.id], environment, seen | {expression.id})
        return set()

    for name, node in functions.items():
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute) and decorator.func.attr == "parametrize" and len(decorator.args) > 1:
                parameter = decorator.args[0]
                if isinstance(parameter, ast.Constant) and isinstance(parameter.value, str) and "," not in parameter.value:
                    result[name][parameter.value] = values(decorator.args[1], {})
    for _ in range(4):
        for name, node in functions.items():
            for call in ast.walk(node):
                if not isinstance(call, ast.Call):
                    continue
                target_name = call.func.id if isinstance(call.func, ast.Name) else call.func.attr if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name) and call.func.value.id in {"self", "cls"} else ""
                if target_name not in functions:
                    continue
                target = functions[target_name]
                parameters = [*target.args.posonlyargs, *target.args.args]
                if isinstance(call.func, ast.Attribute):
                    parameters = parameters[1:]
                for parameter, argument in zip(parameters, call.args):
                    found = values(argument, result[name])
                    if found:
                        result[target_name].setdefault(parameter.arg, set()).update(found)
                    elif isinstance(call.func, ast.Attribute):
                        result[target_name].setdefault(parameter.arg, set()).add("<unknown>")
    return result
