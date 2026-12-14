"""任务与注册集合锁的映射语句执行，复用调用方事务与动态领域 schema。"""

from sqlalchemy import select, update, func, cast, Text, or_, and_, case
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.orm import aliased

from core.storage import postgres, records
from core.storage.orm.bulk_commands import BulkResult, execute as operation
from core.storage.orm.runtime_access import runtime_session, columns, any_values, recordset
from core.storage.orm.record_entities import record_model
from core.storage.orm.operation_entities import (
    OperationTask as Task,
    OperationRun as Run,
    OperationBatch as Batch,
    RegistrationAttempt as Attempt,
)
from core.storage.orm.registration_entities import RegistrationFact as Fact, RegistrationRun as FactRun
from core.storage.orm.projection_entities import OperationProjectionQueue as Queue
from core.storage.orm.operation_bulk_models import (
    OperationBatchRound as Round,
    OperationSelectionTarget as Root,
    OperationTargetRound as Target,
    OperationBatchControl as Control,
    OperationMutationCommand as Command,
    OperationSelection as Selection,
    OperationBatchControlCommand as ControlCommand,
)

Account = record_model(records.ACCOUNTS, schema="record")
Job = record_model(records.JOBS, schema="record")


def registration(cur, statement):
    """注册事实属于业务记录 schema，即使操作投影被切到历史独立 schema。"""
    with runtime_session(cur.connection, operation_schema=postgres.schema_name()) as session:
        return BulkResult(session.execute(statement, execution_options={"synchronize_session": False}))
