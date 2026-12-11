"""批量协调工作的领取、续期和到期选择清理。"""
from __future__ import annotations

from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import BulkError, connect, table


def claim_work(kind: str, owner_id: str, *, limit: int = 1, lease_seconds: int = 30) -> list[dict]:
    bulk_schema.init()
    options = {
        "selection": (
            "operation_selections",
            "status='preparing' AND selection_kind<>'retry_members'",
            "next_attempt_at",
        ),
        "round": ("operation_batch_rounds", "state='preparing'", "next_attempt_at"),
        "control": ("operation_batch_control_commands", "state IN ('accepted','settling')", None),
    }
    if kind not in options:
        raise BulkError("invalid_worker_kind", "不支持的协调任务类型", 422)
    name, predicate, due = options[kind]
    if due:
        predicate += f" AND {due}<=now()"
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""WITH picked AS (SELECT id FROM {table(name)} WHERE {predicate}
          AND (lease_until IS NULL OR lease_until<=now()) ORDER BY id LIMIT %s FOR UPDATE SKIP LOCKED)
          UPDATE {table(name)} target SET owner_id=%s,lease_until=now()+(%s*interval '1 second'),fence=fence+1
          FROM picked WHERE target.id=picked.id RETURNING target.*""",
            (max(1, min(100, limit)), owner_id, max(5, min(300, lease_seconds))),
        )
        return [dict(x) for x in cur.fetchall()]


def renew_work(kind: str, resource_id: int, owner_id: str, fence: int, *, lease_seconds: int = 30) -> bool:
    names = {
        "selection": "operation_selections",
        "round": "operation_batch_rounds",
        "control": "operation_batch_control_commands",
    }
    if kind not in names:
        raise BulkError("invalid_worker_kind", "不支持的协调任务类型", 422)
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""UPDATE {table(names[kind])} SET lease_until=now()+(%s*interval '1 second')
          WHERE id=%s AND owner_id=%s AND fence=%s""",
            (lease_seconds, resource_id, owner_id, fence),
        )
        return bool(cur.rowcount)


def expire_selections(*, limit: int = 100) -> int:
    bulk_schema.init()
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""WITH picked AS (SELECT id FROM {table("operation_selections")}
          WHERE status IN ('ready','failed') AND expires_at<=now() AND consumed_by_batch_id IS NULL
            AND consumed_by_round_id IS NULL ORDER BY id LIMIT %s FOR UPDATE SKIP LOCKED)
          UPDATE {table("operation_selections")} s SET status='expired',updated_at=now()
          FROM picked WHERE s.id=picked.id RETURNING s.id""",
            (max(1, min(100, limit)),),
        )
        ids = [x["id"] for x in cur.fetchall()]
        if ids:
            cur.execute(f"DELETE FROM {table('operation_selection_targets')} WHERE selection_id=ANY(%s)", (ids,))
        return len(ids)
