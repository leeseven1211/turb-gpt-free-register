"""按来源追踪调用者能力与 ORM 类型，不依赖公开名称约定。"""
from __future__ import annotations

import ast

from .symbols import assignment_reference, canonical


FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
EXECUTORS = {"execute", "executemany", "executescript", "query", "scalars"}


def parameter_names(node):
    args = node.args
    parameters = [*args.posonlyargs, *args.args, *args.kwonlyargs]
    if args.vararg:
        parameters.append(args.vararg)
    if args.kwarg:
        parameters.append(args.kwarg)
    return {arg.arg for arg in parameters}


def owned(node):
    """不把嵌套函数的局部赋值混入当前作用域。"""
    yield node
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (*FUNCTIONS, ast.ClassDef)):
            continue
        yield from owned(child)


def derived(expression, names):
    if isinstance(expression, ast.Name):
        return expression.id in names
    if isinstance(expression, ast.Attribute):
        return derived(expression.value, names)
    if isinstance(expression, ast.IfExp):
        return derived(expression.body, names) or derived(expression.orelse, names)
    if isinstance(expression, (ast.BoolOp, ast.Tuple, ast.List, ast.Set)):
        values = expression.values if isinstance(expression, ast.BoolOp) else expression.elts
        return any(derived(value, names) for value in values)
    if isinstance(expression, ast.Subscript):
        return derived(expression.value, names)
    if isinstance(expression, ast.Call) and isinstance(expression.func, ast.Name) and expression.func.id == "getattr":
        return bool(expression.args) and derived(expression.args[0], names)
    return False


def raw_value(expression, aliases, fields=()):
    from .catalog_flow import raw_expression
    if raw_expression(expression, aliases) or isinstance(expression, ast.Attribute) and expression.attr in fields:
        return True
    if isinstance(expression, ast.IfExp):
        return raw_value(expression.body, aliases, fields) or raw_value(expression.orelse, aliases, fields)
    if isinstance(expression, (ast.Tuple, ast.List, ast.Set)):
        return any(raw_value(value, aliases, fields) for value in expression.elts)
    if isinstance(expression, ast.Dict):
        return any(raw_value(value, aliases, fields) for value in expression.values)
    if isinstance(expression, ast.Starred):
        return raw_value(expression.value, aliases, fields)
    return False


def caller_escape(node, aliases, fields=()):
    """调用者控制的函数、对象方法或其别名都不能接收原始能力。"""
    dynamic = parameter_names(node) - {"self", "cls"}
    raw = set(aliases)
    for item in owned(node):
        if isinstance(item, (ast.Assign, ast.AnnAssign)) and item.value is not None:
            targets = item.targets if isinstance(item, ast.Assign) else [item.target]
            names = {target.id for target in targets if isinstance(target, ast.Name)}
            if derived(item.value, dynamic):
                dynamic.update(names)
            if raw_value(item.value, raw, fields):
                raw.update(names)
        if isinstance(item, ast.Call) and derived(item.func, dynamic):
            if any(raw_value(value, raw, fields) for value in [*item.args, *(keyword.value for keyword in item.keywords)]):
                return True
    return False


def statement_value(expression, names):
    """语句来源与 ORM 表达式中的绑定值分开追踪。"""
    if isinstance(expression, (ast.Name, ast.Attribute, ast.Subscript, ast.IfExp, ast.BoolOp)):
        return derived(expression, names)
    if isinstance(expression, (ast.BinOp, ast.JoinedStr, ast.FormattedValue)):
        return any(statement_value(child, names) for child in ast.iter_child_nodes(expression))
    if isinstance(expression, ast.Call):
        call = expression.func
        if isinstance(call, ast.Name) and call.id in {"text", "TextClause", "SQL", "str"}:
            return any(statement_value(value, names) for value in expression.args)
        if isinstance(call, ast.Attribute) and call.attr in {"format", "format_map", "join"}:
            return statement_value(call.value, names) or any(statement_value(value, names) for value in expression.args)
        return derived(call, names)
    return False


def caller_statement(node, aliases):
    """只核验执行器的语句位，绑定参数仍可由业务调用者提供。"""
    dynamic = parameter_names(node)
    raw = set(aliases)
    for item in owned(node):
        if isinstance(item, (ast.Assign, ast.AnnAssign)) and item.value is not None:
            targets = item.targets if isinstance(item, ast.Assign) else [item.target]
            names = {target.id for target in targets if isinstance(target, ast.Name)}
            if statement_value(item.value, dynamic):
                dynamic.update(names)
            if raw_value(item.value, raw):
                raw.update(names)
        if isinstance(item, ast.withitem) and isinstance(item.optional_vars, ast.Name) and raw_value(item.context_expr, raw):
            raw.add(item.optional_vars.id)
        if not isinstance(item, ast.Call) or not isinstance(item.func, ast.Attribute) or item.func.attr not in EXECUTORS:
            continue
        statement = item.args[0] if item.args else next((kw.value for kw in item.keywords if kw.arg in {"query", "statement", "sql", "operation"}), None)
        if statement is not None and raw_value(item.func.value, raw) and statement_value(statement, dynamic):
            return True
    return False


def orm_kind(root, reference, visiting=()):
    """从 SQLAlchemy 继承和动态实体工厂识别模型、Session。"""
    if reference in visiting or len(visiting) > 16:
        return ""
    if reference.startswith("sqlalchemy."):
        name = reference.rsplit(".", 1)[-1]
        if name in {"Session", "AsyncSession", "sessionmaker", "async_sessionmaker"}:
            return "session"
        if name in {"DeclarativeBase", "declarative_base", "DeclarativeBaseNoMeta"}:
            return "model"
    target, node = canonical(root, reference)
    module = target.rpartition(".")[0]
    trail = (*visiting, reference)
    if isinstance(node, ast.ClassDef):
        return next((kind for base in node.bases if (kind := orm_kind(root, assignment_reference(root, module, base), trail))), "")
    if isinstance(node, ast.Call):
        origin = assignment_reference(root, module, node.func)
        return orm_kind(root, origin, trail)
    if isinstance(node, FUNCTIONS):
        for item in owned(node):
            if not isinstance(item, ast.Return) or not isinstance(item.value, ast.Call):
                continue
            call = item.value
            if isinstance(call.func, ast.Name) and call.func.id == "type" and len(call.args) >= 2:
                bases = call.args[1]
                if isinstance(bases, (ast.Tuple, ast.List)) and any(
                        orm_kind(root, assignment_reference(root, module, base), trail) == "model" for base in bases.elts):
                    return "model"
    return ""
