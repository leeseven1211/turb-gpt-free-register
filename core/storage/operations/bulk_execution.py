"""受管 Run、任务归属与待恢复交接的存储操作。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select, update, cast, Text
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import OperationTargetRound as Target, OperationRunLink as Link
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run
from core.storage.orm.operation_runtime_entities import OperationDependency as Dependency

import json
from collections.abc import Mapping

from psycopg.rows import dict_row

from core.storage import records


def schema_initialized() -> bool:
    from core.storage.operations import bulk_schema, store

    return bulk_schema._READY_KEY == f"{store.postgres_store.database_url()}::{store._schema_name()}"


def managed_identity(conn, run_id: int) -> int | None:
    if not schema_initialized():
        return None
    with conn.cursor() as cur:
        orm_result = orm.execute(
            cur, select(Run.data["bulk_target_round_id"].astext.label("target")).where(Run.id == int(run_id))
        )
        row = orm_result.fetchone()
    value = str((row or {}).get("target") or "")
    return int(value) if value.isdigit() and int(value) > 0 else None


def managed_links(conn, run_ids: set[int], *, initialized: bool) -> dict[int, dict]:
    from core.storage.operations import store

    with conn.cursor() as cur:
        if not initialized:
            # 批量表是可选模块，冷启动时由数据库本身判断是否有这两个表。
            cur.execute(
                "SELECT to_regclass(%s) IS NOT NULL AND to_regclass(%s) IS NOT NULL AS present",
                (store._table("operation_batch_run_links"), store._table("operation_batch_target_rounds")),
            )
            if not cur.fetchone()["present"]:
                return {}
        orm_result = orm.execute(
            cur,
            select(Link.run_id, Target.batch_id, Target.round_id, Target.canonical_target_id)
            .join(Target, Target.id == Link.target_round_id)
            .where(
                array_member(Link.run_id, sorted(run_ids)),
                Link.relation.in_(["owned_root", "owned_child", "owned_continuation"]),
            ),
        )
        return {int(row["run_id"]): row for row in orm_result.fetchall()}


def lock_run_account_then_task(conn, run_id: int, *, claim: bool) -> tuple[dict | None, dict | None]:
    from core.storage.operations import store

    with conn.cursor() as cur:
        if claim:
            # 准入锁内不能等待被批量展开或领域写回占住的账号/Task行。
            cur.execute("SET LOCAL lock_timeout = '5ms'")
        orm_result = orm.execute(cur, select(Run.account_id, Run.task_id).where(Run.id == int(run_id)))
        identity = orm_result.fetchone()
        if identity:
            account = None
            if identity.get("account_id"):
                account = records.get_row(records.ACCOUNTS, int(identity["account_id"]), conn=conn, for_update=True)
            _mapped_result = _mapped.operation(
                cur,
                _mapped.select(Task.task_uuid, Task.task_type, Task.email_snapshot, Task.trigger, Task.parent_task_id)
                .where(_mapped.Task.id == identity["task_id"])
                .with_for_update(),
            )
            return account, _mapped_result.fetchone()
        return None, None


def release_queued_refresh(conn, account_id: int, queued_at: str, checked_at: str) -> None:
    records.claim_row(
        records.ACCOUNTS,
        account_id,
        conn=conn,
        guard="live_check_status='queued' AND data->>'live_check_queued_at'=%s AND data->>'live_check_trigger'='manual_bulk'",
        guard_params=(queued_at,),
        changes={
            "live_check_status": "cancelled",
            "live_check_ok": False,
            "live_check_error": "批量任务取消未开始",
            "live_checked_at": checked_at,
        },
    )


def handoffs_pending_repair(conn, limit: int) -> list[dict]:
    with conn.cursor() as cur:
        orm_result = orm.execute(
            cur,
            select(
                Run.id,
                Run.task_id,
                Run.account_id,
                Task.email_snapshot,
                Task.source_system,
                Run.result_summary,
                Run.data["config_snapshot"].label("config_snapshot"),
            )
            .select_from(Link)
            .join(Target, Target.id == Link.target_round_id)
            .join(Run, Run.id == Link.run_id)
            .join(Task, Task.id == Run.task_id)
            .where(
                Target.chain_state != "closed",
                Run.status == "partial_success",
                Link.relation.in_(["owned_root", "owned_continuation"]),
                Run.result_summary["completion_handoff"].is_not(None),
                ~select(Dependency.id)
                .where(
                    Dependency.parent_source_system == Task.source_system,
                    Dependency.parent_source_id == cast(Task.id, Text),
                    Dependency.payload["parent_run_id"].astext == cast(Run.id, Text),
                )
                .exists(),
            )
            .order_by(Run.id)
            .limit(max(1, min(200, int(limit)))),
        )
        return list(orm_result.fetchall())


def dependency_payload(conn, dependency_id: int) -> Mapping:
    with conn.cursor() as cur:
        orm_result = orm.execute(cur, select(Dependency.payload).where(Dependency.id == int(dependency_id)))
        row = orm_result.fetchone()
        return (row or {}).get("payload") or {}


def project_target_round(conn, run_id: int, target_id: int) -> None:
    with conn.cursor() as cur:
        orm.execute(
            cur,
            update(Run)
            .values(data=Run.data.op("||")({"bulk_target_round_id": target_id}))
            .where(Run.id == int(run_id)),
        )


def retry_task_identity(conn, task_id: int) -> dict | None:
    with conn.cursor(row_factory=dict_row) as cur:
        orm_result = orm.execute(
            cur,
            select(Task.batch_id, Task.data, Run.data.label("run_data"))
            .outerjoin(Run, Run.id == Task.last_run_id)
            .where(Task.id == int(task_id)),
        )
        return orm_result.fetchone()


def retry_target(conn, target_round_id: int) -> dict | None:
    with conn.cursor(row_factory=dict_row) as cur:
        orm_result = orm.execute(
            cur, select(Target.batch_id, Target.canonical_target_id).where(Target.id == int(target_round_id))
        )
        return orm_result.fetchone()


def project_codex_queued(conn, changes: list[dict], now: str) -> None:
    with conn.cursor() as cur:
        item = _mapped.recordset(changes, bigint="account_id run_id")
        _mapped.registration(
            cur,
            _mapped.update(_mapped.Account)
            .values(
                codex_execution_status="queued",
                codex_active_run_id=item.c.run_id,
                codex_status=_mapped.case(
                    (
                        _mapped.or_(
                            _mapped.Account.codex_status == "success",
                            _mapped.Account.codex_credential_state.in_(["valid", "pending_confirmation"]),
                        ),
                        _mapped.Account.codex_status,
                    ),
                    else_="retrying",
                ),
                updated_at=now,
                data=_mapped.Account.data.op("||")(_mapped.cast({"updated_at": now}, _mapped.JSONB)),
            )
            .where(_mapped.Account.id == item.c.account_id),
        )


def read_handoffs_pending_repair(*, limit=50):
    from core.storage.operations import store

    with store._connect() as connection:
        return handoffs_pending_repair(connection, limit)


def managed_retry_target(task_id):
    """同一读取事务解析人工重跑的精确批次归属。"""
    from core.storage.operations import store
    from core.storage.operations.bulk_common import BulkError

    with store._connect() as connection:
        task = retry_task_identity(connection, task_id)
        if not task:
            return None
        target_id = (task.get("run_data") or {}).get("bulk_target_round_id") or (task.get("data") or {}).get(
            "bulk_target_round_id"
        )
        if not target_id:
            return None
        target = retry_target(connection, target_id)
        if not target:
            raise BulkError("managed_target_missing", "批量任务归属缺失，已保留原任务，请检查数据。", 409)
        return target
