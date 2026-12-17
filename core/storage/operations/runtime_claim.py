"""领取和延期已有执行代际。"""
from __future__ import annotations
from sqlalchemy import and_, bindparam, case, delete, exists, func, literal_column, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import aliased
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task, OperationEvent as Event
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt

import uuid
from collections.abc import Mapping
from contextlib import nullcontext
from typing import Any
from core.storage import records as record_store
from core.operations import run_log as task_run_log
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema
from core.storage.operations.runtime_terminal_evidence import _finish_deactivated_before_execution
from core.storage.operations.remote_checkpoint_fence import _remote_checkpoint_fence
from core.storage.operations.managed_claim import _lock_context, _record_claim

def claim_run(run_id: int, *, execution_id: str, worker_pid: int, conn=None) -> dict | None:
    """仅一个进程能把 queued attempt 原子认领为 running。"""
    if conn is None:
        _schema.init_operation_schema()
    external_connection = conn is not None
    blocked_before_execution = False
    result: dict | None = None
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur:
        managed = _lock_context(conn, int(run_id))
        entity_row = entities.first(conn, select(*entities.columns(Run)).where(Run.id == int(run_id),
            Run.status == 'queued', Run.cancel_requested_at.is_(None),
            or_(Run.next_attempt_at.is_(None), Run.next_attempt_at <= func.now())).with_for_update())
        run = entity_row
        if not run:
            return None
        account_id = int(run.get("account_id") or 0)
        account = managed.account if managed else None
        fast_claim = (managed is not None and not _common._account_is_deactivated(account)
                      and managed.target["admission_state"] not in ("not_executed", "cancelled"))
        if account_id and not fast_claim:
            # 准入事务内核验账号互斥，不能认领后才在 worker 中等待账号资源。
            occupied = exists(select(Permit.permit_id).where(Permit.run_id == Lease.run_id, Permit.released_at.is_(None)))
            entity_row = entities.first(conn, select(Lease.run_id).where(Lease.account_id == account_id,
                Lease.resource_family == str(run.get("resource_family") or "openai_interactive"), Lease.run_id != int(run_id),
                or_(Lease.expires_at > func.now(), occupied)))
            if entity_row:
                from core.storage.operations.permits import ClaimUnavailable

                raise ClaimUnavailable("account_busy")
        if not managed and account_id:
            account = record_store.get_row(record_store.ACCOUNTS, account_id, conn=conn, for_update=True)
        started_at = _claim_start(run) if external_connection else func.coalesce(Run.started_at, func.now())
        if fast_claim:
            from core.storage.operations.managed_claim_writes import _claim_running

            run = _claim_running(conn, managed, run, execution_id=execution_id,
                                 worker_pid=worker_pid, started_at=started_at)
            if not run:
                return None
            result = _claimed_result(conn, run, managed)
        elif _common._account_is_deactivated(account):
            entity_row = entities.first(conn, update(Run).where(Run.id == int(run_id), Run.status == 'queued').values(
                status='settling', execution_id=str(execution_id), worker_pid=int(worker_pid), next_attempt_at=None,
                started_at=started_at, heartbeat_at=func.now(), progress_stage='preflight')
                .returning(*entities.columns(Run)))
            run = entity_row
            entities.change(conn, update(Task).where(Task.id == int(run["task_id"])).values(
                status='settling', current_stage='preflight', updated_at=func.now()))
            blocked_before_execution = True
            if external_connection:
                result = _claimed_result(conn, run, managed)
                result["_deactivated_before_execution"] = True
        else:
            entity_row = entities.first(conn, update(Run).where(Run.id == int(run_id), Run.status == 'queued',
                Run.cancel_requested_at.is_(None)).values(status='running', execution_id=str(execution_id), worker_pid=int(worker_pid),
                next_attempt_at=None, started_at=started_at, heartbeat_at=func.now(),
                progress_stage='preflight').returning(*entities.columns(Run)))
            run = entity_row
            if not run:
                return None
            entities.change(conn, update(Task).where(Task.id == int(run["task_id"])).values(
                status='running', current_stage='preflight', updated_at=func.now()))
            event_uuid = uuid.uuid4().hex
            entities.change(conn, insert(Event).values(event_uuid=event_uuid, task_id=int(run["task_id"]), run_id=int(run_id),
                source_system=str(run.get("source_system") or "native_operations"), source_id=event_uuid, level='INFO',
                stage='queued', event_type='run.running', message='任务开始执行', detail={}))
            result = _claimed_result(conn, run, managed)
        if managed and not fast_claim:
            _record_claim(conn, managed, int(run_id), str(execution_id))
    if external_connection:
        return result
    if blocked_before_execution:
        _finish_deactivated_before_execution(
            int(run_id),
            execution_id=str(execution_id),
        )
        return None
    if not result:
        return None
    task_run_log.append(
        result.get("log_file"), level="INFO", message="任务开始执行",
        task_id=int(result["task_id"]), run_id=int(run_id), stage="queued", event_type="run.running",
    )
    return result


def _claimed_result(conn, run: dict, managed) -> dict:
    if managed:
        return _common._row(dict(run, **(managed.task or {}))) or {}
    row = entities.first(conn, select(*entities.columns(Run), Task.task_uuid, Task.task_type,
        Task.email_snapshot, Task.trigger, Task.parent_task_id)
        .join(Task, Task.id == Run.task_id).where(Run.id == int(run["id"])))
    return _common._row(dict(row)) or {}


def _claim_start(run):
    """仅在重领时撤销未开工计时，排队期间保留控制和取消判断所用的起点。"""
    if run["started_at"] is None or run["progress_stage"] != "dispatch":
        return func.coalesce(Run.started_at, func.now())

    from core.storage.operations import permits

    # 许可和首次认领在同一事务使用 now()。精确绑定该起点的许可和已提交回执，
    # 避免重领后一次未开工回队抹掉之前已进入业务流程的时间。
    later = aliased(Receipt)
    business_started = exists(select(later.id).where(
        later.domain_id == Receipt.domain_id, later.run_uuid == Receipt.run_uuid,
        later.id > Receipt.id, later.transition_subtype != "unstarted_rollback",
    ))
    unstarted = exists(select(Receipt.id).join(Permit, and_(
        Permit.permit_id == Receipt.permit_id, Permit.execution_id == Receipt.execution_id,
        Permit.run_id == Receipt.run_id,
    )).where(
        Receipt.domain_id == permits._settlement_domain().domain_id,
        Receipt.run_uuid == run["run_uuid"], Receipt.run_id == run["id"], Receipt.task_id == run["task_id"],
        Receipt.transition_kind == "defer", Receipt.transition_subtype == "unstarted_rollback",
        Permit.acquired_at == run["started_at"], ~business_started,
    ))
    return case((unstarted, func.now()), else_=Run.started_at)


def requeue_claimed_run(
    run_id: int,
    *,
    execution_id: str,
    reason: str,
    delay_seconds: float = 1.0,
    data: Mapping[str, Any] | None = None,
    stage: str = "queued",
    lease_token: str | None = None,
    settlement_intent=None, settlement_domain=None, deadline=None,
    _settlement_conn=None,
) -> dict | None:
    """Return a claimed run to the durable queue without creating an attempt.

    A handler can reach this boundary when its account lease is temporarily
    held by another worker.  The transition is guarded by the execution id,
    so a stale worker cannot put a newer claim back into ``queued``.  A cancel
    request wins over requeue and is left for the normal terminal path.
    """
    if settlement_intent is not None:
        from core.storage.operations import settlements
        if settlement_domain is None:
            raise ValueError("settlement_domain is required")
        return settlements.submit_intent(settlement_intent, domain=settlement_domain, deadline=deadline)
    if _settlement_conn is None:
        _schema.init_operation_schema()
    delay = max(0.0, min(300.0, float(delay_seconds or 0.0)))
    patch = dict(data or {})
    if any(key in patch for key in ("remote_intent", "remote_receipt")):
        raise ValueError("延期数据不能覆盖远端请求回执")
    patch.update({"last_requeue_reason": _common._text(reason, 500), "next_attempt_delay_seconds": delay})
    stage_value = _common._text(stage, 100).strip() or "queued"
    with (_common._connect() if _settlement_conn is None else nullcontext(_settlement_conn)) as conn, conn.cursor() as cur:
        work = bulk_fact_work(conn)
        managed = bulk_execution.lock_run(work, int(run_id)) if _settlement_conn is None else None
        entity_row = entities.first(conn, select(*entities.columns(Run), Task.task_type, Task.email_snapshot, Task.trigger).join(
            Task, Task.id == Run.task_id).where(Run.id == int(run_id)).with_for_update(of=Run))
        found = entity_row
        if not found:
            raise LookupError("执行实例不存在")
        if found.get("cancel_requested_at") is not None:
            return None
        if str(found.get("status") or "") not in {"running", "cancelling"}:
            return None
        if str(found.get("execution_id") or "") != str(execution_id):
            raise PermissionError("延期执行的 execution fence 不匹配")
        entity_row = entities.first(conn, select(Lease.lease_token).where(Lease.run_id == int(run_id)))
        owned_lease = entity_row
        if lease_token is not None or owned_lease or (found.get("account_id") is not None and data is not None):
            _remote_checkpoint_fence(
                cur, int(run_id), execution_id=str(execution_id),
                lease_token=lease_token, require_lease=True,
            )
        entity_row = entities.first(conn, update(Run).where(Run.id == int(run_id), Run.status.in_(['running', 'cancelling']),
            Run.execution_id == str(execution_id), Run.cancel_requested_at.is_(None)).values(
            status='queued', execution_id=None, worker_pid=None, heartbeat_at=func.now(), progress_stage=stage_value,
            started_at=Run.started_at if data is not None or stage_value != 'queued' else None,
            next_attempt_at=func.now() + bindparam('delay', delay) * literal_column("interval '1 second'"),
            data=Run.data.op('||')(entities.payload(patch))).returning(*entities.columns(Run)))
        row = entity_row
        if not row:
            return None
        run = dict(row)
        entities.change(conn, update(Task).where(Task.id == int(run["task_id"]), Task.last_run_id == int(run_id)).values(
            status='queued', current_stage=stage_value, updated_at=func.now(),
            error_category=None, error_code=None, error_message=None))
        if owned_lease:
            entities.change(conn, delete(Lease).where(Lease.run_id == int(run_id), Lease.lease_token == str(lease_token)))
        event_uuid = uuid.uuid4().hex
        entity_row = entities.first(conn, insert(Event).values(event_uuid=event_uuid, task_id=int(run["task_id"]), run_id=int(run_id),
            source_system=str(run.get("source_system") or "native_operations"), source_id=event_uuid, level='INFO',
            stage=stage_value, event_type='run.requeued', message=_common._text(f"任务暂回数据库队列：{reason}", 1400),
            detail=entities.payload({"delay_seconds": delay})).returning(Event.id))
        event_id = int(entity_row["id"])
        result = _common._row(run) or {}
        result["transition_event_id"] = event_id
        result["transition_event_uuid"] = event_uuid
        if managed:
            bulk_execution.changed(work, managed)
    if _settlement_conn is not None:
        return result
    task_run_log.append(
        result.get("log_file"), level="INFO", message=f"任务暂回数据库队列：{reason}",
        task_id=int(result["task_id"]), run_id=int(run_id), stage=stage_value,
        event_type="run.requeued",
    )
    return result
