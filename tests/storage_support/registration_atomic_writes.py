"""隔离库中核对注册许可、Job 与来源待办的精确写入边界。"""
from contextlib import contextmanager
from threading import get_ident

from core.storage import postgres
from core.storage.operations import admission_work, permits
from core.storage.registration import admission
from tests.storage_support.account_statement_capture import observe_statements
from tests.storage_support.isolation import require_isolated


def initialize():
    require_isolated()
    admission.initialize()
    permits.ensure_tables()


def admit(job_id, *, owner="first", with_scopes=True, batch_key="registration:sample"):
    require_isolated()
    scopes = [{"kind": "global", "key": "deployment", "limit": 1}] if with_scopes else []
    return admission_work.try_admit(
        execution_key=f"registration_job:{job_id}", execution_id=owner, task_type="registration_proto2",
        run_id=None, batch_key=batch_key, owner=permits.current_owner(), metadata={},
        policy=lambda work: (scopes, 9, []),
        claim=lambda work, generation: work.claim_registration(job_id, execution_id=generation),
    )


def release(result):
    require_isolated()
    return permits.release(result["permit_id"], result["execution_id"])


def cursor_snapshot():
    require_isolated()
    with postgres.connect() as conn:
        return conn.execute(
            f"SELECT task_type, batches, xmin::text FROM {postgres.qualified('operation_execution_dispatch_cursor')} "
            "WHERE id=1"
        ).fetchone()


def reset_cursor():
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"DELETE FROM {postgres.qualified('operation_execution_dispatch_cursor')} WHERE id=1")


@contextmanager
def capture_writes(*, reject_permit=False):
    require_isolated()
    observed = []
    owner = get_ident()

    def note(statement):
        if get_ident() != owner:
            return
        text = statement.strip()
        if text.startswith("INSERT INTO") and "operation_execution_permits" in text and reject_permit:
            raise RuntimeError("注入许可写入中断")
        if text.startswith("INSERT INTO") and "registration_projection_pending" in text:
            observed.append("待办")
        if "registration_jobs" in text:
            if text.startswith("SELECT"):
                observed.append("锁读" if "FOR UPDATE" in text else "读")
            elif text.startswith("UPDATE"):
                observed.append("领取" if "RETURNING" in text else "写")

    with observe_statements(note):
        yield observed
