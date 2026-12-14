"""任务读取 ORM 的真实 SQL 和 mapper 观测，不参与运行代码。"""
from contextlib import contextmanager
from types import SimpleNamespace

from sqlalchemy import event, select
from sqlalchemy.orm import Session
from sqlalchemy.dialects import postgresql

from core.storage.orm.operation_commands import operation_session
from core.storage.orm.operation_entities import OperationTask
from tests.storage_support.orm_rows import query_count


def prime_operation_session(connection):
    """只排除一次性方言初始化，不执行存储写入。"""
    with operation_session(connection) as session:
        session.execute(select(OperationTask.id).where(False)).all()


@contextmanager
def plan_event_read():
    observed = SimpleNamespace(count=0, tables=[], parameter_sets=[])

    def executed(state):
        if state.bind_mapper is not None:
            observed.tables.append(state.bind_mapper.local_table.name)
            # 编译真实映射语句，检查 Run 集合仍作为单次数据库查询的绑定条件。
            observed.parameter_sets.append(state.statement.compile(dialect=postgresql.dialect()).params)

    event.listen(Session, "do_orm_execute", executed)
    try:
        with query_count() as queries:
            yield observed
        observed.count = queries.count
    finally:
        event.remove(Session, "do_orm_execute", executed)


def link_batch_item(connection, *, batch_id, task_id, run_id):
    """构造跨批次关联事实，用于验证两层 EXISTS 的精确关联。"""
    from sqlalchemy import insert
    from core.storage.orm.operation_runtime_entities import OperationBatchItem
    with operation_session(connection) as session:
        session.execute(insert(OperationBatchItem).values(batch_id=batch_id, task_id=task_id, run_id=run_id, ordinal=2))


def attach_plan_failures(items):
    """使用固定任务事务读取套餐证据，仅返回语句计数与映射事实。"""
    from core.storage.operations import common, store
    from tests.storage_support.isolation import require_isolated
    require_isolated()
    with common._connect() as connection:
        prime_operation_session(connection)
        with plan_event_read() as observed:
            store._attach_plan_failure_summaries(items, conn=connection)
    return observed
