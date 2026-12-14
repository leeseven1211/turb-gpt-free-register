"""跨业务 schema 的显式任务映射，复用原事务和领域 schema 选择。"""
from sqlalchemy import MetaData
from sqlalchemy.orm import registry

from core.storage import postgres
from core.storage.operations import common
from core.storage.orm.operation_entities import OperationRun, OperationTask, OperationBatch
from core.storage.orm.operation_runtime_entities import AccountOperationLease, OperationBatchItem
from core.storage.orm.session import orm_session

_REGISTRY = registry(metadata=MetaData())


def _mapped(original):
    table = original.__table__.to_metadata(_REGISTRY.metadata, schema="cleanbiz_operation")
    model = type(f"Cleanbiz{original.__name__}", (), {})
    _REGISTRY.map_imperatively(model, table)
    return model


Run = _mapped(OperationRun)
Task = _mapped(OperationTask)
Batch = _mapped(OperationBatch)
Lease = _mapped(AccountOperationLease)
BatchItem = _mapped(OperationBatchItem)


def rows(connection, statement):
    with orm_session(connection) as session:
        session.connection().execution_options(schema_translate_map={
            "turb": postgres.schema_name(), "cleanbiz_operation": common._schema_name(),
        })
        return [dict(row) for row in session.execute(statement.execution_options(synchronize_session=False)).mappings()]


def execute(connection, statement):
    with orm_session(connection) as session:
        session.connection().execution_options(schema_translate_map={
            "turb": postgres.schema_name(), "cleanbiz_operation": common._schema_name(),
        })
        return session.execute(statement.execution_options(synchronize_session=False)).rowcount
