"""Sub2API 补传任务的受理、待投递扫描和状态查询。"""

from __future__ import annotations

import json

from psycopg.rows import dict_row

from core.storage import postgres, sub2api_associations as associations
from core.storage.sub2api_job_model import ACTIVE, _cancelled_replacement, _public, _table, credential_generation
from core.storage.sub2api_repair_ownership import job_binding_matches, locked_credentials, verified_monitor_targets
from core.storage.sub2api_schema import init


def list_jobs(*, filename=None, backend=None):
    init()
    clauses, args = [], []
    for key, value in (("filename", filename), ("backend", backend)):
        if value is not None:
            clauses.append(f"{key}=%s")
            args.append(value)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table()}{where} ORDER BY id", args)
        return [_public(row) for row in cur.fetchall()]

def queue(
    filename,
    *,
    backend,
    generation,
    account_id,
    email,
    credential_id=None,
    remote_account_ids=None,
    trigger="manual",
    delay_seconds=0,
    failure=None,
    preferred_job_id=None,
    expected_credential_scope=None,
):
    """同后端逐目标幂等更新；新代际覆盖待同步状态，旧 Run 只保留在任务历史。"""
    init()
    remote_ids = None if remote_account_ids is None else list(dict.fromkeys(remote_account_ids))
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
            (_table() + str(credential_id or filename) + backend,),
        )
        credential = None
        if expected_credential_scope is not None:
            credential = locked_credentials(cur, [credential_id]).get(credential_id)
            if not credential or credential.get("archived") or not job_binding_matches({
                "email": email, "generation": generation, "credential_scope": expected_credential_scope,
            }, credential):
                return []
            owned = verified_monitor_targets(cur, credential_id, backend)
            remote_ids = [target for target in remote_ids or [] if target in owned]
            if not remote_ids:
                return []
            filename = credential["filename"]
            generation = credential_generation(credential["content"])
        cur.execute(
            f"""SELECT * FROM {_table()} WHERE (filename=%s OR credential_id=%s)
            AND backend=%s ORDER BY id FOR UPDATE""",
            (filename, credential_id, backend),
        )
        existing = list(cur.fetchall())
        if credential is not None:
            matching = [row for row in existing if row["credential_id"] in (None, credential_id)
                        and job_binding_matches(row, credential)]
            conflicts = {row["target_key"] for row in existing if row["filename"] == filename and row not in matching}
            remote_ids = [target for target in remote_ids if target not in conflicts]
            if not remote_ids:
                return []
            existing = matching
        deleted = associations.deleted_targets(cur, credential_id, backend)
        cancelled = associations.cancelled_replacement_targets(cur, credential_id, backend) if trigger != "manual" else set()
        targets = remote_ids or [
            associations.job_target(row) or 0 for row in existing
            if row["status"] not in {"superseded", "disconnected"}
        ]
        preferred = None
        if preferred_job_id is not None:
            preferred = next((row for row in existing if row["id"] == preferred_job_id), None)
            if trigger != "manual" or not credential_id or not preferred or preferred["credential_id"] != credential_id:
                raise ValueError("原补传记录与当前凭证或后端不匹配")
            target = associations.job_target(preferred) or 0
            if (remote_ids is None and target) or (remote_ids is not None and remote_ids != [target]):
                raise ValueError("原补传记录与指定目标不匹配")
            targets = [target]
        if remote_ids is None and cancelled:
            targets = associations._association_targets(cur, credential_id, backend, set(deleted) | cancelled)
        if not targets and not (deleted or cancelled):
            targets = [0]
        results = []
        for target in dict.fromkeys(targets):
            if (not target and (deleted or cancelled)) or (
                target in deleted and not (trigger == "manual" and remote_ids)
            ):
                continue
            row = preferred or next((r for r in existing if r["target_key"] == target), None)
            if row is None:
                row = next((r for r in existing if r["remote_account_id"] == target), None)
            if row is None:
                cur.execute(
                    f"""INSERT INTO {_table()}
                    (filename,backend,target_key,remote_account_id,account_id,credential_id,email,generation,credential_scope,trigger,next_attempt_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,now()+(%s*interval '1 second')) RETURNING *""",
                    (
                        filename,
                        backend,
                        target,
                        target or None,
                        account_id,
                        credential_id,
                        email,
                        generation,
                        json.dumps(expected_credential_scope) if expected_credential_scope is not None else None,
                        trigger,
                        max(0, delay_seconds),
                    ),
                )
                row = cur.fetchone()
            else:
                if row["filename"] != filename or row["credential_id"] != credential_id:
                    cur.execute(
                        f"UPDATE {_table()} SET filename=%s,credential_id=%s WHERE id=%s RETURNING *",
                        (filename, credential_id, row["id"]),
                    )
                    row = cur.fetchone()
                changed = row["generation"] != generation
                if trigger != "manual" and (
                    row["status"] == "superseded" or _cancelled_replacement(row)
                ):
                    results.append(_public(row))
                    continue
                # 普通队列保持同代际幂等，显式重跑可更新原来成功的任务。
                explicit_retry = preferred is not None and row["status"] not in ACTIVE
                if changed or explicit_retry or row["status"] == "linked" or (
                    row["status"] not in (*ACTIVE, "success") and trigger == "manual"
                ):
                    cur.execute(
                        f"""UPDATE {_table()} SET generation=%s,account_id=%s,email=%s,
                        status='pending',stage='pending',error_code=NULL,error=NULL,trigger=%s,
                        dispatch_requested=TRUE,
                        attempt_count=CASE WHEN generation<>%s THEN 0 ELSE attempt_count END,
                        task_id=NULL,run_id=NULL,next_attempt_at=now()+(%s*interval '1 second'),updated_at=now()
                        WHERE id=%s RETURNING *""",
                        (generation, account_id, email, trigger, generation, max(0, delay_seconds), row["id"]),
                    )
                    row = cur.fetchone()
                elif account_id and not row["account_id"]:
                    cur.execute(
                        f"""UPDATE {_table()} SET account_id=%s,email=%s,stage='pending',
                        error_code=NULL,error=NULL,next_attempt_at=now(),updated_at=now() WHERE id=%s RETURNING *""",
                        (account_id, email, row["id"]),
                    )
                    row = cur.fetchone()
                if (expected_credential_scope is not None and row["credential_scope"] is None
                        and row["status"] not in {"cancelled", "disconnected"}):
                    cur.execute(f"""UPDATE {_table()} SET credential_scope=%s::jsonb,updated_at=now()
                        WHERE id=%s RETURNING *""", (json.dumps(expected_credential_scope), row["id"]))
                    row = cur.fetchone()
            if not failure and row["status"] in ("pending", "blocked_backend"):
                cur.execute(f"UPDATE {_table()} SET dispatch_requested=TRUE WHERE id=%s RETURNING *", (row["id"],))
                row = cur.fetchone()
            if failure and row["status"] not in ACTIVE:
                cur.execute(
                    f"""UPDATE {_table()} SET status='pending',stage=%s,error_code=%s,error=%s,
                    dispatch_requested=FALSE,
                    attempt_count=attempt_count+1,next_attempt_at=now()+(%s*interval '1 second'),updated_at=now()
                    WHERE id=%s AND generation=%s RETURNING *""",
                    (
                        failure.get("stage", "upload"),
                        failure.get("error_code", "sub2api_sync_failed"),
                        failure.get("error", "Sub2API 同步失败"),
                        max(1, delay_seconds),
                        row["id"],
                        generation,
                    ),
                )
                row = cur.fetchone()
            results.append(_public(row))
        return results


def enqueue_due(backend, submit, *, include_retries=True):
    """行锁与 durable 提交共用事务；多进程扫描不会重复创建活跃 Run。"""
    from core.storage.operations import store as operation

    operation.init()
    init()
    queued = pending = 0
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"""UPDATE {_table()} SET status='blocked_backend',stage='configuration',
            error_code='sub2api_backend_changed',error='Sub2API 后端已变化，旧目标保留等待原后端',updated_at=now()
            WHERE backend<>%s AND status='pending'""",
            (backend,),
        )
        cur.execute(
            f"""UPDATE {_table()} j SET status='cancelled',stage='cancelled',
            dispatch_requested=FALSE,error_code='sub2api_sync_cancelled',error='用户已停止补传，可手动再次排队',updated_at=now()
            FROM {operation._table("operation_runs")} r WHERE r.id=j.run_id AND j.status=ANY(%s)
            AND r.status IN ('cancelled','stopped','terminated')""",
            (list((*ACTIVE, "pending", "blocked_backend")),),
        )
        cur.execute(
            f"""UPDATE {_table()} j SET status='pending',stage='recovered',task_id=NULL,run_id=NULL,
            dispatch_requested=TRUE,next_attempt_at=now(),updated_at=now() WHERE j.status=ANY(%s) AND NOT EXISTS
            (SELECT 1 FROM {operation._table("operation_runs")} r WHERE r.id=j.run_id AND r.status=ANY(%s))""",
            (list(ACTIVE), list(ACTIVE)),
        )
        cur.execute(
            f"""SELECT j.* FROM {_table()} j WHERE backend=%s AND status IN ('pending','blocked_backend')
            AND (j.trigger='manual' OR NOT {associations.deleted_job_sql("j")})
            AND (dispatch_requested OR %s) AND next_attempt_at<=now()
            ORDER BY next_attempt_at,id FOR UPDATE SKIP LOCKED LIMIT 100""",
            (backend, bool(include_retries)),
        )
        for row in list(cur.fetchall()):
            if not row["account_id"]:
                cur.execute(
                    f"""UPDATE {_table()} SET stage='waiting_account',error_code='sub2api_local_account_missing',
                    error='本地账号暂不存在，等待账号恢复后继续补传',updated_at=now() WHERE id=%s""",
                    (row["id"],),
                )
                pending += 1
                continue
            from core.storage.sub2api_work import work_on
            with work_on(conn) as work:
                submitted = submit(row, work)
            if not submitted.get("accepted"):
                blocked = submitted.get("blocked_status")
                cur.execute(
                    f"""UPDATE {_table()} SET status=COALESCE(%s,status),stage=%s,error_code=%s,error=%s,
                    dispatch_requested=CASE WHEN %s THEN FALSE ELSE dispatch_requested END,
                    updated_at=now() WHERE id=%s""",
                    (
                        blocked,
                        "blocked" if blocked else "waiting_lease",
                        submitted.get("error_code") or "sub2api_account_busy",
                        submitted.get("error")
                        if blocked
                        else (
                            "账号已有操作，稍后补传" if submitted.get("busy") else "账号当前无法入队，保留补传等待重试"
                        ),
                        bool(blocked),
                        row["id"],
                    ),
                )
                pending += 1
                continue
            cur.execute(
                f"""UPDATE {_table()} SET status='queued',stage='queued',task_id=%s,run_id=%s,
                filename=%s,credential_id=%s,attempt_count=CASE WHEN generation<>%s THEN 0 ELSE attempt_count END,generation=%s,
                dispatch_requested=FALSE,dispatch_no=dispatch_no+1,updated_at=now() WHERE id=%s AND generation=%s""",
                (
                    submitted["task_id"],
                    submitted["run_id"],
                    row["filename"],
                    row["credential_id"],
                    row["generation"],
                    row["generation"],
                    row["id"],
                    row.get("previous_generation", row["generation"]),
                ),
            )
            queued += 1
    return {"queued": queued, "pending": pending}


def job_counts():
    """状态页只查询聚合数量，避免将账号引用带到公开运行状态。"""
    init()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT status,count(*) AS n FROM {_table()} GROUP BY status")
        return {row["status"]: int(row["n"]) for row in cur.fetchall()}


def has_dispatch_requests(backend):
    """已经接受的一次性请求即使全局自动开关关闭也必须完成投递。"""
    init()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""SELECT EXISTS(SELECT 1 FROM {_table()} WHERE backend=%s AND
            ((dispatch_requested AND status IN ('pending','blocked_backend')) OR status=ANY(%s)))""",
            (backend, list(ACTIVE)),
        )
        return bool(cur.fetchone()[0])
