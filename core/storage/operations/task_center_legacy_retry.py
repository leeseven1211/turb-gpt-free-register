"""任务中心历史来源的重试读写与阶段账号投影。"""
from __future__ import annotations

import json

from core.storage import records
from core.storage.accounts import stage_claims
from core.storage.operations import legacy_task_store, store

_CHUNK_SIZE = 500


def read_sources(conn, selected):
    if not selected:
        return {}
    with conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {legacy_task_store._table('account_action_tasks')} WHERE id=ANY(%s)",
            (sorted(set(selected.values())),))
        sources = {int(row["id"]): legacy_task_store._decode_row(dict(row)) for row in cur.fetchall()}
    return {task_id: sources.get(source_id) for task_id, source_id in selected.items()}


def active_runs_by_resource(conn, account_ids: list[int]) -> dict[tuple[int, str], dict]:
    with conn.cursor() as cur:
        # 原普通 submit 唯一约束仅覆盖四状态，不增加 waiting/stopping 限制。
        cur.execute(f"""SELECT account_id,resource_family,task_id,id AS run_id,status
            FROM {store._table('operation_runs')} WHERE account_id=ANY(%s)
              AND status IN ('queued','running','cancelling','settling') ORDER BY id DESC""", (account_ids,))
        active = {}
        for row in cur.fetchall():
            active.setdefault((row["account_id"], row["resource_family"]), dict(row))
    return active


def available_stage_accounts(conn, stage: str, account_ids: list[int]) -> set[int]:
    guard, params = stage_claims.stage_claim_guard(stage, require_alive=stage == "live_check")
    with conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {records._qualified(records.ACCOUNTS)} WHERE id=ANY(%s) AND ({guard})",
            (account_ids, *params))
        return {row["id"] for row in cur.fetchall()}


def queue_stage(conn, stage: str, candidates) -> set[int]:
    guard, params = stage_claims.stage_claim_guard(stage, require_alive=stage == "live_check")
    at, rows = records._now(), []
    for spec in candidates:
        changes = {f"{stage}_trigger": spec["trigger"], f"{stage}_queued_at": at,
            f"{stage}_started_at": None, f"{stage}_error": None}
        if stage == "plan_check":
            changes.update(plan_check_deadline_at=None, plan_check_completed_at=None)
        elif stage == "live_check":
            changes.update(live_check_ok=False, live_checked_at=None, live_check_http_status=None)
        rows.append({"account_id": spec["account_id"], "patch": changes})
    allowed = set()
    with conn.cursor() as cur:
        for offset in range(0, len(rows), _CHUNK_SIZE):
            cur.execute(f"""UPDATE {records._qualified(records.ACCOUNTS)} account
                SET {stage}_status='queued',updated_at=%s,data=account.data || item.patch
                FROM jsonb_to_recordset(%s::jsonb) item(account_id BIGINT,patch JSONB)
                WHERE account.id=item.account_id AND ({guard}) RETURNING account.id""",
                (at, json.dumps(rows[offset:offset + _CHUNK_SIZE], ensure_ascii=False), *params))
            allowed.update(row["id"] for row in cur.fetchall())
    return allowed


def run_log_paths(conn, run_ids: list[int]) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(f"SELECT id,task_id,log_file FROM {store._table('operation_runs')} WHERE id=ANY(%s)",
            (run_ids,))
        return list(cur.fetchall())
