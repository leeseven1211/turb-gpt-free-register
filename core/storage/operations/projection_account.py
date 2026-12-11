"""历史账号批次和账号操作的统一 Task/Run 投影。"""
from __future__ import annotations

from typing import Any

from core.operations import run_log as task_run_log
from core.storage import postgres as postgres_store, records as record_store
from core.storage.operations import common as _common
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
        cur.execute(
            f"""
            SELECT next_actions FROM {_common._table('operation_tasks')}
            WHERE account_id=%s AND task_type='registration'
              AND target_status='email_verification_pending'
            ORDER BY id DESC LIMIT 1
            """,
            (account_id,),
        )
        registration_task = cur.fetchone()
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
    cur.execute(
        f"""
        INSERT INTO {_common._table('operation_tasks')} (
            task_uuid, source_system, source_id, batch_id, task_type, target_type, target_id,
            account_id, email_snapshot, requested_action, status, target_status, current_stage,
            next_actions, error_category, error_code, error_message, trigger,
            created_at, updated_at, completed_at, data
        ) VALUES (%s,'account_action_tasks',%s,%s,%s,'account',%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
        ON CONFLICT (source_system, source_id) DO UPDATE SET
            batch_id=COALESCE(EXCLUDED.batch_id, {_common._table('operation_tasks')}.batch_id),
            task_type=EXCLUDED.task_type, account_id=EXCLUDED.account_id,
            target_id=EXCLUDED.target_id, email_snapshot=EXCLUDED.email_snapshot,
            status=EXCLUDED.status, target_status=EXCLUDED.target_status,
            current_stage=EXCLUDED.current_stage, next_actions=EXCLUDED.next_actions,
            error_category=EXCLUDED.error_category, error_code=EXCLUDED.error_code,
            error_message=EXCLUDED.error_message, created_at=EXCLUDED.created_at,
            updated_at=EXCLUDED.updated_at,
            completed_at=EXCLUDED.completed_at,
            data={_common._table('operation_tasks')}.data || EXCLUDED.data
        RETURNING id
        """,
        (
            task_uuid, source_id, batch_id, task_type,
            account_id, account_id, str(task.get("email_snapshot") or "")[:320], task_type,
            status, target_status, "complete" if status in _common._TERMINAL_STATUSES else "queued",
            _common._json(next_actions),
            category, code, error, str(task.get("trigger") or "manual"),
            queued_at, finished_at or started_at or queued_at,
            finished_at, _common._json({"legacy_account_task_id": legacy_id}),
        ),
    )
    operation_task_id = int(cur.fetchone()["id"])
    cur.execute(
        f"UPDATE {_common._table('operation_tasks')} SET root_task_id=id WHERE id=%s AND root_task_id IS NULL",
        (operation_task_id,),
    )
    cur.execute(
        f"""
        INSERT INTO {_common._table('operation_runs')} (
            run_uuid, task_id, run_no, source_system, source_id, status, progress_stage,
            started_at, completed_at, duration_ms, error_category, error_code, error_message,
            result_summary, log_file, created_at, data
        ) VALUES (%s,%s,1,'account_action_tasks',%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s::jsonb)
        ON CONFLICT (source_system, source_id) DO UPDATE SET
            task_id=EXCLUDED.task_id, status=EXCLUDED.status, progress_stage=EXCLUDED.progress_stage,
            started_at=EXCLUDED.started_at, completed_at=EXCLUDED.completed_at,
            created_at=EXCLUDED.created_at,
            duration_ms=EXCLUDED.duration_ms, error_category=EXCLUDED.error_category,
            error_code=EXCLUDED.error_code, error_message=EXCLUDED.error_message,
            result_summary=EXCLUDED.result_summary, log_file=COALESCE(EXCLUDED.log_file, {_common._table('operation_runs')}.log_file),
            data={_common._table('operation_runs')}.data || EXCLUDED.data
        RETURNING id
        """,
        (
            run_uuid, operation_task_id, source_id, status,
            "complete" if status in _common._TERMINAL_STATUSES else "queued",
            started_at, finished_at, task.get("duration_ms"),
            category, code, error, _common._json(task.get("result_summary") or {}),
            run_log_file, queued_at,
            _common._json({
                "validation_method": task.get("validation_method"),
                "network_route": task.get("network_route"),
                "proxy_mode": task.get("proxy_mode"),
                "proxy_provider": task.get("proxy_provider"),
                "proxy_region": task.get("proxy_region"),
                "proxy_used": task.get("proxy_used"),
            }),
        ),
    )
    run_id = int(cur.fetchone()["id"])
    cur.execute(
        f"UPDATE {_common._table('operation_tasks')} SET last_run_id=%s WHERE id=%s",
        (run_id, operation_task_id),
    )
    return operation_task_id


def sync_account_task(task_id: int, *, diagnostic=None) -> None:
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_common._table('account_action_tasks')} WHERE id=%s", (int(task_id),))
        task = cur.fetchone()
        if not task:
            return
        batch_map: dict[str, int] = {}
        if task.get("batch_id"):
            cur.execute(
                f"SELECT * FROM {_common._table('account_action_batches')} WHERE id=%s",
                (str(task["batch_id"]),),
            )
            batch = cur.fetchone()
            if batch:
                cur.execute(
                    f"SELECT id FROM {_common._table('operation_batches')} "
                    "WHERE source_system='account_action_batches' AND source_id=%s",
                    (str(task["batch_id"]),),
                )
                existing_batch = cur.fetchone()
                if existing_batch:
                    _lock_existing_projection_queue(cur, int(existing_batch["id"]))
                batch_map[str(task["batch_id"])] = _upsert_account_batch(cur, dict(batch))
        accounts_by_id: dict[int, dict] = {}
        if task.get("account_id") is not None:
            cur.execute(
                f"SELECT * FROM {postgres_store.qualified('registered_accounts')} WHERE id=%s",
                (int(task["account_id"]),),
            )
            raw_account = cur.fetchone()
            if raw_account:
                account = record_store.merge_row(record_store.ACCOUNTS, dict(raw_account)) or {}
                accounts_by_id[int(account["id"])] = account
        cur.execute(f"SELECT * FROM {_common._table('operation_runs')} "
                    "WHERE source_system='account_action_tasks' AND source_id=%s", (str(task_id),))
        previous_run = cur.fetchone()
        operation_task_id = _upsert_account_task(cur, dict(task), batch_map, accounts_by_id)
        cur.execute(f"SELECT * FROM {_common._table('account_action_events')} WHERE task_id=%s ORDER BY id", (int(task_id),))
        task_map = {int(task_id): operation_task_id}
        for event in cur.fetchall():
            _upsert_account_event(cur, dict(event), task_map)
        if _common._status(task['status']) in _common._TERMINAL_STATUSES:
            from core.storage.operations.diagnostics import maintain_terminal_diagnostic_cur, write_terminal_diagnostic_cur

            # 使用 UPSERT 已锁定的实际 Run；本事务投影的事件此时也能参与引用核验。
            cur.execute(f"SELECT * FROM {_common._table('operation_runs')} WHERE task_id=%s "
                        "AND source_system='account_action_tasks' AND source_id=%s",
                        (operation_task_id, str(task_id)))
            run = cur.fetchone()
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
