"""共享行表的表达式与既有可信谓词适配，事务仍归调用方。"""
from contextlib import contextmanager
import re

from sqlalchemy import Text, any_, bindparam, cast, false, literal_column, null, text, true
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

from core.storage.orm.session import orm_session
from core.storage.orm.trusted_fragments import validate_fragment


@contextmanager
def row_session(connection):
    from core.storage import records
    if connection is not None:
        with orm_session(connection) as session:
            yield session
    else:
        with records._connect() as own, orm_session(own) as session:
            yield session


def trusted_clause(source, parameters=()):
    """保留内部 SQL 谓词契约，把 psycopg 的位置参数转为独立绑定参数。

    仅供存储层历史条件与排序片段；完整主体必须为真实映射语句。
    不解析或改写运算符。百分号与冒号在编译后恢复原值，
    参数始终独立绑定；JSON 路径、显式类型转换与复杂排序保持原语义。
    """
    validate_fragment(source)
    values = iter(parameters)
    bindings = {}
    source = source.replace(":", r"\:")

    def replace(match):
        if match[0] == "%%":
            return "%"
        key = f"record_arg_{len(bindings)}"
        try:
            bindings[key] = next(values)
        except StopIteration:
            raise ValueError("SQL 谓词绑定参数不足") from None
        return f":{key}"

    clause = text(re.sub(r"%%|%s", replace, source))
    if next(values, _MISSING) is not _MISSING:
        raise ValueError("SQL 谓词绑定参数过多")
    return clause.bindparams(**bindings)


def mapped_clause(model, source, parameters=()):
    """领域可直接传入映射条件或接收本表实体的有限条件构造器。"""
    if isinstance(source, str):
        parameters = tuple(parameters)
        simple = _simple_clause(model, source, parameters)
        return trusted_clause(source, parameters) if simple is None else simple
    if tuple(parameters):
        raise ValueError("映射条件不接受 SQL 位置参数")
    clause = source(model) if callable(source) else source
    from sqlalchemy.sql import visitors
    from sqlalchemy.sql.elements import ColumnElement, TextClause
    if hasattr(clause, "__clause_element__"):
        clause = clause.__clause_element__()
    if not isinstance(clause, ColumnElement):
        raise TypeError("行表条件必须是映射表达式")
    if any(isinstance(node, TextClause) for node in visitors.iterate(clause)):
        raise ValueError("映射条件禁止嵌入文本 SQL")
    return clause


def mapped_order(model, source):
    """排序表达式保留多列顺序，不把表达式转换成 SQL 字符串。"""
    if isinstance(source, str):
        if not source.strip():
            return ()
        clauses = []
        for part in source.split(","):
            match = re.fullmatch(r'\s*"?([a-zA-Z_][a-zA-Z_0-9]*)"?(?:\s+(ASC|DESC))?\s*', part, re.I)
            field = _mapped_field(model, match[1]) if match and part.count('"') != 1 else None
            if field is None:
                return (trusted_clause(source),)
            clauses.append(field.desc() if (match[2] or "").upper() == "DESC" else field.asc())
        return tuple(clauses)
    source = source(model) if callable(source) else source
    clauses = source if isinstance(source, (tuple, list)) else (source,)
    return tuple(mapped_clause(model, clause) for clause in clauses)


def _mapped_field(model, name):
    return getattr(model, name) if name in model.__mapper__.column_attrs else None


def _simple_clause(model, source, parameters):
    """仅匹配有限的单列历史输入；复杂条件保留专用片段，不构造 SQL 解析器。"""
    if not parameters and source.strip().upper() in {"TRUE", "FALSE", "1=1", "1=0"}:
        return true() if source.strip().upper() in {"TRUE", "1=1"} else false()
    match = re.fullmatch(r'\s*"?([a-zA-Z_][a-zA-Z_0-9]*)"?\s*(=|<>|!=|<=|>=|<|>)\s*(%s|ANY\(%s\))\s*', source, re.I)
    if match is None or len(parameters) != 1 or source.count('"') == 1:
        return None
    field = _mapped_field(model, match[1])
    if field is None or isinstance(field.type, JSONB):
        return None
    value = parameters[0]
    if match[3].upper().startswith("ANY"):
        right = any_(bindparam(None, value, type_=ARRAY(field.type), unique=True))
    else:
        right = bindparam(None, value, type_=field.type, unique=True)
    return {"=": field.__eq__, "<>": field.__ne__, "!=": field.__ne__, "<": field.__lt__,
            ">": field.__gt__, "<=": field.__le__, ">=": field.__ge__}[match[2]](right)


_MISSING = object()
ROW_VERSION = cast(literal_column("xmin"), Text)


def promoted_values(spec, values):
    """历史 JSONB 提升列接收 JSON 文本，保留由 PostgreSQL 解析/报错。"""
    normalized = dict(values)
    for name, value in values.items():
        if not spec.promoted.get(name, "").startswith("JSONB"):
            continue
        if isinstance(value, str):
            normalized[name] = cast(bindparam(None, value, type_=Text), JSONB)
        elif value is None:
            normalized[name] = null()
    return normalized


def patch_values(spec, model, changes, *, remove_data_keys=()):
    from core.storage import records
    promoted, rest = records._split(spec, dict(changes or {}), partial=True)
    values = promoted_values(spec, promoted)
    keys = tuple(dict.fromkeys(str(key) for key in remove_data_keys if str(key)))
    data = model.data
    if rest:
        data = data.op("||")(bindparam("record_patch_data", rest, type_=JSONB))
    if keys:
        data = data.op("-")(bindparam("record_remove_keys", list(keys), type_=ARRAY(Text)))
    if rest or keys:
        values["data"] = data
    if "updated_at" not in promoted:
        values["updated_at"] = records._now()
    return values
