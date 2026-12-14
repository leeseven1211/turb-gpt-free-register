"""共享行表的表达式与既有可信谓词适配，事务仍归调用方。"""
from contextlib import contextmanager
import re

from sqlalchemy import Text, bindparam, cast, literal_column, null, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

from core.storage.orm.session import orm_session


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

    只适配既有可信 SQL，不解析或改写运算符。百分号与冒号在编译后恢复原值，
    参数始终独立绑定；JSON 路径、显式类型转换与复杂排序保持原语义。
    """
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
