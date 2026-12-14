"""Sub2API 单账号巡检修复状态、目标替代关系和会话锁。"""

from __future__ import annotations

from contextlib import contextmanager
import json

from psycopg.rows import dict_row
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm.session import orm_session
from core.storage.orm.domain_entities import Sub2apiRepair, entity_dict

from core.storage import postgres
from core.storage.sub2api_schema import init


_REPAIR_FIELDS = frozenset(
    {
        "stage",
        "remote_account_ids",
        "superseded_targets",
        "source_generation",
        "source_credential",
        "run_id",
        "task_id",
        "next_attempt_at",
        "last_code",
        "attempt_count",
        "last_sync_generation",
        "last_sync_at",
        "manual_requested",
    }
)

def _normalise_replaced_targets(value) -> dict[str, int]:
    if not isinstance(value, dict):
        return {}
    result = {}
    for old, new in value.items():
        try:
            old_id, new_id = int(old), int(new)
        except (TypeError, ValueError):
            continue
        if old_id > 0 and new_id > 0 and old_id != new_id:
            result[str(old_id)] = new_id
    return result


def _repair_targets(data: dict, incoming=None) -> tuple[list[int], dict[str, int]]:
    mapping = _normalise_replaced_targets(data.get("superseded_targets"))
    mapping.update(_normalise_replaced_targets(incoming))
    for old in list(mapping):
        seen = {old}
        target = mapping[old]
        while str(target) in mapping and str(target) not in seen:
            seen.add(str(target))
            target = mapping[str(target)]
        mapping[old] = target
    raw_targets = data.get("remote_account_ids") or []
    deleted = set(data.get("disconnected_targets") or [])
    targets = []
    for value in raw_targets:
        try:
            target = int(value)
        except (TypeError, ValueError):
            continue
        if target <= 0:
            continue
        if target in deleted:
            continue
        target = mapping.get(str(target), target)
        if target not in deleted and target not in targets:
            targets.append(target)
    return targets, mapping

def save_repair(backend_key, account_id, **fields):
    """巡检阶段白名单，不接收凭证或任意远端正文。"""
    unknown = set(fields) - _REPAIR_FIELDS
    if unknown:
        raise ValueError("巡检状态包含未允许字段：" + ",".join(sorted(unknown)))
    init()
    with postgres.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        row = session.scalars(select(Sub2apiRepair).where(
            Sub2apiRepair.backend == backend_key, Sub2apiRepair.account_id == int(account_id)).with_for_update()).first()
        existing = entity_dict(row) if row else None
        existing_data = dict(existing["data"] or {}) if existing else {}
        targets, mapping = _repair_targets(existing_data, fields.get("superseded_targets"))
        if "remote_account_ids" in fields:
            incoming = dict(existing_data)
            incoming["remote_account_ids"] = fields.get("remote_account_ids")
            incoming["superseded_targets"] = mapping
            targets, _ = _repair_targets(incoming)
            fields["remote_account_ids"] = targets
        if mapping:
            fields["superseded_targets"] = mapping
        statement = insert(Sub2apiRepair).values(
            backend=backend_key, account_id=int(account_id),
            data=json.loads(json.dumps(fields, ensure_ascii=False, default=str)),
        )
        statement = statement.on_conflict_do_update(
            index_elements=[Sub2apiRepair.backend, Sub2apiRepair.account_id],
            set_={"data": Sub2apiRepair.data.op("||")(statement.excluded.data), "updated_at": func.now()},
        ).returning(Sub2apiRepair)
        return _repair_row(entity_dict(session.scalars(statement.execution_options(populate_existing=True)).one()))


def _repair_row(row):
    if row is None:
        return None
    return {
        **dict(row.get("data") or {}),
        "backend": row["backend"],
        "account_id": int(row["account_id"]),
        "updated_at": row["updated_at"].isoformat(),
    }


def get_repair(backend_key, account_id):
    init()
    with postgres.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        row = session.scalars(select(Sub2apiRepair).where(
            Sub2apiRepair.backend == backend_key, Sub2apiRepair.account_id == int(account_id))).first()
        return _repair_row(entity_dict(row)) if row else None


def list_repairs(backend_key, active_only=True):
    init()
    statement = select(Sub2apiRepair).where(Sub2apiRepair.backend == backend_key)
    if active_only:
        statement = statement.where(func.coalesce(Sub2apiRepair.data["stage"].astext, "idle").not_in(
            ("idle", "done", "disconnected")))
    with postgres.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        return [_repair_row(entity_dict(row)) for row in session.scalars(statement.order_by(Sub2apiRepair.account_id))]


@contextmanager
def repair_lock(backend_key, account_id):
    """会话级 PostgreSQL 锁覆盖整轮决策；其他进程可直接跳过占用账号。"""
    init()
    key = _repair_lock_key(backend_key, account_id)
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_try_advisory_lock(hashtextextended(%s,0))", (key,))
        acquired = bool(cur.fetchone()[0])
        try:
            yield acquired
        finally:
            if acquired:
                cur.execute("SELECT pg_advisory_unlock(hashtextextended(%s,0))", (key,))


def _repair_lock_key(backend_key, account_id):
    return postgres.qualified("sub2api_monitor_repairs") + str(backend_key) + ":" + str(int(account_id))
