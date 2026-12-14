"""执行准入所需的队列和批次额度读取。"""
from __future__ import annotations

from psycopg.rows import dict_row

from core.storage.orm.array_predicates import array_member
from core.storage import postgres, records
from core.storage.operations import store
from sqlalchemy import Text, cast, func, literal, or_, select
from core.storage.orm.operation_bulk_models import OperationBatchControl as BatchControl, OperationRunLink as RunLink, OperationTargetRound as TargetRound
from core.storage.orm.operation_commands import first, jsonb_object, rows as entity_rows
from core.storage.orm.operation_entities import OperationBatch, OperationRun, OperationTask
from core.storage.orm.operation_runtime_entities import OperationDependency
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import row_session


def operation_batch_worker_limit(conn, batch_id: int) -> int | None:
    row = first(conn, select(OperationBatch.data["workers"].astext.label("workers")).where(OperationBatch.id == batch_id))
    return int(row["workers"]) if row and row["workers"] else None


def read_managed_batch_limit(conn, run_id: int) -> dict | None:
    return first(conn, select(BatchControl.batch_id, BatchControl.desired_workers).join(
        TargetRound, TargetRound.batch_id == BatchControl.batch_id,
    ).join(RunLink, RunLink.target_round_id == TargetRound.id).where(
        RunLink.run_id == run_id, RunLink.relation.in_(("owned_root", "owned_child", "owned_continuation")),
    ))


def read_managed_batch_limits(conn, managed_ids: list[int]) -> dict[int, dict]:
    selected = entity_rows(conn, select(RunLink.run_id, BatchControl.batch_id, BatchControl.desired_workers).join(
        TargetRound, TargetRound.id == RunLink.target_round_id,
    ).join(BatchControl, BatchControl.batch_id == TargetRound.batch_id).where(
        array_member(RunLink.run_id, managed_ids), RunLink.relation.in_(("owned_root", "owned_child", "owned_continuation")),
    ))
    return {int(row["run_id"]): row for row in selected}


def read_queued_counts() -> tuple[list[dict], int]:
    store.init()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        driver = OperationRun.data["registration_driver"].astext
        rows = entity_rows(conn, select(OperationTask.task_type, jsonb_object("registration_driver", driver).label("data"),
            func.count().label("queued"), func.min(OperationRun.created_at).label("oldest")).join(
                OperationTask, OperationTask.last_run_id == OperationRun.id,
            ).where(OperationRun.status == "queued", OperationRun.cancel_requested_at.is_(None),
                    or_(OperationRun.next_attempt_at.is_(None), OperationRun.next_attempt_at <= func.now()),
                    OperationRun.source_system != "registration_jobs").group_by(OperationTask.task_type, driver))
        scheduled = first(conn, select(func.count().label("count")).select_from(OperationRun).join(
            OperationTask, OperationTask.last_run_id == OperationRun.id,
        ).where(OperationRun.status == "queued", OperationRun.cancel_requested_at.is_(None),
                OperationRun.next_attempt_at > func.now()))["count"]
        job = record_model(records.JOBS)
        job_driver = job.data[("config_snapshot", "registration_driver")].astext
        batch = (literal("registration:") + func.coalesce(func.nullif(job.batch_id, ""), cast(job.id, Text))).label("batch_key")
        batch_limit = job.data["batch_workers"].astext.label("batch_limit")
        with row_session(conn) as session:
            registration = session.execute(select(job.job_type.label("task_type"), jsonb_object("registration_driver", job_driver).label("data"),
                batch, batch_limit, func.count().label("queued"), func.min(job.created_at).label("oldest")
            ).where(job.status == "pending").group_by(job.job_type, job_driver, batch, batch_limit)).mappings().all()
        for row in registration:
            row = dict(row)
            if row["task_type"] == "twofa_retry":
                row["task_type"] = "account_setup_retry"
            rows.append(row)
        dependency = first(conn, select(func.count().label("queued"), func.min(OperationDependency.created_at).label("oldest")).where(
            OperationDependency.status == "ready",
        ))
        if dependency["queued"]:
            rows.append({"task_type": "account_setup_retry", "data": {}, **dependency})
    return rows, scheduled
