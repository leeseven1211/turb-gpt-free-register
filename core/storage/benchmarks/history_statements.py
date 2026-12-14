"""终态历史集合建数的映射语句，保持原有五次执行及单事务。"""
from datetime import timedelta
from sqlalchemy import BigInteger, Interval, Text, bindparam, cast, column, func, insert, literal, select, update
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.sql.elements import Grouping

from core.storage.orm.operation_entities import OperationBatch as Batch, OperationRun as Run, OperationTask as Task


def history_statements(*, rows, token, batch_id, account_ids):
    source_system = "performance_history"
    task_prefix = f"{token}:task:%"
    series = func.generate_series(0, rows - 1).table_valued(column("ordinal", BigInteger)).render_derived()
    ordinal = series.c.ordinal
    ids = Grouping(bindparam("account_ids", account_ids, type_=ARRAY(BigInteger)))
    account_id = ids[func.mod(ordinal, len(account_ids)) + 1]
    created_at = func.now() - ordinal * literal(timedelta(seconds=1), type_=Interval)
    task_values = {
        "task_uuid": func.concat(token, "-task-", cast(ordinal, Text)),
        "source_system": literal(source_system), "source_id": func.concat(token, ":task:", cast(ordinal, Text)),
        "batch_id": literal(batch_id), "task_type": literal("performance.history"),
        "target_type": literal("account"), "target_id": account_id, "account_id": account_id,
        "email_snapshot": func.concat("performance-history-", cast(ordinal, Text), "@example.test"),
        "requested_action": literal("performance.history"), "status": literal("success"),
        "target_status": literal("completed"), "current_stage": literal("complete"),
        "next_actions": literal([], type_=JSONB), "trigger": literal("performance_history"),
        "created_at": created_at, "updated_at": created_at, "completed_at": created_at,
        "data": func.jsonb_build_object("synthetic", True, "network", "none", "terminal_history", True, "ordinal", ordinal),
    }
    tasks = insert(Task).from_select(list(task_values), select(*task_values.values()))
    task_filter = (Task.batch_id == batch_id, Task.source_system == source_system, Task.source_id.like(task_prefix))
    run_values = {
        "run_uuid": func.concat(token, "-run-", cast(Task.id, Text)), "task_id": Task.id,
        "run_no": literal(1), "source_system": literal(source_system),
        "source_id": func.concat(token, ":run:", cast(Task.id, Text)), "status": literal("success"),
        "batch_id": Task.batch_id, "account_id": Task.account_id,
        "resource_family": literal("openai_interactive"),
        "cancellation_token": func.concat(token, "-cancel-", cast(Task.id, Text)),
        "progress_stage": literal("complete"), "progress_steps": literal({}, type_=JSONB),
        "started_at": Task.created_at, "completed_at": Task.completed_at, "duration_ms": literal(1),
        "result_summary": literal({"synthetic": True, "network": "none", "terminal_history": True}, type_=JSONB),
        "created_at": Task.created_at, "data": Task.data,
    }
    runs = insert(Run).from_select(list(run_values), select(*run_values.values()).where(*task_filter))
    run_filter = (Run.batch_id == batch_id, Run.source_system == source_system, Run.source_id.like(f"{token}:run:%"))
    link = update(Task).values(last_run_id=Run.id).where(
        Run.task_id == Task.id, Run.source_system == source_system,
        Run.source_id.like(f"{token}:run:%"), Task.batch_id == batch_id)
    batch = update(Batch).where(Batch.id == batch_id).values(
        status="success", queued_count=0, running_count=0, success_count=rows, completed_at=func.now(),
        data=Batch.data.concat(literal({"synthetic": True, "network": "none", "terminal_history": True}, type_=JSONB)))
    counts = select(
        select(func.count()).select_from(Task).where(*task_filter).scalar_subquery(),
        select(func.count()).select_from(Run).where(*run_filter).scalar_subquery(),
        select(func.count()).select_from(Task).where(*task_filter, Task.last_run_id.is_not(None)).scalar_subquery(),
    )
    return tasks, runs, link, batch, counts
