"""由行表的唯一结构契约建立映射；不反射数据库、不执行 DDL。"""
from threading import RLock

from sqlalchemy import BigInteger, Boolean, Date, DateTime, Float, Identity, Integer, Text
from sqlalchemy import FetchedValue
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import deferred, mapped_column

from core.storage.orm.base import Base
from core.storage.record_tables import ALL_TABLES


class _DatabaseBoolean(Boolean):
    """保留 PostgreSQL 对历史布尔输入的转换与原生错误类型。"""
    def bind_processor(self, dialect):
        return None


def _type(declaration):
    name = declaration.split()[0]
    types = {
        "TEXT": Text, "BIGINT": BigInteger, "INTEGER": Integer, "BOOLEAN": _DatabaseBoolean,
        "DOUBLE": Float, "DATE": Date,
        "TIMESTAMPTZ": lambda: DateTime(timezone=True),
        "JSONB": lambda: JSONB(none_as_null=True),
    }
    column_type = types[name]()
    return column_type if name == "JSONB" else column_type.evaluates_none()


def _model(spec, *, schema="turb"):
    fields = {
        "__tablename__": spec.name,
        "__table_args__": {"schema": schema},
        # 只读回主键，不为服务端默认值增加 RETURNING 或 SELECT。
        "__mapper_args__": {"eager_defaults": False},
        "id": mapped_column(BigInteger, Identity(), primary_key=True),
        "data": mapped_column(JSONB(none_as_null=True), nullable=False, server_default=FetchedValue()),
    }
    for name, declaration in spec.promoted.items():
        # FetchedValue 仅说明默认值由既有数据库负责；不创建默认值/迁移。
        # evaluates_none 保留历史显式 None，缺字段则完全省略 INSERT 列。
        fields[name] = mapped_column(
            _type(declaration), nullable="NOT NULL" not in declaration,
            server_default=FetchedValue(),
        )
    for name, declaration in spec.generated.items():
        # 生成列供专用查询使用，业务扁平字典从不返回，也不能触发隐式懒加载。
        fields[name] = deferred(mapped_column(
            _type(declaration), server_default=FetchedValue(), server_onupdate=FetchedValue(),
        ), raiseload=True)
    class_name = "AccountIdentity" if spec.name == "registered_accounts" else "".join(
        part.title() for part in spec.name.split("_")
    )
    return type(class_name if schema == "turb" else f"{class_name}RecordDomain", (Base,), fields)


MODELS = {spec.name: _model(spec) for spec in ALL_TABLES}
AccountIdentity = MODELS["registered_accounts"]
_MODEL_LOCK = RLock()
_RECORD_DOMAIN_MODELS = {}


def record_model(spec, *, schema="turb"):
    """跨任务域语句显式选 record 占位，默认映射保持历史调用契约。"""
    if schema not in {"turb", "record"}:
        raise ValueError("不支持的行表 schema 占位")
    models = MODELS if schema == "turb" else _RECORD_DOMAIN_MODELS
    with _MODEL_LOCK:
        if spec.name not in models:
            # 兼容历史显式 TableSpec；只声明映射，表仍须由原拥有者先建立。
            models[spec.name] = _model(spec, schema=schema)
        return models[spec.name]


def entity_row(spec, entity):
    """只在会话内复制已加载字段，出层后不携带 ORM 状态。"""
    return {name: getattr(entity, name) for name in ("id", *spec.promoted, "data")}
