"""历史注册来源表的显式窄映射；来源列契约固定，不反射数据库。"""

from functools import lru_cache
import re

from sqlalchemy import BigInteger, Column, MetaData, Table, Text
from sqlalchemy.orm import registry

_IDENT = r'(?:"(?:[^"]|"")+"|[A-Za-z_][A-Za-z0-9_]*)'
_QUALIFIED = re.compile(rf"^({_IDENT})\.({_IDENT})$")
_REGISTRY = registry(metadata=MetaData())


@lru_cache(maxsize=32)
def registration_source_model(qualified: str):
    """仅接受已有内部签名的 schema.table；固定映射四个读取字段。"""
    match = _QUALIFIED.fullmatch(qualified)
    if match is None:
        raise ValueError("历史注册来源必须为限定表名")
    schema, name = (
        part[1:-1].replace('""', '"') if part.startswith('"') else part.lower() for part in match.groups()
    )
    table = Table(
        name,
        MetaData(),
        Column("id", BigInteger, primary_key=True),
        Column("account_id", BigInteger),
        Column("email", Text),
        Column("job_type", Text),
        Column("status", Text),
        schema=schema,
    )
    model = type("HistoricalRegistrationSource", (), {})
    _REGISTRY.map_imperatively(model, table)
    return model
