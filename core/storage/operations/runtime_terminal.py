"""写入原生任务终态及清理所属资源。"""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import nullcontext
from core.operations import run_log as task_run_log
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema
from core.storage.operations import projection as _projection
from core.storage.operations.terminal_errors import legacy_terminal_error_fields, read_legacy_stage_context
from core.storage.operations.runtime_terminal_evidence import _confirmed_account_setup_partial
from core.storage.operations.runtime_terminal_evidence import _confirmed_plan_refresh
from core.storage.operations.runtime_terminal_evidence import _password_change_pending_closeout
from core.storage.operations.remote_checkpoint import _remote_write_checkpoint
from core.storage.operations.runtime_progress import _insert_terminal_event
from core.storage.operations.runtime_dependencies import _notify_parent_dependency_after_finish


def finish_run(
    run_id: int,
    *,
    status: str,
    message: str = "",
    result_summary: dict | None = None,
    diagnostic: Mapping | None = None,
    error: str | None = None,
    execution_id: str | None = None,
    lease_token: str | None = None,
    force_terminate: bool = False,
    settlement_intent=None, settlement_domain=None, deadline=None,
    _settlement_conn=None,
) -> dict:
    from core.storage.operations import runtime

    if settlement_intent is not None:
        from core.storage.operations import settlements
        if settlement_domain is None:
            raise ValueError("settlement_domain is required")
        return settlements.submit_intent(settlement_intent, domain=settlement_domain, deadline=deadline)
    if _settlement_conn is None:
        _schema.init_operation_schema()
    status_value = _common._status(status)
    if status_value not in _common._TERMINAL_STATUSES:
        raise ValueError(f"非法终态: {status_value}")
    parent_task_id: int | None = None
    dependency_result = dict(result_summary or {})
    requested_terminal_status = status_value
    cancel_reason = _common._text(
        dependency_result.get("cancel_reason") or message or error or "任务被终止",
        500,
    ).strip() or "任务被终止"
    idempotent = False
    with (_common._connect() if _settlement_conn is None else nullcontext(_settlement_conn)) as conn, conn.cursor() as cur, (bulk_execution.fact_update(bulk_fact_work(conn), int(run_id)) if _settlement_conn is None else nullcontext(None)):
        cur.execute(
            f"""
            SELECT r.*, t.task_type, t.parent_task_id, t.email_snapshot, t.trigger
            FROM {_common._table('operation_runs')} r
            JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
            WHERE r.id=%s
            FOR UPDATE OF r
            """,
            (int(run_id),),
        )
        found = cur.fetchone()
        if not found:
            raise LookupError("执行实例不存在")
        found = dict(found)
        parent_task_id = int(found["parent_task_id"]) if found.get("parent_task_id") else None
        found_status = str(found.get("status") or "").strip().lower()
        if force_terminate and found_status not in _common._TERMINAL_STATUSES:
            # 在锁定 Run 行时决定终态，避免 worker 抢到排队 Run 后与取消语义竞争。
            requested_terminal_status = "cancelled" if found_status == "queued" else "stopped"
            status_value = requested_terminal_status
        if execution_id and str(found.get("execution_id") or "") != str(execution_id):
            raise PermissionError("执行实例 fence 不匹配，拒绝覆盖其他 worker 的结果")
        if lease_token:
            cur.execute(
                f"""
                SELECT 1 FROM {_common._table('account_operation_leases')}
                WHERE run_id=%s AND lease_token=%s AND expires_at > now()
                """,
                (int(run_id), str(lease_token)),
            )
            if not cur.fetchone():
                raise PermissionError("账号 lease owner 不匹配，拒绝写入结果")
        if str(found.get("status") or "") in _common._TERMINAL_STATUSES:
            result = _common._row(found) or {}
            idempotent = True
        else:
            intent = _remote_write_checkpoint(found.get("data"))
            receipt = str(intent.get("receipt_state") or intent.get("state") or "started")
            password_page_failure = (
                str(found.get("task_type") or "") in {"token_refresh", "live_check"}
                and status_value == "failed"
                and str(dependency_result.get("cause_code") or "") in {
                    "password_change_required", "password_page_error",
                }
            )
            confirmed_independent_partial = (
                status_value == "partial_success" and receipt == "confirmed"
                and (_confirmed_account_setup_partial(cur, found, dependency_result)
                     or (found.get("task_type") == "team_member_leave"
                         and dependency_result.get("remote_left") is True)
                     or (found.get("task_type") == "team_member_remove"
                         and dependency_result.get("remote_removed") is True))
            )
            confirmed_plan_refresh = (
                status_value in {"failed", "partial_success", "cancelled", "stopped"}
                and _confirmed_plan_refresh(found, dependency_result)
            )
            password_change_pending_closeout = _password_change_pending_closeout(
                found, dependency_result,
            )
            if password_change_pending_closeout and status_value in {"success", "partial_success"}:
                status_value = "failed"
                if not error:
                    error = str(
                        dependency_result.get("cause_code")
                        or dependency_result.get("error")
                        or "password_change_completion_pending"
                    )
            if status_value != "deactivated" and intent and receipt not in {"rejected", "not_submitted"} and (
                not (
                    confirmed_independent_partial
                    or confirmed_plan_refresh
                    or password_change_pending_closeout
                )
                and (status_value != "success" or receipt != "confirmed")
            ):
                # 未确认的远端写入保留在当前 Run，人工重跑会创建新的 Run，
                # 不会覆盖这条用于排障与审计的远端请求证据。
                dependency_result.update({
                    "outcome": "request_unknown",
                    "reconcile_required": True,
                    "requested_status": status_value,
                    "remote_action": intent.get("action"),
                    "remote_intent_state": receipt,
                })
                if not password_page_failure:
                    status_value = "attention_required"
                # 回执是否完整独立保留，不覆盖驱动已经报告的具体失败。
                if not error:
                    error = message or f"{intent.get('action') or '远端请求'}未保存完整回执"
            task_type = str(found.get("task_type") or "")
            dependency_result.update({
                "task_type": task_type, "task_id": int(found["task_id"]), "run_id": int(run_id),
            })
            stage_context = read_legacy_stage_context(cur, found, dependency_result)
            (category, code, error_message), failure_context = legacy_terminal_error_fields(
                error, task_type, status_value, dependency_result, stage_context,
            )
            dependency_result.update(failure_context)
            if password_change_pending_closeout:
                # P1 收尾失败已经有结构化具体原因；不要让通用阶段兜底码
                # 覆盖 token_revoked 等可重跑原因。
                specific_cause = str(
                    dependency_result.get("cause_code")
                    or dependency_result.get("error_code")
                    or ""
                ).strip()
                if specific_cause:
                    code = specific_cause
            cur.execute(
                f"""
                UPDATE {_common._table('operation_runs')}
            SET status=%s,
                cancel_requested_at=CASE WHEN %s IN ('cancelled', 'stopped')
                    THEN COALESCE(cancel_requested_at, now()) ELSE cancel_requested_at END,
                cancel_reason=CASE WHEN %s IN ('cancelled', 'stopped')
                    THEN COALESCE(cancel_reason, %s) ELSE cancel_reason END,
                completed_at=now(), heartbeat_at=now(), progress_stage='complete',
                duration_ms=GREATEST(0, (EXTRACT(EPOCH FROM (now() - COALESCE(started_at, created_at))) * 1000)::BIGINT),
                error_category=%s, error_code=%s, error_message=%s, result_summary=%s::jsonb,
                data=data || %s::jsonb
                WHERE id=%s RETURNING *
                """,
                (
                    status_value, requested_terminal_status, requested_terminal_status,
                    cancel_reason, category, code, error_message,
                    _common._json(dependency_result), _common._json(failure_context), int(run_id),
                ),
            )
            run = dict(cur.fetchone())
            if diagnostic is not None:
                from core.storage.operations.diagnostics import write_terminal_diagnostic_cur

                legacy = {key: run.get(key) for key in ("error_code", "error_message", "cancel_reason", "progress_stage")}
                run = write_terminal_diagnostic_cur(cur, run=run, observation=diagnostic, legacy=legacy)
            target_status = {
                "success": "credential_valid" if task_type == "codex_retry" else "completed",
                "attention_required": "credential_pending_confirmation" if task_type == "codex_retry" else "attention_required",
                "deactivated": "account_deactivated",
                "cancelled": "cancelled",
                "stopped": "cancelled",
            }.get(status_value, "failed")
            cur.execute(
                f"""
                UPDATE {_common._table('operation_tasks')}
                SET status=%s, target_status=%s, current_stage='complete', updated_at=now(),
                    completed_at=now(), error_category=%s, error_code=%s, error_message=%s,
                    next_actions=%s::jsonb, data=data || %s::jsonb
                WHERE id=%s AND last_run_id=%s
                """,
                (
                    status_value, target_status, category, code, error_message,
                    _common._json(
                        [] if status_value in {"success", "deactivated"}
                        else [{"action": "retry", "label": "重新执行"}]
                    ),
                    _common._json(failure_context),
                    int(run["task_id"]), int(run_id),
                ),
            )
            terminal_event_id, event_uuid = _insert_terminal_event(
                cur, run, run_id=run_id, status_value=status_value, message=message,
                error_message=error_message, category=category, code=code,
            )
            cur.execute(
                f"""
                UPDATE {_common._table('operation_resources')}
                SET state='reconciliation_required',
                    detail=detail || %s::jsonb
                WHERE run_id=%s AND state='acquired'
                """,
                (_common._json({"terminal_run_status": status_value}), int(run_id)),
            )
            if _settlement_conn is None:
                cur.execute(f"DELETE FROM {_common._table('account_operation_leases')} WHERE run_id=%s", (int(run_id),))
            elif lease_token:
                cur.execute(f"DELETE FROM {_common._table('account_operation_leases')} WHERE run_id=%s AND lease_token=%s", (int(run_id), str(lease_token)))
            if run.get("batch_id"):
                _projection._refresh_batches(cur, [int(run["batch_id"])])
            result = _common._row(run) or {}
            result["task_type"] = task_type
            result["parent_task_id"] = parent_task_id
            result["terminal_event_id"] = terminal_event_id
            result["terminal_event_uuid"] = event_uuid
            if found.get("source_system") == "team_management":
                from core.storage.teams.notifications import signal_change
                signal_change(conn)
        if parent_task_id:
            # Child terminal state is reflected in the same transaction.  The
            # helper is idempotent and also works when finish_run is retried.
            runtime._reconcile_parent_task_cur(cur, parent_task_id, child_task_id=int(found["task_id"]))
        if str(found.get("task_type") or "") == "password_setup":
            from core.storage.operations import registration_completion

            registration_completion.reconcile_for_child(cur, int(found["task_id"]))
        if (str(result.get("status") or status_value) == "success"
                and str(found.get("source_system") or "") == "registration_jobs"):
            # 直接来源于旧注册 Job 的 Run 仍沿用原有收口入口。
            from core.storage.operations import registration_completion

            registration_completion.reconcile_parent_registration_job(
                cur, int(found.get("source_id") or 0), account_id=found.get("account_id"),
            )
        elif (str(result.get("status") or status_value) == "success"
              and str(found.get("source_system") or "") == "webui_runtime"
              and str(found.get("task_type") or "") in {"account_setup_retry", "password_setup"}):
            # 账号配置子 Run 成功后，按当前父链在同一事务内回写原注册 Job。
            from core.storage.operations import registration_completion

            registration_completion.reconcile_parent_registration_job_for_child(
                cur, int(found["task_id"]), child_run_id=int(run_id),
            )
        elif (str(result.get("status") or status_value) == "success"
              and str(found.get("source_system") or "") == "native_operations"
              and str(found.get("task_type") or "") in {"plan_check", "codex_retry"}):
            # 套餐及 Codex 补跑按冻结的原 Job 关联完成收口。
            from core.storage.operations import registration_completion

            registration_completion.reconcile_parent_registration_job_for_child(
                cur, int(found["task_id"]), child_run_id=int(run_id),
            )
    if _settlement_conn is not None:
        return result
    task_run_log.append(
        result.get("log_file"),
        level="INFO" if str(result.get("status") or status_value) == "success" else "WARNING",
        message=message or result.get("error_message") or f"执行结束：{result.get('status') or status_value}",
        task_id=int(result["task_id"]),
        run_id=int(run_id),
        stage="complete",
        event_type=f"run.{result.get('status') or status_value}",
        fields={"status": result.get("status") or status_value, "idempotent": idempotent},
        event_id=result.get("terminal_event_id"), event_uuid=result.get("terminal_event_uuid"),
    )
    _notify_parent_dependency_after_finish(result, status_value, dependency_result, run_id)
    return result
