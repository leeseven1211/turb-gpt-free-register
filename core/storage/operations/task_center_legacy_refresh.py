"""历史 Codex 刷新重试的资源占用与账号状态投影。"""
from __future__ import annotations

import json

from core.storage import records
from core.storage.operations import common


def mark_credentials_deactivated(conn, rows: list[dict], now: str) -> None:
    with conn.cursor() as cur:
        cur.execute(f"""UPDATE {records._qualified(records.CODEX_CREDENTIALS)} credential
            SET oauth_status='deactivated',oauth_account_status='deactivated',
                oauth_account_status_reason=s.reason,oauth_account_status_at=%s,
                oauth_reauth_required=true,data=credential.data ||
                    jsonb_build_object('oauth_refresh_error',s.reason),updated_at=%s
            FROM jsonb_to_recordset(%s::jsonb) s(email TEXT,reason TEXT)
            WHERE lower(btrim(credential.email))=s.email""", (now, now, json.dumps(rows)))


def project_queued(conn, values: list[dict]) -> None:
    with conn.cursor() as cur:
        cur.execute(f"""UPDATE {records._qualified(records.ACCOUNTS)} account
            SET codex_execution_status='queued',codex_active_run_id=s.run_id,
                codex_status=CASE lower(COALESCE(account.codex_credential_state,''))
                    WHEN 'valid' THEN 'success' WHEN 'pending_confirmation' THEN 'pending_confirmation'
                    WHEN 'deactivated' THEN 'deactivated'
                    ELSE CASE WHEN lower(COALESCE(account.codex_status,''))='success'
                        THEN account.codex_status ELSE 'retrying' END END,
                updated_at=%s
            FROM jsonb_to_recordset(%s::jsonb) s(account_id BIGINT,run_id BIGINT)
            WHERE account.id=s.account_id""", (records._now(), json.dumps(values)))


def active_runs(conn, account_ids: list[int], resource_family: str, active_statuses: tuple[str, ...]) -> dict[int, dict]:
    active = {}
    if account_ids:
        with conn.cursor() as cur:
            cur.execute(f"""SELECT id,task_id,account_id,status FROM {common._table('operation_runs')}
                WHERE account_id=ANY(%s) AND resource_family=%s AND status=ANY(%s) ORDER BY id DESC""",
                (account_ids, resource_family, list(active_statuses)))
            for row in cur.fetchall():
                active.setdefault(int(row["account_id"]), dict(row))
    return active
