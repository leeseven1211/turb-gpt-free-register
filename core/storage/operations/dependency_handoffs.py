"""Rollback only an admitted dependency whose business callback never started."""
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations import common
from sqlalchemy import func
from core.storage.orm.operation_runtime_entities import OperationDependency
from core.storage.orm.operation_commands import change
from sqlalchemy import select
from core.storage.orm.execution_entities import ExecutionPermit
from core.storage.orm.runtime_access import first as permit_first


def requeue_dependency(dependency_id: int, *, permit_id: str, execution_id: str,
                       attempts: int, reason: str) -> bool:
    # Dependencies have no execution_id column. The existing unreleased permit
    # plus the exact claimed attempt fences this transition without new DDL.
    with common._connect() as conn, conn.cursor() as cur, bulk_execution.dependency_update(
            bulk_fact_work(conn), dependency_id=int(dependency_id)):
        locked = permit_first(conn, select(ExecutionPermit.permit_id).where(
            ExecutionPermit.permit_id == str(permit_id), ExecutionPermit.execution_id == str(execution_id),
            ExecutionPermit.execution_key == f"operation_dependency:{int(dependency_id)}", ExecutionPermit.released_at.is_(None),
        ).with_for_update(), permit_schema=common._schema_name())
        if locked is None:
            return False
        return change(conn, OperationDependency, {
            "status": "ready", "attempts": func.greatest(OperationDependency.attempts - 1, 0),
            "next_attempt_at": None, "last_error": str(reason)[:500], "updated_at": func.now(),
        }, OperationDependency.id == int(dependency_id), OperationDependency.status == "running",
            OperationDependency.attempts == int(attempts)) > 0
