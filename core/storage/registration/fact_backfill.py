"""历史注册作业的兼容回填与迁移核对。"""

from __future__ import annotations

import uuid
from typing import Any

from core.storage import registration
from core.storage.orm.record_entities import MODELS
from core.storage.registration import orm_facts as orm


def _migrate_legacy_checkpoints(cur) -> int:
    """Normalize old projection defaults and append one deterministic audit event."""
    attempts = registration._table("registration_attempts")
    cur.execute(
        f"""
        WITH candidates AS (
            SELECT id, checkpoint AS old_checkpoint,
                   remote_identity_state AS old_remote_identity_state,
                   remote_account_state AS old_remote_account_state,
                   local_account_state AS old_local_account_state,
                   target_status AS old_target_status
            FROM {attempts}
            WHERE checkpoint IS NULL OR checkpoint='' OR checkpoint NOT IN (
                'created','email_claimed','auth_started','password_request_started',
                'password_confirmed','otp_started','otp_confirmed','account_request_started',
                'account_confirmed','token_obtained','core_persisted','postprocessing',
                'completed','manual_reconcile','failed'
            ) OR remote_identity_state IS NULL OR remote_identity_state='' OR remote_identity_state NOT IN (
                'not_started','request_unknown','confirmed','rejected'
            ) OR remote_account_state IS NULL OR remote_account_state='' OR remote_account_state NOT IN (
                'not_started','request_unknown','confirmed','rejected'
            ) OR local_account_state IS NULL OR local_account_state='' OR local_account_state NOT IN (
                'none','token_obtained','persisted'
            )
        )
        UPDATE {attempts} AS current
        SET checkpoint=CASE
                WHEN candidates.old_checkpoint='registered' THEN 'core_persisted'
                WHEN candidates.old_checkpoint='email_verification_pending' THEN 'account_request_started'
                WHEN candidates.old_checkpoint IS NULL OR candidates.old_checkpoint IN ('','unknown') THEN
                    CASE candidates.old_target_status
                        WHEN 'email_verification_pending' THEN 'account_request_started'
                        WHEN 'account_available' THEN 'core_persisted'
                        ELSE 'created'
                    END
                WHEN candidates.old_checkpoint IN (
                    'created','email_claimed','auth_started','password_request_started',
                    'password_confirmed','otp_started','otp_confirmed','account_request_started',
                    'account_confirmed','token_obtained','core_persisted','postprocessing',
                    'completed','manual_reconcile','failed'
                ) THEN candidates.old_checkpoint
                ELSE 'created'
            END,
            remote_identity_state=CASE
                WHEN candidates.old_checkpoint IN ('registered','email_verification_pending') THEN 'confirmed'
                WHEN candidates.old_remote_identity_state IN ('verified','created','created_unverified') THEN 'confirmed'
                WHEN candidates.old_remote_identity_state IN ('not_started','request_unknown','confirmed','rejected') THEN candidates.old_remote_identity_state
                ELSE CASE WHEN candidates.old_target_status='email_verification_pending' THEN 'confirmed' ELSE 'not_started' END
            END,
            remote_account_state=CASE
                WHEN candidates.old_checkpoint='registered' THEN 'confirmed'
                WHEN candidates.old_checkpoint='email_verification_pending' THEN 'request_unknown'
                WHEN candidates.old_remote_account_state IN ('created','pending_profile') THEN 'confirmed'
                WHEN candidates.old_remote_account_state IN ('not_started','request_unknown','confirmed','rejected') THEN candidates.old_remote_account_state
                ELSE CASE
                    WHEN candidates.old_target_status='email_verification_pending' THEN 'request_unknown'
                    WHEN candidates.old_target_status='account_available' THEN 'confirmed'
                    ELSE 'not_started'
                END
            END,
            local_account_state=CASE
                WHEN candidates.old_checkpoint='registered' THEN 'persisted'
                WHEN candidates.old_checkpoint='email_verification_pending' THEN 'none'
                WHEN candidates.old_local_account_state IN ('saved','checkpoint_saved') THEN
                    CASE WHEN candidates.old_target_status='account_available' THEN 'persisted' ELSE 'none' END
                WHEN candidates.old_local_account_state IN ('none','token_obtained','persisted') THEN candidates.old_local_account_state
                ELSE CASE WHEN candidates.old_target_status='account_available' THEN 'persisted' ELSE 'none' END
            END,
            data=COALESCE(current.data, '{{}}'::jsonb) || jsonb_strip_nulls(jsonb_build_object(
                'legacy_checkpoint', CASE WHEN candidates.old_checkpoint IS NULL OR candidates.old_checkpoint='' OR candidates.old_checkpoint NOT IN (
                    'created','email_claimed','auth_started','password_request_started','password_confirmed',
                    'otp_started','otp_confirmed','account_request_started','account_confirmed','token_obtained',
                    'core_persisted','postprocessing','completed','manual_reconcile','failed'
                ) THEN candidates.old_checkpoint END,
                'legacy_registration_checkpoint', CASE WHEN candidates.old_checkpoint IS NULL OR candidates.old_checkpoint='' OR candidates.old_checkpoint NOT IN (
                    'created','email_claimed','auth_started','password_request_started','password_confirmed',
                    'otp_started','otp_confirmed','account_request_started','account_confirmed','token_obtained',
                    'core_persisted','postprocessing','completed','manual_reconcile','failed'
                ) THEN candidates.old_checkpoint END,
                'legacy_remote_identity_state', CASE WHEN candidates.old_remote_identity_state NOT IN ('not_started','request_unknown','confirmed','rejected') THEN candidates.old_remote_identity_state END,
                'legacy_remote_account_state', CASE WHEN candidates.old_remote_account_state NOT IN ('not_started','request_unknown','confirmed','rejected') THEN candidates.old_remote_account_state END,
                'legacy_local_account_state', CASE WHEN candidates.old_local_account_state NOT IN ('none','token_obtained','persisted') THEN candidates.old_local_account_state END,
                'checkpoint_migration', jsonb_build_object(
                    'from', candidates.old_checkpoint,
                    'to', CASE candidates.old_checkpoint
                        WHEN 'registered' THEN 'core_persisted'
                        WHEN 'email_verification_pending' THEN 'account_request_started'
                        WHEN 'unknown' THEN CASE candidates.old_target_status
                            WHEN 'email_verification_pending' THEN 'account_request_started'
                            WHEN 'account_available' THEN 'core_persisted'
                            ELSE 'created'
                        END
                        ELSE CASE
                            WHEN candidates.old_checkpoint IN (
                                'created','email_claimed','auth_started','password_request_started',
                                'password_confirmed','otp_started','otp_confirmed','account_request_started',
                                'account_confirmed','token_obtained','core_persisted','postprocessing',
                                'completed','manual_reconcile','failed'
                            ) THEN candidates.old_checkpoint
                            ELSE 'created'
                        END
                    END,
                    'migrated_at', now()
                )
            )),
            updated_at=now()
        FROM candidates
        WHERE current.id=candidates.id
        RETURNING current.id, candidates.old_checkpoint, current.checkpoint, current.data
        """
    )
    migrated = cur.fetchall()
    for item in migrated:
        migrated_data = registration._decode(item["data"])
        migrated_data = migrated_data if isinstance(migrated_data, dict) else {}
        old_value = item.get("old_checkpoint")
        if old_value is None:
            old_value = migrated_data.get("legacy_checkpoint", "")
        new_value = str(item["checkpoint"])
        registration._insert_event(
            cur,
            attempt_id=int(item["id"]),
            run_id=None,
            job_id=None,
            checkpoint=new_value,
            event_type="checkpoint_migrated",
            level="INFO",
            message=f"兼容检查点已映射: {old_value} -> {new_value}",
            detail={"legacy_checkpoint": old_value, "mapped_checkpoint": new_value},
            execution_id=None,
            event_uuid=str(uuid.uuid5(uuid.NAMESPACE_URL, f"turb-registration-checkpoint-migration:{item['id']}:{old_value}")),
        )
    return len(migrated)



def _legacy_run_status(value: Any) -> str:
    status = str(value or "failed").strip().lower()
    if status == "pending":
        return "queued"
    if status == "stopping":
        return "interrupted"
    if status in registration.RUN_STATUSES:
        return status
    return "interrupted"



def backfill(*, apply: bool = True) -> dict[str, int | bool]:
    """Backfill one Attempt and one Run per historical registration job, idempotently."""
    if not apply:
        with registration._connect() as conn, conn.cursor() as cur:
            jobs = attempts = 0
            if registration._table_exists(cur, "registration_jobs"):
                table = registration._table("registration_jobs")
                cur.execute(
                    "SELECT 1 FROM pg_attribute WHERE attrelid=%s::regclass "
                    "AND attname='root_job_id' AND NOT attisdropped", (table,),
                )
                root = "COALESCE(root_job_id, id)" if cur.fetchone() else "id"
                cur.execute(f"SELECT count(*) AS jobs, count(DISTINCT {root}) AS attempts FROM {table}")
                counts = cur.fetchone()
                jobs, attempts = counts["jobs"], counts["attempts"]
        return {"jobs": jobs, "attempts": attempts, "runs": jobs,
                "legacy_checkpoint_migrated": 0, "applied": False}
    registration.init()
    migrated_checkpoints = registration._LAST_LEGACY_CHECKPOINT_MIGRATED
    with registration._connect() as conn, conn.cursor() as cur:
        Job = MODELS["registration_jobs"]
        jobs = [registration._row(item) for item in orm.rows(cur, Job, order=(Job.id,))]
    created_attempts = 0
    created_runs = 0
    for job in jobs:
        job_id = int(job["id"])
        before = registration.get_attempt_by_job(job_id)
        attempt = registration.ensure_attempt_for_job(job_id)
        if before is None:
            created_attempts += 1
        runs_before = registration.list_runs(int(attempt["id"]), limit=10000)
        registration.start_run(
            int(attempt["id"]),
            job_id=job_id,
            action_type=str(job.get("job_type") or "registration"),
            execution_id=job.get("execution_id"),
            worker_pid=job.get("worker_pid"),
            initial_status=registration._legacy_run_status(job.get("status")),
            started_at=job.get("started_at"),
            completed_at=job.get("completed_at"),
            error_code="legacy_job_error" if job.get("error_message") else None,
            error_message=job.get("error_message"),
            data={"legacy_job_status": str(job.get("status") or "")},
            historical=True,
        )
        if len(registration.list_runs(int(attempt["id"]), limit=10000)) > len(runs_before):
            created_runs += 1
    return {
        "jobs": len(jobs), "attempts": created_attempts, "runs": created_runs,
        "legacy_checkpoint_migrated": migrated_checkpoints, "applied": True,
    }



def verify() -> dict[str, Any]:
    """Read the installed migration version and verify its persisted facts."""
    with registration._connect() as conn, conn.cursor() as cur:
        if not registration._migration_completed(cur):
            return {"ok": False, "checks": {"schema_version_missing": 1}}
        queries = {
            "registration_jobs": f"SELECT COUNT(*) AS n FROM {registration._table('registration_jobs')}",
            "jobs_without_attempt": f"SELECT COUNT(*) AS n FROM {registration._table('registration_jobs')} WHERE attempt_id IS NULL",
            "orphan_runs": f"SELECT COUNT(*) AS n FROM {registration._table('registration_runs')} r LEFT JOIN {registration._table('registration_attempts')} a ON a.id=r.attempt_id WHERE a.id IS NULL",
            "orphan_events": f"SELECT COUNT(*) AS n FROM {registration._table('registration_events')} e LEFT JOIN {registration._table('registration_attempts')} a ON a.id=e.attempt_id WHERE a.id IS NULL",
            "invalid_checkpoints": f"SELECT COUNT(*) AS n FROM {registration._table('registration_attempts')} WHERE checkpoint NOT IN ({','.join(repr(item) for item in registration.CHECKPOINTS)})",
            "legacy_registered_checkpoints": f"SELECT COUNT(*) AS n FROM {registration._table('registration_attempts')} WHERE checkpoint='registered'",
            "invalid_remote_identity_states": f"SELECT COUNT(*) AS n FROM {registration._table('registration_attempts')} WHERE remote_identity_state NOT IN ({','.join(repr(item) for item in registration.REMOTE_STATES)})",
            "invalid_remote_account_states": f"SELECT COUNT(*) AS n FROM {registration._table('registration_attempts')} WHERE remote_account_state NOT IN ({','.join(repr(item) for item in registration.REMOTE_STATES)})",
            "invalid_local_account_states": f"SELECT COUNT(*) AS n FROM {registration._table('registration_attempts')} WHERE local_account_state NOT IN ({','.join(repr(item) for item in registration.LOCAL_ACCOUNT_STATES)})",
            "duplicate_active_runs": f"SELECT COUNT(*) AS n FROM (SELECT attempt_id FROM {registration._table('registration_runs')} WHERE status IN ('queued','running') GROUP BY attempt_id HAVING COUNT(*)>1) x",
            "terminal_jobs_with_active_run": f"SELECT COUNT(*) AS n FROM {registration._table('registration_jobs')} j JOIN {registration._table('registration_runs')} r ON r.job_id=j.id WHERE LOWER(COALESCE(j.status,'')) IN ('success','partial_success','failed','stopped','cancelled','interrupted','deactivated','unsupported','attention_required') AND r.status IN ('queued','running')",
            "jobs_without_run": f"SELECT COUNT(*) AS n FROM {registration._table('registration_jobs')} j LEFT JOIN {registration._table('registration_runs')} r ON r.job_id=j.id WHERE r.id IS NULL",
        }
        checks: dict[str, int] = {}
        for key, sql in queries.items():
            cur.execute(sql)
            checks[key] = int(cur.fetchone()["n"])
    checks["mapped_jobs"] = checks["registration_jobs"] - checks["jobs_without_run"]
    ok = all(value == 0 for key, value in checks.items() if key not in {"registration_jobs", "mapped_jobs"})
    return {"ok": ok, "checks": checks}
