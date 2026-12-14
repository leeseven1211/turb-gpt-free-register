"""历史账号批次和账号操作的统一 Task/Run 投影。"""
from __future__ import annotations

from typing import Any

from core.operations import run_log as task_run_log
from core.storage import postgres as postgres_store, records as record_store
from core.storage.operations import common as _common
from core.storage.operations import projection_orm as orm
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run, OperationBatch as Batch
from core.storage.orm.legacy_task_entities import LegacyTask, LegacyBatch, LegacyEvent
from sqlalchemy import func
from core.storage.orm.record_entities import AccountIdentity
from core.storage.registration import orm_facts
from core.storage.operations import schema as _schema
from core.storage.operations.projection_batches import _upsert_batch
from core.storage.operations.projection_events import _upsert_account_event
from core.storage.operations.projection_queue import _enqueue_batch_projection_cur, _lock_existing_projection_queue


def _upsert_account_batch(cur, batch: dict) -> int:
    return _upsert_batch(
        cur,
        source_system="account_action_batches",
        source_id=str(batch["id"]),
        batch_type="account_action",
        title=str(batch.get("action_type") or "账号操作批次"),
        requested_count=int(batch.get("total_count") or 0),
        created_by=str(batch.get("trigger") or "manual"),
        created_at=_common._legacy_account_timestamp(batch.get("created_at")),
        completed_at=_common._legacy_account_timestamp(batch.get("completed_at")),
        data={"legacy_action_type": batch.get("action_type")},
    )


def _upsert_account_task(
    cur,
    task: dict,
    batch_map: dict[str, int],
    accounts_by_id: dict[int, dict] | None = None,
) -> int:
    legacy_id = int(task["id"])
    task_type = str(task.get("task_type") or "unknown")
    status = _common._status(task.get("status"))
    category, code, error = _common._error_fields(
        task.get("error"), stage="complete", task_type=task_type,
        result_summary=task.get("result_summary"), task_status=status,
    )
    batch_id = batch_map.get(str(task.get("batch_id") or ""))
    account_id = int(task["account_id"]) if task.get("account_id") is not None else None
    account = (accounts_by_id or {}).get(account_id) if account_id is not None else None
    account_state = _common._account_state(account)
    account_deactivated = status == "deactivated" or _common._account_is_deactivated(account)
    target_status = "account_deactivated" if account_deactivated else account_state["target_status"]
    next_actions: list[dict[str, Any]] = []
    if target_status == "email_verification_pending" and account_id is not None:
        registration_task = orm.first(cur, Task, Task.account_id == account_id, Task.task_type == 'registration',
            Task.target_status == 'email_verification_pending', fields=[Task.next_actions], order=(Task.id.desc(),), limit=1)
        if registration_task:
            next_actions = _common._decode(registration_task["next_actions"]) or []
    elif status != "success" and not account_deactivated:
        next_actions = [{"action": "retry", "label": "重新执行", "source_task_id": legacy_id}]
    source_id = str(legacy_id)
    task_uuid = _common._uuid("task", f"account_action_tasks:{legacy_id}")
    run_uuid = _common._uuid("run", f"account_action_tasks:{legacy_id}")
    run_log_file = str(task.get("log_file") or "").strip() or task_run_log.build_path(
        task_uuid=task_uuid, run_no=1, run_uuid=run_uuid,
    )
    queued_at = _common._legacy_account_timestamp(task.get("queued_at")) or _common._now()
    started_at = _common._legacy_account_timestamp(task.get("started_at"))
    finished_at = _common._legacy_account_timestamp(task.get("finished_at"))
    operation_task_id = int(orm.upsert(cur, Task, {
        'task_uuid': task_uuid, 'source_system': 'account_action_tasks', 'source_id': source_id,
        'batch_id': batch_id, 'task_type': task_type, 'target_type': 'account', 'target_id': account_id,
        'account_id': account_id, 'email_snapshot': str(task.get('email_snapshot') or '')[:320],
        'requested_action': task_type, 'status': status, 'target_status': target_status,
        'current_stage': 'complete' if status in _common._TERMINAL_STATUSES else 'queued',
        'next_actions': _common._decode(_common._json(next_actions)), 'error_category': category,
        'error_code': code, 'error_message': error, 'trigger': str(task.get('trigger') or 'manual'),
        'created_at': queued_at, 'updated_at': finished_at or started_at or queued_at,
        'completed_at': finished_at, 'data': {'legacy_account_task_id': legacy_id},
    }, lambda excluded: {
        'batch_id': func.coalesce(excluded.batch_id, Task.batch_id),
        **{key: getattr(excluded, key) for key in (
            'task_type', 'account_id', 'target_id', 'email_snapshot', 'status', 'target_status',
            'current_stage', 'next_actions', 'error_category', 'error_code', 'error_message',
            'created_at', 'updated_at', 'completed_at')},
        'data': Task.data.op('||')(excluded.data),
    }))
    orm.change(cur, Task, {'root_task_id': Task.id}, Task.id == operation_task_id, Task.root_task_id.is_(None))
    run_id = int(orm.upsert(cur, Run, {
        'run_uuid': run_uuid, 'task_id': operation_task_id, 'run_no': 1,
        'source_system': 'account_action_tasks', 'source_id': source_id, 'status': status,
        'progress_stage': 'complete' if status in _common._TERMINAL_STATUSES else 'queued',
        'started_at': started_at, 'completed_at': finished_at, 'duration_ms': task.get('duration_ms'),
        'error_category': category, 'error_code': code, 'error_message': error,
        'result_summary': _common._decode(_common._json(task.get('result_summary') or {})),
        'log_file': run_log_file, 'created_at': queued_at,
        'data': _common._decode(_common._json({key: task.get(key) for key in (
            'validation_method', 'network_route', 'proxy_mode', 'proxy_provider', 'proxy_region', 'proxy_used')})),
    }, lambda excluded: {
        **{key: getattr(excluded, key) for key in (
            'task_id', 'status', 'progress_stage', 'started_at', 'completed_at', 'created_at',
            'duration_ms', 'error_category', 'error_code', 'error_message', 'result_summary')},
        'log_file': func.coalesce(excluded.log_file, Run.log_file), 'data': Run.data.op('||')(excluded.data),
    }))
    orm.change(cur, Task, {'last_run_id': run_id}, Task.id == operation_task_id)
    return operation_task_id


def sync_account_task(task_id: int, *, diagnostic=None) -> None:
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        task = orm.first(cur, LegacyTask, LegacyTask.id == int(task_id))
        if not task:
            return
        batch_map: dict[str, int] = {}
        if task.get("batch_id"):
            batch = orm.first(cur, LegacyBatch, LegacyBatch.id == str(task['batch_id']))
            if batch:
                existing_batch = orm.first(cur, Batch, Batch.source_system == 'account_action_batches',
                    Batch.source_id == str(task['batch_id']), fields=[Batch.id])
                if existing_batch:
                    _lock_existing_projection_queue(cur, int(existing_batch["id"]))
                batch_map[str(task["batch_id"])] = _upsert_account_batch(cur, dict(batch))
        accounts_by_id: dict[int, dict] = {}
        if task.get("account_id") is not None:
            raw_account = orm_facts.first(cur, AccountIdentity, AccountIdentity.id == int(task['account_id']))
            if raw_account:
                account = record_store.merge_row(record_store.ACCOUNTS, dict(raw_account)) or {}
                accounts_by_id[int(account["id"])] = account
        previous_run = orm.first(cur, Run, Run.source_system == "account_action_tasks", Run.source_id == str(task_id))
        operation_task_id = _upsert_account_task(cur, dict(task), batch_map, accounts_by_id)
        events = orm.rows(cur, LegacyEvent, LegacyEvent.task_id == int(task_id), order=(LegacyEvent.id,))
        task_map = {int(task_id): operation_task_id}
        for event in events:
            _upsert_account_event(cur, dict(event), task_map)
        if _common._status(task['status']) in _common._TERMINAL_STATUSES:
            from core.storage.operations.diagnostics import maintain_terminal_diagnostic_cur, write_terminal_diagnostic_cur

            # 使用 UPSERT 已锁定的实际 Run；本事务投影的事件此时也能参与引用核验。
            run = orm.first(cur, Run, Run.task_id == operation_task_id,
                            Run.source_system == 'account_action_tasks', Run.source_id == str(task_id))
            if run and run['status'] in _common._TERMINAL_STATUSES:
                if diagnostic is not None and not run['diagnostic_revision'] and run['diagnostic'] is None:
                    write_terminal_diagnostic_cur(cur, run=run, observation=diagnostic, legacy=run)
                elif previous_run and previous_run.get('diagnostic') is not None and any(
                    previous_run.get(key) != run.get(key) for key in (
                        "status", "completed_at", "error_category", "error_code", "error_message",
                        "result_summary", "progress_stage", "progress_steps",
                    )
                ):
                    maintain_terminal_diagnostic_cur(
                        cur, run=run, observation=diagnostic, legacy=run, only_if_source_changed=True,
                        rule_id="account_result_sync", reason="账号任务正式结果同步后维护已保存诊断",
                    )
        if task.get("batch_id") and batch_map.get(str(task["batch_id"])):
            _enqueue_batch_projection_cur(
                cur,
                batch_map[str(task["batch_id"])],
                reason="account_task_updated",
                source_system="account_action_tasks",
                source_id=str(task_id),
            )
