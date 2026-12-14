"""已审查公开接口的可重复生成与能力核验。"""
from __future__ import annotations

import ast
from pathlib import Path

from .contracts import DRIVERS, GENERIC, RAW_NAMES, forbidden
from .catalog_flow import constructor_taint, finite_annotations, finite_guard_names, raw_expression, unit_adapter, unit_factory, wrapper_error
from .returns import raw_result
from .effects import exception_symbol
from .capabilities import caller_statement, derived, parameter_names, raw_value


class CatalogError(ValueError):
    """错误只含模块与符号，不含函数体或实参。"""


from .symbols import canonical, declarations, module_source, relative_module


def check_symbol(root: Path, module: str, name: str, seen=None):
    full = module + "." + name
    if seen and exception_symbol(full):
        return
    declaration = declarations(root, module).get(name)
    metadata = isinstance(declaration, ast.ClassDef) and not any(part in {"orm", "models", "record_tables", "record_schema", "record_rows", "records", "postgres"} for part in module.split(".")) and any(
        isinstance(decorator, ast.Name) and decorator.id == "dataclass" or isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Name) and decorator.func.id == "dataclass"
        for decorator in declaration.decorator_list) and wrapper_error(declaration) is None
    if (forbidden(full) and not metadata) or (name.startswith("_") and not seen) or name in GENERIC:
        raise CatalogError(f"公开 API 暴露内部能力：{full}")
    seen = set() if seen is None else seen
    if full in seen:
        raise CatalogError(f"公开 API 循环重导出：{full}")
    seen.add(full)
    declaration = declarations(root, module).get(name)
    if declaration is None:
        raise CatalogError(f"公开 API 符号不存在：{full}")
    if isinstance(declaration, (ast.Name, ast.Attribute)):
        target, actual = canonical(root, full)
        if target != full:
            origin, _, symbol = target.rpartition(".")
            return check_symbol(root, origin, symbol, seen)
    if isinstance(declaration, str):
        if exception_symbol(declaration):
            return
        origin, _, symbol = declaration.rpartition(".")
        if not origin.startswith("core.storage."):
            raise CatalogError(f"公开 API 不是领域接口：{full}")
        return check_symbol(root, origin, symbol, seen)
    if not isinstance(declaration, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        if not constant_value(root, module, declaration):
            raise CatalogError(f"公开 API 常量含数据库能力：{full}")
        return
    if isinstance(declaration, ast.ClassDef):
        inspect_wrapper(root, full, declaration)
    if raw_result(root, full):
        raise CatalogError(f"公开 API 返回原始句柄：{full}")
    arguments = declaration.args if isinstance(declaration, (ast.FunctionDef, ast.AsyncFunctionDef)) else None
    if arguments:
        positional = [*arguments.posonlyargs, *arguments.args]
        defaults = [None] * (len(positional) - len(arguments.defaults)) + list(arguments.defaults)
        pairs = [*zip(positional, defaults), *zip(arguments.kwonlyargs, arguments.kw_defaults)]
        typed = finite_annotations(root, module, declaration)
        if any(arg.arg in RAW_NAMES - typed and not (isinstance(default, ast.Constant) and default.value is None)
               for arg, default in pairs) and not unit_adapter(root, full):
            raise CatalogError(f"公开 API 接收原始句柄：{full}")
    aliases = set() if unit_adapter(root, full) else set(RAW_NAMES) - finite_annotations(root, module, declaration)
    guarded = finite_guard_names(root, module, declaration)
    bindings = {name: value for name, value in declarations(root, module).items() if isinstance(value, str)}
    parameters = parameter_names(declaration) if arguments else set()
    dynamic = set(parameters)
    if arguments and caller_statement(declaration, aliases):
        raise CatalogError(f"公开 API 接收调用方SQL：{full}")
    for node in ast.walk(declaration):
        if isinstance(node, ast.Call) and derived(node.func, dynamic) and any(
                raw_value(argument, aliases)
                for argument in [*node.args, *(keyword.value for keyword in node.keywords)]):
            raise CatalogError(f"公开 API 回调暴露原始句柄：{full}")
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            value = node.value
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if derived(value, dynamic):
                dynamic.update(target.id for target in targets if isinstance(target, ast.Name))
            if isinstance(value, ast.Name) and value.id in aliases:
                aliases.update(target.id for target in targets if isinstance(target, ast.Name))
            if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and value.func.attr in {"connect", "_connect", "cursor", "Session"}:
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                aliases.update(target.id for target in targets if isinstance(target, ast.Name))
        if isinstance(node, ast.withitem) and isinstance(node.optional_vars, ast.Name):
            expression = node.context_expr
            if isinstance(expression, ast.Call) and isinstance(expression.func, ast.Attribute) and expression.func.attr in {"connect", "_connect", "cursor", "transaction", "session_scope"}:
                aliases.add(node.optional_vars.id)
            if isinstance(expression, ast.Call) and isinstance(expression.func, ast.Name):
                origin = bindings.get(expression.func.id)
                reference = origin if isinstance(origin, str) else module + "." + expression.func.id
                if unit_factory(root, reference):
                    aliases.discard(node.optional_vars.id)
        if isinstance(node, (ast.Return, ast.Yield, ast.YieldFrom)) and node.value is not None:
            pending = [node.value]
            while pending:
                value = pending.pop()
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    from .python_scan import SQL
                    if SQL.search(value.value):
                        raise CatalogError(f"公开 API 返回SQL：{full}")
                if isinstance(value, ast.Attribute) and value.attr in {"_connection", "connection", "conn", "_conn", "cursor", "session", "raw"}:
                    raise CatalogError(f"公开 API 返回原始句柄：{full}")
                # 名称的返回能力由raw_result按赋值来源检查，不能仅凭connection等名字判定。
                if isinstance(value, (ast.Tuple, ast.List, ast.Set)):
                    pending.extend(value.elts)
                if isinstance(value, ast.Dict):
                    pending.extend(value.values)
                if isinstance(value, ast.Call):
                    called = value.func
                    alias = bindings.get(called.id, "") if isinstance(called, ast.Name) else ""
                    origin = alias or (module + "." + called.id if isinstance(called, ast.Name) else "")
                    target, factory = canonical(root, origin)
                    if isinstance(factory, ast.ClassDef):
                        inspect_wrapper(root, target, factory, constructor_taint(factory, value, aliases))
                    # ORM辅助函数可返回已加载dict/计数；仅模型构造、驱动工厂等原始能力失败。
                    low_result = alias.split(".")[0] in DRIVERS or ".models." in alias or ".orm.models." in alias or (isinstance(factory, ast.ClassDef) and any(part in {"orm", "models"} for part in target.split(".")))
                    if low_result or isinstance(called, ast.Attribute) and called.attr in {"connect", "_connect", "cursor", "transaction", "Session", "session_scope"}:
                        raise CatalogError(f"公开 API 返回原始句柄：{full}")
        if isinstance(declaration, ast.ClassDef) and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            arguments = (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)
            if node.name in {"execute", "executemany", "cursor", "query", "scalars"} and any(
                    arg.arg in {"sql", "statement", "params", "parameters", "query"} for arg in arguments):
                raise CatalogError(f"公开 API 类暴露数据库能力：{full}")


def generate(root: Path, reviewed: dict, *, prune=False) -> tuple[dict, list[str]]:
    modules, errors = {}, []
    for module, names in sorted(reviewed.items()):
        if not module.startswith("core.storage.") or not isinstance(names, list):
            errors.append(f"公开 API 模块无效：{module}")
            continue
        accepted = []
        for name in sorted(set(names)):
            try:
                check_symbol(root, module, name)
                accepted.append(name)
            except (CatalogError, OSError, SyntaxError) as exc:
                errors.append(str(exc) if isinstance(exc, CatalogError) else f"公开 API 源文件无效：{module}.{name}")
        if accepted:
            modules[module] = accepted
    if errors and not prune:
        raise CatalogError("\n".join(errors))
    return modules, errors


def pure_constant(value):
    if isinstance(value, ast.Constant) and isinstance(value.value, str):
        from .python_scan import SQL
        if SQL.search(value.value):
            return False
    return isinstance(value, ast.Constant) and not isinstance(value.value, bytes) or isinstance(value, (ast.Tuple, ast.List, ast.Set)) and all(pure_constant(item) for item in value.elts) or isinstance(value, ast.Dict) and all(pure_constant(item) for item in [*value.keys, *value.values] if item is not None)


def inspect_wrapper(root, full, node, tainted=None, seen=()):
    if full in seen:
        return
    module = full.rpartition(".")[0]
    for base in node.bases:
        if isinstance(base, ast.Name):
            binding = declarations(root, module).get(base.id)
            target, parent = canonical(root, binding if isinstance(binding, str) else module + "." + base.id)
            if isinstance(parent, ast.ClassDef):
                inspect_wrapper(root, target, parent, None, (*seen, full))
    error = wrapper_error(node, tainted)
    if error:
        raise CatalogError(f"公开 API 包装泄漏数据库能力：{full} ({error})")


def constant_value(root, module, value, seen=None):
    seen = set() if seen is None else seen
    if isinstance(value, (ast.Name, ast.Attribute)):
        from .symbols import assignment_reference
        reference = assignment_reference(root, module, value)
        if reference in seen:
            return False
        if exception_symbol(reference):
            return True
        target, actual = canonical(root, reference)
        if exception_symbol(target):
            return True
        origin = target.rpartition(".")[0]
        return actual is not None and constant_value(root, origin, actual, seen | {reference})
    if isinstance(value, (ast.Tuple, ast.List, ast.Set)):
        return all(constant_value(root, module, item, seen) for item in value.elts)
    if isinstance(value, ast.Dict):
        return all(constant_value(root, module, item, seen) for item in [*value.keys, *value.values] if item is not None)
    if isinstance(value, ast.BinOp) and isinstance(value.op, (ast.Sub, ast.BitOr, ast.BitAnd, ast.BitXor)):
        return constant_value(root, module, value.left, seen) and constant_value(root, module, value.right, seen)
    if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id in {"frozenset", "tuple", "list", "set"}:
        if value.func.id in declarations(root, module):
            return False
        return not value.keywords and len(value.args) <= 1 and all(constant_value(root, module, arg, seen) for arg in value.args)
    return pure_constant(value)
