"""重建任务的下一执行代际。"""
from __future__ import annotations
from sqlalchemy import func, select, update
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task

from contextlib import nullcontext
from core.storage import records as record_store
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema
from core.storage.operations import projection as _projection


def retry_runtime_task(task_id: int, *, trigger: str = "manual_retry", data: dict | None = None,
                       expected_previous_run_id: int | None = None, conn=None) -> dict:
    """在同一逻辑任务下新建 attempt；不会制造第二条逻辑任务。"""
    from core.storage.operations import runtime

    from core.storage.operations.submission import SubmissionWork

    if isinstance(conn, SubmissionWork):
        return conn.retry_runtime_task(task_id, trigger=trigger, data=data,
                                      expected_previous_run_id=expected_previous_run_id)

    if conn is None:
        _schema.init_operation_schema()
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur:
        entity_row = entities.first(conn, select(Task.account_id, Task.last_run_id).where(Task.id == int(task_id)))
        identity = entity_row or {}
        source_run_id = int(identity.get("last_run_id") or 0)
        # 新轮已有新target锁；依赖续接继续使用原轮target。
        managed = None
        new_target = (data or {}).get("bulk_target_round_id")
        if source_run_id and not new_target:
            managed = bulk_execution.lock_run(bulk_fact_work(conn), source_run_id)
        if (managed or new_target) and identity.get("account_id"):
            record_store.get_row(record_store.ACCOUNTS, int(identity["account_id"]), conn=conn, for_update=True)
        entity_row = entities.first(conn, select(*entities.columns(Task)).where(Task.id == int(task_id)).with_for_update())
        task = entity_row
        if not task:
            raise LookupError("任务不存在")
        if expected_previous_run_id is not None and int(task.get("last_run_id") or 0) != int(expected_previous_run_id):
            return {"id": task.get("last_run_id"), "task_id": int(task_id), "dependency_stale": True}
        if str(task.get("source_system") or "") in {"registration_jobs", "account_action_tasks"}:
            raise ValueError("历史兼容任务需先迁移为原生任务后再重跑")
        task_status = str(task.get("status") or "").strip().lower()
        if task_status in _common._ACTIVE_RUN_STATUSES:
            raise ValueError("任务仍在执行")
        entity_row = entities.first(conn, select((func.coalesce(func.max(Run.run_no), 0) + 1).label('n')).where(
            Run.task_id == int(task_id)))
        run_no = int(entity_row["n"])
        merged_data = dict(_common._decode(task.get("data")) or {})
        merged_data.update(data or {})
        merged_data["retry_trigger"] = str(trigger or "manual_retry")
        entity_row = entities.first(conn, select(Run.id, Run.status, Run.resource_family, Run.batch_id, Run.data,
            Run.result_summary).where(Run.task_id == int(task_id)).order_by(Run.run_no.desc(), Run.id.desc()).limit(1))
        previous_run = entity_row or {}
        if str(previous_run.get("status") or "").strip().lower() in _common._ACTIVE_RUN_STATUSES:
            raise ValueError("任务仍在执行")
        summary = _common._decode(previous_run.get("result_summary")) or {}
        account_id = int(task.get("account_id") or 0)
        account = (
            record_store.get_row(
                record_store.ACCOUNTS, account_id, conn=conn, for_update=True,
            )
            if account_id else None
        )
        target_status = str(task.get("target_status") or "").strip().lower()
        summary_statuses = {
            str(summary.get(key) or "").strip().lower()
            for key in ("status", "requested_status")
        } if isinstance(summary, dict) else set()
        if (
            task_status == "deactivated"
            or target_status in {"deactivated", "account_deactivated"}
            or "deactivated" in summary_statuses
            or _common._account_is_deactivated(account)
        ):
            raise ValueError("账号已废号，禁止重跑")
        task_type = str(task.get("task_type") or "").strip()
        if task_type in {"live_check", "token_refresh"} and account_id and account:
            # 持久化重试和账号侧投影必须是同一个状态迁移。否则 worker 可能先收到新 Run，
            # 而 mark_account_live_check_running 仍读到 request_unknown，在发起外部请求前取消任务。
            queued_at = _common._now().isoformat(timespec="seconds")
            record_store.patch_row(
                record_store.ACCOUNTS,
                account_id,
                changes={
                    "live_check_status": "queued",
                    "live_check_ok": False,
                    "live_check_trigger": str(trigger or "manual_retry"),
                    "live_check_queued_at": queued_at,
                    "live_check_started_at": None,
                    "live_checked_at": None,
                    "live_check_error": None,
                    "live_check_http_status": None,
                    "updated_at": queued_at,
                },
                conn=conn,
            )
        elif task_type == "plan_check" and account_id and account:
            # 套餐查询 worker 只接受已排队的账号投影；状态重置与新 Run 必须同事务提交。
            # 只清理本次查询状态，保留之前成功取得的套餐、优惠和额度。
            queued_at = _common._now().isoformat(timespec="seconds")
            record_store.patch_row(
                record_store.ACCOUNTS,
                account_id,
                changes={
                    "plan_check_status": "queued",
                    "plan_check_ok": False,
                    "plan_check_trigger": str(trigger or "manual_retry"),
                    "plan_check_queued_at": queued_at,
                    "plan_check_started_at": None,
                    "plan_check_deadline_at": None,
                    "plan_check_completed_at": None,
                    "plan_check_error": None,
                    "plan_check_http_status": None,
                    "updated_at": queued_at,
                },
                conn=conn,
            )
        previous_data = _common._decode(previous_run.get("data"))
        if isinstance(previous_data, dict):
            previous_data = dict(previous_data)
            previous_data.update(merged_data)
            merged_data = previous_data
        if managed:
            # Task数据保留首轮身份；后轮自动续接必须继承确切上一Run归属。
            merged_data["bulk_target_round_id"] = int(managed["id"])
        # Clear after merging the previous Run, otherwise its checkpoints are
        # copied back into the supposedly fresh attempt.
        merged_data.pop("remote_intent", None)
        merged_data.pop("remote_receipt", None)
        run = runtime._insert_runtime_run(
            cur,
            task_id=int(task_id),
            run_no=run_no,
            source_system=str(task.get("source_system") or "native_operations"),
            account_id=int(task["account_id"]) if task.get("account_id") else None,
            batch_id=previous_run.get("batch_id"),
            resource_family=str(previous_run.get("resource_family") or "openai_interactive"),
            data=merged_data,
        )
        if managed:
            bulk_execution.inherit(bulk_fact_work(conn), int(run["id"]), source_run_id=source_run_id, step_key=task_type)
            bulk_execution.changed(bulk_fact_work(conn), managed)
        entities.change(conn, update(Task).where(Task.id == int(task_id)).values(
            status='queued', target_status='pending', current_stage='queued', last_run_id=int(run["id"]),
            error_category=None, error_code=None, error_message=None, completed_at=None, next_actions=[],
            updated_at=func.now(), trigger=str(trigger or "manual_retry")))
        refreshed_batch_ids = {
            int(value)
            for value in (task.get("batch_id"), previous_run.get("batch_id"))
            if value
        }
        parent_task_id = int(task.get("parent_task_id") or 0)
        if parent_task_id:
            runtime._reconcile_parent_task_cur(
                cur,
                parent_task_id,
                child_task_id=int(task_id),
            )
            entity_row = entities.first(conn, select(Task.batch_id).where(Task.id == parent_task_id))
            parent_row = entity_row or {}
            if parent_row.get("batch_id"):
                refreshed_batch_ids.add(int(parent_row["batch_id"]))
        if refreshed_batch_ids:
            _projection._refresh_batches(cur, sorted(refreshed_batch_ids))
        if task_type == "password_setup":
            from core.storage.operations import registration_completion

            registration_completion.reconcile_for_child(cur, int(task_id))
        return _common._row(run) or {}
