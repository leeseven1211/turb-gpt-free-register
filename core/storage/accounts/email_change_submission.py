"""换邮批次的幂等读写和活动账号查询，复用调用方事务。"""
from __future__ import annotations

import json

from psycopg.rows import dict_row

from core.storage import records
from core.storage.operations import common


def lock_and_read_request(conn, identity: str) -> dict | None:
    source_id = f"email-change-bulk:{identity}"
    records.advisory_xact_lock(conn, source_id)
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT data FROM {common._table('operation_batches')} "
            "WHERE source_system='native_operations' AND source_id=%s",
            (source_id,),
        )
        return cur.fetchone()


def active_account_ids(conn, account_ids, family: str) -> set[int]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT account_id,task_id,id AS run_id FROM {common._table('operation_runs')} "
            "WHERE account_id=ANY(%s) AND resource_family=%s AND status=ANY(%s)",
            (account_ids, family, list(common._ACTIVE_RUN_STATUSES)),
        )
        return {int(row["account_id"]) for row in cur.fetchall()}


def save_result(conn, *, identity: str | None, fingerprint: str, result: dict) -> None:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"UPDATE {common._table('operation_batches')} SET skipped_count=%s,"
            "status=%s,source_id=COALESCE(%s,source_id),data=data || %s::jsonb WHERE id=%s",
            (
                result["skipped_count"],
                "queued" if result["started"] else "failed",
                f"email-change-bulk:{identity}" if identity else None,
                json.dumps({
                    "skipped": result["skipped"],
                    "email_change_request": identity,
                    "request_fingerprint": fingerprint,
                    "submission_result": result,
                }, ensure_ascii=False),
                result["batch_id"],
            ),
        )
