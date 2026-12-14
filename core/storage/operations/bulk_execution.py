"""受管 Run、任务归属与待恢复交接的存储操作。"""
from __future__ import annotations

import json
from collections.abc import Mapping

from psycopg.rows import dict_row

from core.storage import records


def schema_initialized() -> bool:
    from core.storage.operations import bulk_schema, store

    return bulk_schema._READY_KEY == f"{store.postgres_store.database_url()}::{store._schema_name()}"


def managed_identity(conn, run_id: int) -> int | None:
    from core.storage.operations import store

    if not schema_initialized():
        return None
    with conn.cursor() as cur:
        cur.execute(f"SELECT data->>'bulk_target_round_id' AS target FROM {store._table('operation_runs')} WHERE id=%s", (int(run_id),))
        row = cur.fetchone()
    value = str((row or {}).get("target") or "")
    return int(value) if value.isdigit() and int(value) > 0 else None


def managed_links(conn, run_ids: set[int], *, initialized: bool) -> dict[int, dict]:
    from core.storage.operations import store

    with conn.cursor() as cur:
        if not initialized:
            # 批量表是可选模块，冷启动时由数据库本身判断是否有这两个表。
            cur.execute("SELECT to_regclass(%s) IS NOT NULL AND to_regclass(%s) IS NOT NULL AS present",
                        (store._table("operation_batch_run_links"), store._table("operation_batch_target_rounds")))
            if not cur.fetchone()["present"]:
                return {}
        cur.execute(f"""SELECT l.run_id,tr.batch_id,tr.round_id,tr.canonical_target_id
            FROM {store._table('operation_batch_run_links')} l
            JOIN {store._table('operation_batch_target_rounds')} tr ON tr.id=l.target_round_id
            WHERE l.run_id=ANY(%s) AND l.relation IN ('owned_root','owned_child','owned_continuation')""", (sorted(run_ids),))
        return {int(row["run_id"]): row for row in cur.fetchall()}


def lock_run_account_then_task(conn, run_id: int, *, claim: bool) -> None:
    from core.storage.operations import store

    with conn.cursor() as cur:
        if claim:
            # 准入锁内不能等待被批量展开或领域写回占住的账号/Task行。
            cur.execute("SET LOCAL lock_timeout = '5ms'")
        cur.execute(f"SELECT account_id,task_id FROM {store._table('operation_runs')} WHERE id=%s", (int(run_id),))
        identity = cur.fetchone()
        if identity:
            if identity.get("account_id"):
                records.get_row(records.ACCOUNTS, int(identity["account_id"]), conn=conn, for_update=True)
            cur.execute(f"SELECT id FROM {store._table('operation_tasks')} WHERE id=%s FOR UPDATE", (identity["task_id"],))
            cur.fetchone()


def release_queued_refresh(conn, account_id: int, queued_at: str, checked_at: str) -> None:
    records.claim_row(records.ACCOUNTS, account_id, conn=conn,
        guard="live_check_status='queued' AND data->>'live_check_queued_at'=%s AND data->>'live_check_trigger'='manual_bulk'",
        guard_params=(queued_at,), changes={"live_check_status": "cancelled", "live_check_ok": False,
            "live_check_error": "批量任务取消未开始", "live_checked_at": checked_at})


def handoffs_pending_repair(conn, limit: int) -> list[dict]:
    from core.storage.operations import store

    with conn.cursor() as cur:
        cur.execute(f"""SELECT r.id,r.task_id,r.account_id,t.email_snapshot,t.source_system,
                r.result_summary,r.data->'config_snapshot' AS config_snapshot
            FROM {store._table('operation_batch_run_links')} l
            JOIN {store._table('operation_batch_target_rounds')} tr ON tr.id=l.target_round_id
            JOIN {store._table('operation_runs')} r ON r.id=l.run_id
            JOIN {store._table('operation_tasks')} t ON t.id=r.task_id
            WHERE tr.chain_state<>'closed' AND r.status='partial_success'
              AND l.relation IN ('owned_root','owned_continuation')
              AND r.result_summary->'completion_handoff' IS NOT NULL
              AND NOT EXISTS (SELECT 1 FROM {store._table('operation_task_dependencies')} d
                WHERE d.parent_source_system=t.source_system AND d.parent_source_id=t.id::text
                  AND d.payload->>'parent_run_id'=r.id::text)
            ORDER BY r.id LIMIT %s""", (max(1, min(200, int(limit))),))
        return list(cur.fetchall())


def dependency_payload(conn, dependency_id: int) -> Mapping:
    from core.storage.operations import store

    with conn.cursor() as cur:
        cur.execute(f"SELECT payload FROM {store._table('operation_task_dependencies')} WHERE id=%s", (int(dependency_id),))
        row = cur.fetchone()
        return (row or {}).get("payload") or {}


def project_target_round(conn, run_id: int, target_id: int) -> None:
    from core.storage.operations import store

    with conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET data=data || %s::jsonb WHERE id=%s", (store._json({"bulk_target_round_id": target_id}), int(run_id)))


def retry_task_identity(conn, task_id: int) -> dict | None:
    from core.storage.operations import store

    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT t.batch_id,t.data,r.data AS run_data FROM {store._table('operation_tasks')} t "
                    f"LEFT JOIN {store._table('operation_runs')} r ON r.id=t.last_run_id WHERE t.id=%s", (int(task_id),))
        return cur.fetchone()


def retry_target(conn, target_round_id: int) -> dict | None:
    from core.storage.operations import store

    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT batch_id,canonical_target_id FROM {store._table('operation_batch_target_rounds')} WHERE id=%s",
                    (int(target_round_id),))
        return cur.fetchone()


def project_codex_queued(conn, changes: list[dict], now: str) -> None:
    with conn.cursor() as cur:
        cur.execute(f"""UPDATE {records._qualified(records.ACCOUNTS)} a
          SET codex_execution_status='queued',codex_active_run_id=s.run_id,
              codex_status=CASE WHEN a.codex_status='success' OR a.codex_credential_state IN ('valid','pending_confirmation')
                THEN a.codex_status ELSE 'retrying' END,
              updated_at=%s,data=a.data || %s::jsonb
          FROM jsonb_to_recordset(%s::jsonb) s(account_id BIGINT,run_id BIGINT) WHERE a.id=s.account_id""",
          (now, json.dumps({"updated_at": now}), json.dumps(changes)))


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
        target_id = ((task.get("run_data") or {}).get("bulk_target_round_id")
                     or (task.get("data") or {}).get("bulk_target_round_id"))
        if not target_id:
            return None
        target = retry_target(connection, target_id)
        if not target:
            raise BulkError("managed_target_missing", "批量任务归属缺失，已保留原任务，请检查数据。", 409)
        return target
