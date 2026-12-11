"""任务中心原生 Task 的同事务集合重试；不改变原来的执行资格。"""
from __future__ import annotations

import json

from psycopg.errors import SerializationFailure
from psycopg.pq import TransactionStatus

from core.storage import records
from core.storage.operations import common
from core.storage.operations.bulk_retry_candidates import (
    _ParentChanged,
    _prepare_chunk,
    _rejected,
    prelock_selected_parents,
)

_CHUNK_SIZE = 500


def lock_retry_parents_many(conn, task_ids, *, additional_parent_task_ids=()) -> dict[int, int]:
    """在账号和子 Task 锁之前锁定精确父上下文，返回父 Task 的 Run 代次。

    调用者拥有完整受理保存点并负责竞争重试；返回后须在后续 Task 锁内核对代次。
    锁冲突或代次变化抛 PostgreSQL 序列化异常，不能忽略该异常继续写入事实。
    注册后处理解析出的父 Task 可一并传入，批次及父 Run/Task 按全局顺序预锁。
    """
    specs = [{"task_id": int(value)} for value in dict.fromkeys(task_ids)]
    additional = {int(value) for value in additional_parent_task_ids}
    if not specs and not additional:
        return {}
    try:
        return _prelock_selected_parents(conn, specs, additional_parent_task_ids=additional)
    except _ParentChanged:
        raise SerializationFailure("父任务状态已变化，请刷新后重试") from None


def prepare_retry_tasks_many(
    conn, specifications: list[dict], *, selected_parents: dict[int, int] | None = None,
) -> dict:
    """锁定并完整验证原生重试，供跨来源规划器在写入之前挑选账号/资源赢家。

    本函数不追加 Run、不重置账号排队投影，也不替候选预占资源名额。调用者必须
    在同一事务保留返回行对应的 Task/账号锁，并把最终赢家传给 commit 接口。
    已先锁全部来源父上下文的调用者可传 selected_parents，避免反向补拿父锁。
    """
    selected = {}
    for spec in specifications:
        selected.setdefault(int(spec["task_id"]), dict(spec))
    specs = list(selected.values())
    try:
        parents = (_prelock_selected_parents(conn, specs) if specs else {}) if selected_parents is None else dict(selected_parents)
        rows, replies = [], {}
        for offset in range(0, len(specs), _CHUNK_SIZE):
            prepared = _prepare_chunk(conn, specs[offset:offset + _CHUNK_SIZE], selected_parents=parents)
            rows.extend(prepared["rows"])
            replies.update(prepared["replies"])
        return {"rows": rows, "replies": replies, "selected_parents": parents}
    except _ParentChanged:
        raise SerializationFailure("父任务状态已变化，请刷新后重试") from None


def commit_retry_tasks_many(conn, rows: list[dict]) -> dict[int, dict]:
    """只写入已准备行中的最终赢家；与调用方事实及整波回执保持同一事务。"""
    selected = {}
    for row in rows:
        selected.setdefault(int(row["task_id"]), dict(row))
    planned = list(selected.values())
    if not planned:
        return {}
    if conn.info.transaction_status == TransactionStatus.IDLE:
        conn.execute("BEGIN")
    output = {}
    with conn.transaction():
        for offset in range(0, len(planned), _CHUNK_SIZE):
            output.update(_commit_chunk(conn, planned[offset:offset + _CHUNK_SIZE]))
    return output


def retry_tasks_many(conn, specifications: list[dict]) -> dict[int, dict]:
    """集合追加各原生逻辑任务的新 Run，不提交事务或发送调度通知。

    调用者先完成领域配置检查并拥有事务。规格包含 task_id、可选 data/trigger、
    expected_previous_run_id 和 codex_state；同一 Task 只使用首次规格。
    """
    selected = {}
    for spec in specifications:
        selected.setdefault(int(spec["task_id"]), dict(spec))
    output = {}
    specs = list(selected.values())
    if not specs:
        return output
    if conn.info.transaction_status == TransactionStatus.IDLE:
        # 先进入调用方事务，再创建内层保存点；IDLE 上直接 transaction() 会提前提交。
        conn.execute("BEGIN")
    # 调用方即使捕获异常，整次集合追加也不能留下半条 Task/Run/账号投影。
    for attempt in range(3):
        try:
            with conn.transaction():
                group_results = {}
                selected_parents = _prelock_selected_parents(conn, specs)
                for offset in range(0, len(specs), _CHUNK_SIZE):
                    output.update(_retry_chunk(conn, specs[offset:offset + _CHUNK_SIZE],
                                               selected_parents=selected_parents, group_results=group_results))
            return output
        except _ParentChanged:
            output.clear()
            if attempt == 2:
                raise SerializationFailure("父任务状态已变化，请刷新后重试") from None
    return output


def _prelock_selected_parents(conn, specs: list[dict], *, additional_parent_task_ids=()) -> dict[int, int]:
    return prelock_selected_parents(
        conn, specs, chunk_size=_CHUNK_SIZE, additional_parent_task_ids=additional_parent_task_ids,
    )


def _retry_chunk(conn, specs: list[dict], *, selected_parents: dict[int, int], group_results: dict) -> dict[int, dict]:
    prepared = _prepare_chunk(conn, specs, selected_parents=selected_parents, group_results=group_results)
    output = prepared["replies"]
    output.update(_commit_chunk(conn, prepared["rows"]))
    for key, winner in prepared["planned_groups"].items():
        if output[winner].get("accepted"):
            group_results[key] = output[winner]
    for task_id, winner in prepared["reuse"].items():
        output[task_id] = {**output[winner], **({"reused": True} if output[winner].get("accepted") else {})}
    return output


def _commit_chunk(conn, prepared_rows: list[dict]) -> dict[int, dict]:
    if not prepared_rows:
        return {}
    rows = [dict(row) for row in prepared_rows]
    output = {}
    with conn.cursor() as cur:
        payload = json.dumps(rows, ensure_ascii=False)
        cur.execute(f"""INSERT INTO {common._table('operation_runs')}
            (run_uuid,task_id,run_no,source_system,source_id,status,batch_id,account_id,
             resource_family,cancellation_token,log_file,data)
            SELECT s.run_uuid,s.task_id,s.run_no,s.source_system,s.run_uuid,'queued',
                s.batch_id,s.account_id,s.resource_family,s.cancellation_token,s.log_file,s.data
            FROM jsonb_to_recordset(%s::jsonb) s(run_uuid TEXT,task_id BIGINT,run_no INTEGER,
                source_system TEXT,batch_id BIGINT,account_id BIGINT,resource_family TEXT,
                cancellation_token TEXT,log_file TEXT,data JSONB)
            ON CONFLICT DO NOTHING RETURNING *""", (payload,))
        inserted = {int(row["task_id"]): dict(row) for row in cur.fetchall()}
        for row in rows:
            if row["task_id"] not in inserted:
                output[row["task_id"]] = _rejected(row["task_id"], "账号操作仍在执行，请稍后重试", busy=True)
        rows = [row for row in rows if row["task_id"] in inserted]
        if not rows:
            return output
        batches = {int(value) for row in rows
                   for value in (row["task_batch_id"], row["previous_batch_id"]) if value}
        parents = {int(row["parent_task_id"]) for row in rows if row["parent_task_id"]}
        passwords = {row["task_id"] for row in rows if row["task_type"] == "password_setup"}
        for row in rows:
            row["run_id"] = int(inserted[row["task_id"]]["id"])
        payload = json.dumps(rows, ensure_ascii=False)
        cur.execute(f"""UPDATE {common._table('operation_tasks')} t
            SET status='queued',target_status='pending',current_stage='queued',last_run_id=s.run_id,
                error_category=NULL,error_code=NULL,error_message=NULL,completed_at=NULL,
                next_actions='[]'::jsonb,updated_at=now(),trigger=s.trigger
            FROM jsonb_to_recordset(%s::jsonb) s(task_id BIGINT,run_id BIGINT,trigger TEXT)
            WHERE t.id=s.task_id""", (payload,))
        cur.execute(f"""INSERT INTO {common._table('operation_events')}
            (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
            SELECT s.event_uuid,s.task_id,s.run_id,s.source_system,s.event_uuid,'INFO','queued',
                'run.queued','任务已加入队列','{{}}'::jsonb
            FROM jsonb_to_recordset(%s::jsonb) s(event_uuid TEXT,task_id BIGINT,run_id BIGINT,source_system TEXT)
            RETURNING id,run_id,event_uuid,created_at""", (payload,))
        events = {int(row["run_id"]): common._row(dict(row)) for row in cur.fetchall()}
        _update_accounts(cur, rows)
        registration_runs = set()
        if parents:
            from core.storage.operations.bulk_retry_reconcile import reconcile_parents_many
            facts = reconcile_parents_many(cur, sorted(parents), child_task_ids=[row["task_id"] for row in rows])
            batches.update(facts["batch_ids"])
            registration_runs.update(facts["registration_run_ids"])
        if passwords or registration_runs:
            from core.storage.operations.bulk_retry_registration import reconcile_registration_many
            batches.update(reconcile_registration_many(cur, child_task_ids=sorted(passwords),
                                                       parent_run_ids=sorted(registration_runs)))
        if batches:
            from core.storage.operations.bulk_retry_projection import refresh_batches_many
            refresh_batches_many(cur, sorted(batches))
        for row in rows:
            run = common._row(inserted[row["task_id"]])
            event = events[row["run_id"]]
            output[row["task_id"]] = {**run, "accepted": True, "busy": False, "reused": False,
                "task_id": row["task_id"], "run_id": row["run_id"], "account_id": row["account_id"],
                "email": row["email"], "source_system": row["source_system"], "status": "queued",
                "event_id": event["id"], "event_uuid": event["event_uuid"], "event_created_at": event["created_at"]}
        return output


def _update_accounts(cur, rows: list[dict]) -> None:
    stage_changes = {}
    for row in rows:
        if not row["account_exists"]:
            continue
        task_type, account_id = row["task_type"], row["account_id"]
        stage = ("plan_check" if task_type == "plan_check" else "live_check"
                 if task_type in {"live_check", "token_refresh"} else None)
        if not stage:
            continue
        queued_at = row["queued_at"]
        item = stage_changes.setdefault(account_id, {"account_id": account_id, "data": {},
            "plan_check": False, "live_check": False})
        item["queued_at"] = queued_at
        item[stage] = True
        item["data"].update({f"{stage}_ok": False, f"{stage}_trigger": row["trigger"],
            f"{stage}_queued_at": queued_at, f"{stage}_started_at": None,
            f"{stage}_error": None, f"{stage}_http_status": None})
        if stage == "plan_check":
            item["data"].update(plan_check_deadline_at=None, plan_check_completed_at=None)
        else:
            item["data"]["live_checked_at"] = None
    if stage_changes:
        # 原单项重试只重置账号排队投影，不增加 stage 占用判断。
        cur.execute(f"""UPDATE {records._qualified(records.ACCOUNTS)} account
            SET plan_check_status=CASE WHEN s.plan_check THEN 'queued' ELSE account.plan_check_status END,
                live_check_status=CASE WHEN s.live_check THEN 'queued' ELSE account.live_check_status END,
                plan_check_ok=CASE WHEN s.plan_check THEN false ELSE account.plan_check_ok END,
                updated_at=s.queued_at,data=account.data || s.data
            FROM jsonb_to_recordset(%s::jsonb) s(account_id BIGINT,plan_check BOOLEAN,live_check BOOLEAN,data JSONB,queued_at TEXT)
            WHERE account.id=s.account_id""", (json.dumps(list(stage_changes.values()), ensure_ascii=False),))
    codex = {row["account_id"]: row for row in rows if row["codex_state"] and row["account_exists"]}
    if codex:
        cur.execute(f"""UPDATE {records._qualified(records.ACCOUNTS)} account
            SET codex_execution_status='queued',codex_active_run_id=s.run_id,updated_at=s.queued_at,
                codex_status=CASE
                    WHEN lower(COALESCE(account.codex_credential_state,''))='valid' THEN 'success'
                    WHEN lower(COALESCE(account.codex_credential_state,''))='pending_confirmation' THEN 'pending_confirmation'
                    WHEN lower(COALESCE(account.codex_credential_state,''))='deactivated' THEN 'deactivated'
                    WHEN lower(COALESCE(account.codex_status,''))<>'success' THEN 'retrying'
                    ELSE account.codex_status END
            FROM jsonb_to_recordset(%s::jsonb) s(account_id BIGINT,run_id BIGINT,queued_at TEXT)
            WHERE account.id=s.account_id""", (json.dumps(list(codex.values()), ensure_ascii=False),))
