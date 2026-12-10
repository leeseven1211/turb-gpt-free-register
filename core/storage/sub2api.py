"""Sub2API 补传与巡检状态；只保存引用、摘要和阶段，不复制凭证。"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone

from psycopg.errors import LockNotAvailable, UniqueViolation
from psycopg.rows import dict_row

from core.storage import postgres, sub2api_associations as associations
from core.storage.sub2api_repair_ownership import credential_scope as binding_scope
from core.storage.sub2api_repair_ownership import job_binding_matches, locked_credentials, verified_monitor_targets

_READY = set()
_INIT_LOCK = threading.Lock()
ACTIVE = ("queued", "running", "waiting", "cancelling", "settling", "stopping")

association_policy = associations.association_policy
disconnect_target = associations.disconnect_target
list_association_targets = associations.list_association_targets
restore_manual_association = associations.restore_manual_association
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


def _table():
    return postgres.qualified("sub2api_sync_jobs")


def init():
    """建表跟随现有 PostgreSQL 的数据库保护和 schema 隔离。"""
    postgres.ensure_schema()
    key = (postgres.database_url(), postgres.schema_name())
    with _INIT_LOCK:
        if key in _READY:
            return
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (_table() + ":init",))
            cur.execute(f"""CREATE TABLE IF NOT EXISTS {_table()} (
                id BIGSERIAL PRIMARY KEY, filename TEXT NOT NULL, backend TEXT NOT NULL,
                target_key BIGINT NOT NULL DEFAULT 0, remote_account_id BIGINT,
                account_id BIGINT, credential_id BIGINT, email TEXT NOT NULL DEFAULT '', generation TEXT NOT NULL,
                credential_scope JSONB,
                status TEXT NOT NULL DEFAULT 'pending', stage TEXT NOT NULL DEFAULT 'pending',
                error_code TEXT, error TEXT, trigger TEXT NOT NULL DEFAULT 'manual',
                attempt_count INTEGER NOT NULL DEFAULT 0, dispatch_no INTEGER NOT NULL DEFAULT 0,
                dispatch_requested BOOLEAN NOT NULL DEFAULT TRUE,
                task_id BIGINT, run_id BIGINT, next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                UNIQUE(filename,backend,target_key))""")
            cur.execute(
                f"ALTER TABLE {_table()} ADD COLUMN IF NOT EXISTS dispatch_requested BOOLEAN NOT NULL DEFAULT TRUE"
            )
            cur.execute(f"ALTER TABLE {_table()} ADD COLUMN IF NOT EXISTS credential_id BIGINT")
            cur.execute(f"ALTER TABLE {_table()} ADD COLUMN IF NOT EXISTS credential_scope JSONB")
            cur.execute(f"""CREATE UNIQUE INDEX IF NOT EXISTS sub2api_sync_credential_target
                ON {_table()} (credential_id,backend,target_key) WHERE credential_id IS NOT NULL""")
            cur.execute(f"CREATE INDEX IF NOT EXISTS sub2api_sync_jobs_due ON {_table()} (status,next_attempt_at)")
            cur.execute(f"""CREATE TABLE IF NOT EXISTS {postgres.qualified("sub2api_monitor_repairs")} (
                backend TEXT NOT NULL, account_id BIGINT NOT NULL, data JSONB NOT NULL DEFAULT '{{}}',
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now(), PRIMARY KEY(backend,account_id))""")
            associations.initialize(cur)
            _backfill_credential_account_ids(cur)
        _READY.add(key)


def _backfill_credential_account_ids(cur):
    """仅从唯一且成功的历史目标补齐关联，不增加上传次数或改变同步状态。"""
    from core.storage import records

    credentials = postgres.qualified(records.CODEX_CREDENTIALS.name)
    cur.execute("SELECT to_regclass(%s) AS credential_table", (credentials,))
    if cur.fetchone()["credential_table"] is None:
        return
    cur.execute(f"""
        WITH targets AS (
            SELECT j.credential_id, MIN(j.remote_account_id) AS remote_id,
                   MIN(j.backend) AS backend, MIN(LOWER(BTRIM(j.email))) AS email
            FROM {_table()} j
            WHERE j.status NOT IN ('superseded','disconnected') AND j.remote_account_id > 0
              AND j.credential_id IS NOT NULL AND NOT {associations.deleted_job_sql("j")}
            GROUP BY j.credential_id
            HAVING COUNT(DISTINCT (j.backend, j.remote_account_id)) = 1
               AND COUNT(DISTINCT LOWER(BTRIM(email))) = 1
               AND BOOL_OR(status = 'success')
               AND BOOL_AND(COALESCE(error_code, '') <> 'sub2api_account_missing')
        )
        SELECT c.*, t.remote_id, t.backend, j.generation, j.credential_scope
        FROM targets t JOIN {credentials} c ON c.id=t.credential_id
        JOIN {_table()} j ON j.credential_id=c.id AND j.backend=t.backend AND j.remote_account_id=t.remote_id
        WHERE j.status='success' AND NOT {associations.deleted_job_sql("j")}
          AND LOWER(BTRIM(c.email))=t.email AND t.email<>'' AND t.backend<>''
          AND NULLIF(BTRIM(c.data->>'sub2api_account_id'), '') IS NULL
        ORDER BY c.id FOR UPDATE OF c
    """)
    proven = {row["id"]: (row["remote_id"], row["backend"], row["id"]) for row in cur.fetchall()
              if job_binding_matches(row, records.merge_row(records.CODEX_CREDENTIALS, row))}
    cur.executemany(f"""UPDATE {credentials}
        SET data=data || jsonb_build_object('sub2api_account_id', %s::bigint, 'sub2api_backend_identity', %s::text)
        WHERE id=%s""", proven.values())


def credential_generation(auth_json):
    """内容摘要只用于比较凭证代际，原始凭证不写入补传表。"""
    return hashlib.sha256(
        json.dumps(auth_json, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def _public(row):
    if row is None:
        return None
    item = dict(row)
    due = item.get("next_attempt_at")
    item["retry_in_seconds"] = max(0, (due - datetime.now(timezone.utc)).total_seconds()) if due else 0
    for name, value in item.items():
        if isinstance(value, datetime):
            item[name] = value.isoformat()
    return item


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


def _cancelled_replacement(row):
    return row["status"] == "cancelled" and row["trigger"] == "replacement"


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
            submitted = submit(row, conn)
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


def begin(job_id, *, generation, run_id):
    init()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"""UPDATE {_table()} j SET status='running',stage='upload',attempt_count=attempt_count+1,
            updated_at=now() WHERE id=%s AND generation=%s AND run_id=%s AND status=ANY(%s)
            AND (j.trigger='manual' OR NOT {associations.deleted_job_sql("j")}) RETURNING *""",
            (job_id, generation, run_id, list(ACTIVE)),
        )
        return _public(cur.fetchone())


def rename_reference(job_id, *, filename, generation, run_id):
    init()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {_table()} SET filename=%s,updated_at=now() WHERE id=%s AND generation=%s AND run_id=%s",
            (filename, job_id, generation, run_id),
        )


def requeue_generation(job, observed_credential):
    """只接续原 Run 的目标，在账本事务内重新核验已读取的稳定凭证行。"""
    credential_id = int(observed_credential["id"])
    if job.get("credential_id") not in (None, credential_id):
        return False
    observed_scope = binding_scope(observed_credential)
    if not observed_scope:
        return False
    observed = {"email": job["email"], "credential_scope": observed_scope,
                "generation": credential_generation(observed_credential["content"])}
    table = _table()
    try:
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            if not associations._queue_lock(cur, credential_id, job["backend"]):
                return False
            credential = locked_credentials(cur, [credential_id]).get(credential_id)
            if (not credential or credential.get("archived") or not job_binding_matches(observed, credential)
                    or ((job.get("credential_scope") is not None or associations.job_target(job)
                         or not job.get("credential_id")) and not job_binding_matches(job, credential))):
                return False
            generation = credential_generation(credential["content"])
            if generation == job["generation"]:
                return False
            cur.execute(f"""WITH original AS (
                SELECT id FROM {table} WHERE id=%s FOR UPDATE NOWAIT
            )
                UPDATE {table} j SET filename=%s,credential_id=%s,generation=%s,
                status='pending',stage='pending',error_code=NULL,error=NULL,trigger='generation_changed',
                dispatch_requested=TRUE,attempt_count=0,task_id=NULL,run_id=NULL,next_attempt_at=now(),updated_at=now()
                FROM original
                WHERE j.id=original.id AND j.generation=%s AND j.run_id=%s AND j.status='running'
                  AND j.credential_id IS NOT DISTINCT FROM %s AND j.remote_account_id IS NOT DISTINCT FROM %s
                  AND NOT {associations.deleted_job_sql("j")}
                  AND NOT EXISTS (SELECT 1 FROM {table} other WHERE other.id<>j.id
                    AND other.backend=j.backend AND other.target_key=j.target_key
                    AND (other.filename=%s OR other.credential_id=%s))""",
                        (job["id"], credential["filename"], credential_id, generation, job["generation"],
                         job["run_id"], job.get("credential_id"), job["remote_account_id"],
                         credential["filename"], credential_id))
            return cur.rowcount == 1
    except (LockNotAvailable, UniqueViolation):
        # 其他执行仍持有或已占用目标账本位置，保留原记录等下次收口。
        return False


def cancel(job_id, *, generation, run_id, execution_id):
    """取消只收口匹配的执行，不写凭证元数据，也不替代账号租约。"""
    from core.storage.operations import store as operation

    init()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""UPDATE {_table()} j SET status='cancelled',stage='cancelled',
            dispatch_requested=FALSE,error_code='sub2api_sync_cancelled',error='用户已停止补传，可手动再次排队',updated_at=now()
            FROM {operation._table("operation_runs")} r WHERE j.id=%s AND j.generation=%s AND j.run_id=%s
            AND r.id=j.run_id AND r.execution_id=%s AND j.status NOT IN ('superseded','disconnected')""",
            (job_id, generation, run_id, execution_id),
        )
        return cur.rowcount == 1


def finish(
    job_id,
    *,
    generation,
    run_id,
    status,
    stage,
    error_code=None,
    error=None,
    remote_account_id=None,
    delay_seconds=0,
    write_metadata=None,
    fence=None,
    credential_scope=None,
):
    """旧代际/旧 Run 不可回写；元数据在持有该目标行锁期间一起确认。"""
    init()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        if fence is not None:
            from core.storage.operations import store as operation

            operation.fence_execution(cur, run_id, execution_id=fence["execution_id"], lease_token=fence["lease_token"])
        cur.execute(
            f"SELECT * FROM {_table()} WHERE id=%s AND generation=%s AND run_id=%s FOR UPDATE",
            (job_id, generation, run_id),
        )
        row = cur.fetchone()
        if not row or row["status"] in {"superseded", "disconnected"}:
            return False
        deleted = associations.deleted_targets(cur, row["credential_id"], row["backend"])
        if associations.job_is_deleted(row, deleted) or remote_account_id in deleted:
            associations.mark_jobs_disconnected(cur, [job_id])
            return False
        if write_metadata is not None:
            write_metadata()
        cur.execute(
            f"""UPDATE {_table()} SET status=%s,stage=%s,error_code=%s,error=%s,
            dispatch_requested=%s,credential_scope=COALESCE(%s::jsonb,credential_scope),
            remote_account_id=COALESCE(%s,remote_account_id),next_attempt_at=now()+(%s*interval '1 second'),
            updated_at=now() WHERE id=%s""",
            (
                status,
                stage,
                error_code,
                error,
                status == "blocked_backend",
                json.dumps(credential_scope) if status == "success" and credential_scope else None,
                remote_account_id,
                max(0, delay_seconds),
                job_id,
            ),
        )
        return True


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


def confirm_sync(
    *,
    credential_id: int,
    backend: str,
    generation: str,
    remote_account_id: int,
    replaced_job_id: int | None = None,
    replaced_run_id: int | None = None,
    fence: dict | None = None,
    count_upload: bool = False,
    credentials_confirmed: bool = True,
) -> bool:
    """在凭证身份和代际确认后记录远端状态，并可原子替代失效目标。"""
    try:
        credential_id = int(credential_id)
        remote_account_id = int(remote_account_id)
    except (TypeError, ValueError):
        return False
    if credential_id <= 0 or remote_account_id <= 0 or not str(backend).strip() or not str(generation).strip():
        return False
    if replaced_job_id is not None:
        try:
            replaced_job_id = int(replaced_job_id)
            replaced_run_id = int(replaced_run_id)
        except (TypeError, ValueError):
            return False
        if replaced_job_id <= 0 or replaced_run_id <= 0:
            return False
    if not credentials_confirmed and replaced_job_id is None:
        return False
    if fence is not None and replaced_run_id is None:
        return False

    init()
    try:
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            return _confirm_sync(
                conn, cur, credential_id=credential_id, backend=backend, generation=generation,
                remote_account_id=remote_account_id, replaced_job_id=replaced_job_id,
                replaced_run_id=replaced_run_id, fence=fence, count_upload=count_upload,
                credentials_confirmed=credentials_confirmed,
            )
    except LockNotAvailable:
        # 补传生产者先锁目标再创建账号任务；对账不反向等待它，回滚后沿原入口重试。
        return False


def _confirm_sync(
    conn, cur, *, credential_id, backend, generation, remote_account_id,
    replaced_job_id, replaced_run_id, fence, count_upload,
    credentials_confirmed,
):
    from core.storage import records
    from core.storage.operations import store as operation

    snapshot = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn)
    if not snapshot or not isinstance(snapshot.get("content"), dict):
        return False
    email = str(snapshot["content"].get("email") or "").strip()
    account = records.get_row_by(records.ACCOUNTS, "email", email, lower=True, conn=conn)
    if account:
        # 与巡检整轮决策使用相同锁键，锁内再读取身份，避免旧扫描覆盖替代结果。
        cur.execute(
            "SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0))",
            (_repair_lock_key(backend, account["id"]),),
        )
        if not cur.fetchone()["pg_try_advisory_xact_lock"]:
            return False
    if replaced_job_id is not None:
        if not account:
            return False
        # Run → 账号 → 凭证 → 目标，与执行 fence 的顺序一致；取消事实必须在事务内再核对。
        cur.execute(
            f"SELECT * FROM {operation._table('operation_runs')} WHERE id=%s FOR UPDATE",
            (replaced_run_id,),
        )
        run = cur.fetchone()
        if (
            not run or run["account_id"] != account["id"] or run.get("cancel_requested_at")
            or run["status"] in {"cancelled", "cancelling", "stopping", "stopped", "terminated"}
        ):
            return False
        if fence is not None:
            try:
                operation.fence_execution(
                    cur, replaced_run_id, execution_id=str(fence["execution_id"]),
                    lease_token=str(fence["lease_token"]),
                )
            except (KeyError, PermissionError):
                return False
    if account:
        account = records.get_row(records.ACCOUNTS, account["id"], conn=conn, for_update=True)
        if not account or str(account.get("email") or "").strip().casefold() != email.casefold():
            return False
    credential = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn, for_update=True)
    if not credential or credential.get("archived") or not isinstance(credential.get("content"), dict):
        return False
    content = credential["content"]
    if (
        not email or str(content.get("email") or "").strip().casefold() != email.casefold()
        or credential_generation(content) != generation
    ):
        return False
    cur.execute(
        "SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0))",
        (_table() + str(credential_id) + backend,),
    )
    if not cur.fetchone()["pg_try_advisory_xact_lock"]:
        return False
    if not associations.automatic_confirmation_allowed(
        cur, credential_id, backend, remote_account_id, replacement=replaced_job_id is not None,
    ):
        return False

    old_job = repair = None
    repair_data = {}
    if replaced_job_id is not None:
        provider_account_id = str(content.get("account_id") or content.get("chatgpt_account_id") or "").strip()
        if not provider_account_id:
            return False
        cur.execute(f"SELECT * FROM {_table()} WHERE id=%s FOR UPDATE NOWAIT", (replaced_job_id,))
        old_job = cur.fetchone()
        if (
            not old_job or old_job["credential_id"] != credential_id or old_job["backend"] != backend
            or old_job["generation"] != generation or old_job["run_id"] != replaced_run_id
            or old_job["status"] in {"cancelled", "superseded", "disconnected"}
            or old_job["remote_account_id"] in (None, remote_account_id)
            or associations.job_is_deleted(old_job, associations.deleted_targets(cur, credential_id, backend))
        ):
            return False
        cur.execute(
            f"""SELECT * FROM {postgres.qualified("sub2api_monitor_repairs")}
            WHERE backend=%s AND account_id=%s FOR UPDATE NOWAIT""",
            (backend, int(account["id"])),
        )
        repair = cur.fetchone()
        if repair:
            repair_data = dict(repair.get("data") or {})
            if str(repair_data.get("last_code") or "") in {"sub2api_sync_cancelled", "repair_cancelled"}:
                return False
            targets, _ = _repair_targets(repair_data)
            if int(old_job["remote_account_id"]) not in targets:
                return False

    if credentials_confirmed:
        confirmed, count_now = _confirm_success_job(
            cur, credential=credential, account=account, backend=backend, generation=generation,
            remote_account_id=remote_account_id, count_upload=count_upload,
        )
    else:
        confirmed = _prepare_unconfirmed_replacement_job(
            cur, credential=credential, account=account, backend=backend, generation=generation,
            remote_account_id=remote_account_id,
        )
        count_now = False
    if confirmed is None:
        return False
    changes = {
        "sub2api_account_id": remote_account_id,
        "sub2api_backend_identity": backend,
    }
    if count_now:
        changes.update(
            {
                "sub2_uploaded_count": int(credential.get("sub2_uploaded_count") or 0) + 1,
                "sub2_uploaded_at": datetime.now(timezone.utc).isoformat(), "sub2_sync_error": None,
            }
        )
    if confirmed["status"] == "success":
        records.patch_row(records.CODEX_CREDENTIALS, credential_id, changes, conn=conn)

    if old_job is None:
        return True
    cur.execute(
        f"""UPDATE {_table()} SET status='superseded',stage='superseded',
        dispatch_requested=FALSE,updated_at=now() WHERE id=%s""",
        (replaced_job_id,),
    )
    if not repair:
        if (
            (credentials_confirmed or confirmed["status"] == "success")
            and str(credential.get("sub2_sync_error") or "").startswith("sub2api_account_missing:")
        ):
            cur.execute(
                f"""SELECT 1 FROM {_table()} WHERE credential_id=%s AND generation=%s
                AND status NOT IN ('success','superseded','disconnected') LIMIT 1""",
                (credential_id, generation),
            )
            if not cur.fetchone():
                records.patch_row(records.CODEX_CREDENTIALS, credential_id, {"sub2_sync_error": None}, conn=conn)
        return True
    targets, mapping = _repair_targets(repair_data)
    targets = list(dict.fromkeys(
        remote_account_id if target == old_job["remote_account_id"] else target for target in targets
    ))
    mapping[str(int(old_job["remote_account_id"]))] = remote_account_id
    remaining = []
    for target in targets:
        cur.execute(
            f"""SELECT 1 FROM {_table()} WHERE credential_id=%s AND backend=%s
            AND generation=%s AND remote_account_id=%s AND status='success' LIMIT 1""",
            (credential_id, backend, generation, int(target)),
        )
        if cur.fetchone():
            remaining.append(target)
    complete = len(remaining) == len(targets)
    repair_data.update(
        remote_account_ids=targets, superseded_targets=mapping, source_generation=generation,
        stage="idle" if complete else "sync_wait",
    )
    if complete:
        repair_data.update(
            last_sync_generation=generation, last_sync_at=time.time(),
            last_code="sync_complete", manual_requested=False,
        )
    else:
        repair_data.update(last_code="sync_pending")
    cur.execute(
        f"""UPDATE {postgres.qualified("sub2api_monitor_repairs")} SET data=%s::jsonb,updated_at=now()
        WHERE backend=%s AND account_id=%s""",
        (json.dumps(repair_data, ensure_ascii=False), backend, int(account["id"])),
    )
    if (
        complete
        and (credentials_confirmed or confirmed["status"] == "success")
        and str(credential.get("sub2_sync_error") or "").startswith("sub2api_account_missing:")
    ):
        cur.execute(
            f"""SELECT 1 FROM {_table()} WHERE credential_id=%s AND generation=%s
            AND status NOT IN ('success','superseded','disconnected') LIMIT 1""",
            (credential_id, generation),
        )
        if not cur.fetchone():
            records.patch_row(records.CODEX_CREDENTIALS, credential_id, {"sub2_sync_error": None}, conn=conn)
    return True


def save_repair(backend_key, account_id, **fields):
    """巡检阶段白名单，不接收凭证或任意远端正文。"""
    unknown = set(fields) - _REPAIR_FIELDS
    if unknown:
        raise ValueError("巡检状态包含未允许字段：" + ",".join(sorted(unknown)))
    init()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        table = postgres.qualified("sub2api_monitor_repairs")
        cur.execute(
            f"SELECT data FROM {table} WHERE backend=%s AND account_id=%s FOR UPDATE",
            (backend_key, int(account_id)),
        )
        existing = cur.fetchone()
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
        cur.execute(
            f"""INSERT INTO {table} (backend,account_id,data)
            VALUES (%s,%s,%s::jsonb) ON CONFLICT(backend,account_id) DO UPDATE
            SET data={table}.data || EXCLUDED.data,updated_at=now() RETURNING *""",
            (backend_key, int(account_id), json.dumps(fields, ensure_ascii=False, default=str)),
        )
        return _repair_row(cur.fetchone())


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
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {postgres.qualified('sub2api_monitor_repairs')} WHERE backend=%s AND account_id=%s",
            (backend_key, int(account_id)),
        )
        return _repair_row(cur.fetchone())


def list_repairs(backend_key, active_only=True):
    init()
    where = " AND COALESCE(data->>'stage','idle') NOT IN ('idle','done','disconnected')" if active_only else ""
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {postgres.qualified('sub2api_monitor_repairs')} WHERE backend=%s{where} ORDER BY account_id",
            (backend_key,),
        )
        return [_repair_row(row) for row in cur.fetchall()]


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
