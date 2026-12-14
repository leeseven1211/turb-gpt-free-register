"""批量命令的启动恢复候选及队列汇总读取。"""

from sqlalchemy import select, func, and_, cast, Text
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import OperationMutationCommand as Command
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease
from core.storage.operations import common


def list_recoverable_commands(
    operations: tuple[str, ...], *, limit: int = 100, task_types: tuple[str, ...] = ("bulk_mutation",)
) -> list[dict]:
    """Only the current attempt of a native orphan with released ownership may resume."""
    from core.storage.operations.bulk_mutations import init

    init()
    with common._connect() as conn, conn.cursor() as cur:
        orm_result = orm.execute(
            cur,
            select(Command.task_id, Run.id.label("run_id"))
            .select_from(Task)
            .join(Run, and_(Run.id == Task.last_run_id, Run.task_id == Task.id))
            .join(
                Command,
                and_(Command.task_id == Task.id, Run.data["command_id"].astext == cast(Command.id, Text)),
            )
            .where(
                Task.task_type.in_(task_types),
                Task.source_system == "native_operations",
                Task.status == "interrupted",
                Run.status == "interrupted",
                Run.result_summary["recovery_reason"].astext == "worker_restart",
                Run.cancel_requested_at.is_(None),
                Command.operation.in_(operations),
                ~select(Permit.permit_id)
                .where(Permit.run_id == Run.id, Permit.released_at.is_(None))
                .exists(),
                ~select(Lease.account_id)
                .where(Lease.run_id == Run.id, Lease.expires_at > func.now())
                .exists(),
            )
            .order_by(Run.id)
            .limit(limit),
        )
        return list(orm_result.fetchall())


def queue_counts() -> dict:
    """Aggregate live queue facts without fetching command payloads or receipts."""
    from core.storage.operations.bulk_mutations import init

    init()
    with common._connect() as conn, conn.cursor() as cur:
        orm_result = orm.execute(
            cur,
            select(
                func.count().filter(Task.status == "queued").label("queued_commands"),
                func.count()
                .filter(Task.status.in_(["running", "cancelling", "settling", "stopping"]))
                .label("active_commands"),
            ).where(
                Task.task_type.in_(["bulk_mutation", "task_terminate_bulk"]),
                Task.source_system == "native_operations",
                Task.status.in_(["queued", "running", "cancelling", "settling", "stopping"]),
            ),
        )
        return dict(orm_result.fetchone())
