"""兼容 Run 读取使用映射 JOIN；历史来源派生表达式保持原契约。"""
from sqlalchemy import literal_column, select
from sqlalchemy.orm import aliased

from core.storage.orm.legacy_task_entities import LegacyTask
from core.storage.orm.operation_commands import columns
from core.storage.orm.operation_entities import OperationRun, OperationTask
from core.storage.orm.record_entities import record_model


_FIELDS = (
    "effective_status", "effective_progress_stage", "effective_created_at", "effective_started_at",
    "effective_completed_at", "effective_created_at_sort", "effective_error_message", "effective_debug_pause",
)


def run_query(*, join_task=False, task_fields=()):
    from core.storage.operations import common
    from core.storage.operations.diagnostic_reads import stored_diagnostic_sql

    run = aliased(OperationRun, name="rr")
    task = aliased(OperationTask, name="t")
    registration = aliased(record_model(common.record_store.JOBS, schema="record"), name="registration_job")
    account = aliased(LegacyTask, name="account_task")
    derived = []
    for name in _FIELDS:
        expression = common._compatibility_run_projection_sql(fields=(name,)).removesuffix(f" AS {name}")
        derived.append(literal_column(expression).label(name))
    statement = select(*columns(run), *(getattr(task, name) for name in task_fields),
        literal_column(stored_diagnostic_sql(run_alias="rr")).label("diagnostic_check"), *derived)
    if join_task:
        statement = statement.join(task, task.id == run.task_id)
    statement = statement.outerjoin(registration, registration.id == literal_column(
        common._compatibility_source_bigint_sql("rr", "registration_jobs"),
    )).outerjoin(account, account.id == literal_column(common._compatibility_source_bigint_sql("rr", "account_action_tasks")))
    return statement, run, task
