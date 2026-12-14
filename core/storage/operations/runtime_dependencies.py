"""任务依赖登记、领取和回执。"""
from __future__ import annotations
from datetime import timedelta
from sqlalchemy import Text, cast, exists, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_runtime_entities import OperationDependency as Dependency
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.legacy_task_entities import LegacyTask

import logging
from contextlib import nullcontext
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema


logger = logging.getLogger('core.storage.operation')


def register_task_dependency(
    *,
    parent_source_system: str,
    parent_source_id: str,
    child_source_system: str,
    child_source_id: str,
    dependency_type: str,
    payload: dict | None = None,
    expected_parent_run_id: int | None = None,
) -> dict:
    """Persist a parent/child handoff without coupling two ID namespaces.

    During the migration window a completion coordinator may still be a
    legacy ``account_action_tasks`` row while its Codex child is a native
    operation.  The dependency table is intentionally source-keyed instead
    of using a misleading cross-table foreign key.  Repeating the registration
    is idempotent and never resets an already-ready/completed child.
    """
    _schema.init_operation_schema()
    parent_system = _common._text(parent_source_system, 120)
    parent_id = _common._text(parent_source_id, 240)
    child_system = _common._text(child_source_system, 120)
    child_id = _common._text(child_source_id, 240)
    dependency = _common._text(dependency_type, 120)
    with _common._connect() as conn, conn.cursor() as cur, bulk_execution.dependency_update(bulk_fact_work(conn), payload=payload):
        if expected_parent_run_id is not None:
            # Existing source ids can be synthetic; the original Run is the
            # unambiguous native parent identity and same-transaction CAS.
            entity_row = entities.first(conn, select(Task.last_run_id, Task.source_system, Task.source_id, Task.id).join(
                Run, Run.task_id == Task.id).where(Run.id == int(expected_parent_run_id)).with_for_update(of=Task))
            parent=entity_row
            matches_source=(parent and str(parent['source_system'])==parent_system
                and (str(parent['source_id'])==parent_id or str(parent['id'])==parent_id))
            if (not matches_source or int(parent.get('last_run_id') or 0)!=int(expected_parent_run_id)):
                return {'status':'superseded','dependency_stale':True,
                        'expected_parent_run_id':int(expected_parent_run_id)}
        statement = insert(Dependency).values(parent_source_system=parent_system, parent_source_id=parent_id,
            child_source_system=child_system, child_source_id=child_id, dependency_type=dependency,
            payload=entities.payload(payload or {}))
        entity_row = entities.first(conn, statement.on_conflict_do_update(
            index_elements=[Dependency.parent_source_system, Dependency.parent_source_id, Dependency.child_source_system,
                            Dependency.child_source_id, Dependency.dependency_type],
            set_={'payload': statement.excluded.payload, 'updated_at': func.now()},
        ).returning(*entities.columns(Dependency)))
        row = dict(entity_row)
        # A fast child can reach a terminal state before the parent finishes
        # recording this handoff. Resolve that race at registration time so a
        # completed child never leaves a permanent ``waiting`` dependency.
        child = None
        try:
            child_number = int(child_id)
        except (TypeError, ValueError):
            child_number = None
        if child_system in {"native_operations", "webui_runtime"} and child_number is not None:
            entity_row = entities.first(conn, select(Task.status.label('task_status'), Run.status.label('run_status'),
                Run.result_summary).outerjoin(Run, Run.id == Task.last_run_id).where(
                Task.id == child_number, Task.source_system == child_system))
            child = entity_row
        elif child_system == "account_action_tasks" and child_number is not None:
            entity_row = entities.first(conn, select(LegacyTask.status, LegacyTask.result_summary).where(
                LegacyTask.id == child_number))
            child = entity_row
        else:
            entity_row = entities.first(conn, select(Task.status.label('task_status'), Run.status.label('run_status'),
                Run.result_summary).outerjoin(Run, Run.id == Task.last_run_id).where(
                Task.source_system == child_system, Task.source_id == child_id))
            child = entity_row
        if child:
            child_status = _common._status(child.get("run_status") or child.get("task_status") or child.get("status"))
            if child_status in _common._TERMINAL_STATUSES and str(row.get("status") or "") == "waiting":
                entity_row = entities.first(conn, update(Dependency).where(Dependency.id == int(row["id"]),
                    Dependency.status == 'waiting').values(status='ready', child_status=child_status,
                    child_result=entities.payload(_common._decode(child.get("result_summary")) or {}),
                    ready_at=func.now(), next_attempt_at=None, updated_at=func.now()).returning(*entities.columns(Dependency)))
                row = dict(entity_row or row)
        return _common._row(row) or {}


def mark_task_dependency_ready(
    *,
    child_source_system: str,
    child_source_id: str,
    child_status: str,
    child_result: dict | None = None,
    conn=None,
) -> list[dict]:
    """Make all waiting parents recoverably ready after a child reaches a terminal state."""
    if conn is None:
        _schema.init_operation_schema()
    status_value = _common._status(child_status)
    if status_value not in _common._TERMINAL_STATUSES:
        return []
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur:
        entity_rows = entities.rows(conn, update(Dependency).where(Dependency.status == 'waiting',
            Dependency.child_source_system == _common._text(child_source_system, 120),
            Dependency.child_source_id == _common._text(child_source_id, 240)).values(
            status='ready', child_status=status_value, child_result=entities.payload(child_result or {}),
            ready_at=func.now(), next_attempt_at=None, last_error=None, updated_at=func.now(),
        ).returning(*entities.columns(Dependency)))
        return [_common._row(dict(row)) or {} for row in entity_rows]


def list_ready_task_dependencies(*, limit: int = 100, initialize: bool = True) -> list[dict]:
    """Read ready handoffs; callers claim them with :func:`claim_task_dependency`."""
    if initialize:
        _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        entity_rows = entities.rows(conn, select(*entities.columns(Dependency)).where(
            Dependency.status == 'ready', or_(Dependency.next_attempt_at.is_(None), Dependency.next_attempt_at <= func.now()),
        ).order_by(Dependency.next_attempt_at.nulls_first(), Dependency.ready_at.nulls_first(), Dependency.id).limit(
            max(1, min(5000, int(limit or 100)))))
        return [_common._row(dict(row)) or {} for row in entity_rows]


def claim_task_dependency(dependency_id: int, *, initialize: bool = True, conn=None) -> dict | None:
    """Atomically claim one ready handoff so restart/reconcile cannot double-run it."""
    if initialize and conn is None:
        _schema.init_operation_schema()
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur, bulk_execution.dependency_update(bulk_fact_work(conn), dependency_id=dependency_id):
        occupied = exists(select(Permit.permit_id).where(
            Permit.execution_key == 'operation_dependency:' + cast(Dependency.id, Text), Permit.released_at.is_(None)))
        entities.change(conn, update(Dependency).where(Dependency.status == 'running',
            Dependency.updated_at < func.now() - timedelta(minutes=15), ~occupied,
        ).values(status='ready', next_attempt_at=None, updated_at=func.now()))
        entity_row = entities.first(conn, update(Dependency).where(Dependency.id == int(dependency_id),
            Dependency.status == 'ready', or_(Dependency.next_attempt_at.is_(None), Dependency.next_attempt_at <= func.now()),
        ).values(status='running', attempts=Dependency.attempts + 1, next_attempt_at=None,
            updated_at=func.now()).returning(*entities.columns(Dependency)))
        row = entity_row
        return _common._row(dict(row)) if row else None


def complete_task_dependency(
    dependency_id: int,
    *,
    success: bool,
    error: str | None = None,
) -> bool:
    """Ack a claimed handoff; failed continuation remains retryable as ``ready``."""
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur, bulk_execution.dependency_update(bulk_fact_work(conn), dependency_id=dependency_id):
        entity_count = entities.change(conn, update(Dependency).where(Dependency.id == int(dependency_id),
            Dependency.status == 'running').values(status="completed" if success else "ready",
            last_error=_common._text(error, 1200) or None, completed_at=func.now() if success else None,
            next_attempt_at=None if success else func.now() + timedelta(seconds=1),
            ready_at=Dependency.ready_at if success else func.coalesce(Dependency.ready_at, func.now()),
            updated_at=func.now()))
        return entity_count > 0


def _notify_parent_dependency_after_finish(result, status_value, dependency_result, run_id):
    """Run 终态提交后通知父依赖，失败由后台恢复。"""
    from core.storage.operations import runtime

    try:
        ready_dependencies = runtime.mark_task_dependency_ready(
            child_source_system=str(result.get("source_system") or "native_operations"),
            child_source_id=str(result["task_id"]),
            child_status=str(result.get("status") or status_value),
            child_result=dependency_result,
        )
        if ready_dependencies:
            from core.operations import task_gateway

            for dependency in ready_dependencies:
                task_gateway.notify_dependency_ready(dependency)
    except Exception:
        # A dependency projection is a follow-up; never turn a completed
        # remote operation into a failure merely because its wakeup failed.
        logger.exception("写入父任务依赖 ready 状态失败：run_id=%s", run_id)
