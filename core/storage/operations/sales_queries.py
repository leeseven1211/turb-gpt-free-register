"""销售任务的事务锁、原请求回执与作业读取。"""
from __future__ import annotations

from core.storage import postgres, records
from core.storage.operations import store as operations
from sqlalchemy import select, true
from sqlalchemy.orm import aliased
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_commands import first, rows
from core.storage.orm.record_statements import trusted_clause


def lock_sales_request(conn, key):
    records.advisory_xact_lock(conn, f"sales:{postgres.schema_name()}:{key}")


def read_sales_request(source_system, source_id, *, conn):
    latest = select(Run.id, Run.status).where(Run.task_id == Task.id).order_by(Run.run_no.desc()).limit(1).lateral()
    return first(conn, select(Task.id.label("task_id"), Task.data, latest.c.id.label("run_id"), latest.c.status).outerjoin(
        latest, true(),
    ).where(Task.source_system == source_system, Task.source_id == source_id))


def active_sales_payloads(task_type, source_system, *, conn):
    selected = rows(conn, select(Task.data).join(Run, Run.task_id == Task.id).where(
        Task.task_type == task_type, Task.source_system == source_system,
        Run.status.in_(("queued", "running", "cancelling", "settling", "stopping", "waiting")),
    ))
    return [row["data"] for row in selected]


def list_sales_job_rows(task_type, source_system, *, limit):
    operations.init()
    task = aliased(Task, name="t")
    latest = select(Run.id, Run.status, Run.result_summary, Run.error_code, Run.error_message, Run.created_at).where(
        Run.task_id == task.id,
    ).order_by(Run.run_no.desc()).limit(1).lateral()
    # 生成索引列只做谓词，不加载到实体返回值。
    statement = select(task.id, task.data, latest.c.id.label("run_id"), latest.c.status, latest.c.result_summary,
                       latest.c.error_code, latest.c.error_message, task.created_at, task.updated_at).join(
        latest, true(),
    ).where(task.task_type == task_type, task.source_system == source_system,
            trusted_clause("t.task_deleted_by_user IS FALSE")).order_by(latest.c.created_at.desc(), latest.c.id.desc()).limit(limit)
    with records.transaction() as conn:
        return rows(conn, statement)
