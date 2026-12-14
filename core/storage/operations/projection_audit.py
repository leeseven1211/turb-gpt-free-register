"""历史来源全量回填与统一任务投影不变量核验。"""

from __future__ import annotations

from typing import Any
from core.storage.orm import closing_job_access as _mapped

from core.storage import postgres as postgres_store, records as record_store
from core.storage.operations import common as _common
from core.storage.operations import projection_orm as orm
from core.storage.registration import orm_facts
from core.storage.orm.record_entities import AccountIdentity, MODELS
from core.storage.orm.legacy_task_entities import LegacyTask, LegacyEvent, LegacyBatch
from core.storage.operations import schema as _schema
from core.storage.operations.projection_account import _upsert_account_batch, _upsert_account_task
from core.storage.operations.projection_batches import _refresh_batches
from core.storage.operations.projection_events import _upsert_account_event
from core.storage.operations.projection_registration_job import _upsert_registration_job


def reconcile_all() -> dict[str, int]:
    """从两套旧表幂等回填统一模型；不会删除旧数据，也不会改账号业务字段。"""
    _schema.init_operation_schema()
    record_store.init()
    with _schema._LOCK, _common._connect() as conn, conn.cursor() as cur:
        accounts = [record_store.merge_row(record_store.ACCOUNTS, row) or {}
                    for row in orm_facts.rows(cur, AccountIdentity, order=(AccountIdentity.id,))]
        accounts_by_id = {int(row["id"]): row for row in accounts if row.get("id") is not None}
        accounts_by_email = {
            str(row.get("email") or "").strip().lower(): row for row in accounts if str(row.get("email") or "").strip()
        }
        Job = MODELS["registration_jobs"]
        jobs = [record_store.merge_row(record_store.JOBS, row) or {} for row in orm_facts.rows(cur, Job, order=(Job.id,))]
        for job in jobs:
            _upsert_registration_job(cur, job, accounts_by_id, accounts_by_email)

        account_batches = orm.rows(cur, LegacyBatch, order=(LegacyBatch.created_at, LegacyBatch.id))
        batch_map = {str(row["id"]): _upsert_account_batch(cur, row) for row in account_batches}
        account_tasks = orm.rows(cur, LegacyTask, order=(LegacyTask.id,))
        task_map = {
            int(row["id"]): _upsert_account_task(cur, row, batch_map, accounts_by_id)
            for row in account_tasks
        }
        account_events = orm.rows(cur, LegacyEvent, order=(LegacyEvent.id,))
        for event in account_events:
            _upsert_account_event(cur, event, task_map)
        _refresh_batches(cur)
        return {
            "registration_jobs": len(jobs),
            "account_action_batches": len(account_batches),
            "account_action_tasks": len(account_tasks),
            "account_action_events": len(account_events),
        }


def verify() -> dict[str, Any]:
    """返回迁移不变量；ok=False 时不得切换生产 UI。"""
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        checks: dict[str, int] = {}
        queries = {
            "legacy_registration_jobs": f"SELECT COUNT(*) FROM {postgres_store.qualified('registration_jobs')}",
            "mapped_registration_runs": f"SELECT COUNT(*) FROM {_common._table('operation_runs')} WHERE source_system='registration_jobs'",
            "legacy_account_tasks": f"SELECT COUNT(*) FROM {_common._table('account_action_tasks')}",
            "mapped_account_runs": f"SELECT COUNT(*) FROM {_common._table('operation_runs')} WHERE source_system='account_action_tasks'",
            "legacy_account_events": f"SELECT COUNT(*) FROM {_common._table('account_action_events')}",
            "mapped_account_events": f"SELECT COUNT(*) FROM {_common._table('operation_events')} WHERE source_system='account_action_events'",
            "orphan_runs": f"SELECT COUNT(*) FROM {_common._table('operation_runs')} r LEFT JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id WHERE t.id IS NULL",
            "orphan_events": f"SELECT COUNT(*) FROM {_common._table('operation_events')} e LEFT JOIN {_common._table('operation_tasks')} t ON t.id=e.task_id WHERE t.id IS NULL",
            "duplicate_active_account_families": f"SELECT COUNT(*) FROM (SELECT account_id, resource_family FROM {_common._table('operation_runs')} WHERE account_id IS NOT NULL AND status IN ('queued','running','cancelling','settling','waiting') GROUP BY account_id, resource_family HAVING COUNT(*) > 1) AS duplicates",
            "terminal_run_leases": f"SELECT COUNT(*) FROM {_common._table('account_operation_leases')} lease JOIN {_common._table('operation_runs')} run ON run.id=lease.run_id WHERE run.status NOT IN ('queued','running','cancelling','settling','waiting')",
            "terminal_acquired_resources": f"SELECT COUNT(*) FROM {_common._table('operation_resources')} resource JOIN {_common._table('operation_runs')} run ON run.id=resource.run_id WHERE run.status NOT IN ('queued','running','cancelling','settling','waiting') AND resource.state='acquired'",
            "projection_queue_invalid_status": f"SELECT COUNT(*) FROM {_common._table('operation_projection_queue')} WHERE status NOT IN ('queued','running','succeeded','failed')",
            "projection_queue_orphans": f"SELECT COUNT(*) FROM {_common._table('operation_projection_queue')} q LEFT JOIN {_common._table('operation_batches')} b ON b.id=q.batch_id WHERE b.id IS NULL",
        }
        for key, sql in queries.items():
            cur.execute(sql)
            checks[key] = int(cur.fetchone()["count"])
        result = _mapped.operation(
            cur,
            _mapped.select(_mapped.func.count().label("count"))
            .select_from(_mapped.Attempt)
            .where(_mapped.Attempt.target_status == "email_verification_pending"),
        )
        checks["pending_email_verification_attempts"] = int(result.fetchone()["count"])
    ok = (
        checks["legacy_registration_jobs"] == checks["mapped_registration_runs"]
        and checks["legacy_account_tasks"] == checks["mapped_account_runs"]
        and checks["legacy_account_events"] == checks["mapped_account_events"]
        and checks["orphan_runs"] == 0
        and checks["orphan_events"] == 0
        and checks["duplicate_active_account_families"] == 0
        and checks["terminal_run_leases"] == 0
        and checks["terminal_acquired_resources"] == 0
        and checks["projection_queue_invalid_status"] == 0
        and checks["projection_queue_orphans"] == 0
    )
    return {"ok": ok, "checks": checks}


def repair_stale_compatibility_projections(*, limit: int, sync_registration_job, sync_account_task, logger) -> int:
    """收口旧任务已结束、统一执行实例仍显示活动的投影。"""
    _schema.init_operation_schema()
    record_store.init()
    with _common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT DISTINCT run.source_system, run.source_id
            FROM {_common._table('operation_runs')} run
            LEFT JOIN {_common._table('account_action_tasks')} account_task
              ON run.source_system='account_action_tasks'
             AND account_task.id::text=run.source_id
            LEFT JOIN {postgres_store.qualified(record_store.JOBS.name)} registration_job
              ON run.source_system='registration_jobs'
             AND registration_job.id::text=run.source_id
            WHERE run.status IN ({_common._ACTIVE_RUN_STATUS_SQL})
              AND (
                    (run.source_system='account_action_tasks'
                     AND account_task.id IS NOT NULL
                     AND account_task.status NOT IN ('queued','running'))
                 OR (run.source_system='registration_jobs'
                     AND registration_job.id IS NOT NULL
                     AND registration_job.status NOT IN ('pending','queued','running','cancelling','settling','stopping'))
              )
            ORDER BY run.source_system, run.source_id
            LIMIT %s
            """,
            (max(1, min(5000, int(limit or 500))),),
        )
        stale = [(str(row["source_system"]), str(row["source_id"])) for row in cur.fetchall()]

    repaired = 0
    for source_system, source_id in stale:
        try:
            if source_system == "account_action_tasks":
                sync_account_task(int(source_id))
            elif source_system == "registration_jobs":
                sync_registration_job(int(source_id))
            else:
                continue
            repaired += 1
        except Exception:
            logger.exception(
                "收口兼容任务投影失败：source_system=%s source_id=%s",
                source_system,
                source_id,
            )
    return repaired
