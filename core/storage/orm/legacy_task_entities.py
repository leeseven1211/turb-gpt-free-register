"""历史账号任务显式映射及独立 schema 的会话边界。"""
from contextlib import contextmanager

from sqlalchemy import FetchedValue, Integer, Text, insert, null, select, update
from sqlalchemy.orm import mapped_column

from core.storage.orm.base import Base
from core.storage.orm.operation_entities import _entity
from core.storage.orm.operation_commands import columns
from core.storage.orm.session import orm_session


LegacyTask = _entity(
    "LegacyTask", "account_action_tasks",
    text="task_uuid batch_id task_type email_snapshot trigger status validation_method network_route "
         "proxy_mode proxy_provider proxy_region proxy_used error queued_at started_at finished_at log_file",
    bigint="account_id", integer="duration_ms", json="result_summary",
)
LegacyEvent = _entity(
    "LegacyEvent", "account_action_events",
    text="created_at level stage message event_type visibility", bigint="task_id", json="detail",
)


class LegacyBatch(Base):
    __tablename__ = "account_action_batches"
    __table_args__ = {"schema": "turb"}
    id = mapped_column(Text, primary_key=True)
    action_type = mapped_column(Text)
    trigger = mapped_column(Text)
    total_count = mapped_column(Integer, server_default=FetchedValue())
    queued_count = mapped_column(Integer, server_default=FetchedValue())
    running_count = mapped_column(Integer, server_default=FetchedValue())
    success_count = mapped_column(Integer, server_default=FetchedValue())
    failed_count = mapped_column(Integer, server_default=FetchedValue())
    created_at = mapped_column(Text)
    completed_at = mapped_column(Text, nullable=True)


@contextmanager
def legacy_session(connection):
    from core.storage.operations import legacy_task_store as legacy
    legacy._schema()  # 保留历史可替换 schema 的标识符验证。
    with orm_session(connection) as session:
        session.bind.execution_options(schema_translate_map={"turb": legacy._SCHEMA})
        yield session


def read(connection, model, *conditions, fields=None):
    with legacy_session(connection) as session:
        statement = select(*(fields or columns(model))).where(*conditions)
        return [dict(row) for row in session.execute(statement).mappings()]


def add(connection, model, values, *, returning=True):
    with legacy_session(connection) as session:
        statement = insert(model).values(**_values(values))
        if returning:
            return session.scalar(statement.returning(model.id))
        session.execute(statement)


def change(connection, model, values, *conditions):
    with legacy_session(connection) as session:
        session.execute(update(model).values(**_values(values)).where(*conditions),
                        execution_options={"synchronize_session": False})


def _values(values):
    # 兼容表原入口的 None 表示 SQL NULL，实际 JSON null 仍由值自身表达。
    return {key: null() if key in {"detail", "result_summary"} and value is None else value
            for key, value in values.items()}
