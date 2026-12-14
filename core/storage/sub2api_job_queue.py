"""Sub2API 补传任务的受理、待投递扫描和状态查询。"""

from __future__ import annotations

from datetime import timedelta
from sqlalchemy import any_, bindparam, case, exists, func, insert, or_, select, update
from core.storage.orm.domain_commands import all_rows, columns, equal, execute, one
from core.storage.orm.integration_entities import Sub2apiJob as Job


from psycopg.rows import dict_row

from core.storage import postgres, sub2api_associations as associations
from core.storage.sub2api_job_model import ACTIVE, _cancelled_replacement, _public, _table, credential_generation
from core.storage.sub2api_repair_ownership import job_binding_matches, locked_credentials, verified_monitor_targets
from core.storage.sub2api_schema import init


def list_jobs(*, filename=None, backend=None):
    init()
    conditions = [getattr(Job, key) == value for key, value in (("filename", filename), ("backend", backend)) if value is not None]
    with postgres.connect(row_factory=dict_row) as conn:
        return [_public(row) for row in all_rows(conn, select(*columns(Job)).where(*conditions).order_by(Job.id))]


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
        existing = all_rows(conn, select(*columns(Job)).where(
            or_(equal(Job.filename, filename), equal(Job.credential_id, credential_id)), equal(Job.backend, backend))
            .order_by(Job.id).with_for_update())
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
                row = one(conn, insert(Job).values(filename=filename, backend=backend, target_key=target,
                    remote_account_id=target or None, account_id=account_id, credential_id=credential_id,
                    email=email, generation=generation, credential_scope=expected_credential_scope,
                    trigger=trigger, next_attempt_at=func.now() + timedelta(seconds=max(0, delay_seconds)))
                    .returning(*columns(Job)))
            else:
                if row["filename"] != filename or row["credential_id"] != credential_id:
                    row = one(conn, update(Job).where(Job.id == row["id"]).values(filename=filename, credential_id=credential_id)
                              .returning(*columns(Job)))
                changed = row["generation"] != generation
                if trigger != "manual" and (row["status"] == "superseded" or _cancelled_replacement(row)):
                    results.append(_public(row))
                    continue
                explicit_retry = preferred is not None and row["status"] not in ACTIVE
                if changed or explicit_retry or row["status"] == "linked" or (
                    row["status"] not in (*ACTIVE, "success") and trigger == "manual"
                ):
                    row = one(conn, update(Job).where(Job.id == row["id"]).values(
                        generation=generation, account_id=account_id, email=email, status="pending", stage="pending",
                        error_code=None, error=None, trigger=trigger, dispatch_requested=True,
                        attempt_count=case((Job.generation != generation, 0), else_=Job.attempt_count),
                        task_id=None, run_id=None, next_attempt_at=func.now() + timedelta(seconds=max(0, delay_seconds)),
                        updated_at=func.now()).returning(*columns(Job)))
                elif account_id and not row["account_id"]:
                    row = one(conn, update(Job).where(Job.id == row["id"]).values(account_id=account_id, email=email,
                        stage="pending", error_code=None, error=None, next_attempt_at=func.now(), updated_at=func.now()).returning(*columns(Job)))
                if (expected_credential_scope is not None and row["credential_scope"] is None
                        and row["status"] not in {"cancelled", "disconnected"}):
                    row = one(conn, update(Job).where(Job.id == row["id"]).values(
                        credential_scope=expected_credential_scope, updated_at=func.now()).returning(*columns(Job)))
            if not failure and row["status"] in ("pending", "blocked_backend"):
                row = one(conn, update(Job).where(Job.id == row["id"]).values(dispatch_requested=True).returning(*columns(Job)))
            if failure and row["status"] not in ACTIVE:
                row = one(conn, update(Job).where(Job.id == row["id"], equal(Job.generation, generation)).values(
                    status="pending", stage=failure.get("stage", "upload"),
                    error_code=failure.get("error_code", "sub2api_sync_failed"),
                    error=failure.get("error", "Sub2API 同步失败"), dispatch_requested=False,
                    attempt_count=Job.attempt_count + 1, next_attempt_at=func.now() + timedelta(seconds=max(1, delay_seconds)),
                    updated_at=func.now()).returning(*columns(Job)))
            results.append(_public(row))
        return results


def enqueue_due(backend, submit, *, include_retries=True):
    """行锁与 durable 提交共用事务；多进程扫描不会重复创建活跃 Run。"""
    from core.storage.operations import store as operation

    operation.init()
    init()
    queued = pending = 0
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        execute(conn, update(Job).where(Job.backend != backend, Job.status == "pending").values(status="blocked_backend", stage="configuration",
            error_code="sub2api_backend_changed", error="Sub2API 后端已变化，旧目标保留等待原后端", updated_at=func.now()))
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
                execute(conn, update(Job).where(Job.id == row["id"]).values(stage="waiting_account",
                    error_code="sub2api_local_account_missing", error="本地账号暂不存在，等待账号恢复后继续补传", updated_at=func.now()))
                pending += 1
                continue
            from core.storage.sub2api_work import work_on
            with work_on(conn) as work:
                submitted = submit(row, work)
            if not submitted.get("accepted"):
                blocked = submitted.get("blocked_status")
                execute(conn, update(Job).where(Job.id == row["id"]).values(
                    status=func.coalesce(bindparam("status", blocked, type_=Job.status.type), Job.status),
                    stage="blocked" if blocked else "waiting_lease", error_code=submitted.get("error_code") or "sub2api_account_busy",
                    error=submitted.get("error") if blocked else (
                        "账号已有操作，稍后补传" if submitted.get("busy") else "账号当前无法入队，保留补传等待重试"),
                    dispatch_requested=case((bool(blocked), False), else_=Job.dispatch_requested), updated_at=func.now()))
                pending += 1
                continue
            execute(conn, update(Job).where(Job.id == row["id"], equal(Job.generation, row.get("previous_generation", row["generation"]))).values(
                status="queued", stage="queued", task_id=submitted["task_id"], run_id=submitted["run_id"], filename=row["filename"],
                credential_id=row["credential_id"], attempt_count=case((Job.generation != row["generation"], 0), else_=Job.attempt_count),
                generation=row["generation"], dispatch_requested=False, dispatch_no=Job.dispatch_no + 1, updated_at=func.now()))
            queued += 1
    return {"queued": queued, "pending": pending}


def job_counts():
    """状态页只查询聚合数量，避免将账号引用带到公开运行状态。"""
    init()
    with postgres.connect(row_factory=dict_row) as conn:
        return {row["status"]: int(row["n"]) for row in all_rows(conn,
            select(Job.status, func.count().label("n")).group_by(Job.status))}


def has_dispatch_requests(backend):
    """已经接受的一次性请求即使全局自动开关关闭也必须完成投递。"""
    init()
    with postgres.connect() as conn:
        row = one(conn, select(exists().where(equal(Job.backend, backend), or_(
            Job.dispatch_requested & Job.status.in_(("pending", "blocked_backend")), Job.status == any_(list(ACTIVE)))).label("present")))
        return bool(row["present"])
