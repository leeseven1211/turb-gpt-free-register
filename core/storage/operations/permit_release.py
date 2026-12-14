"""执行许可的心跳、精确释放和所有者退出恢复。"""
from __future__ import annotations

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
        cur.execute(f"""UPDATE {repository._permit_table(schema)}
            SET heartbeat_at=now(), state=COALESCE(%s,state), verification_state='alive',
                owner=owner || %s::jsonb
            WHERE permit_id=%s AND execution_id=%s AND released_at IS NULL""",
                    (state, json.dumps({"thread_id": thread_id} if thread_id is not None else {}), permit_id, execution_id))
        return cur.rowcount > 0


def release(permit_id: str, execution_id: str, *, reason: str = "worker_exit",
            schema: str | None = None, database_url: str | None = None,
            settlement_verified: bool = False, deadline: float | None = None) -> bool:
    from core.storage.operations import permits as repository

    from core.storage.database_identity import resolve_database
    target_url = resolve_database(database_url) if database_url is not None else repository.postgres.database_url()
    target_schema = schema or repository.postgres.schema_name()
    checkout_options = {"deadline": deadline} if deadline is not None else {}
    with repository.postgres.connect(target_url, **checkout_options) as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                    (f"operation-execution-admission:{target_schema}",))
        cur.execute("SELECT to_regclass(%s) AS relation", (repository._permit_table(target_schema),))
        relation = cur.fetchone()
        if (relation.get("relation") if isinstance(relation, Mapping) else relation[0]) is None:
            return False
        cur.execute(f"""SELECT permit_id,execution_id,owner,metadata,released_at
            FROM {repository._permit_table(target_schema)} WHERE permit_id=%s AND execution_id=%s""",
                    (permit_id, execution_id))
        row = cur.fetchone()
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
        cur.execute(f"""UPDATE {repository._permit_table(target_schema)}
            SET released_at=now(), release_reason=%s, state='released'
            WHERE permit_id=%s AND execution_id=%s AND released_at IS NULL""", (reason, permit_id, execution_id))
        return cur.rowcount > 0


def recover_execution_permits() -> dict[str, int]:
    from core.storage.operations import permits as repository

    repository.ensure_tables()
    with repository.postgres.connect() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT permit_id, execution_id, owner, metadata FROM {repository.postgres.qualified('operation_execution_permits')} WHERE released_at IS NULL")
        rows = list(cur.fetchall())
    result = {"released": 0, "alive": 0, "unverified": 0}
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
        if state != "exited":
            result[state] += 1
            with repository.postgres.connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {repository.postgres.qualified('operation_execution_permits')} SET verification_state=%s WHERE permit_id=%s AND execution_id=%s AND released_at IS NULL", (state, row["permit_id"], row["execution_id"]))
    return result
