"""注册重试后处理的分块建单、账号预占和来源回执提交。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped


def _commit(cur, prepared: PreparedFollowups, rows: list[dict]) -> dict[int, dict]:
    output = dict(prepared.replies)
    references, repairs = list(prepared.references), list(prepared.repairs)
    written = []
    for chunk in owner._chunks(rows):
        owner._claim_plans(cur, chunk, output)
        if not chunk:
            continue
        owner._insert(cur, chunk)
        for row in chunk:
            output[row["source_job_id"]] = owner._receipt(row, reused=False)
        references.extend(row for row in chunk if row["action"] == "twofa")
        written.extend(chunk)
    for chunk in owner._chunks(references):
        cur.execute(f"""UPDATE {owner.records._qualified(owner.records.JOBS)} job
            SET data=job.data || jsonb_build_object('registration_account_task_id',item.task_id),
                updated_at=%s
            FROM jsonb_to_recordset(%s::jsonb) item(source_job_id bigint,task_id bigint)
            WHERE job.id=item.source_job_id""", (owner.records._now(), owner._json(chunk)))
    for chunk in owner._chunks(repairs):
        cur.execute(f"""UPDATE {owner.common._table('operation_tasks')} task
            SET parent_task_id=item.parent_task_id,root_task_id=item.root_task_id
            FROM jsonb_to_recordset(%s::jsonb) item(task_id bigint,parent_task_id bigint,root_task_id bigint)
            WHERE task.id=item.task_id AND task.parent_task_id IS NULL""", (owner._json(chunk),))
    changed = [row for row in written if row.get("reconcile_parent")] + repairs
    if changed:
        from core.storage.operations.bulk_retry_reconcile import reconcile_parents_many
        from core.storage.operations.bulk_retry_registration import reconcile_registration_many

        facts = reconcile_parents_many(cur, [row["parent_task_id"] for row in changed],
                                       child_task_ids=[row["task_id"] for row in changed])
        registration_batches = reconcile_registration_many(
            cur, child_task_ids=[], parent_run_ids=facts["registration_run_ids"],
        )
        from core.storage.operations.bulk_retry_projection import refresh_batches_many

        refresh_batches_many(cur, set(facts["batch_ids"]) | set(registration_batches))
    return output


def _claim_plans(cur, rows: list[dict], output: dict) -> None:
    plans = [row for row in rows if row["action"] == "plan_check"]
    if not plans:
        return
    guard, params = owner.stage_claims.stage_claim_guard("plan_check")
    now = owner.records._now()
    # 时间边界继续由原入口计算，条件只改为显式映射表达式。
    status = _mapped.Account.plan_check_status
    queued = _mapped.Account.data["plan_check_queued_at"].astext
    started = _mapped.Account.data["plan_check_started_at"].astext
    deadline = _mapped.Account.data["plan_check_deadline_at"].astext
    timestamp = lambda field: _mapped.func.coalesce(field, "").op("~")("^[0-9]{4}-")
    available = _mapped.or_(
        _mapped.func.coalesce(status, "").not_in(["queued", "running"]),
        _mapped.and_(status == "queued", _mapped.or_(~timestamp(queued), queued < params[0])),
        _mapped.and_(status == "running", _mapped.or_(~timestamp(started), started < params[1])),
    )
    guard = _mapped.and_(
        available, ~_mapped.and_(status == "running", timestamp(deadline), deadline > params[2])
    )
    result = _mapped.registration(
        cur,
        _mapped.update(_mapped.Account)
        .values(
            plan_check_status="queued",
            updated_at=now,
            data=_mapped.Account.data.op("||")(
                _mapped.cast(
                    {
                        "plan_check_trigger": "registration_retry_plan_check",
                        "plan_check_queued_at": now,
                        "plan_check_started_at": None,
                        "plan_check_deadline_at": None,
                        "plan_check_completed_at": None,
                        "plan_check_error": None,
                    },
                    _mapped.JSONB,
                )
            ),
        )
        .where(_mapped.any_values(_mapped.Account.id, [row["account_id"] for row in plans]), guard)
        .returning(_mapped.Account.id),
    )
    allowed = {row["id"] for row in result.fetchall()}
    rejected = {row["source_job_id"] for row in plans if row["account_id"] not in allowed}
    for source_id in rejected:
        output[source_id] = owner._error("该账号正在查询套餐", busy=True)
    rows[:] = [row for row in rows if row["source_job_id"] not in rejected]


def _insert(cur, rows: list[dict]) -> None:
    fresh = [row for row in rows if row["new_task"]]
    if fresh:
        cur.execute(f"""INSERT INTO {owner.common._table('operation_tasks')}
            (task_uuid,source_system,source_id,task_type,target_type,target_id,account_id,email_snapshot,
             requested_action,status,target_status,current_stage,next_actions,trigger,data,parent_task_id,root_task_id)
            SELECT task_uuid,source_system,source_id,task_type,'account',account_id,account_id,email,
                task_type,'queued','pending','queued','[]'::jsonb,trigger,data,parent_task_id,root_task_id
            FROM jsonb_to_recordset(%s::jsonb) item(task_uuid text,source_system text,source_id text,
                task_type text,account_id bigint,email text,trigger text,data jsonb,parent_task_id bigint,root_task_id bigint)
            RETURNING id,task_uuid""", (owner._json(fresh),))
        created = {row["task_uuid"]: row["id"] for row in cur.fetchall()}
        for row in fresh:
            row["task_id"] = created[row["task_uuid"]]
    cur.execute(f"""INSERT INTO {owner.common._table('operation_runs')}
        (run_uuid,task_id,run_no,source_system,source_id,status,account_id,resource_family,
         batch_id,cancellation_token,log_file,data)
        SELECT run_uuid,task_id,run_no,source_system,run_uuid,'queued',account_id,resource_family,
            batch_id,cancellation_token,log_file,data
        FROM jsonb_to_recordset(%s::jsonb) item(run_uuid text,task_id bigint,run_no int,source_system text,
            account_id bigint,resource_family text,batch_id bigint,cancellation_token text,log_file text,data jsonb)
        RETURNING id,task_id""", (owner._json(rows),))
    created_runs = {row["task_id"]: row["id"] for row in cur.fetchall()}
    for row in rows:
        row["run_id"] = created_runs[row["task_id"]]
    payload = owner._json(rows)
    cur.execute(f"""UPDATE {owner.common._table('operation_tasks')} task
        SET status='queued',target_status='pending',current_stage='queued',last_run_id=item.run_id,
            error_category=NULL,error_code=NULL,error_message=NULL,completed_at=NULL,
            next_actions='[]'::jsonb,updated_at=now(),trigger=item.trigger,
            parent_task_id=COALESCE(task.parent_task_id,item.parent_task_id),
            root_task_id=COALESCE(item.root_task_id,task.root_task_id,task.id)
        FROM jsonb_to_recordset(%s::jsonb) item(task_id bigint,run_id bigint,trigger text,
            parent_task_id bigint,root_task_id bigint)
        WHERE task.id=item.task_id""", (payload,))
    cur.execute(f"""INSERT INTO {owner.common._table('operation_events')}
        (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
        SELECT event_uuid,task_id,run_id,source_system,event_uuid,'INFO','queued',
            'run.queued','任务已加入队列','{{}}'::jsonb
        FROM jsonb_to_recordset(%s::jsonb) item(event_uuid text,task_id bigint,run_id bigint,source_system text)""",
        (payload,))
    codex = [row for row in rows if row["action"] == "codex"]
    if codex:
        cur.execute(f"""UPDATE {owner.records._qualified(owner.records.ACCOUNTS)} account
            SET codex_execution_status='queued',codex_active_run_id=item.run_id,updated_at=%s,
                codex_status=CASE
                    WHEN account.codex_credential_state='valid' THEN 'success'
                    WHEN account.codex_credential_state='pending_confirmation' THEN 'pending_confirmation'
                    WHEN account.codex_status='success' THEN account.codex_status ELSE 'retrying' END
            FROM jsonb_to_recordset(%s::jsonb) item(account_id bigint,run_id bigint)
            WHERE account.id=item.account_id""", (owner.records._now(), owner._json(codex)))


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.registration.retry_followups as owner

PreparedFollowups = owner.PreparedFollowups
