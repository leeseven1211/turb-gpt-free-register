"""提链 Provider 的远端任务状态与私有恢复凭据存储。"""
from __future__ import annotations

from contextlib import nullcontext

import json
import logging
import re
import threading
import time
import uuid
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from psycopg.errors import LockNotAvailable, QueryCanceled
from psycopg_pool import PoolTimeout

from core.storage import postgres, records as record_store
from core.extract_link.contracts import safe_links, safe_payment_artifact
from core.extract_link.payment_confirmation import payment_scan_completed
from core.storage.operations import store as operation_store
from core.operations.presentation import public_result_status_sql


logger = logging.getLogger('core.storage.extract_link_jobs')

# The dispatcher runs this optional sweep before dispatching new work.
_RECONCILE_PAGE_SIZE = 64
_RECONCILE_SWEEP_SECONDS = 0.75
_RECONCILE_ATTEMPT_SECONDS = 0.25
_reconcile_sweep_lock = threading.Lock()
# Database/schema identity, last examined provider Run, upper bound for this pass.
_reconcile_position: tuple[int, int, int] | None = None


_SUMMARY_FIELDS = frozenset({
    "current_step", "percent", "outcome", "preflight_status", "plus_status",
    "aftercare_status", "message", "remote_status", "remote_terminal_failure",
    "failure_message",
    "completed_steps", "total_steps", "run_attempt", "step_attempt", "failure_code",
    "failure_type", "last_event", "plus_verification_status", "automatic_payment_status",
    "automatic_payment_terminal", "automatic_payment_requires_reconcile", "remote_polling",
    "payment_check_status", "platform_plus_status", "entitlement_active", "entitlement_inferred", "xxsyun_status",
    "payment_confirmation_source", "payment_confirmed_plan_checked_at", "platform_plus_checked_at",
    "queue_position", "max_attempts", "cdk_state",
    "submission_receipt_pending", "auto_relink_status", "auto_relink_attempt", "remote_chain_length", "remote_chain_error",
    "extraction_ever_succeeded", "local_plan_check_pending",
    "local_reconcile_halted", "local_reconcile_reason", "local_reconcile_halted_at",
    "payment_source", "payment_order_id", "payment_provider", "payment_submitted_at",
    "payment_remote_order_id", "payment_submission_state",
})
_REMOTE_STATUSES = frozenset({
    "QUEUED", "RUNNING", "AWAITING_BLIK_CODE", "SUCCEEDED", "FAILED",
    "CANCELED", "CANCELLED", "DONE", "ERROR",
})


def _json_object(value: Any, *, field_name: str) -> dict:
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except (TypeError, ValueError):
            parsed = None
        if isinstance(parsed, dict):
            return parsed
    raise ValueError(f"{field_name} 必须是对象")


def _public_state(value: Mapping[str, Any]) -> dict:
    if not isinstance(value, Mapping):
        raise ValueError("public_state 必须是对象")
    result: dict[str, Any] = {}
    for field_name in (
        "extraction_state", "payment_state", "preflight_status", "plus_status",
        "aftercare_status", "message", "payment_source",
    ):
        field_value = value.get(field_name)
        if isinstance(field_value, str):
            result[field_name] = field_value[:300]

    for field_name in ("links", "payment_links"):
        links = value.get(field_name)
        if isinstance(links, (list, tuple)):
            safe = list(safe_links(*links[:20]))
            if safe:
                result[field_name] = safe

    artifact = safe_payment_artifact(value.get("payment_artifact"))
    if artifact:
        result["payment_artifact"] = artifact

    summary = value.get("summary")
    if isinstance(summary, Mapping):
        safe_summary: dict[str, Any] = {}
        for key in _SUMMARY_FIELDS:
            item = summary.get(key)
            if key == "payment_confirmation_source" and (
                not isinstance(item, str) or item not in {"local_plan_check", "platform_order_check"}
            ):
                continue
            if key == "remote_status":
                normalized = item.strip().upper() if isinstance(item, str) else ""
                if normalized in _REMOTE_STATUSES:
                    safe_summary[key] = normalized
                continue
            if key in {"remote_terminal_failure", "local_reconcile_halted"}:
                if type(item) is bool:
                    safe_summary[key] = item
                continue
            if key == "local_reconcile_reason":
                if isinstance(item, str) and item in {"remote_not_found", "query_failures", "timeout", "no_progress"}:
                    safe_summary[key] = item
                continue
            if key in {"local_reconcile_halted_at", "platform_plus_checked_at"}:
                if isinstance(item, str) and len(item) <= 64:
                    try:
                        parsed = datetime.fromisoformat(item.replace("Z", "+00:00"))
                        if parsed.tzinfo is not None:
                            safe_summary[key] = item
                    except ValueError:
                        pass
                continue
            if isinstance(item, str):
                safe_summary[key] = item[:160]
            elif isinstance(item, (int, float, bool)) or item is None:
                safe_summary[key] = item
        if safe_summary:
            result["summary"] = safe_summary
    return result


def _private_data(value: Mapping[str, Any]) -> dict:
    if not isinstance(value, Mapping):
        raise ValueError("private_data 必须是对象")
    return dict(value)


def _dump(value: Mapping[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def save_provider_job(
    run_id: int,
    provider_id: str,
    job_id: str | None,
    public_state: Mapping[str, Any],
    private_data: Mapping[str, Any],
    *,
    execution_fence: dict | None = None,
) -> dict:
    """保存远端任务；公开摘要与只供 worker 恢复的凭据分列存放。"""
    operation_store.init()
    run_value = int(run_id)
    provider_value = str(provider_id or "").strip()
    if run_value <= 0 or not provider_value:
        raise ValueError("run_id 和 provider_id 必须有效")
    public_value = _public_state(public_state)
    private_value = _private_data(private_data)
    extraction_state = public_value.get("extraction_state", "unknown")
    payment_state = public_value.get("payment_state", "not_started")
    job_value = str(job_id).strip() if job_id not in (None, "") else None
    material_changed = """COALESCE(NULLIF(EXCLUDED.private_data->>'material_job_id', ''),
            NULLIF(EXCLUDED.private_data->>'active_job_id', '')) IS NOT NULL
        AND COALESCE(NULLIF(EXCLUDED.private_data->>'material_job_id', ''),
            NULLIF(EXCLUDED.private_data->>'active_job_id', '')) IS DISTINCT FROM
            COALESCE(NULLIF(stored.private_data->>'material_job_id', ''),
                NULLIF(stored.private_data->>'active_job_id', ''), stored.job_id)"""
    same_payment_order = """stored.provider_id='legacy' AND EXCLUDED.provider_id='legacy'
        AND stored.job_id IS NOT DISTINCT FROM COALESCE(EXCLUDED.job_id, stored.job_id)
        AND NOT EXISTS (
            SELECT 1 FROM (VALUES ('legacy_payment_order_id'), ('legacy_payment_order_no')) identity(key)
            WHERE NULLIF(EXCLUDED.private_data->>identity.key, '') IS NOT NULL
              AND NULLIF(stored.private_data->>identity.key, '') IS NOT NULL
              AND EXCLUDED.private_data->>identity.key IS DISTINCT FROM stored.private_data->>identity.key
        )"""
    with operation_store._connect() as conn, conn.cursor() as cur:
        if execution_fence is not None:
            from core.operations.task_gateway import OperationLeaseLost
            try:
                if int(execution_fence.get("run_id") or 0) != run_value:
                    raise PermissionError("执行围栏与远端任务不匹配")
                operation_store.fence_execution(cur, **execution_fence)
            except (PermissionError, LookupError) as exc:
                raise OperationLeaseLost("当前执行或租约失效，平台状态未写入") from exc
        cur.execute(
            f"""
            INSERT INTO {operation_store._table('extract_link_provider_jobs')} AS stored (
                run_id, provider_id, job_id, extraction_state, payment_state,
                public_state, private_data
            ) VALUES (%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb)
            ON CONFLICT(run_id) DO UPDATE SET
                provider_id=EXCLUDED.provider_id,
                job_id=COALESCE(EXCLUDED.job_id, stored.job_id),
                extraction_state=EXCLUDED.extraction_state,
                payment_state=EXCLUDED.payment_state,
                public_state=EXCLUDED.public_state || jsonb_build_object(
                    'links', CASE WHEN {material_changed} THEN COALESCE(EXCLUDED.public_state->'links', '[]'::jsonb)
                        ELSE COALESCE(EXCLUDED.public_state->'links', stored.public_state->'links', '[]'::jsonb) END,
                    'payment_links', CASE WHEN {material_changed} THEN COALESCE(EXCLUDED.public_state->'payment_links', '[]'::jsonb)
                        ELSE COALESCE(EXCLUDED.public_state->'payment_links', stored.public_state->'payment_links', '[]'::jsonb) END,
                    'payment_artifact',
                    CASE WHEN {material_changed} THEN COALESCE(EXCLUDED.public_state->'payment_artifact', '{{}}'::jsonb)
                        ELSE COALESCE(stored.public_state->'payment_artifact', '{{}}'::jsonb)
                        || COALESCE(EXCLUDED.public_state->'payment_artifact', '{{}}'::jsonb) END
                ),
                private_data=CASE WHEN stored.provider_id='legacy' THEN
                    (CASE WHEN {same_payment_order} THEN stored.private_data
                        ELSE stored.private_data - 'legacy_payment_cdk' END) || EXCLUDED.private_data
                    || CASE WHEN {same_payment_order}
                            AND NULLIF(BTRIM(stored.private_data->>'legacy_payment_cdk'), '') IS NOT NULL
                        THEN jsonb_build_object('legacy_payment_cdk', stored.private_data->'legacy_payment_cdk')
                        ELSE '{{}}'::jsonb END
                    ELSE stored.private_data || EXCLUDED.private_data END,
                updated_at=now()
            """,
            (
                run_value,
                provider_value,
                job_value,
                extraction_state,
                payment_state,
                _dump(public_value),
                _dump(private_value),
            ),
        )
    saved = get_provider_job_private(run_value)
    if saved is None:
        raise RuntimeError("提链 Provider 任务保存后不可读取")
    return saved


def restore_legacy_payment_query_credential(
    task_id: int, *, expected_run_id: int, provider_job_run_id: int, expected_job_id: str,
    payment_cdk: str, expected_order_id: str = "", expected_order_no: str = "",
) -> dict:
    """仅补齐已由服务验证的原单查询凭据；不创建订单，也不改变任务状态。"""
    identifiers = (task_id, expected_run_id, provider_job_run_id)
    if any(isinstance(value, bool) or not isinstance(value, int) or value < 1 for value in identifiers):
        raise ValueError("原单任务标识无效")
    if not isinstance(payment_cdk, str) or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{7,255}", payment_cdk) is None:
        raise ValueError("支付查询凭据格式无效")
    if (not isinstance(expected_job_id, str) or not expected_job_id
            or not all(isinstance(value, str) and len(value) <= 256 for value in (expected_order_id, expected_order_no))
            or not (expected_order_id or expected_order_no)):
        raise ValueError("原单身份信息不足")
    operation_store.init()
    with operation_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {operation_store._table('operation_runs')} WHERE id=%s FOR UPDATE", (expected_run_id,))
        current = cur.fetchone()
        if not current or current["task_id"] != task_id or current["source_system"] != "native_operations":
            raise LookupError("当前任务执行记录已变化")
        cur.execute(f"SELECT * FROM {operation_store._table('operation_tasks')} WHERE id=%s FOR UPDATE", (task_id,))
        task = cur.fetchone()
        if (not task or task["last_run_id"] != expected_run_id or task["task_type"] != "extract_link"
                or task["source_system"] != "native_operations"):
            raise ValueError("当前原单任务已变化")
        task_data = _json_object(task["data"], field_name="任务数据")
        current_data = _json_object(current["data"], field_name="执行数据")
        if (current_data.get("provider_id", task_data.get("provider_id")) != "legacy"
                or current_data.get("mode", task_data.get("mode")) not in {"auto_payment", "manual_payment"}):
            raise ValueError("当前任务不支持恢复支付查询凭据")
        chain = [expected_run_id]
        row = current
        while chain[-1] != provider_job_run_id and len(chain) < 20:
            data = _json_object(row["data"], field_name="执行数据")
            parent = data.get("provider_job_run_id")
            if (data.get("workbench_action") != "sync_status" or isinstance(parent, bool)
                    or not isinstance(parent, int) or parent < 1 or parent in chain):
                raise ValueError("当前执行与待恢复原单不一致")
            cur.execute(f"SELECT * FROM {operation_store._table('operation_runs')} WHERE id=%s FOR UPDATE", (parent,))
            row = cur.fetchone()
            if not row or row["task_id"] != task_id or row["source_system"] != "native_operations":
                raise ValueError("当前执行与待恢复原单不一致")
            chain.append(parent)
        if chain[-1] != provider_job_run_id:
            raise ValueError("原单执行关联过深")
        cur.execute(f"SELECT * FROM {operation_store._table('extract_link_provider_jobs')} WHERE run_id=ANY(%s) ORDER BY run_id FOR UPDATE", (chain,))
        jobs = list(cur.fetchall())
        source = next((job for job in jobs if job["run_id"] == provider_job_run_id), None)
        if not source or source["provider_id"] != "legacy" or source["job_id"] != expected_job_id:
            raise ValueError("待恢复的远端原单已变化")
        for job in jobs:
            if job["provider_id"] != "legacy" or job["job_id"] != expected_job_id:
                raise ValueError("当前执行包含其他远端原单")
            private = _json_object(job["private_data"], field_name="平台恢复数据")
            for key, expected in (("legacy_payment_order_id", expected_order_id), ("legacy_payment_order_no", expected_order_no)):
                if expected and private.get(key) != expected:
                    raise ValueError("待恢复的支付订单已变化")
            existing = private.get("legacy_payment_cdk")
            if existing not in (None, "", payment_cdk):
                raise ValueError("原单已保存其他支付查询凭据")
        # 查询凭据补齐不代表远端状态发生变化，保留原有观测时间供到账归因使用。
        cur.execute(f"UPDATE {operation_store._table('extract_link_provider_jobs')} "
                    "SET private_data=private_data || %s::jsonb WHERE run_id=ANY(%s)",
                    (_dump({"legacy_payment_cdk": payment_cdk}), [job["run_id"] for job in jobs]))
    return {"task_id": task_id, "run_id": expected_run_id, "provider_job_run_id": provider_job_run_id, "updated": True}


def get_provider_job_private(run_id: int) -> dict | None:
    """仅供内部 worker 恢复远端 job，不用于 API 或 WebUI 投影。"""
    operation_store.init()
    with operation_store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT run_id, provider_id, job_id, extraction_state, payment_state,
                   public_state, private_data, created_at, updated_at
            FROM {operation_store._table('extract_link_provider_jobs')}
            WHERE run_id=%s
            """,
            (int(run_id),),
        )
        row = cur.fetchone()
    if row is None:
        return None
    result = dict(row)
    result["public_state"] = _json_object(result["public_state"], field_name="public_state")
    result["private_data"] = _json_object(result["private_data"], field_name="private_data")
    return result


def get_provider_job_public(run_id: int) -> dict | None:
    """读取工作台可展示状态，不返回 job_secret 等恢复凭据。"""
    operation_store.init()
    with operation_store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT run_id, provider_id, job_id, extraction_state, payment_state,
                   public_state, created_at, updated_at
            FROM {operation_store._table('extract_link_provider_jobs')}
            WHERE run_id=%s
            """,
            (int(run_id),),
        )
        row = cur.fetchone()
    if row is None:
        return None
    result = dict(row)
    result["public_state"] = _json_object(result["public_state"], field_name="public_state")
    return result


def list_recoverable_workbench_jobs() -> list[dict]:
    """读取重启后需要继续同步的原生提链任务，不包含远端私有凭据。"""
    operation_store.init()
    with operation_store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT task.id AS task_id,
                   run.id AS run_id,
                   job.run_id AS provider_job_run_id,
                   COALESCE(job.provider_id, run.data->>'provider_id', task.data->>'provider_id', 'legacy') AS provider_id,
                   COALESCE(run.data->>'mode', task.data->>'mode', 'extract_only') AS mode,
                   COALESCE(task.data->>'payment_source', 'native') AS payment_source
            FROM {operation_store._table('operation_tasks')} task
            JOIN {operation_store._table('operation_runs')} run ON run.id=task.last_run_id
            LEFT JOIN {operation_store._table('operation_batches')} batch ON batch.id=task.batch_id
            JOIN LATERAL (
                SELECT original.* FROM {operation_store._table('extract_link_provider_jobs')} original
                JOIN {operation_store._table('operation_runs')} source_run
                  ON source_run.id=original.run_id AND source_run.task_id=task.id
                WHERE original.run_id=run.id OR (
                    run.data->>'workbench_action'='sync_status'
                    AND original.run_id=CASE WHEN run.data->>'provider_job_run_id' ~ '^[0-9]{{1,18}}$'
                        THEN (run.data->>'provider_job_run_id')::bigint END
                )
                ORDER BY (original.run_id=run.id) DESC LIMIT 1
            ) job ON true
            WHERE task.task_type='extract_link'
              AND task.source_system='native_operations'
              AND run.status IN ('attention_required', 'interrupted')
              AND run.cancel_requested_at IS NULL
              AND (batch.id IS NULL OR batch.status NOT IN ('cancelled', 'stopped', 'paused'))
              AND (task.data->>'payment_source'='xxsyun' OR (
                  (job.provider_id<>'legacy' OR run.data->>'extract_poll_continuation'='true'
                   OR jsonb_typeof(job.private_data->'local_reconcile')='object'
                   OR job.public_state->'summary'->'local_plan_check_pending'='true'::jsonb)
              AND (job.provider_id<>'legacy' OR (
                  job.extraction_state <> 'failed'
                  AND COALESCE(job.public_state->'summary'->>'outcome', '') <> 'REJECTED'
                  AND job.public_state->'summary'->'remote_terminal_failure' IS DISTINCT FROM 'true'::jsonb
                  AND (
                      (job.payment_state NOT IN ('failed', 'succeeded')
                       AND (job.extraction_state IN ('pending', 'queued', 'running', 'unknown')
                            OR (COALESCE(run.data->>'mode', task.data->>'mode', 'extract_only')='auto_payment'
                                AND job.payment_state IN ('pending', 'not_started', 'unknown')
                                AND job.public_state->'summary'->'automatic_payment_terminal' IS DISTINCT FROM 'true'::jsonb)))
                      OR (job.payment_state='succeeded'
                          AND COALESCE(run.data->>'mode', task.data->>'mode', 'extract_only') IN ('auto_payment', 'manual_payment')
                          AND job.public_state->>'plus_status' IS DISTINCT FROM 'confirmed'
                          AND COALESCE(job.public_state->'summary'->>'remote_chain_error', '')=''
                          AND UPPER(COALESCE(job.public_state->'summary'->>'automatic_payment_status', ''))
                              NOT IN ('FAILED', 'FAILED_REFUNDED', 'CANCELLED', 'CANCELED', 'EXPIRED', 'NEED_REUPLOAD')
                          AND (run.status='interrupted' OR run.result_summary->>'cause_code'='worker_interrupted'
                               OR job.public_state->'summary'->'local_plan_check_pending'='true'::jsonb))
                  )
              ))
              AND (job.provider_id NOT IN ('huanguang', 'legacy')
                   OR job.public_state->'summary'->'local_reconcile_halted' IS DISTINCT FROM 'true'::jsonb)
              AND (job.provider_id<>'anguang' OR (
                  job.payment_state<>'failed'
                  AND COALESCE(job.public_state->'summary'->>'outcome', '')<>'REJECTED'
                  AND job.public_state->'summary'->'remote_terminal_failure' IS DISTINCT FROM 'true'::jsonb
                  AND (
                      (job.private_data->>'anguang_submission_pending'='true'
                       AND NULLIF(job.private_data->>'anguang_request_encrypted', '') IS NOT NULL)
                      OR (NULLIF(BTRIM(job.job_id), '') IS NOT NULL AND (
                          (job.payment_state<>'succeeded'
                           AND job.public_state->'summary'->'automatic_payment_terminal' IS DISTINCT FROM 'true'::jsonb
                           AND (job.extraction_state IN ('pending', 'queued', 'running', 'unknown')
                                OR job.payment_state IN ('pending', 'not_started', 'unknown')))
                          OR (job.payment_state='succeeded'
                              AND job.public_state->>'plus_status' IS DISTINCT FROM 'confirmed'
                              AND (run.status='interrupted'
                                   OR run.result_summary->>'cause_code'='worker_interrupted'
                                   OR job.public_state->'summary'->'local_plan_check_pending'='true'::jsonb))
                      ))
                  )
              ))
              AND (
                  (job.provider_id<>'huanguang' AND NULLIF(BTRIM(job.job_id), '') IS NOT NULL)
                  OR (job.provider_id='anguang' AND job.private_data->>'anguang_submission_pending'='true'
                      AND NULLIF(job.private_data->>'anguang_request_encrypted', '') IS NOT NULL)
                  OR (job.provider_id='huanguang' AND (
                      (job.private_data->>'batch_receipt_pending'='true'
                       AND NULLIF(job.private_data->>'batch_receipt_secret', '') IS NOT NULL)
                      OR (NULLIF(BTRIM(job.job_id), '') IS NOT NULL
                          AND COALESCE(job.public_state->'summary'->>'remote_chain_error', '')=''
                          AND (job.public_state->'summary'->>'remote_polling'='true'
                               OR (job.public_state->'summary'->>'local_plan_check_pending'='true'
                                   AND job.extraction_state='succeeded'
                                   AND job.public_state->>'plus_status'='pending'
                                   AND job.public_state->'summary'->>'remote_status'='DONE'
                                   AND job.public_state->'summary'->>'automatic_payment_terminal'='true')
                               OR (job.extraction_state IN ('pending', 'queued', 'running', 'unknown')
                                   AND COALESCE(job.public_state->'summary'->>'automatic_payment_requires_reconcile', '')<>'true'
                                   AND COALESCE(job.public_state->'summary'->>'remote_terminal_failure', '')<>'true')))
                  ))
              )
              ))
            ORDER BY job.updated_at, run.id
            """
        )
        return [operation_store._row(dict(row)) or {} for row in cur.fetchall()]


def _workbench_where(*, provider_id=None, mode=None, query="", batch_id=None, batch_ids=None):
    clauses = [
        "t.task_type='extract_link'",
        "t.task_deleted_by_user IS FALSE",
    ]
    params: list[Any] = []
    if batch_id is not None:
        clauses.append("t.batch_id=%s")
        params.append(int(batch_id))
    if batch_ids is not None:
        clauses.append("t.batch_id = ANY(%s)")
        params.append([int(value) for value in batch_ids])
    if provider_id:
        clauses.append("COALESCE(t.task_extract_provider_id, 'legacy')=%s")
        params.append(str(provider_id))
    if mode:
        clauses.append("COALESCE(t.task_extract_mode, 'extract_only')=%s")
        params.append(str(mode))
    if query:
        clauses.append("(t.email_snapshot ILIKE %s OR CAST(t.id AS TEXT) ILIKE %s)")
        pattern = f"%{str(query)[:200]}%"
        params.extend((pattern, pattern))
    return clauses, params


def _workbench_columns() -> str:
    return f"""t.id AS task_id, t.account_id, t.batch_id, t.email_snapshot AS email, t.data AS task_data,
                   t.status AS task_status, t.target_status, t.current_stage,
                   t.created_at AS task_created_at, t.updated_at AS task_updated_at,
                   t.last_run_id,
                   (SELECT COUNT(*) FROM {operation_store._table('operation_runs')} history
                    WHERE history.task_id=t.id) AS run_count,
                   r.id AS run_id, r.status AS run_status, r.progress_stage,
                   r.created_at AS run_created_at, r.completed_at AS run_completed_at,
                   r.result_summary, r.error_message,
                   job.provider_id AS job_provider_id,
                   job.job_id AS remote_job_id,
                   job.extraction_state, job.payment_state, job.public_state,
                   job.updated_at AS job_updated_at"""


def _workbench_joins() -> str:
    return f"""FROM {operation_store._table('operation_tasks')} t
        LEFT JOIN {operation_store._table('operation_runs')} r ON r.id=t.last_run_id
        LEFT JOIN {operation_store._table('extract_link_provider_jobs')} job ON job.run_id=r.id"""


def _workbench_rows(rows) -> list[dict]:
    rows = [operation_store._row(dict(row)) or {} for row in rows]
    for row in rows:
        row["task_data"] = _json_object(row.get("task_data") or {}, field_name="task_data")
        row["result_summary"] = _json_object(row.get("result_summary") or {}, field_name="result_summary")
        row["public_state"] = _json_object(row.get("public_state") or {}, field_name="public_state")
    return rows


def list_workbench_rows(
    *, provider_id: str | None = None, mode: str | None = None, query: str = "",
    batch_id: int | None = None, batch_ids: list[int] | None = None,
) -> list[dict]:
    """批量读取公开状态；交互列表应使用数据库分页入口。"""
    operation_store.init()
    clauses, params = _workbench_where(provider_id=provider_id, mode=mode, query=query, batch_id=batch_id, batch_ids=batch_ids)
    with operation_store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""SELECT {_workbench_columns()} {_workbench_joins()}
                WHERE {' AND '.join(clauses)}
                ORDER BY COALESCE(r.created_at, t.created_at) DESC, t.id DESC""",
            tuple(params),
        )
        return _workbench_rows(cur.fetchall())


_WORKBENCH_STATUS_SQL = {
    "processing": """NOT local_reconcile_halted AND (task_status IN ('queued','running','waiting','cancelling','settling','stopping')
        OR (mode='auto_payment' AND payment_status='pending_payment'
            AND task_status NOT IN ('attention_required','request_unknown','failed','cancelled','stopped','interrupted'))
        OR (payment_status='paid' AND plus_status IN ('unknown','pending','queued')))""",
    "running": "NOT local_reconcile_halted AND task_status IN ('running','cancelling','settling','stopping')",
    "queued": """NOT local_reconcile_halted
        AND task_status IN ('queued','running','waiting','cancelling','settling','stopping')
        AND (extraction_status='queued' OR
            (task_status IN ('queued','waiting') AND extraction_status IN ('pending','not_started','unknown')))""",
    "extracting": """NOT local_reconcile_halted
        AND task_status IN ('queued','running','waiting','cancelling','settling','stopping')
        AND (extraction_status='running' OR
            (task_status IN ('running','cancelling','settling','stopping')
                AND extraction_status IN ('pending','not_started','unknown')))""",
    "scanning": """NOT local_reconcile_halted AND mode='auto_payment'
        AND task_status NOT IN ('attention_required','request_unknown','failed','cancelled','stopped','interrupted','paused')
        AND extraction_status='success' AND payment_status='pending_payment' AND payment_processing""",
    "paused": "task_status='paused'",
    "extraction_succeeded": "extraction_status='success'",
    "payment_succeeded": "payment_status='paid'",
    "plus_confirmed": "plus_status='confirmed'",
    "awaiting_payment": """NOT local_reconcile_halted AND extraction_status='success'
        AND (payment_status='pending_payment' OR (mode='manual_payment' AND payment_status='unpaid'))""",
    "needs_review": """local_reconcile_halted OR task_status IN ('request_unknown','attention_required')
        OR extraction_status='unknown' OR payment_status='request_unknown'
        OR plus_status IN ('failed','not_confirmed') OR (payment_status='paid' AND plus_status='unknown')""",
    "failed": "task_status IN ('failed','interrupted') OR extraction_status='failed' OR payment_status='failed'",
    "cancelled": "task_status IN ('cancelled','stopped')",
    "needs_attention": """local_reconcile_halted OR task_status IN ('failed','request_unknown','cancelled','attention_required','partial_success','stopped','interrupted')
        OR extraction_status IN ('unknown','failed') OR payment_status IN ('request_unknown','failed')
        OR plus_status IN ('failed','not_confirmed') OR (payment_status='paid' AND plus_status='unknown')""",
}


def _workbench_payment_processing_sql(summary_sql: str) -> str:
    """只用已保存的扫码进度或提交记录判定处理中，不把待支付当作扫码中。"""
    from core.extract_link.workbench_queries import _PAYMENT_PROCESSING_HINTS

    raw = "LOWER(CONCAT_WS(' ', " + ", ".join(
        f"({summary_sql})->>'{key}'" for key in (
            "payment_check_status", "automatic_payment_status", "xxsyun_status", "payment_status", "current_step",
        )
    ) + "))"
    pattern = "|".join(re.escape(hint) for hint in _PAYMENT_PROCESSING_HINTS).replace("'", "''")
    hints = f"{raw} ~ '{pattern}'"
    submitted = " OR ".join(
        f"COALESCE(({summary_sql})->'{key}' NOT IN ('null'::jsonb, 'false'::jsonb, '0'::jsonb, '\"\"'::jsonb), FALSE)"
        for key in ("payment_order_id", "payment_submitted_at")
    )
    return f"({hints} OR {submitted})"


def workbench_status_conditions(*, public_status: bool = False) -> dict[str, str]:
    """公开失败与待核对分开，保留已支付和已出链的独立统计维度。"""
    result = dict(_WORKBENCH_STATUS_SQL)
    if public_status:
        # 缺少平台响应已由公开投影归类为失败；不能把全部失败再次算成待核对。
        # 仅已停止自动续查，或收款已确认但 Plus 尚未确认的任务需要核对。
        result["needs_review"] = "local_reconcile_halted OR (payment_status='paid' AND plus_status IN ('failed','not_confirmed','unknown'))"
        result["processing"] = result["processing"].replace("('unknown','pending','queued')", "('pending','queued')")
    return result


_WORKBENCH_TIMESTAMP_PATTERN = (
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}[T ](0[0-9]|1[0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]"
    r"([.][0-9]{1,6})?(Z|[+-](0[0-9]|1[0-4]):[0-5][0-9])?$"
)


def _workbench_timestamp(value: Any) -> datetime | None:
    """兼容本地无时区快照与显式时区，坏时间不能影响任务列表。"""
    try:
        if isinstance(value, datetime):
            parsed = value
        else:
            text = str(value or "").strip(" ")
            if not re.fullmatch(_WORKBENCH_TIMESTAMP_PATTERN, text):
                return None
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return operation_store._legacy_timestamp(parsed)
    except (TypeError, ValueError, OverflowError):
        return None


def independent_plus_is_confirmed(account: dict | None, *, task_created_at: Any) -> bool:
    """本任务创建后的独立套餐事实只确认到账，不改写平台支付结果。"""
    if not account or str(account.get("plan_check_status") or "").lower() != "success":
        return False
    plan = str(account.get("current_plan_type") or account.get("plan_type") or "").strip(" ").lower()
    if plan not in {"plus", "pro"}:
        return False
    checked_at = _workbench_timestamp(
        str(account.get("plan_checked_at") or "").strip(" ") or account.get("plan_last_success_at")
    )
    created_at = _workbench_timestamp(task_created_at)
    return checked_at is not None and created_at is not None and checked_at > created_at


def _reconcile_connection(deadline: float | None):
    if deadline is None:
        return operation_store._connect()
    from psycopg.rows import dict_row

    return postgres.connect(row_factory=dict_row, deadline=deadline)


def _reconcile_completed_payment(run_id: int, *, expected_job_id: str, deadline: float | None = None) -> bool:
    """在同一事务内核实最新终态与套餐事实，再补齐本地任务记录。"""
    with _reconcile_connection(deadline) as conn, conn.cursor() as cur:
        if deadline is None:
            # Account-triggered checks have no sweep deadline. Bound all later locks
            # too, including the account row and the batch projection advisory lock.
            cur.execute("SET LOCAL lock_timeout='100ms'")
        cur.execute(f"SELECT * FROM {operation_store._table('operation_runs')} WHERE id=%s FOR UPDATE NOWAIT", (run_id,))
        run = cur.fetchone()
        if not run or run["source_system"] != "native_operations" or run["status"] not in {"attention_required", "request_unknown", "partial_success", "success", "interrupted"}:
            return False
        if run["cancel_requested_at"] is not None:
            return False
        intent = operation_store._remote_write_checkpoint(run.get("data"))
        if intent and str(intent.get("receipt_state") or intent.get("state") or "started") != "confirmed":
            return False
        cur.execute(f"SELECT * FROM {operation_store._table('operation_tasks')} WHERE id=%s FOR UPDATE NOWAIT", (run["task_id"],))
        task = cur.fetchone()
        if not task or task["last_run_id"] != run_id or task["source_system"] != "native_operations" or task["task_type"] != "extract_link":
            return False
        if task["status"] not in {"attention_required", "request_unknown", "partial_success", "success", "interrupted"} or not task["account_id"]:
            return False
        data = _json_object(task["data"], field_name="任务数据")
        if data.get("payment_source") == "xxsyun":
            return False
        if data.get("mode") not in {"auto_payment", "manual_payment"}:
            return False
        cur.execute(f"SELECT * FROM {operation_store._table('extract_link_provider_jobs')} WHERE run_id=%s FOR UPDATE NOWAIT", (run_id,))
        job = cur.fetchone()
        if not job or job["provider_id"] != data.get("provider_id") or job["job_id"] != expected_job_id or not job["job_id"]:
            return False
        state = _json_object(job["public_state"], field_name="平台公开状态")
        if run["status"] == "success" and state.get("plus_status") == "confirmed":
            return False
        if data.get("mode") == "manual_payment" and job["payment_state"] != "succeeded":
            return False
        if job["payment_state"] not in {"unknown", "succeeded"} or not payment_scan_completed(state, provider_id=job["provider_id"]):
            return False
        summary = state.get("summary") or {}
        private = _json_object(job["private_data"], field_name="平台恢复数据")
        result_summary = _json_object(run.get("result_summary") or {}, field_name="执行摘要")
        interrupted_verification = (
            job["provider_id"] in {"legacy", "anguang"} and job["payment_state"] == "succeeded"
            and (run["status"] == "interrupted" or result_summary.get("cause_code") == "worker_interrupted")
            and (isinstance(private.get("local_reconcile"), dict) or summary.get("local_plan_check_pending") is True)
        )
        if (run["status"] == "interrupted" or task["status"] == "interrupted") and not interrupted_verification:
            return False
        if interrupted_verification and task["batch_id"]:
            cur.execute(f"SELECT status FROM {operation_store._table('operation_batches')} WHERE id=%s", (task["batch_id"],))
            batch = cur.fetchone()
            if batch and batch["status"] in {"paused", "stopped", "cancelled"}:
                return False
        saved_arrival = (interrupted_verification and state.get("plus_status") == "confirmed"
                         and summary.get("payment_confirmation_source") == "local_plan_check")
        account = record_store.get_row(record_store.ACCOUNTS, int(task["account_id"]), conn=conn, for_update=True)
        cur.execute(f"""SELECT 1 FROM {operation_store._table('operation_tasks')} newer
            LEFT JOIN {operation_store._table('operation_runs')} related ON related.task_id=newer.id
            WHERE newer.account_id=%s AND newer.task_type='extract_link'
              AND (newer.id>%s OR related.id>%s) LIMIT 1""", (task["account_id"], task["id"], run_id))
        if cur.fetchone() and not saved_arrival:
            return False
        if saved_arrival:
            account = {"plan_check_status": "success", "current_plan_type": "plus",
                       "plan_checked_at": summary.get("payment_confirmed_plan_checked_at")}
        if not independent_plus_is_confirmed(account, task_created_at=task["created_at"]):
            return False
        checked_at = str(account.get("plan_checked_at") or "").strip(" ") or str(account.get("plan_last_success_at") or "").strip(" ")
        checked_time = _workbench_timestamp(checked_at)
        boundary_job, boundary_run = job, run
        run_data = _json_object(run.get("data") or {}, field_name="执行数据")
        source_id = run_data.get("provider_job_run_id")
        if (job["payment_state"] == "succeeded" and run_data.get("workbench_action") == "sync_status"
                and isinstance(source_id, int) and not isinstance(source_id, bool)):
            cur.execute(f"""SELECT source.*, original.completed_at AS original_completed_at
                FROM {operation_store._table('extract_link_provider_jobs')} source
                JOIN {operation_store._table('operation_runs')} original ON original.id=source.run_id
                WHERE source.run_id=%s AND original.task_id=%s FOR UPDATE OF source, original NOWAIT""", (source_id, task["id"]))
            original = cur.fetchone()
            if (original and original["job_id"] == job["job_id"] and original["provider_id"] == job["provider_id"]
                    and payment_scan_completed(_json_object(original["public_state"], field_name="原单公开状态"), provider_id=job["provider_id"])):
                boundary_job = original
                boundary_run = {"completed_at": original["original_completed_at"]}
        boundaries = [_workbench_timestamp(value) for value in (task["created_at"], boundary_job["updated_at"], boundary_run["completed_at"])]
        if interrupted_verification:
            # 重启收口时间不是付款时间；已写入的独立到账证据不能因此失效。
            boundaries = [_workbench_timestamp(task["created_at"])]
            if not saved_arrival:
                boundaries.append(_workbench_timestamp(boundary_job["updated_at"]))
        # 普通终态只接受结束后的独立查询；中断核验仍须晚于任务及已支付快照。
        if any(value is None for value in boundaries) or checked_time <= max(boundaries):
            return False
        summary = dict(state.get("summary") or {})
        message = "原单扫码已完成，后续独立套餐查询确认 Plus 到账"
        for key in ("local_reconcile_reason", "local_reconcile_halted_at", "failure_message", "failure_code", "failure_type"):
            summary.pop(key, None)
        summary.update({
            "payment_confirmation_source": "local_plan_check", "payment_confirmed_plan_checked_at": checked_at,
            "automatic_payment_requires_reconcile": False, "local_plan_check_pending": False,
            "local_reconcile_halted": False, "current_step": message, "percent": 100,
            "outcome": "success", "plus_status": "confirmed",
        })
        state.update(extraction_state="succeeded", payment_state="succeeded", plus_status="confirmed", summary=summary, message=message)
        result_summary = _json_object(run.get("result_summary") or {}, field_name="执行摘要")
        for key in ("failure_stage", "failure_event_id", "failure_evidence", "requested_status"):
            result_summary.pop(key, None)
        result_summary.update({
            "extraction_status": "succeeded", "payment_status": "succeeded", "plus_status": "confirmed",
            "payment_confirmation_source": "local_plan_check", "payment_confirmed_plan_checked_at": checked_at,
            "outcome": "success", "reconcile_required": False, "message": message,
        })
        cur.execute(f"""UPDATE {operation_store._table('extract_link_provider_jobs')}
            SET extraction_state='succeeded', payment_state='succeeded', public_state=%s::jsonb, updated_at=now() WHERE run_id=%s""", (_dump(state), run_id))
        failure_keys = ['failure_stage', 'failure_event_id', 'failure_evidence']
        cur.execute(f"""UPDATE {operation_store._table('operation_runs')}
            SET status='success', progress_stage='complete', error_category=NULL, error_code=NULL,
                error_message=NULL, result_summary=%s::jsonb, data=data - %s::text[] WHERE id=%s""",
            (_dump(result_summary), failure_keys, run_id))
        cur.execute(f"""UPDATE {operation_store._table('operation_tasks')}
            SET status='success', target_status='completed', current_stage='complete', updated_at=now(),
                error_category=NULL, error_code=NULL, error_message=NULL, next_actions='[]'::jsonb,
                data=data - %s::text[] WHERE id=%s AND last_run_id=%s""", (failure_keys, task["id"], run_id))
        event_id = uuid.uuid4().hex
        cur.execute(f"""INSERT INTO {operation_store._table('operation_events')}
            (event_uuid, task_id, run_id, source_system, source_id, level, stage, event_type, message, detail)
            VALUES (%s,%s,%s,'native_operations',%s,'INFO','payment','payment.local_reconciled',%s,%s::jsonb)""",
            (event_id, task["id"], run_id, event_id, message, _dump({
                "previous_status": run["status"], "payment_confirmation_source": "local_plan_check",
                "payment_confirmed_plan_checked_at": checked_at, "payment_status": "succeeded", "plus_status": "confirmed",
                "step_state": "success", "percent": 100,
            })))
        # 同一 Run 的后续独立证据解除原失败阶段；历史事件继续保留用于排查。
        for stage, stage_message in (("plan_check", "后续独立套餐查询已确认 Plus 到账"), ("plus", "Plus 到账已由独立套餐查询核实")):
            stage_event_id = uuid.uuid4().hex
            cur.execute(f"""INSERT INTO {operation_store._table('operation_events')}
                (event_uuid, task_id, run_id, source_system, source_id, level, stage, event_type, message, detail)
                VALUES (%s,%s,%s,'native_operations',%s,'INFO',%s,'stage.success',%s,%s::jsonb)""",
                (stage_event_id, task["id"], run_id, stage_event_id, stage, stage_message, _dump({
                    "step_state": "success", "payment_confirmation_source": "local_plan_check",
                    "payment_confirmed_plan_checked_at": checked_at,
                })))
        # 有旧 revision 时由当前业务来源变化标为 stale，原诊断及结算回执由审计路径维护。
        if not run.get("diagnostic_revision") and run.get("diagnostic") is None:
            from core.operations.diagnostics.adapters import commerce
            from core.storage.operations.diagnostic_bulk import write_terminal_run_diagnostics_cur

            observation = commerce.observation(stage="plus", actions=[
                commerce.action("payment", business_result="confirmed_success", local_result="saved"),
                commerce.action("payment_plus_verify", business_result="confirmed_success", local_result="saved"),
            ])
            write_terminal_run_diagnostics_cur(cur, observations={run_id: observation},
                source_systems=("native_operations",), include_legacy=False)
        if task["batch_id"]:
            operation_store._refresh_batches(cur, [int(task["batch_id"])])
        return True


def _payment_candidates_sql() -> str:
    return f"""SELECT run.id, job.job_id FROM {operation_store._table('operation_tasks')} task
            JOIN {operation_store._table('operation_runs')} run ON run.id=task.last_run_id AND run.task_id=task.id
            JOIN {operation_store._table('extract_link_provider_jobs')} job ON job.run_id=run.id
            WHERE task.source_system='native_operations' AND task.task_type='extract_link'
              AND task.data->>'mode' IN ('auto_payment','manual_payment')
              AND COALESCE(task.data->>'payment_source','native')<>'xxsyun'
              AND run.source_system='native_operations' AND run.cancel_requested_at IS NULL
              AND run.status IN ('attention_required','request_unknown','partial_success','success','interrupted')
              AND task.status IN ('attention_required','request_unknown','partial_success','success','interrupted')
              AND job.provider_id IN ('huanguang','legacy','lumen_flow','anguang')
              AND job.payment_state IN ('unknown','succeeded') AND COALESCE(job.job_id,'')<>''
              AND (run.status<>'success' OR job.public_state->>'plus_status' IS DISTINCT FROM 'confirmed')"""


def _attempt_payment(candidate, *, deadline: float | None = None) -> str:
    run_id = int(candidate["id"])
    try:
        confirmed = _reconcile_completed_payment(run_id, expected_job_id=str(candidate["job_id"]), deadline=deadline)
    except LockNotAvailable:
        return "skipped"
    except (QueryCanceled, PoolTimeout, TimeoutError) as exc:
        if deadline is not None:
            return "skipped"
        logger.warning("[提链] 本地支付状态补齐失败：run_id=%s error_type=%s", run_id, type(exc).__name__)
    except Exception as exc:
        logger.warning("[提链] 本地支付状态补齐失败：run_id=%s error_type=%s", run_id, type(exc).__name__)
    else:
        return "confirmed" if confirmed else "skipped"
    return "failed"


def _sweep_payment_page(result: dict[str, int]) -> None:
    global _reconcile_position
    # No credentials are retained in the per-process cursor. A restart starts a new pass.
    domain = hash((postgres.database_url(), operation_store._schema_name()))
    position = _reconcile_position
    after, high = position[1:] if position and position[0] == domain else (0, 0)
    deadline = time.monotonic() + _RECONCILE_SWEEP_SECONDS
    jobs = operation_store._table("extract_link_provider_jobs")
    try:
        with _reconcile_connection(deadline) as conn, conn.cursor() as cur:
            cur.execute(f"SELECT COALESCE(MAX(run_id),0) AS high FROM {jobs}")
            current_high = int(cur.fetchone()["high"])
            if not high or after >= current_high:
                # Retention can remove the end of the pass between two calls.
                after, high = 0, current_high
            else:
                high = min(high, current_high)
            # Page the primary key before eligibility filters. Otherwise a sparse match
            # can spend every sweep scanning the same long prefix before yielding an ID.
            cur.execute(f"""SELECT run_id FROM {jobs} WHERE run_id>%s AND run_id<=%s
                ORDER BY run_id LIMIT %s""", (after, high, _RECONCILE_PAGE_SIZE))
            run_ids = [int(row["run_id"]) for row in cur.fetchall()]
            if not run_ids:
                _reconcile_position = None
                return
            cur.execute(_payment_candidates_sql() + " AND job.run_id=ANY(%s) ORDER BY run.id", (run_ids,))
            candidates = cur.fetchall()
    except (LockNotAvailable, QueryCanceled, PoolTimeout, TimeoutError) as exc:
        logger.debug("[提链] 本轮本地支付扫描延后：error_type=%s", type(exc).__name__)
        return
    for candidate in candidates:
        now = time.monotonic()
        if now >= deadline:
            return
        attempt_deadline = min(deadline, now + _RECONCILE_ATTEMPT_SECONDS)
        result[_attempt_payment(candidate, deadline=attempt_deadline)] += 1
        _reconcile_position = (domain, int(candidate["id"]), high)
    # All candidates in this page were attempted, including busy or ineligible ones.
    # Returning to the head at the original upper bound revisits them under continuous arrivals.
    _reconcile_position = (domain, run_ids[-1], high) if run_ids[-1] < high else None


def reconcile_completed_payments(*, account_id: int | None = None) -> dict[str, int]:
    """用已保存的原单及后续 Plus 查询补齐支付状态，不发起网络请求或重跑。"""
    if account_id is not None and (isinstance(account_id, bool) or not isinstance(account_id, int) or account_id < 1):
        raise ValueError("account_id 参数无效")
    operation_store.init()
    result = {"confirmed": 0, "skipped": 0, "failed": 0}
    if account_id is not None:
        with operation_store._connect() as conn, conn.cursor() as cur:
            cur.execute("SET LOCAL lock_timeout='100ms'")
            cur.execute(_payment_candidates_sql() + " AND task.account_id=%s ORDER BY run.id", (account_id,))
            candidates = cur.fetchall()
        for candidate in candidates:
            result[_attempt_payment(candidate)] += 1
    elif _reconcile_sweep_lock.acquire(blocking=False):
        try:
            _sweep_payment_page(result)
        finally:
            _reconcile_sweep_lock.release()
    return result


def _workbench_timestamp_sql(value_sql: str) -> str:
    # 无时区时间沿用账号快照的进程本地语义，与 Python 的兼容时间解析一致。
    offset = datetime.now().astimezone().utcoffset()
    offset_seconds = int(offset.total_seconds()) if offset is not None else 0
    # PostgreSQL 16 的输入校验会拒绝非法日期，避免合法外形的坏快照使分页报错。
    return f"""CASE WHEN {value_sql} ~ '{_WORKBENCH_TIMESTAMP_PATTERN}'
        AND pg_input_is_valid({value_sql}, 'timestamp with time zone')
        THEN CASE WHEN {value_sql} ~ '(Z|[+-][0-9]{{2}}:[0-9]{{2}})$'
            THEN {value_sql}::timestamptz
            ELSE ({value_sql}::timestamp AT TIME ZONE INTERVAL '{offset_seconds} seconds') END
        ELSE NULL END"""


def _workbench_projection_sql(
    clauses: list[str], *, public_status: bool = False, materialized: bool = False,
    include_payment_processing: bool = True, include_provider_metrics: bool = False,
) -> str:
    """仅归一化筛选所需标量，不载入账号凭据、付款内容和历史 Run。"""
    accounts = record_store._qualified(record_store.ACCOUNTS)
    # 账号 JSON 可能存放在 TOAST 中；仅对已出链已付款且尚未 confirmed 的少数任务回查账号套餐时间，
    # 避免每次工作台汇总、分页或分析对全量 registered_accounts 做 Hash Join 与 TOAST 解压。
    def _account_plan_checked_sql(alias: str) -> str:
        return (
            f"CASE WHEN LOWER({alias}.plan_check_status)='success' "
            f"AND BTRIM(LOWER(COALESCE(NULLIF({alias}.current_plan_type, ''), {alias}.plan_type, ''))) IN ('plus','pro') "
            f"THEN COALESCE(NULLIF(BTRIM({alias}.data->>'plan_checked_at'), ''), "
            f"NULLIF(BTRIM({alias}.plan_last_success_at), '')) END"
        )

    by_id_checked_sql = _account_plan_checked_sql("by_id")
    by_email_checked_sql = _account_plan_checked_sql("by_email")
    raw_checked_expr = f"COALESCE({by_id_checked_sql}, {by_email_checked_sql})"
    checked_at_sql = _workbench_timestamp_sql("candidate_checked.raw_plan_checked_at")
    payment_anchor_sql = _workbench_timestamp_sql("candidate_checked.raw_payment_submitted_at")
    mode_sql = "COALESCE(NULLIF(t.task_mode, ''), 'extract_only')"
    paid_mode_sql = f"{mode_sql} IN ('auto_payment', 'manual_payment')"
    provider_id_sql = "COALESCE(NULLIF(t.task_provider_id, ''), NULLIF(job.provider_id, ''), 'legacy')"
    task_status = "LOWER(COALESCE(NULLIF(r.status, ''), NULLIF(t.status, ''), 'queued'))"
    task_status_sql = (
        public_result_status_sql(
            task_status, "r.result_summary",
            requested_status_expression="NULLIF(r.run_requested_status, '')",
        )
        if public_status else
        f"CASE WHEN {task_status}='attention_required' THEN 'request_unknown' ELSE {task_status} END"
    )
    active_statuses = "'queued','running','waiting','cancelling','settling','stopping'"
    extraction_failure_sql = (f"WHEN extraction IN ('unknown','pending','') AND task_status NOT IN ({active_statuses},'cancelled','stopped','paused') THEN 'failed' "
                              f"WHEN extraction='unknown' AND task_status IN ({active_statuses}) THEN 'pending' "
                              if public_status else "")
    payment_unknown_sql = (f"CASE WHEN task_status IN ({active_statuses}) THEN 'pending_payment' ELSE 'failed' END"
                           if public_status else "'request_unknown'")
    payment_unknown_condition = "payment IN ('unknown','request_unknown')" if public_status else "payment='unknown'"
    raw_payment_sql = "LOWER(COALESCE(NULLIF(job.job_public_payment_state, ''), NULLIF(r.run_extract_payment_status, ''), 'not_started'))"
    payment_sql = f"CASE WHEN {mode_sql}='extract_only' THEN 'not_started' ELSE {raw_payment_sql} END"
    payment_processing_exclusions = "'unknown','not_started','failed','succeeded','success','paid'" + (
        ",'request_unknown'" if public_status else ""
    )
    payment_processing_sql = "FALSE"
    if include_payment_processing:
        # 仅自动付款且可能处于扫码阶段的任务才读取付款进度摘要。
        progress = _workbench_payment_processing_sql("job.public_state->'summary'")
        payment_processing_sql = (
            f"CASE WHEN {mode_sql}='auto_payment' AND {raw_payment_sql} NOT IN ({payment_processing_exclusions}) "
            f"THEN {progress} ELSE FALSE END"
        )
    provider_raw_columns = ""
    provider_projected_columns = ""
    if include_provider_metrics:
        provider_raw_columns = """,
            t.task_provider_id AS raw_task_provider_id,
            LOWER(COALESCE(r.status, t.status, 'queued')) AS raw_active_status,
            LOWER(COALESCE(r.status, t.status, '')) AS raw_outcome_status,
            CASE WHEN LOWER(COALESCE(r.status, ''))='success'
                AND r.completed_at IS NOT NULL AND r.started_at IS NOT NULL
                THEN EXTRACT(EPOCH FROM (r.completed_at - r.started_at)) END AS raw_success_seconds"""
        provider_projected_columns = (
            ", n.raw_task_provider_id, n.raw_active_status, n.raw_outcome_status, n.raw_success_seconds"
        )
    # 账号关联与套餐时间正则解析推迟到 normalized 之后，仅对少数待确认 Plus 的已出链已付款任务执行；
    # 主链路仅读取生成列，让 operation_tasks / operation_runs / extract_link_provider_jobs 均可走覆盖索引扫描。
    return f"""filtered_tasks AS MATERIALIZED (
        SELECT t.id, t.batch_id, t.account_id, t.email_snapshot, t.last_run_id, t.created_at, t.status,
            t.task_extract_provider_id AS task_provider_id,
            t.task_extract_mode AS task_mode,
            t.task_extract_payment_source AS task_payment_source
        FROM {operation_store._table('operation_tasks')} t WHERE {' AND '.join(clauses)}
    ), raw AS (
        SELECT t.id AS task_id, t.batch_id, t.account_id, t.email_snapshot, t.created_at AS task_created_at,
            t.task_payment_source,
            CASE WHEN {paid_mode_sql} AND t.task_payment_source='xxsyun'
                THEN job.job_payment_submitted_at END AS raw_payment_submitted_at,
            COALESCE(r.created_at, t.created_at) AS sort_created_at,
            {task_status_sql} AS task_status,
            {provider_id_sql} AS provider_id,
            {mode_sql} AS mode,
            COALESCE(job.provider_id IN ('huanguang', 'legacy')
                AND job.job_local_reconcile_halted, FALSE) AS local_reconcile_halted,
            CASE WHEN job.provider_id='huanguang' AND job.job_extraction_ever_succeeded
                THEN 'succeeded' ELSE LOWER(COALESCE(NULLIF(job.job_public_extraction_state, ''),
                    NULLIF(r.run_extract_extraction_status, ''), '')) END AS extraction,
            {payment_sql} AS payment,
            {payment_processing_sql} AS payment_processing,
            LOWER(COALESCE(NULLIF(job.job_public_plus_status, ''), NULLIF(r.run_extract_plus_status, ''), 'unknown')) AS plus,
            CASE WHEN {provider_id_sql}='legacy' AND NULLIF(job.job_public_extraction_state, '') IS NULL
                THEN COALESCE(r.run_extract_legacy_succeeded, FALSE)
                ELSE FALSE END AS legacy_succeeded{provider_raw_columns}
        FROM filtered_tasks t
        LEFT JOIN {operation_store._table('operation_runs')} r ON r.id=t.last_run_id
        LEFT JOIN {operation_store._table('extract_link_provider_jobs')} job ON job.run_id=r.id
    ), normalized AS MATERIALIZED (
        SELECT *, CASE
            WHEN extraction IN ('succeeded','success') THEN 'success'
            WHEN extraction='' AND provider_id='legacy' AND task_status='success' AND legacy_succeeded THEN 'success'
            {extraction_failure_sql}
            WHEN extraction IN ('queued','running','failed','pending','unknown','not_started') THEN extraction
            WHEN extraction='' AND provider_id='legacy' AND task_status IN ('failed','request_unknown','cancelled','stopped') THEN 'failed'
            WHEN extraction='' THEN 'pending' ELSE 'unknown' END AS extraction_status,
            CASE WHEN mode='extract_only' THEN 'unpaid'
                WHEN payment IN ('succeeded','success','paid') THEN 'paid'
                WHEN payment='not_started' THEN 'unpaid' WHEN payment='failed' THEN 'failed'
                WHEN {payment_unknown_condition} THEN {payment_unknown_sql} ELSE 'pending_payment' END AS payment_status
        FROM raw
    ), plus_candidates AS MATERIALIZED (
        SELECT task_id, account_id, email_snapshot, task_created_at, task_payment_source, raw_payment_submitted_at
        FROM normalized
        WHERE mode IN ('auto_payment','manual_payment')
            AND extraction_status='success'
            AND payment_status='paid'
            AND plus <> 'confirmed'
    ), missing_account_emails AS MATERIALIZED (
        SELECT DISTINCT LOWER(BTRIM(c.email_snapshot)) AS email_key
        FROM plus_candidates c WHERE BTRIM(c.email_snapshot) <> ''
            AND NOT EXISTS (SELECT 1 FROM {accounts} known WHERE known.id=c.account_id)
    ), account_emails AS (
        SELECT LOWER(fallback_account.email) AS email_key, MIN(fallback_account.id) AS account_id
        FROM {accounts} fallback_account
        WHERE EXISTS (SELECT 1 FROM missing_account_emails)
            AND LOWER(fallback_account.email) IN (SELECT email_key FROM missing_account_emails)
        GROUP BY LOWER(fallback_account.email)
    ), confirmed_plus_tasks AS MATERIALIZED (
        SELECT candidate_checked.task_id
        FROM (
            SELECT c.task_id, c.task_created_at, c.task_payment_source, c.raw_payment_submitted_at,
                {raw_checked_expr} AS raw_plan_checked_at
            FROM plus_candidates c
            LEFT JOIN {accounts} by_id ON by_id.id=c.account_id
            LEFT JOIN account_emails email_match ON by_id.id IS NULL AND BTRIM(c.email_snapshot) <> ''
                AND email_match.email_key=LOWER(BTRIM(c.email_snapshot))
            LEFT JOIN {accounts} by_email ON by_email.id=email_match.account_id
        ) candidate_checked
        WHERE candidate_checked.raw_plan_checked_at IS NOT NULL
            AND ({checked_at_sql}) > (
                CASE WHEN candidate_checked.task_payment_source='xxsyun'
                    THEN {payment_anchor_sql} ELSE candidate_checked.task_created_at END
            )
    ), projected AS {"MATERIALIZED " if materialized else ""}(
        SELECT n.task_id, n.batch_id, n.task_created_at, n.sort_created_at, n.task_status, n.provider_id, n.mode,
            n.local_reconcile_halted, n.extraction_status, n.payment_status, n.payment_processing,
            CASE WHEN cp.task_id IS NOT NULL THEN 'confirmed' ELSE n.plus END AS plus_status{provider_projected_columns}
        FROM normalized n
        LEFT JOIN confirmed_plus_tasks cp ON cp.task_id=n.task_id
    )"""


def workbench_summary(*, public_status: bool = False) -> dict:
    """北京时间今日创建的未删除任务按最新 Run 统计产出，积压统计全部日期。"""
    operation_store.init()
    clauses, params = _workbench_where()
    # 汇总卡片与分平台指标共享同一次投影扫描，避免重复全表扫描 operation_tasks 与 operation_runs。
    projection = _workbench_projection_sql(
        clauses, public_status=public_status, materialized=True,
        include_payment_processing=False, include_provider_metrics=True,
    )
    status_conditions = workbench_status_conditions(public_status=public_status)
    # 公开映射下未确认状态只会归入 partial_success 或 failed，二者均计入今日失败，无需读取 result_summary。
    provider_failure_status = (
        public_result_status_sql("raw_outcome_status", requested_status_expression="NULL")
        if public_status else "raw_outcome_status"
    )
    today_sql = "date_trunc('day', now() AT TIME ZONE 'Asia/Shanghai') AT TIME ZONE 'Asia/Shanghai'"
    with operation_store._connect() as conn, conn.cursor() as cur:
        # 交互聚合的 JIT 编译成本高于执行收益；仅作用于本次只读事务。
        cur.execute("SET LOCAL jit = off")
        cur.execute(
            f"""WITH {projection}, summary_totals AS (
                    SELECT
                        COUNT(*) FILTER (WHERE task_created_at >= {today_sql}
                            AND task_created_at < {today_sql} + INTERVAL '1 day'
                            AND extraction_status='success') AS today_extracted,
                        COUNT(*) FILTER (WHERE task_created_at >= {today_sql}
                            AND task_created_at < {today_sql} + INTERVAL '1 day'
                            AND plus_status='confirmed') AS today_plus_confirmed,
                        COUNT(*) FILTER (WHERE {status_conditions["awaiting_payment"]}) AS awaiting_payment,
                        COUNT(*) FILTER (WHERE {status_conditions["needs_review"]}) AS needs_review,
                        COUNT(*) FILTER (WHERE {status_conditions["processing"]}) AS processing,
                        COUNT(*) AS all_tasks
                    FROM projected
                ), provider_totals AS (
                    SELECT COALESCE(NULLIF(raw_task_provider_id, ''), 'legacy') AS provider_id,
                        COUNT(*) FILTER (WHERE raw_active_status
                            IN ('queued','running','waiting','cancelling','settling','stopping')) AS active_now,
                        COUNT(*) FILTER (WHERE raw_active_status='queued') AS queued_now,
                        COUNT(*) FILTER (WHERE raw_outcome_status='success'
                            AND COALESCE(task_created_at, now()) >= {today_sql}) AS today_success,
                        COUNT(*) FILTER (WHERE COALESCE(task_created_at, now()) >= {today_sql}
                            AND ({provider_failure_status})
                                IN ('failed','attention_required','partial_success')) AS today_failed,
                        AVG(raw_success_seconds) FILTER (WHERE raw_success_seconds IS NOT NULL
                            AND COALESCE(task_created_at, now()) >= {today_sql}) AS avg_seconds
                    FROM projected
                    GROUP BY 1 ORDER BY 1
                )
                SELECT 'totals' AS kind, to_jsonb(summary_totals) AS data FROM summary_totals
                UNION ALL
                SELECT 'provider' AS kind, to_jsonb(provider_totals) AS data FROM provider_totals""",
            tuple(params),
        )
        totals: dict[str, Any] = {}
        providers = []
        for raw_row in cur.fetchall():
            entry = dict(raw_row) if isinstance(raw_row, dict) else {"kind": raw_row[0], "data": raw_row[1]}
            payload = entry.get("data") if isinstance(entry.get("data"), dict) else {}
            if entry.get("kind") == "totals":
                totals = payload
            else:
                success = int(payload.get("today_success") or 0)
                failed = int(payload.get("today_failed") or 0)
                providers.append({
                    "provider_id": str(payload.get("provider_id") or "legacy"),
                    "active_now": int(payload.get("active_now") or 0),
                    "queued_now": int(payload.get("queued_now") or 0),
                    "today_success": success,
                    "today_failed": failed,
                    "success_rate": round(success / (success + failed), 4) if success + failed else None,
                    "avg_seconds": int(round(float(payload["avg_seconds"]))) if payload.get("avg_seconds") is not None else None,
                })
    return {
        "today_extracted": int(totals.get("today_extracted") or 0),
        "today_plus_confirmed": int(totals.get("today_plus_confirmed") or 0),
        "awaiting_payment": int(totals.get("awaiting_payment") or 0),
        "needs_review": int(totals.get("needs_review") or 0),
        "processing": int(totals.get("processing") or 0),
        "all": int(totals.get("all_tasks") or 0),
        "providers": providers,
    }


def list_workbench_page(
    *, provider_id: str | None = None, mode: str | None = None, query: str = "",
    status: str = "", page: int = 1, page_size: int = 20, batch_id: int | None = None,
    public_status: bool = False,
) -> dict:
    """数据库内统计、筛选和分页，仅返回当前页的公开任务明细。"""
    operation_store.init()
    page = max(1, int(page or 1))
    page_size = max(1, min(100, int(page_size or 20)))
    clauses, params = _workbench_where(provider_id=provider_id, mode=mode, query=query, batch_id=batch_id)
    projection = _workbench_projection_sql(clauses, public_status=public_status, materialized=True)
    status_conditions = workbench_status_conditions(public_status=public_status)
    predicate = status_conditions.get(status, "FALSE") if status else "TRUE"
    count_columns = [f"COUNT(*) FILTER (WHERE {condition}) AS {name}" for name, condition in status_conditions.items()]
    counts_sql = f"""SELECT COUNT(*) AS all, {', '.join(count_columns)},
        COUNT(*) FILTER (WHERE {predicate}) AS total FROM projected"""
    page_sql = f"""SELECT {_workbench_columns()} {_workbench_joins()}
        JOIN selected ON selected.task_id=t.id"""
    page_params = (page_size, (page - 1) * page_size)
    with operation_store._connect() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL jit = off")
        if status:
            # 分面计数与状态筛选共用同一份投影；空页仍保留计数。
            cur.execute(
                f"""WITH {projection}, totals AS ({counts_sql}), selected AS (
                    SELECT task_id FROM projected WHERE {predicate}
                    ORDER BY sort_created_at DESC, task_id DESC LIMIT %s OFFSET %s
                ), page_rows AS ({page_sql})
                SELECT page_rows.*, to_jsonb(totals) AS workbench_counts
                FROM totals LEFT JOIN page_rows ON TRUE
                ORDER BY COALESCE(run_created_at, task_created_at) DESC, task_id DESC""",
                (*params, *page_params),
            )
            rows = cur.fetchall()
            totals = rows[0]["workbench_counts"]
            for row in rows:
                row.pop("workbench_counts")
            items = _workbench_rows(row for row in rows if row["task_id"] is not None)
        else:
            cur.execute(f"WITH {projection} {counts_sql}", tuple(params))
            totals = dict(cur.fetchone() or {})
            # 无状态筛选时直接按任务与最新 Run 排序取当前页。
            cur.execute(
                f"""WITH selected AS (
                    SELECT t.id AS task_id FROM {operation_store._table('operation_tasks')} t
                    LEFT JOIN {operation_store._table('operation_runs')} r ON r.id=t.last_run_id
                    WHERE {' AND '.join(clauses)}
                    ORDER BY COALESCE(r.created_at, t.created_at) DESC, t.id DESC LIMIT %s OFFSET %s
                ) {page_sql} ORDER BY COALESCE(r.created_at, t.created_at) DESC, t.id DESC""",
                (*params, *page_params),
            )
            items = _workbench_rows(cur.fetchall())
    return {"items": items, "total": int(totals.pop("total", 0) or 0), "page": page, "page_size": page_size,
            "counts": {key: int(value or 0) for key, value in totals.items()}}


def get_workbench_detail_rows(task_id: int) -> dict | None:
    """精确读取提链任务、批量历史 Run，以及最近 200 条事件。"""
    operation_store.init()
    clauses, _ = _workbench_where()
    with operation_store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT {_workbench_columns()} {_workbench_joins()} WHERE {' AND '.join(clauses)} AND t.id=%s",
            (int(task_id),),
        )
        row = cur.fetchone()
        if row is None:
            return None
        item = _workbench_rows([row])[0]
        cur.execute(
            f"""SELECT r.id AS run_id, r.run_no, r.status, r.source_system,
                COALESCE(NULLIF(job.provider_id, ''), NULLIF(r.data->>'provider_id', ''),
                    NULLIF(t.data->>'provider_id', ''), 'legacy') AS provider_id,
                COALESCE(NULLIF(r.data->>'mode', ''), NULLIF(t.data->>'mode', ''), 'extract_only') AS mode,
                COALESCE(NULLIF(job.public_state->>'extraction_state', ''), 'unknown') AS extraction_status,
                COALESCE(NULLIF(job.public_state->>'payment_state', ''), 'not_started') AS payment_status,
                r.result_summary, job.public_state, r.created_at, r.completed_at, r.error_message,
                {operation_store._compatibility_run_projection_sql(run_alias='r')}
                FROM {operation_store._table('operation_runs')} r
                JOIN {operation_store._table('operation_tasks')} t ON t.id=r.task_id
                {operation_store._compatibility_run_joins_sql(run_alias='r')}
                LEFT JOIN {operation_store._table('extract_link_provider_jobs')} job ON job.run_id=r.id
                WHERE r.task_id=%s ORDER BY r.run_no, r.id""",
            (int(task_id),),
        )
        history = [operation_store._normalize_compatibility_run(operation_store._row(dict(row)) or {})
                   for row in cur.fetchall()]
        cur.execute(
            f"""SELECT e.*, r.run_no FROM {operation_store._table('operation_events')} e
                LEFT JOIN {operation_store._table('operation_runs')} r ON r.id=e.run_id
                WHERE e.task_id=%s ORDER BY e.created_at DESC, e.id DESC LIMIT 200""",
            (int(task_id),),
        )
        events = [operation_store._normalize_compatibility_event(operation_store._read_event(dict(row)))
                  for row in reversed(cur.fetchall())]
    return {"item": item, "history": history, "events": events}


def update_provider_job_state(run_id: int, public_state: Mapping[str, Any]) -> bool:
    """更新受控公开状态；保留 Huanguang 等 Provider 的私有恢复字段。"""
    operation_store.init()
    run_value = int(run_id)
    incoming = _public_state(public_state)
    with operation_store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT public_state
            FROM {operation_store._table('extract_link_provider_jobs')}
            WHERE run_id=%s
            FOR UPDATE
            """,
            (run_value,),
        )
        row = cur.fetchone()
        if row is None:
            return False
        merged = _json_object(row["public_state"], field_name="public_state")
        artifact = {**safe_payment_artifact(merged.get("payment_artifact")), **incoming.get("payment_artifact", {})}
        merged.update(incoming)
        if artifact:
            merged["payment_artifact"] = artifact
        cur.execute(
            f"""
            UPDATE {operation_store._table('extract_link_provider_jobs')}
            SET extraction_state=%s, payment_state=%s, public_state=%s::jsonb, updated_at=now()
            WHERE run_id=%s
            """,
            (
                str(merged.get("extraction_state") or "unknown")[:80],
                str(merged.get("payment_state") or "not_started")[:80],
                _dump(merged),
                run_value,
            ),
        )
        return cur.rowcount == 1
