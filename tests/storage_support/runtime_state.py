"""运行期场景的数据库准备与独立断言。"""
from core.storage import postgres, runtime_workers
from tests.storage_support.isolation import require_isolated


def scheduler_payload():
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"SELECT payload FROM {postgres.qualified('app_collections')} WHERE name = %s",
            ("scheduler_state",),
        )
        row = cursor.fetchone()
        return row[0] if row else {}


def seed_scheduler_payload(payload):
    require_isolated()
    postgres.save_collection("scheduler_state", payload)


def begin_retention_generation():
    require_isolated()
    with postgres.connect() as connection:
        runtime_workers.ensure_tables(connection)
        return runtime_workers.begin_generation("retention-test", "nonce", {
            "host": "test-host", "pid": 42, "process_start": "test-start",
            "release": "test-release", "mode": "worker",
        }, conn=connection)


def expire_worker_heartbeats():
    require_isolated()
    with postgres.connect() as connection:
        connection.execute(f"UPDATE {postgres.qualified('runtime_workers')} "
                           "SET heartbeat_at=clock_timestamp()-interval '30 seconds'")


def assign_registration_attempt_accounts(assignments):
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        for attempt_id, account_id in assignments:
            cursor.execute(
                f"UPDATE {postgres.qualified('registration_attempts')} SET account_id=%s WHERE id=%s",
                (account_id, int(attempt_id)),
            )


def registration_job_count():
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"SELECT COUNT(*) FROM {postgres.qualified('registration_jobs')}")
        return cursor.fetchone()[0]
