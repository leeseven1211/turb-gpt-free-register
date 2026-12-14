"""父子任务的状态投影和注册补全关系。"""
from __future__ import annotations

import uuid
from core.operations import run_log as task_run_log
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema
from core.storage.operations import projection as _projection


def _reconcile_parent_task_cur(cur, parent_task_id: int, *, child_task_id: int | None = None) -> dict | None:
    """Advance a native parent from child states while holding one DB transaction."""
    from core.storage.operations import runtime

    cur.execute(
        f"SELECT * FROM {_common._table('operation_tasks')} WHERE id=%s",
        (int(parent_task_id),),
    )
    parent = cur.fetchone()
    if not parent:
        return None
    if (
        parent.get("source_system") == "team_management"
        and (
            parent.get("task_type") in {"team_join", "team_join_request", "team_member_roles", "team_member_leave", "team_member_remove"}
            or (
                parent.get("task_type") in {"team_probe", "team_sync", "team_reverify"}
                and not (_common._decode(parent.get("data")) or {}).get("identity_child")
            )
        )
    ):
        # Team 父任务还需接受、核验、保存或继续受理名单，由所属协调层显式推进和收口。
        return None
    observed_run_id = int(parent.get("last_run_id") or 0)
    terminal_registration_child = False
    if str(parent.get("source_system") or "") == "registration_chains":
        cur.execute(f"SELECT data,status FROM {_common._table('operation_runs')} WHERE id=%s", (observed_run_id,))
        completion_parent = cur.fetchone() or {}
        auto_child = False
        if child_task_id:
            cur.execute(f"SELECT status,data->>'registration_completion' AS automatic FROM {_common._table('operation_tasks')} WHERE id=%s",
                        (int(child_task_id),))
            child_state = cur.fetchone() or {}
            auto_child = child_state.get("automatic") == "true"
            terminal_registration_child = child_state.get("status") in _common._TERMINAL_STATUSES
        if terminal_registration_child and (
            parent.get("status") in {"cancelled", "stopped"}
            or completion_parent.get("status") in {"cancelled", "stopped"}
        ):
            return None
        if auto_child or (_common._decode(completion_parent.get("data")) or {}).get("completion_handoff"):
            from core.storage.operations import registration_completion

            return registration_completion.reconcile(cur, observed_run_id)
    if observed_run_id:
        cur.execute(f"SELECT status FROM {_common._table('operation_runs')} WHERE id=%s FOR UPDATE", (observed_run_id,))
        locked_run = cur.fetchone() or {}
    else:
        locked_run = {}
    cur.execute(f"SELECT * FROM {_common._table('operation_tasks')} WHERE id=%s FOR UPDATE", (int(parent_task_id),))
    parent = cur.fetchone()
    if not parent or int(parent.get("last_run_id") or 0) != observed_run_id:
        return None
    if terminal_registration_child and (
        parent.get("status") in {"cancelled", "stopped"}
        or locked_run.get("status") in {"cancelled", "stopped"}
    ):
        # 迟到的补跑回执保留子任务结果，不撤销用户对原批次的取消或停止。
        return None
    cur.execute(
        f"""
        SELECT t.id, t.status, t.task_type, t.last_run_id,
               r.result_summary, r.error_message, r.error_code, r.data
        FROM {_common._table('operation_tasks')} t
        LEFT JOIN {_common._table('operation_runs')} r ON r.id=t.last_run_id
        WHERE t.parent_task_id=%s
        ORDER BY t.id
        """,
        (int(parent_task_id),),
    )
    children = [dict(row) for row in cur.fetchall()]
    if not children:
        return None
    active = [
        child for child in children
        if str(child.get("status") or "") in _common._ACTIVE_RUN_STATUSES
    ]
    if active:
        desired = "waiting"
        current_stage = "waiting"
        target_status = "pending"
        next_actions = [{"action": "await_child", "label": "等待子任务完成"}]
        completed_at_sql = "NULL"
        event_type = "task.waiting_for_child"
        message = "父任务等待子任务完成，未占用账号操作租约"
        level = "INFO"
    else:
        statuses = {str(child.get("status") or "") for child in children}
        if statuses and statuses <= {"success"}:
            desired = "success"
            target_status = "completed"
            next_actions = []
            message = "所有子任务已完成，父任务自动收口"
            level = "INFO"
        elif "deactivated" in statuses:
            desired = "deactivated"
            target_status = "account_deactivated"
            next_actions = []
            message = "子任务已确认废号，父任务停止重跑"
            level = "WARNING"
        elif "attention_required" in statuses or any(
            str(child.get("status") or "") == "failed"
            and str(child.get("task_type") or "") in {"token_refresh", "live_check"}
            and isinstance(summary := _common._decode(child.get("result_summary")), dict)
            and summary.get("outcome") == "request_unknown"
            and summary.get("cause_code") in {"password_change_required", "password_page_error"}
            for child in children
        ):
            desired = "attention_required"
            target_status = "attention_required"
            next_actions = [{"action": "reconcile", "label": "确认远端结果后继续"}]
            message = "子任务需要确认，父任务保留待对账状态"
            level = "WARNING"
        else:
            desired = "partial_success"
            target_status = "attention_required"
            next_actions = [{"action": "retry", "label": "重试失败子任务"}]
            message = "子任务已结束，父任务保留部分成功结果"
            level = "WARNING"
        current_stage = "complete"
        completed_at_sql = "now()"
        event_type = "task.children_reconciled"
    cur.execute(
        f"""
        UPDATE {_common._table('operation_tasks')}
        SET status=%s, target_status=%s, current_stage=%s,
            next_actions=%s::jsonb, completed_at={completed_at_sql}, updated_at=now()
        WHERE id=%s
        """,
        (desired, target_status, current_stage, _common._json(next_actions), int(parent_task_id)),
    )
    parent_source_system = str(parent.get("source_system") or "native_operations")
    parent_run_id = int(parent.get("last_run_id") or 0) or None
    if parent_run_id:
        cur.execute(
            f"SELECT * FROM {_common._table('operation_runs')} WHERE id=%s FOR UPDATE",
            (parent_run_id,),
        )
        parent_run = cur.fetchone()
        # 协调任务的终态仅表示上一轮子任务已经结束。子任务重跑时建立新的
        # waiting Run，保留旧终态 Run 的审计记录，同时让读模型指向当前协调态。
        if (
            parent_run
            and desired == "waiting"
            and str(parent_run.get("status") or "") in _common._TERMINAL_STATUSES
        ):
            cur.execute(
                f"SELECT COALESCE(MAX(run_no), 0) + 1 AS n FROM {_common._table('operation_runs')} WHERE task_id=%s",
                (int(parent_task_id),),
            )
            replacement = runtime._insert_runtime_run(
                cur,
                task_id=int(parent_task_id),
                run_no=int(cur.fetchone()["n"]),
                source_system=parent_source_system,
                account_id=int(parent["account_id"]) if parent.get("account_id") else None,
                batch_id=parent_run.get("batch_id") or parent.get("batch_id"),
                resource_family=str(parent_run.get("resource_family") or "completion_coordinator"),
                data=_common._decode(parent_run.get("data")) or _common._decode(parent.get("data")) or {},
                initial_status="waiting",
            )
            parent_run = replacement
            parent_run_id = int(replacement["id"])
            cur.execute(
                f"UPDATE {_common._table('operation_tasks')} SET last_run_id=%s WHERE id=%s",
                (parent_run_id, int(parent_task_id)),
            )
        if parent_run and str(parent_run.get("status") or "") not in _common._TERMINAL_STATUSES:
            summary = _common._decode(parent_run.get("result_summary"))
            summary = dict(summary) if isinstance(summary, dict) else {}
            summary["children"] = {
                str(child["id"]): str(child.get("status") or "") for child in children
            }
            summary["child_tasks"] = []
            for child in children:
                child_summary = _common._decode(child.get("result_summary")) or {}
                child_data = _common._decode(child.get("data")) or {}
                summary["child_tasks"].append({
                    "task_id": int(child["id"]), "run_id": child.get("last_run_id"),
                    "task_type": child.get("task_type"), "status": child.get("status"),
                    "failure_stage": child_summary.get("failure_stage") or child_data.get("failure_stage"),
                    "failure_event_id": child_summary.get("failure_event_id") or child_data.get("failure_event_id"),
                    "error_code": child.get("error_code") or child_summary.get("error_code") or child_data.get("error_code"),
                    "error_message": task_run_log.redact_text(child.get("error_message") or child_summary.get("error_message") or child_data.get("failure_message") or "", 500),
                })
            cur.execute(
                f"""
                UPDATE {_common._table('operation_runs')}
                SET status=%s, progress_stage=%s, heartbeat_at=now(),
                    completed_at=CASE WHEN %s THEN now() ELSE NULL END,
                    result_summary=%s::jsonb,
                    duration_ms=CASE WHEN %s THEN GREATEST(0,
                        (EXTRACT(EPOCH FROM (now() - COALESCE(started_at, created_at))) * 1000)::BIGINT)
                        ELSE duration_ms END
                WHERE id=%s RETURNING *
                """,
                (
                    desired, current_stage, desired != "waiting", _common._json(summary),
                    desired != "waiting", parent_run_id,
                ),
            )
            updated_run = cur.fetchone()
            if desired in _common._TERMINAL_STATUSES:
                from core.operations.diagnostics.adapters.aggregates import parent_status_observation
                from core.storage.operations.diagnostics import write_terminal_diagnostic_cur

                write_terminal_diagnostic_cur(cur, run=updated_run, observation=parent_status_observation(children),
                                              legacy={}, include_legacy=False)
            if desired == "waiting":
                # A coordinator must release any accidentally retained account
                # lease before its child can acquire that account/family.
                cur.execute(
                    f"DELETE FROM {_common._table('account_operation_leases')} WHERE run_id=%s",
                    (parent_run_id,),
                )
            event_uuid = uuid.uuid4().hex
            cur.execute(
                f"""
                INSERT INTO {_common._table('operation_events')} (
                    event_uuid, task_id, run_id, source_system, source_id,
                    level, stage, event_type, message, detail
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'{{}}'::jsonb)
                """,
                (
                    event_uuid, int(parent_task_id), parent_run_id, parent_source_system,
                    event_uuid, level,
                    current_stage, event_type, _common._text(message, 1400),
                ),
            )
    batch_id = parent.get("batch_id")
    if batch_id:
        _projection._refresh_batches(cur, [int(batch_id)])
    return {
        "parent_task_id": int(parent_task_id),
        "status": desired,
        "child_task_id": int(child_task_id) if child_task_id else None,
        "children": [{"id": int(child["id"]), "status": child.get("status")} for child in children],
    }


def _reconcile_parent_task(parent_task_id: int) -> dict | None:
    """Public transaction boundary for a native parent/child reconciliation."""
    from core.storage.operations import runtime

    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        return runtime._reconcile_parent_task_cur(cur, int(parent_task_id))


def reconcile_parent_task(task_id: int) -> dict | None:
    return _reconcile_parent_task(task_id)


def link_registration_setup_parent(*, task_id: int, job_id: int, parent_task_id: int) -> None:
    """仅在明确重跑原注册补全时，补齐该来源子任务的父关联。"""
    from core.storage.operations import runtime

    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""UPDATE {_common._table('operation_tasks')} child
                SET parent_task_id=parent.id, root_task_id=COALESCE(parent.root_task_id,parent.id)
                FROM {_common._table('operation_tasks')} parent
                WHERE child.id=%s AND parent.id=%s AND child.id<>parent.id
                  AND child.source_system='webui_runtime' AND child.source_id=%s
                  AND child.task_type='account_setup_retry'
                  AND (child.parent_task_id IS NULL OR child.parent_task_id=parent.id)
                  AND (parent.account_id IS NULL OR parent.account_id=child.account_id)
                  AND (
                    EXISTS (SELECT 1 FROM {_common._table('operation_runs')} r
                            WHERE r.task_id=parent.id AND r.source_system='registration_jobs'
                              AND r.source_id=%s)
                    OR (parent.source_system='registration_jobs' AND parent.source_id=%s)
                  )
                RETURNING child.id""",
            (int(task_id), int(parent_task_id), f"registration-account-setup:{int(job_id)}",
             str(int(job_id)), str(int(job_id))),
        )
        if cur.fetchone() is None:
            raise ValueError("注册补全任务来源或父任务关联不匹配")
        runtime._reconcile_parent_task_cur(cur, int(parent_task_id), child_task_id=int(task_id))
