"""已审查公开接口的可重复生成与能力核验。"""
from __future__ import annotations

import ast
from pathlib import Path

from .contracts import DRIVERS, GENERIC, RAW_NAMES, forbidden


class CatalogError(ValueError):
    """错误只含模块与符号，不含函数体或实参。"""


def relative_module(module: str, level: int, package: str) -> str:
    if not level:
        return module
    parts = package.split(".")
    return ".".join(parts[:len(parts) - level + 1] + ([module] if module else []))


def module_source(root: Path, module: str) -> Path:
    source = root / (module.replace(".", "/") + ".py")
    return source if source.is_file() else root / module.replace(".", "/") / "__init__.py"


def declarations(root: Path, module: str) -> dict:
    source = module_source(root, module)
    if not source.is_file():
        raise CatalogError(f"公开 API 模块不存在：{module}")
    package = module if source.name == "__init__.py" else module.rpartition(".")[0]
    result = {}
    for node in ast.parse(source.read_text()).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            result[node.name] = node
        elif isinstance(node, ast.ImportFrom):
            origin = relative_module(node.module or "", node.level, package)
            for alias in node.names:
                result[alias.asname or alias.name] = origin + "." + alias.name
    return result


def check_symbol(root: Path, module: str, name: str, seen=None):
    full = module + "." + name
    if forbidden(full) or name.startswith("_") or name in GENERIC:
        raise CatalogError(f"公开 API 暴露内部能力：{full}")
    seen = set() if seen is None else seen
    if full in seen:
        raise CatalogError(f"公开 API 循环重导出：{full}")
    seen.add(full)
    declaration = declarations(root, module).get(name)
    if declaration is None:
        raise CatalogError(f"公开 API 符号不存在：{full}")
    if isinstance(declaration, str):
        origin, _, symbol = declaration.rpartition(".")
        if not origin.startswith("core.storage."):
            raise CatalogError(f"公开 API 不是领域接口：{full}")
        return check_symbol(root, origin, symbol, seen)
    arguments = declaration.args if isinstance(declaration, (ast.FunctionDef, ast.AsyncFunctionDef)) else None
    if arguments:
        positional = [*arguments.posonlyargs, *arguments.args]
        defaults = [None] * (len(positional) - len(arguments.defaults)) + list(arguments.defaults)
        pairs = [*zip(positional, defaults), *zip(arguments.kwonlyargs, arguments.kw_defaults)]
        if any(arg.arg in RAW_NAMES and not (isinstance(default, ast.Constant) and default.value is None)
               for arg, default in pairs):
            raise CatalogError(f"公开 API 接收原始句柄：{full}")
    aliases = set(RAW_NAMES)
    bindings = {name: value for name, value in declarations(root, module).items() if isinstance(value, str)}
    parameters = {arg.arg for arg in (*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs)} if arguments else set()
    for node in ast.walk(declaration):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in parameters and any(
                isinstance(argument, ast.Name) and argument.id in aliases for argument in node.args):
            raise CatalogError(f"公开 API 回调暴露原始句柄：{full}")
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            value = node.value
            if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and value.func.attr in {"connect", "_connect", "cursor", "Session"}:
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                aliases.update(target.id for target in targets if isinstance(target, ast.Name))
        if isinstance(node, ast.withitem) and isinstance(node.optional_vars, ast.Name):
            expression = node.context_expr
            if isinstance(expression, ast.Call) and isinstance(expression.func, ast.Attribute) and expression.func.attr in {"connect", "_connect", "cursor", "transaction", "session_scope"}:
                aliases.add(node.optional_vars.id)
        if isinstance(node, (ast.Return, ast.Yield, ast.YieldFrom)) and node.value is not None:
            pending = [node.value]
            while pending:
                value = pending.pop()
                if isinstance(value, ast.Name) and value.id in aliases:
                    raise CatalogError(f"公开 API 返回原始句柄：{full}")
                if isinstance(value, (ast.Tuple, ast.List, ast.Set)):
                    pending.extend(value.elts)
                if isinstance(value, ast.Dict):
                    pending.extend(value.values)
                if isinstance(value, ast.Call):
                    called = value.func
                    alias = bindings.get(called.id, "") if isinstance(called, ast.Name) else ""
                    low_result = alias.split(".")[0] in DRIVERS or ".orm." in alias or ".models." in alias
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
        if not module.startswith("core.storage.") or forbidden(module) or not isinstance(names, list):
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
