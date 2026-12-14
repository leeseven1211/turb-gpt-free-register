"""根据账号事实收口历史注册 Job、父任务及批次。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

import json

from core.accounts.password_evidence import password_is_confirmed
from core.storage import records, registration
from core.storage.orm.registration_entities import RegistrationRun as FactRun
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.operations import projection_orm as orm
from core.storage.registration import orm_facts
from sqlalchemy import func
from core.operations.diagnostics.adapters import registration as registration_diagnostics
from core.storage.operations.diagnostics import maintain_terminal_diagnostic_cur


def _completion_requirements(job: dict) -> dict[str, bool]:
    """读取旧注册 Job 自己冻结的补全要求，不受当前全局开关影响。"""
    data = job.get("data")
    data = data if isinstance(data, dict) else {}
    snapshot = job.get("config_snapshot")
    if not isinstance(snapshot, dict):
        snapshot = data.get("config_snapshot")
    snapshot = snapshot if isinstance(snapshot, dict) else {}
    steps = job.get("progress_steps")
    if not isinstance(steps, dict):
        steps = data.get("progress_steps")
    steps = steps if isinstance(steps, dict) else {}
    requirements: dict[str, bool] = {}
    for key, step in (
        ("password_enabled", "password"),
        ("plan_check_enabled", "plan_check"),
        ("twofa_enabled", "twofa"),
        ("codex_enabled", "codex"),
    ):
        if key in snapshot:
            requirements[key] = bool(snapshot[key])
        else:
            detail = steps.get(step)
            requirements[key] = not (
                isinstance(detail, dict) and str(detail.get("state") or "").strip().lower() == "skipped"
            )
    return requirements


def _account_matches_registration_requirements(account: dict, requirements: dict[str, bool]) -> bool:
    """只按当前账号事实判断收口，旧 Job 的失败步骤仅作为历史证据。"""
    if not str(account.get("access_token") or "").strip():
        return False
    if requirements.get("password_enabled", True) and not password_is_confirmed(account):
        return False
    if requirements.get("plan_check_enabled", True) and str(account.get("plan_check_status") or "").strip().lower() != "success":
        return False
    if requirements.get("twofa_enabled", True):
        if not str(account.get("totp_secret") or "").strip():
            return False
        extra = account.get("extra_json")
        if isinstance(extra, str):
            try:
                extra = json.loads(extra)
            except (TypeError, ValueError, json.JSONDecodeError):
                extra = {}
        if isinstance(extra, dict) and extra.get("totp_setup_pending"):
            return False
    return not requirements.get("codex_enabled", True) or str(account.get("codex_status") or "").strip().lower() == "success"


def reconcile_parent_registration_job(cur, job_id: int, *, account_id: int | None = None) -> bool:
    """账号配置子任务成功的同一事务内，把父注册任务直接收口为成功。

    不再依赖周期对账：子任务结算时父任务仍停在 partial/failed，且账号实际
    已完整（AT、密码、2FA、套餐），就在这里同步改写，避免状态长期不一致。
    """
    from datetime import datetime, timezone
    from core.storage.operations import common

    captured = common.current_settlement_domain() is not None
    job = (
        common._settlement_record(cur, records.JOBS, int(job_id), for_update=True)
        if captured else records.get_row(records.JOBS, int(job_id), conn=cur.connection, for_update=True)
    )
    if not job:
        return False
    if str(job.get("status") or "") not in {"partial_success", "failed"}:
        return False
    job_account_id = int(job.get("account_id") or 0)
    if account_id is not None and job_account_id > 0 and int(account_id) != job_account_id:
        return False
    resolved_account_id = int(account_id or job.get("account_id") or 0)
    if resolved_account_id <= 0:
        return False
    account = (
        common._settlement_account(cur, resolved_account_id)
        if captured else records.get_row(records.ACCOUNTS, resolved_account_id, conn=cur.connection)
    )
    if not account:
        return False
    if not _account_matches_registration_requirements(account, _completion_requirements(job)):
        return False
    completed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    changes = {"status": "success", "error_message": "", "completed_at": completed_at}
    if captured:
        # 捕获结算域已完成初始化，只使用当前事务，避免就绪缓存漂移后另借连接。
        _mapped.registration(
            cur,
            _mapped.update(_mapped.Job)
            .values(
                status="success",
                updated_at=completed_at,
                data=_mapped.Job.data.op("||")(
                    _mapped.cast({"error_message": "", "completed_at": completed_at}, _mapped.JSONB)
                ),
            )
            .where(_mapped.Job.id == int(job_id)),
        )
    else:
        records.patch_row(records.JOBS, int(job_id), changes, conn=cur.connection)
    return True


def reconcile_parent_registration_job_for_child(
    cur,
    child_task_id: int,
    *,
    child_run_id: int | None = None,
) -> bool:
    """同步成功补跑的原 Job、当前父任务和批次；锁争用留给周期重试。"""
    from core.storage.operations import projection, store

    child_query = f"""SELECT child.id AS child_task_id, child.last_run_id AS child_last_run_id,
                   child.parent_task_id, child.account_id AS child_account_id, child.data AS child_data,
                   child_run.id AS child_run_id, child_run.status AS child_run_status,
                   child_run.completed_at AS child_completed_at
              FROM {store._table('operation_tasks')} child
              JOIN {store._table('operation_runs')} child_run ON child_run.id=child.last_run_id
             WHERE child.id=%s"""
    cur.execute(child_query, (int(child_task_id),))
    relation = cur.fetchone()
    if not relation or str(relation.get("child_run_status") or "") != "success":
        return False
    if child_run_id is not None and int(relation["child_run_id"]) != int(child_run_id):
        return False

    data = relation.get("child_data")
    data = data if isinstance(data, dict) else {}
    explicit_job_id = data.get("source_job_id")
    registration_run_id = data.get("registration_run_id")
    if explicit_job_id is None and registration_run_id:
        try:
            registration_run_id = int(registration_run_id)
        except (TypeError, ValueError):
            return False
        registration_run = orm_facts.first(cur, FactRun, FactRun.id == registration_run_id, fields=[FactRun.job_id])
        explicit_job_id = registration_run.get("job_id") if registration_run else None

    try:
        job_id = int(explicit_job_id or 0)
    except (TypeError, ValueError):
        return False
    if job_id <= 0:
        return False

    # 注册 Run 结束后，父 Task 可能切到 registration_chains 的协调 Run。
    # 只按同一父 Task 上最新的 registration_jobs Run 解析原 Job，
    # 既保留代次 fence，也不会把协调 Run 错当成新注册执行。
    parent_query = f"""SELECT registration_run.id AS registration_run_id,
                   registration_run.task_id AS parent_task_id,
                   parent.last_run_id AS parent_last_run_id,
                   parent.batch_id AS parent_batch_id, parent.status AS parent_status,
                   current_run.id AS current_parent_run_id,
                   current_run.status AS current_parent_run_status
              FROM {store._table('operation_runs')} registration_run
              JOIN {store._table('operation_tasks')} parent
                ON parent.id=registration_run.task_id
              JOIN {store._table('operation_runs')} current_run
                ON current_run.id=parent.last_run_id
             WHERE registration_run.source_system='registration_jobs'
               AND registration_run.source_id=%s
               AND NOT EXISTS (
                   SELECT 1
                     FROM {store._table('operation_runs')} newer
                    WHERE newer.task_id=registration_run.task_id
                      AND newer.source_system='registration_jobs'
                      AND newer.id > registration_run.id
               )
             ORDER BY registration_run.id DESC
             LIMIT 1"""
    cur.execute(parent_query, (str(job_id),))
    parent = cur.fetchone()
    if not parent or not parent.get("current_parent_run_id"):
        return False
    if relation.get("parent_task_id") and int(relation["parent_task_id"]) != int(parent["parent_task_id"]):
        return False
    allowed_statuses = {"success", "partial_success", "failed", "interrupted", "attention_required"}
    if parent["current_parent_run_status"] not in allowed_statuses:
        return False
    if parent["parent_status"] not in allowed_statuses:
        return False

    # 业务重跑按 batch→父 Run/Task→Job→child 加锁。结算调用已持有 child，
    # 此处只尝试取锁，避免反向等待；失败时不写任何状态，周期会再次对账。
    batch_id = parent.get("parent_batch_id")
    if batch_id is not None:
        cur.execute("SELECT pg_try_advisory_xact_lock(%s) AS acquired", (int(batch_id),))
        if not cur.fetchone()["acquired"]:
            return False
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(_mapped.Batch.id)
            .where(_mapped.Batch.id == int(batch_id))
            .with_for_update(key_share=True, skip_locked=True),
        )
        if not _mapped_result.fetchone():
            return False

    cur.execute(child_query + " FOR UPDATE OF child, child_run SKIP LOCKED", (int(child_task_id),))
    locked_child = cur.fetchone()
    if not locked_child or locked_child != relation:
        return False
    cur.execute(
        parent_query + " FOR UPDATE OF parent, current_run, registration_run SKIP LOCKED",
        (str(job_id),),
    )
    locked_parent = cur.fetchone()
    if not locked_parent or locked_parent != parent:
        return False
    _mapped_result = _mapped.registration(
        cur, _mapped.select(_mapped.Job.id).where(_mapped.Job.id == job_id).with_for_update(skip_locked=True)
    )
    if not _mapped_result.fetchone():
        return False
    if not reconcile_parent_registration_job(
        cur, job_id, account_id=relation.get("child_account_id"),
    ):
        return False

    evidence = {"registration_followup_completed": {
        "source_job_id": job_id, "child_task_id": int(child_task_id),
        "child_run_id": int(relation["child_run_id"]),
    }}
    run = orm.change(cur, Run, {'status': 'success', 'progress_stage': 'complete',
        'error_category': None, 'error_code': None, 'error_message': None,
        'completed_at': func.coalesce(Run.completed_at, relation.get('child_completed_at'), func.now()),
        'result_summary': Run.result_summary.op('||')(store._decode(store._json(evidence))),
    }, Run.id == int(parent['current_parent_run_id']), returning=True)
    maintain_terminal_diagnostic_cur(cur, run=run, observation=registration_diagnostics.completion_observation(
        None, status="success", completed=True), legacy={}, include_legacy=False,
        rule_id="registration_followup_completed", reason="注册补跑已完成，更新父执行诊断")
    orm.change(cur, Task, {'status': 'success', 'target_status': 'account_available', 'current_stage': 'complete',
        'error_category': None, 'error_code': None, 'error_message': None, 'next_actions': [],
        'completed_at': func.coalesce(Task.completed_at, relation.get('child_completed_at'), func.now()),
        'updated_at': func.now()}, Task.id == int(parent['parent_task_id']), Task.last_run_id == int(parent['current_parent_run_id']))
    if batch_id is not None:
        projection._refresh_batches(cur, [int(batch_id)])
    return True
