"""复用已锁事实认领单个 Run，并立即写入本事务可见的许可和票据。"""
import json
from uuid import uuid4
from sqlalchemy import insert
from core.storage.operations import common, permits
from core.storage.operations.managed_claim_writes import _claim_running
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit, ExecutionScope as Scope


def _same_json(left, right):
    """保留 JSON 数字与布尔类型，字典键顺序不影响持久票据身份。"""
    options = dict(sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return json.dumps(left, **options) == json.dumps(right, **options)


def _grant(conn, request, locked, scopes, revision, *, domain, owner):
    from core.storage.operations.runtime_claim import _claim_start

    execution_id = str(request["execution_id"])
    run = _claim_running(conn, locked.context, locked.run, execution_id=execution_id,
                         worker_pid=int(request["worker_pid"]), started_at=_claim_start(locked.run))
    if run is None:
        raise permits._ClaimRejected()
    return common._row(dict(run, **locked.context.task))


def _permit_values(request, claimed, revision, *, domain, owner):
    permit_id, execution_id = uuid4().hex, str(request["execution_id"])
    ticket = {
        "version": 1, "ticket_id": uuid4().hex, "domain_id": domain.domain_id,
        "operation_schema": domain.operation_schema, "permit_schema": domain.permit_schema,
        "task_id": claimed["task_id"], "task_uuid": claimed["task_uuid"],
        "run_id": claimed["id"], "run_uuid": claimed["run_uuid"], "execution_id": execution_id,
        "permit_id": permit_id, "execution_key": request["execution_key"], "owner": dict(owner),
    }
    metadata = dict(request.get("metadata") or {})
    metadata["settlement_ticket"] = ticket
    values = dict(permit_id=permit_id, execution_key=request["execution_key"], execution_id=execution_id,
                  run_id=int(request["run_id"]), task_type=request["task_type"], owner=json.loads(json.dumps(dict(owner))),
                  policy_revision=int(revision), metadata_payload=json.loads(json.dumps(metadata)))
    result = {"attempted": True, "permit_id": permit_id, "execution_id": execution_id,
              "policy_revision": int(revision), "claimed_run": claimed, "blocked_by": [],
              "settlement_ticket": permits._freeze_ticket(ticket), "settlement_domain": domain}
    return values, result


def _permit(conn, request, claimed, scopes, revision, *, domain, owner):
    values, result = _permit_values(request, claimed, revision, domain=domain, owner=owner)
    permit_id = values["permit_id"]
    rows = entities.rows(conn, insert(Permit).values(**values).returning(
        Permit.permit_id, Permit.execution_key, Permit.execution_id, Permit.run_id, Permit.task_type,
        Permit.policy_revision, Permit.owner, Permit.metadata_payload.label("metadata_payload")),
        permit_schema=domain.permit_schema)
    if len(rows) != 1 or not _same_json(rows[0], values):
        raise RuntimeError("受管准入缺少精确许可写入")
    if scopes:
        expected = [dict(permit_id=permit_id, scope_kind=scope["kind"], scope_key=scope["key"],
                         units=int(scope.get("units", 1)), limit_snapshot=int(scope["limit"])) for scope in scopes]
        rows = entities.rows(conn, insert(Scope).values(expected).returning(
            Scope.permit_id, Scope.scope_kind, Scope.scope_key, Scope.units, Scope.limit_snapshot),
            permit_schema=domain.permit_schema)
        identity = lambda row: (row["permit_id"], row["scope_kind"], row["scope_key"], row["units"], row["limit_snapshot"])
        if sorted(map(identity, rows)) != sorted(map(identity, expected)):
            raise RuntimeError("受管准入缺少完整作用域写入")
    return result
