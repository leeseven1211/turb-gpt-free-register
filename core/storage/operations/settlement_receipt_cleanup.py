"""在原回执事务内批量完成正常的阻塞清理，外部动作沿用逐项路径。"""
from collections.abc import Mapping
from datetime import timedelta
import uuid

from sqlalchemy import func, select, update

from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationTask as Task
from core.storage.orm.operation_runtime_entities import OperationResource as Resource
from core.storage.orm.settlement_entities import SettlementCleanup as Cleanup, SettlementHandoff as Handoff
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt

from . import common, runtime
from .settlement_identity import _RECEIPT_VERSION, _protocol, _thaw, _verify_domain_identity
from .settlement_resource_cleanup import _resource_release_confirmed, _resource_release_identity
from .settlement_write_fences import _permit_fence


class _Fallback(Exception):
    pass


_IDENTITY = ("domain_id", "run_id", "run_uuid", "task_id", "execution_id", "permit_id", "ticket_id")
_HANDOFF = ("domain_id", "run_uuid", "execution_id", "permit_id", "ticket_id")


def _matching_receipt(connection, ticket):
    receipt = entities.first(connection, select(*entities.columns(Receipt)).where(
        *(getattr(Receipt, key) == ticket[key] for key in _IDENTITY),
        Receipt.transition_kind == "terminal",
    ))
    if receipt is None:
        raise _Fallback()
    origin = common._decode(receipt["origin"]) or {}
    if any(str(origin.get(key) or "") != str(ticket[key]) for key in _IDENTITY):
        raise _Fallback()
    handoff = entities.first(connection, select(Handoff.receipt_id).where(
        Handoff.receipt_id == receipt["id"], Handoff.callback_exited.is_(True), Handoff.actors_stopped.is_(True),
        *(getattr(Handoff, key) == ticket[key] for key in _HANDOFF),
    ))
    if handoff is None:
        raise _Fallback()
    return receipt


def _normal_jobs(connection, receipt):
    jobs = entities.rows(connection, select(*entities.columns(Cleanup)).where(
        Cleanup.receipt_id == receipt["id"], Cleanup.blocks_permit.is_(True),
        Cleanup.state.not_in(("done", "superseded")),
    ).order_by(Cleanup.id).limit(9))
    if len(jobs) > 8:
        raise _Fallback()
    for job in jobs:
        if (job["state"] != "pending" or job["attempts"] != 0 or job["claim_token"] is not None
                or job["claim_until"] is not None or job["last_error_code"] is not None
                or job["completed_at"] is not None
                or job["action_kind"] not in {"resource_release", "dependency_ready"}
                or any(str(job[key]) != str(receipt[key]) for key in
                       ("domain_id", "run_id", "run_uuid", "execution_id", "permit_id"))):
            raise _Fallback()
    return jobs


def _confirmed_resources(connection, receipt, jobs):
    payloads = [common._decode(job["payload"]) or {} for job in jobs if job["action_kind"] == "resource_release"]
    if any(type(payload.get("resource_id")) is not int or not payload.get("resource_uuid") for payload in payloads):
        raise _Fallback()
    rows = entities.rows(connection, select(*entities.columns(Resource)).where(
        Resource.id.in_([payload["resource_id"] for payload in payloads]), Resource.run_id == receipt["run_id"],
    ).order_by(Resource.id).with_for_update()) if payloads else []
    resources = {row["id"]: row for row in rows}
    for payload in payloads:
        resource = resources.get(payload["resource_id"])
        if not resource or str(resource["resource_uuid"]) != str(payload["resource_uuid"]):
            raise _Fallback()
        _resource_release_identity(resource, payload)
        if not _resource_release_confirmed(resource):
            raise _Fallback()


def _dependencies(connection, receipt, jobs, current_run):
    ready, superseded = [], []
    for job in jobs:
        if job["action_kind"] != "dependency_ready":
            continue
        payload = common._decode(job["payload"]) or {}
        if any(str(payload.get("origin_" + key) or "") != str(receipt[key]) for key in
               ("task_id", "run_id", "run_uuid", "execution_id")):
            raise _Fallback()
        if current_run != receipt["run_id"]:
            superseded.append(job["id"])
            continue
        keys = ("child_source_system", "child_source_id", "child_status", "child_result")
        if any(key not in payload for key in keys):
            raise _Fallback()
        ready.extend(runtime.mark_task_dependency_ready(**{key: payload[key] for key in keys}, conn=connection))
    return ready, superseded


def _complete(connection, receipt, jobs, domain, ticket):
    if not jobs:
        return []
    with connection.cursor() as cursor:
        permit = _permit_fence(cursor, ticket, domain)
    if (common._decode(permit.get("metadata")) or {}).get("settlement_ticket") != ticket:
        raise _Fallback()
    # 依赖动作先锁原 Task，随后才锁清理行，保持旧路径的业务锁顺序。
    task = entities.first(connection, select(Task.last_run_id).where(
        Task.id == receipt["task_id"],
    ).with_for_update())
    if task is None:
        raise _Fallback()
    ids, token = [job["id"] for job in jobs], uuid.uuid4().hex
    claimed = entities.rows(connection, update(Cleanup).where(
        Cleanup.id.in_(ids), Cleanup.receipt_id == receipt["id"], Cleanup.domain_id == domain.domain_id,
        Cleanup.state == "pending", Cleanup.attempts == 0, Cleanup.next_attempt_at <= func.now(),
        Cleanup.last_error_code.is_(None), Cleanup.claim_token.is_(None),
    ).values(state="claimed", claim_token=token, claim_until=func.now() + timedelta(seconds=30),
             attempts=Cleanup.attempts + 1).returning(*entities.columns(Cleanup)))
    if {row["id"] for row in claimed} != set(ids):
        raise _Fallback()
    before = {job["id"]: job for job in jobs}
    immutable = ("receipt_id", "domain_id", "run_id", "run_uuid", "execution_id", "permit_id",
                 "action_kind", "resource_identity", "payload", "blocks_permit")
    if any(any(row[key] != before[row["id"]][key] for key in immutable) for row in claimed):
        raise _Fallback()
    # 原许可、Task、清理行、资源依次加锁，确认事实持续有效到同一事务提交。
    _confirmed_resources(connection, receipt, claimed)
    ready, superseded = _dependencies(connection, receipt, claimed, task["last_run_id"])
    for state, members in (
        ("done", [key for key in ids if key not in superseded]), ("superseded", superseded),
    ):
        if not members:
            continue
        completed = entities.rows(connection, update(Cleanup).where(
            Cleanup.id.in_(members), Cleanup.receipt_id == receipt["id"], Cleanup.domain_id == domain.domain_id,
            Cleanup.state == "claimed", Cleanup.claim_token == token, Cleanup.claim_until > func.now(),
        ).values(state=state, completed_at=func.now(), last_error_code=None, claim_token=None,
                 claim_until=None, next_attempt_at=func.now(), disposition={}).returning(Cleanup.id))
        if {row["id"] for row in completed} != set(members):
            raise _Fallback()
    return ready


def cleanup_receipt_blocking(ticket, *, domain, deadline=None):
    """仅对原移交回执的首次正常内部动作返回完成结果，否则交回通用清理。"""
    if not isinstance(ticket, Mapping):
        return None
    ticket = _thaw(ticket)
    if (ticket.get("domain_id") != domain.domain_id or ticket.get("version") != _RECEIPT_VERSION
            or ticket.get("operation_schema") != domain.operation_schema
            or ticket.get("permit_schema") != domain.permit_schema
            or any(not ticket.get(key) for key in _IDENTITY)):
        return None
    _verify_domain_identity(domain)
    ready = []
    try:
        with common.settlement_scope(domain, deadline=deadline), common._connect() as connection:
            receipt = _matching_receipt(connection, ticket)
            jobs = _normal_jobs(connection, receipt)
            ready = _complete(connection, receipt, jobs, domain, ticket)
    except (_Fallback, ValueError, _protocol().OperationSettlementConflict, _protocol().OperationSettlementFenced):
        return None
    from core.operations import task_gateway

    for dependency in ready:
        task_gateway.notify_dependency_ready(dependency)
    return {"state": "done", "completed_jobs": len(jobs)}
