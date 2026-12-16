"""启动时收口遗留的注册任务。"""
from __future__ import annotations

import logging
import uuid
from typing import Any, Iterable

from core.operations import run_log as task_run_log
from core.storage import records as record_store, registration
from core.storage.registration.job_legacy_callbacks import _registration_now, _sync_operation_job
from core.storage.registration.job_progress import _JOB_PROGRESS_KEYS
from core.storage.registration.job_source_writes import queue_job, transition_payload

logger = logging.getLogger("core.storage.registration.jobs_repository")


def recover_interrupted_registration_jobs(
    *,
    excluded_account_ids: Iterable[int] | None = None,
    excluded_source_ids: Iterable[str | int] | None = None,
) -> int:
    """启动时把上个进程遗留的排队/运行任务收口为可重试中断状态。"""
    record_store.init()
    registration.init()
    detail = "WebUI 进程重启导致任务中断；浏览器和接码资源将在启动恢复阶段回收，请重新执行任务"
    now = _registration_now()
    recovered_rows: list[dict] = []
    account_changed = False
    active_states = ("pending", "running", "stopping")
    placeholders = ", ".join("%s" for _ in active_states)
    excluded_accounts = sorted({int(item) for item in (excluded_account_ids or ())})
    excluded_sources = sorted({str(item).strip() for item in (excluded_source_ids or ()) if str(item).strip()})
    from core.storage.operations.permits import active_execution_keys, admission_transaction
    where_parts = [f'"status" IN ({placeholders})']
    where_params: list[Any] = list(active_states)
    if excluded_accounts:
        where_parts.append('("account_id" IS NULL OR "account_id" <> ALL(%s))')
        where_params.append(excluded_accounts)
    # 恢复与新准入使用同一短事务锁，防止排除快照之后刚获准的任务被收口。
    with admission_transaction() as conn:
        active_keys = active_execution_keys(prefix="registration_job:", conn=conn)
        excluded_sources = sorted(set(excluded_sources) | {
            key.removeprefix("registration_job:") for key in active_keys
        })
        if excluded_sources:
            where_parts.append('"id"::text <> ALL(%s)')
            where_params.append(excluded_sources)
        rows = record_store.list_rows(
            record_store.JOBS,
            where=" AND ".join(where_parts),
            params=where_params,
            order_by="id",
            conn=conn, include_version=True,
        )
        for row in rows:
            current = str(row.get("progress_stage") or "email")
            if current not in _JOB_PROGRESS_KEYS and current not in (row.get("progress_steps") or {}):
                current = "email"
            steps = row.get("progress_steps")
            if not isinstance(steps, dict):
                steps = {}
            item = steps.get(current)
            if not isinstance(item, dict):
                item = {"started_at": row.get("started_at") or now}
            item.update({
                "state": "failed", "detail": detail[:300], "completed_at": now,
                "transition_id": uuid.uuid4().hex, "evidence": "recovery",
                "occurred_at": now,
            })
            steps[current] = item
            changes: dict[str, Any] = {
                # A process restart is not a business failure. Keep it as a
                # distinct terminal state so batch metrics and retry UX do not
                # blame the registration flow.
                "status": "interrupted",
                "error_message": detail,
                "completed_at": now,
                "progress_steps": steps,
                "progress_stage": current,
                "progress_updated_at": now,
                "progress_contract_version": 2,
                "failure_stage": current,
            }
            if row.get("proxy_status") in {"acquiring", "leased"}:
                changes["proxy_status"] = "interrupted"
            if not record_store.patch_row_if_version(
                record_store.JOBS, int(row["id"]), changes,
                expected_version=row["__record_version"], conn=conn,
            ):
                # 来源已更新，本轮后续恢复 Run 时也必须跳过同一个 Job。
                excluded_sources.append(str(row["id"]))
                continue
            queue_job(conn, row["id"], {"transitions": [transition_payload(current, item)]})
            recovered_row = dict(row)
            recovered_row.update(changes)
            recovered_rows.append(recovered_row)

            if str(row.get("job_type") or "") == "codex_retry":
                email = str(row.get("email") or "").strip()
                account = record_store.get_row_by(
                    record_store.ACCOUNTS, "email", email, lower=True, conn=conn,
                ) if email else None
                if account is not None and str(account.get("codex_status") or "") == "retrying":
                    account_changed = record_store.claim_row(
                        record_store.ACCOUNTS,
                        int(account["id"]),
                        changes={
                            "codex_status": "failed",
                            "codex_error": "WebUI 进程重启导致 Codex OAuth 中断，请重新补跑",
                            "updated_at": now,
                        },
                        guard='"codex_status" = %s',
                        guard_params=("retrying",),
                        conn=conn,
                    ) or account_changed

    recovered = len(recovered_rows)
    for row in recovered_rows:
        _sync_operation_job(int(row["id"]))
        stage = str(row.get("progress_stage") or "interrupted")
        item = (row.get("progress_steps") or {}).get(stage) or {}
        task_run_log.append(
            row.get("log_file"), level="WARNING", message=detail,
            task_id=int(row["id"]), stage=stage, event_type="run.interrupted",
            event_uuid=item.get("transition_id"), source_system="registration_progress_events",
            fields={"evidence": "recovery", "step_state": "failed"}, created_at=now,
        )
    try:
        registration.recover_interrupted_runs(
            excluded_account_ids=excluded_accounts,
            excluded_source_ids=excluded_sources,
        )
    except Exception:
        logger.exception("恢复 RegistrationRun 失败")
    return recovered
