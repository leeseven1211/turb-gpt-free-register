"""执行许可的心跳、精确释放和所有者退出恢复。"""
from __future__ import annotations
from sqlalchemy import column, func, select, update, values
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit

import json
from collections.abc import Mapping
from types import SimpleNamespace
from typing import Any

from psycopg.rows import dict_row


def _ticket(row: Mapping[str, Any]) -> Mapping[str, Any] | None:
    metadata = row.get("metadata") or {}
    value = metadata.get("settlement_ticket") if isinstance(metadata, Mapping) else None
    return value if isinstance(value, Mapping) else None


def _ticket_liveness(row: Mapping[str, Any]) -> str:
    from core.storage.operations import permits as repository

    ticket = repository._ticket(row)
    if not ticket:
        return repository.owner_liveness(row["owner"])
    # The callback thread is allowed to exit while the process's managed
    # carrier retains responsibility. Do not change legacy owner semantics.
    process_owner = dict(ticket.get("owner") or row["owner"])
    process_owner.pop("thread_id", None)
    return repository.owner_liveness(process_owner)


def _cleanup_blocks_permit(row: Mapping[str, Any], *, conn, database_url: str, schema: str) -> bool:
    from core.storage.operations import permits as repository

    from core.operations.settlement_contracts import SettlementDomain
    from core.storage.operations.settlements import cleanup_blocks_permit

    ticket = repository._ticket(row)
    if not ticket:
        return False
    if ticket.get("version") != 1 or ticket.get("permit_schema") != schema:
        return True
    if repository._domain_id(database_url, str(ticket["operation_schema"]), schema) != ticket.get("domain_id"):
        return True
    domain = SettlementDomain(
        database_url=database_url, operation_schema=str(ticket["operation_schema"]),
        permit_schema=schema, domain_id=str(ticket["domain_id"]),
    )
    return cleanup_blocks_permit(row["permit_id"], row["execution_id"], domain=domain, conn=conn)


def _local_settlement_releasable(row: Mapping[str, Any]) -> bool:
    from core.storage.operations import permits as repository

    from core.operations import settlement

    ticket = repository._ticket(row)
    identity = SimpleNamespace(permit_id=row["permit_id"], execution_id=row["execution_id"],
                               settlement_domain=SimpleNamespace(domain_id=ticket.get("domain_id")))
    return settlement.responsibility(identity) is not None and settlement.release_eligible(identity)


def heartbeat(permit_id: str, execution_id: str, *, state: str | None = None, thread_id: int | None = None,
              schema: str | None = None, database_url: str | None = None) -> bool:
    from core.storage.operations import permits as repository

    with repository.postgres.connect(database_url) as conn, conn.cursor() as cur:
        entity_count = entities.change(conn, update(Permit).where(Permit.permit_id == permit_id,
            Permit.execution_id == execution_id, Permit.released_at.is_(None)).values(heartbeat_at=func.now(),
            state=func.coalesce(state, Permit.state), verification_state='alive',
            owner=Permit.owner.op('||')({"thread_id": thread_id} if thread_id is not None else {})), permit_schema=schema)
        return entity_count > 0


def release(permit_id: str, execution_id: str, *, reason: str = "worker_exit",
            schema: str | None = None, database_url: str | None = None,
            settlement_verified: bool = False, deadline: float | None = None, handoff_ticket=None) -> bool:
    from core.storage.operations import permits as repository

    if handoff_ticket is not None:
        from .settlement_permit_handoff import _release_handoff
        return _release_handoff(permit_id, execution_id, ticket=handoff_ticket, reason=reason,
            schema=schema, database_url=database_url, deadline=deadline)

    from core.storage.database_identity import resolve_database
    target_url = resolve_database(database_url) if database_url is not None else repository.postgres.database_url()
    target_schema = schema or repository.postgres.schema_name()
    checkout_options = {"deadline": deadline} if deadline is not None else {}
    with repository.postgres.connect(target_url, **checkout_options) as conn, conn.cursor(row_factory=dict_row) as cur:
        # 归还只减少占用。新准入仍由公共锁裁决，归还仅锁原许可避免等待无关认领。
        cur.execute("SELECT to_regclass(%s) AS relation", (repository._permit_table(target_schema),))
        relation = cur.fetchone()
        if (relation.get("relation") if isinstance(relation, Mapping) else relation[0]) is None:
            return False
        entity_row = entities.first(conn, select(Permit.permit_id, Permit.execution_id, Permit.owner,
            Permit.metadata_payload.label('metadata'), Permit.released_at).where(Permit.permit_id == permit_id,
            Permit.execution_id == execution_id).with_for_update(), permit_schema=target_schema)
        row = entity_row
        if row is None:
            return False
        from core.operations.concurrency import local_renewal_pending
        if local_renewal_pending(permit_id, execution_id, schema=target_schema, database_url=target_url):
            return False
        if repository._ticket(row):
            if row.get("released_at") is not None:
                return True  # Exact same permit ACK after successful commit.
            if not settlement_verified and repository._ticket_liveness(row) != "exited" and not repository._local_settlement_releasable(row):
                return False
            if repository._cleanup_blocks_permit(row, conn=conn, database_url=target_url, schema=target_schema):
                return False
        entity_count = entities.change(conn, update(Permit).where(Permit.permit_id == permit_id,
            Permit.execution_id == execution_id, Permit.released_at.is_(None)).values(released_at=func.now(),
            release_reason=reason, state='released'), permit_schema=target_schema)
        return entity_count > 0


def _apply_verifications(changes: list[tuple]) -> None:
    """同一轮只回写有变化且核验期间未换代、续期或释放的许可。"""
    from core.storage.operations import permits as repository

    if not changes:
        return
    columns = [column(field.key, field.type) for field in (
        Permit.permit_id, Permit.execution_id, Permit.heartbeat_at, Permit.owner, Permit.verification_state,
    )]
    columns.append(column("verified", Permit.verification_state.type))
    with repository.postgres.connect() as conn:
        for start in range(0, len(changes), 256):
            source = values(*columns, name="checked").data(changes[start:start + 256])
            entities.change(conn, update(Permit).where(
                Permit.permit_id == source.c.permit_id,
                Permit.execution_id == source.c.execution_id,
                Permit.released_at.is_(None),
                Permit.heartbeat_at == source.c.heartbeat_at,
                Permit.owner == source.c.owner,
                Permit.verification_state == source.c.verification_state,
            ).values(verification_state=source.c.verified))


def recover_execution_permits() -> dict[str, int]:
    from core.storage.operations import permits as repository

    repository.ensure_tables()
    with repository.postgres.connect() as conn:
        rows = entities.rows(conn, select(Permit.permit_id, Permit.execution_id, Permit.owner,
            Permit.heartbeat_at, Permit.verification_state,
            Permit.metadata_payload.label('metadata')).where(Permit.released_at.is_(None)))
    result = {"released": 0, "alive": 0, "unverified": 0}
    changes = []
    for row in rows:
        from core.operations.concurrency import local_renewal_pending
        participating = repository._ticket(row) is not None
        state = ("alive" if local_renewal_pending(row["permit_id"], row["execution_id"]) else
                 repository._ticket_liveness(row) if participating else
                 "exited" if (row["permit_id"], row["execution_id"]) in repository._LOCAL_EXITS else repository.owner_liveness(row["owner"]))
        if state == "exited":
            released = repository.release(row["permit_id"], row["execution_id"], reason="owner_exit_confirmed")
            result["released"] += int(released)
            if participating and not released:
                state = "unverified"
            else:
                continue
        result[state] += 1
        if row.get("verification_state") != state:
            changes.append((row["permit_id"], row["execution_id"], row.get("heartbeat_at"),
                            row["owner"], row.get("verification_state"), state))
    _apply_verifications(changes)
    return result
