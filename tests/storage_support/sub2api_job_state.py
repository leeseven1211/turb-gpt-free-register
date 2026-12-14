"""Sub2API 作业的固定测试状态准备，不接收表、SQL 或会话。"""

from psycopg.types.json import Jsonb
from core.storage import postgres, records, sub2api
from tests.storage_support.isolation import require_isolated

_FIELDS = frozenset(
    {
        "status",
        "stage",
        "run_id",
        "task_id",
        "credential_scope",
        "remote_account_id",
        "dispatch_requested",
        "error_code",
        "error",
        "generation",
        "next_attempt_at",
        "updated_at",
        "attempt_count",
        "credential_id",
        "email",
        "trigger",
        "last_error",
        "lease_token",
        "lease_expires_at",
    }
)


def set_job_fields(job_id, changes, *, encode_json=False):
    require_isolated()
    if not changes.keys() <= _FIELDS:
        raise ValueError("测试作业字段不在固定状态集合内")
    assignments = ", ".join(f"{key}=%s" for key in changes)
    values = [
        Jsonb(value) if encode_json and isinstance(value, dict) else value
        for value in changes.values()
    ]
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {sub2api._table()} SET {assignments} WHERE id=%s", (*values, job_id))


def clear_legacy_backend_identity(credential_id):
    require_isolated()
    return records.patch_row(
        records.CODEX_CREDENTIALS, credential_id, {}, remove_data_keys=("sub2api_backend_identity",)
    )


def restore_manual_target(credential_id, backend, generation, target):
    require_isolated()
    with records.transaction() as conn:
        return sub2api.restore_manual_association(
            conn,
            credential_id=credential_id,
            backend=backend,
            generation=generation,
            remote_account_id=target,
        )


def confirm_while_job_locked(job_id, arguments):
    require_isolated()
    with postgres.connect() as blocker, blocker.cursor() as blocked:
        blocked.execute(
            f"SELECT 1 FROM {postgres.qualified('sub2api_sync_jobs')} WHERE id=%s FOR UPDATE",
            (job_id,),
        )
        return sub2api.confirm_sync(**arguments)


def fixed_admission(backend):
    require_isolated()
    return sub2api.enqueue_due(
        backend, lambda row, conn: {"accepted": True, "task_id": 78, "run_id": 79}
    )


def begin_fixed_run(job_id, generation):
    require_isolated()
    return sub2api.begin(job_id, generation=generation, run_id=79)


def enqueue_without_admission(backend, failure_message):
    require_isolated()

    def reject_admission(row, conn):
        raise AssertionError(failure_message)

    return sub2api.enqueue_due(backend, reject_admission)
