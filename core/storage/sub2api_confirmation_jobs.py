"""Sub2API 远端确认和失效目标替代时的任务账本写入。"""

from __future__ import annotations

import json

from core.storage.sub2api_job_model import ACTIVE, _table
from core.storage.sub2api_repair_ownership import credential_scope as binding_scope


def _confirm_success_job(cur, *, credential, account, backend, generation, remote_account_id, count_upload):
    scope = json.dumps(binding_scope(credential))
    cur.execute(
        f"""SELECT * FROM {_table()}
        WHERE credential_id=%s AND backend=%s AND (target_key=%s OR remote_account_id=%s)
        ORDER BY id FOR UPDATE NOWAIT""",
        (int(credential["id"]), backend, remote_account_id, remote_account_id),
    )
    rows = list(cur.fetchall())
    if rows:
        if any(row["status"] in {"cancelled", "superseded", "disconnected"} for row in rows):
            return None, False
        counted = any(
            row["generation"] == generation and row["trigger"] == "confirmation_counted" for row in rows
        )
        count_now = bool(count_upload and not counted)
        cur.execute(
            f"""UPDATE {_table()} SET filename=%s,remote_account_id=%s,account_id=%s,email=%s,
            generation=%s,credential_scope=%s::jsonb,status='success',stage='complete',error_code=NULL,error=NULL,
            trigger=%s,task_id=NULL,run_id=NULL,dispatch_requested=FALSE,
            next_attempt_at=now(),updated_at=now()
            WHERE id=ANY(%s) RETURNING *""",
            (
                credential["filename"],
                int(remote_account_id),
                int(account["id"]) if account else None,
                account["email"] if account else credential["content"]["email"],
                generation, scope,
                "confirmation_counted" if counted or count_upload else "confirmation",
                [row["id"] for row in rows],
            ),
        )
        return cur.fetchone(), count_now
    cur.execute(
        f"""INSERT INTO {_table()}
        (filename,backend,target_key,remote_account_id,account_id,credential_id,email,generation,credential_scope,
         status,stage,trigger,dispatch_requested,next_attempt_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,'success','complete',%s,FALSE,now())
        RETURNING *""",
        (
            credential["filename"],
            backend,
            int(remote_account_id),
            int(remote_account_id),
            int(account["id"]) if account else None,
            int(credential["id"]),
            account["email"] if account else credential["content"]["email"],
            generation, scope,
            "confirmation_counted" if count_upload else "confirmation",
        ),
    )
    return cur.fetchone(), bool(count_upload)


def _prepare_unconfirmed_replacement_job(
    cur, *, credential, account, backend, generation, remote_account_id
):
    cur.execute(
        f"""SELECT * FROM {_table()}
        WHERE credential_id=%s AND backend=%s AND (target_key=%s OR remote_account_id=%s)
        ORDER BY id FOR UPDATE NOWAIT""",
        (int(credential["id"]), backend, remote_account_id, remote_account_id),
    )
    rows = list(cur.fetchall())
    if any(row["status"] in {"cancelled", "superseded", "disconnected"} for row in rows):
        return None
    current_rows = [row for row in rows if row["generation"] == generation]
    current = next((row for row in current_rows if row["status"] == "success"), None)
    if current:
        confirmed, _ = _confirm_success_job(
            cur, credential=credential, account=account, backend=backend,
            generation=generation, remote_account_id=remote_account_id, count_upload=False,
        )
        return confirmed
    current = next((row for row in current_rows if row["status"] in ACTIVE), None)
    if current:
        return current
    current = next((row for row in current_rows if row["status"] == "pending"), None)

    account_id = int(account["id"]) if account else None
    email = account["email"] if account else credential["content"]["email"]
    if rows:
        row = current or rows[0]
        cur.execute(
            f"""UPDATE {_table()} SET filename=%s,remote_account_id=%s,account_id=%s,email=%s,
            generation=%s,status='pending',stage='pending',error_code=NULL,error=NULL,
            trigger='replacement',task_id=NULL,run_id=NULL,dispatch_requested=TRUE,
            attempt_count=CASE WHEN generation<>%s THEN 0 ELSE attempt_count END,
            next_attempt_at=now(),updated_at=now()
            WHERE id=%s RETURNING *""",
            (
                credential["filename"],
                int(remote_account_id),
                account_id,
                email,
                generation,
                generation,
                row["id"],
            ),
        )
        return cur.fetchone()
    cur.execute(
        f"""INSERT INTO {_table()}
        (filename,backend,target_key,remote_account_id,account_id,credential_id,email,generation,
         status,stage,trigger,dispatch_requested,next_attempt_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'pending','pending','replacement',TRUE,now())
        RETURNING *""",
        (
            credential["filename"],
            backend,
            int(remote_account_id),
            int(remote_account_id),
            account_id,
            int(credential["id"]),
            email,
            generation,
        ),
    )
    return cur.fetchone()
