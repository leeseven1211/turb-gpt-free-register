"""持久关联注册执行和补密码任务，任务投影可在重启后重新汇总。"""
from __future__ import annotations

import uuid

from core.accounts.password_evidence import password_is_confirmed
from core.operations import task_gateway
from core.storage import records
from core.storage import registration
from core.storage.orm.registration_entities import RegistrationRun as FactRun
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task, OperationEvent as Event
from core.storage.operations import projection_orm as orm
from core.storage.registration import orm_facts
from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm.operation_commands import columns
from core.operations.diagnostics.adapters import registration as registration_diagnostics
from core.storage.operations.diagnostics import maintain_terminal_diagnostic_cur
from core.storage.operations.registration_followup import (
    reconcile_parent_registration_job as reconcile_parent_registration_job,
    reconcile_parent_registration_job_for_child as reconcile_parent_registration_job_for_child,
)

_SETUP_CONFIG_KEYS = (
    "password_enabled", "password_reset_enabled", "password_driver", "password_proxy_mode",
    "protocol_version", "auth_password_email_fallback", "auth_raw_context_enabled",
    "twofa_driver", "twofa_browser_fallback_enabled", "twofa_protocol_reauth_enabled",
)


def enqueue(*, registration_run_id: int, account: dict, settings: dict, remaining_error: str) -> dict:
    """同一注册 Run 只衔接一次，活动补密码任务可被多个续跑共同等待。"""
    from core.storage.operations import store

    store.init()
    with store._connect() as conn, conn.cursor() as cur:
        source = orm_facts.first(cur, FactRun, FactRun.id == int(registration_run_id), lock=True)
        if not source:
            raise LookupError("原注册执行不存在")
        source = dict(source)
        data = dict(store._decode(source.get("data")) or {})
        handoff = data.get("completion_handoff")
        if isinstance(handoff, dict) and handoff.get("task_id"):
            return {**handoff, "accepted": True, "reused": True}
        if source["action_type"] != "registration_resume" or source["status"] != "running":
            raise ValueError("原注册续跑已结束，不能创建新的自动补密码任务")
        if source.get("job_id"):
            job = records.get_row(records.JOBS, int(source["job_id"]), conn=conn)
            if not job or job.get("status") in {"stopping", "stopped", "cancelled"}:
                return {"accepted": False, "cancelled": True}
        current = records.get_row(records.ACCOUNTS, int(account["id"]), conn=conn, for_update=True)
        if not current or not current.get("access_token") or password_is_confirmed(current):
            return {"accepted": False, "ready": bool(current and password_is_confirmed(current))}
        parent = orm.first(cur, Run, Run.source_system == 'registration_jobs', Run.source_id == str(source['job_id']),
                           fields=[Run.id, Run.task_id])
        if not source.get('job_id'):
            parent = None
        statement = select(Run.id.label('run_id'), Task.id.label('task_id')).join(
            Task, (Task.id == Run.task_id) & (Task.last_run_id == Run.id)).where(
            Run.account_id == int(account['id']), Task.task_type == 'password_setup',
            Run.status.in_(['queued', 'running', 'waiting', 'cancelling', 'settling'])).order_by(Run.id).limit(1)
        found = orm.execute_rows(cur, statement)
        active = found[0] if found else None
        if active:
            queued = {"accepted": True, "task_id": int(active["task_id"]),
                      "run_id": int(active["run_id"]), "reused": True}
        else:
            source_id = f"registration-resume-completion:{registration_run_id}"
            queued = task_gateway.submit_durable_operation(
                task_type="password_setup", account_id=int(account["id"]), email=str(account["email"]),
                trigger="registration_resume_completion", source_system="webui_runtime", source_id=source_id,
                parent_task_id=int(parent["task_id"]) if parent else None,
                # 排队身份独立；执行仍申请 openai_interactive 许可及账号租约。
                resource_family="registration_completion",
                data={"steps": ["password"], "completion_auth": True,
                      "registration_completion": True, "registration_run_id": int(registration_run_id),
                      "task_trigger": "registration_resume_completion"},
                config_snapshot=settings, config_allowlist=_SETUP_CONFIG_KEYS, dispatch=False, conn=conn,
            )
            if not queued.get("accepted"):
                raise RuntimeError("自动补密码任务未能持久入队")
        handoff = {
            "task_id": int(queued["task_id"]), "run_id": int(queued["run_id"]),
            "registration_run_id": int(registration_run_id),
            "remaining_error": store._text(remaining_error, 1400),
        }
        fragment = store._decode(store._json({'completion_handoff': handoff}))
        orm_facts.change(cur, FactRun, {'data': FactRun.data.op('||')(fragment)}, FactRun.id == int(registration_run_id))
        if parent:
            orm.change(cur, Run, {'data': Run.data.op('||')(fragment)}, Run.id == int(parent['id']))
        return {**handoff, "accepted": True, "reused": bool(queued.get("reused"))}


def reconcile(cur, parent_run_id: int, *, enqueue_projection: bool = True) -> dict | None:
    """只更新关联代次的投影，不改写原注册认证事实，也不覆盖新的续跑。"""
    from core.storage.operations import common, store

    statement = select(*columns(Run), Task.last_run_id, Task.task_type,
        Task.account_id.label('resolved_account_id'), Task.batch_id.label('resolved_batch_id')).join(
        Task, Task.id == Run.task_id).where(Run.id == int(parent_run_id))
    found = orm.execute_rows(cur, statement)
    parent = found[0] if found else None
    if not parent or parent["task_type"] != "registration_resume" or int(parent["last_run_id"] or 0) != int(parent_run_id):
        return None
    data = dict(store._decode(parent.get("data")) or {})
    handoff = data.get("completion_handoff")
    if not isinstance(handoff, dict) or not handoff.get("task_id"):
        return None
    captured = common.current_settlement_domain() is not None
    job = (
        common._settlement_record(cur, records.JOBS, int(parent["source_id"]))
        if captured else records.get_row(records.JOBS, int(parent["source_id"]), conn=cur.connection)
    )
    if not job or job.get("status") not in {"success", "partial_success"}:
        return None
    # 与兼容投影写入保持 queue→batch→Run→Task 的锁顺序。
    if enqueue_projection and parent.get("resolved_batch_id"):
        store._enqueue_batch_projection_cur(
            cur, int(parent["resolved_batch_id"]), reason="registration_completion",
            source_system="registration_completion", source_id=str(parent_run_id),
        )
    orm.first(cur, Run, Run.id == int(parent_run_id), fields=[Run.id], lock=True)
    locked = orm.first(cur, Task, Task.id == int(parent["task_id"]), fields=[Task.last_run_id, Task.status], lock=True)
    if not locked or int(locked["last_run_id"] or 0) != int(parent_run_id):
        return None
    statement = select(Task.id, Task.task_type, Run.id.label('run_id'), Run.status, Run.error_category,
        Run.error_code, Run.error_message, Run.result_summary, Run.completed_at).join(
        Run, Run.id == Task.last_run_id).where(Task.id == int(handoff['task_id']))
    found = orm.execute_rows(cur, statement)
    child = found[0] if found else None
    if not child:
        return None
    if child["status"] not in store._ACTIVE_RUN_STATUSES and locked.get("status") in {"cancelled", "stopped"}:
        return None
    remaining = str(handoff.get("remaining_error") or "")
    account_id = parent.get("resolved_account_id") or parent.get("account_id")
    account = (
        common._settlement_account(cur, int(account_id)) if captured
        else records.get_row(records.ACCOUNTS, int(account_id), conn=cur.connection)
    ) if account_id else None
    waiting = child["status"] in store._ACTIVE_RUN_STATUSES
    complete = child["status"] == "success" and password_is_confirmed(account)
    error = remaining
    if waiting:
        status, message = "waiting", "注册认证已成功，正在自动补密码"
    elif complete:
        status = "partial_success" if remaining else "success"
        message = "自动补密码已完成，其他注册后处理仍待补齐" if remaining else "注册续跑和自动补密码均已完成"
    else:
        status, message = "partial_success", "自动补密码未完成，账号 Token 已保留"
        error = "; ".join(item for item in (
            remaining, child.get("error_message") or "registration_completion_incomplete: 自动补密码未完成",
        ) if item)
    category, code, safe_error = store._error_fields(
        error or None, task_type="registration_resume", task_status=status,
    )
    if not waiting and not complete and child.get("error_code"):
        category, code = child.get("error_category"), child["error_code"]
    summary = dict(store._decode(parent.get("result_summary")) or {})
    summary["completion_handoff"] = {
        **handoff, "run_id": int(child["run_id"]), "status": str(child["status"]), "message": message,
    }
    summary["child_tasks"] = [{
        "task_id": int(child["id"]), "run_id": int(child["run_id"]), "task_type": child["task_type"],
        "status": child["status"], "error_code": child.get("error_code"),
        "error_message": store._text(child.get("error_message") or "", 500),
    }]
    stage = "waiting" if waiting else "complete"
    actions = ([{"action": "await_child", "label": "等待自动补密码"}] if waiting else []
               if status == "success" else [{"action": "retry", "label": "重试未完成步骤"}])
    completed = None if waiting else func.coalesce(child.get('completed_at'), func.now())
    updated_run = orm.change(cur, Run, {'status': status, 'progress_stage': stage, 'completed_at': completed,
        'error_category': category, 'error_code': code, 'error_message': safe_error,
        'result_summary': store._decode(store._json(summary))}, Run.id == int(parent_run_id), returning=True)
    if not waiting and ((not updated_run.get("diagnostic") and not updated_run.get("diagnostic_revision")) or any(
        parent.get(key) != updated_run.get(key) for key in (
            "status", "completed_at", "error_category", "error_code", "error_message", "result_summary", "progress_stage",
        )
    )):
        # 原业务按逻辑子 Task 的当前 Run 收口；诊断只关联交接时保存的子代。
        bound = (str(handoff.get("task_id")) == str(child["id"])
                 and str(handoff.get("run_id")) == str(child["run_id"]))
        observation = registration_diagnostics.completion_observation(
            child if bound else None, status=status, completed=complete and bound)
        maintain_terminal_diagnostic_cur(cur, run=updated_run, observation=observation, legacy={}, include_legacy=False,
            rule_id="registration_completion_result", reason="注册补全结果已变化，更新父执行诊断")
    orm.change(cur, Task, {'status': status, 'current_stage': stage, 'target_status': 'account_available',
        'completed_at': completed, 'error_category': category, 'error_code': code, 'error_message': safe_error,
        'next_actions': store._decode(store._json(actions)), 'updated_at': func.now()},
        Task.id == int(parent['task_id']), Task.last_run_id == int(parent_run_id))
    if str(parent["status"]) != status or parent.get("error_message") != safe_error:
        event_uuid = uuid.uuid5(
            uuid.NAMESPACE_URL, f"registration-completion:{parent_run_id}:{child['run_id']}:{status}",
        ).hex
        statement = insert(Event).values(event_uuid=event_uuid, task_id=int(parent['task_id']),
            run_id=int(parent_run_id), source_system='registration_completion', source_id=event_uuid,
            level='INFO' if waiting or status == 'success' else 'WARNING', stage=stage,
            event_type='task.completion_updated', message=message,
            detail=store._decode(store._json({'child_task_id': int(child['id']), 'child_status': str(child['status'])})),
        ).on_conflict_do_nothing()
        with orm.operation_session(cur.connection) as session:
            session.execute(statement)
    return {"parent_task_id": int(parent["task_id"]), "status": status}


def reconcile_for_child(cur, child_task_id: int) -> None:
    """子任务重跑或结束后，在同一事务内刷新全部等待它的原续跑。"""
    from core.storage.operations import store

    rows = orm.rows(cur, Run, Run.data.has_key('completion_handoff'),
                    Run.data['completion_handoff']['task_id'].astext == str(int(child_task_id)),
                    fields=[Run.id], order=(Run.id,))
    for row in rows:
        reconcile(cur, int(row['id']))
