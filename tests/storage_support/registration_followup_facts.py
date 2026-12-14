"""注册后处理的固定快照和事务故障场景。"""

from contextlib import contextmanager

from core.storage import records
from core.storage.operations import store
from core.storage.operations.bulk_retry_tasks import lock_retry_parents_many
from core.storage.registration import retry_followups as api
from tests.storage_support.isolation import require_isolated


def tasks():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_tasks')} ORDER BY id")
        return [dict(row) for row in cur.fetchall()]


def runs():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_runs')} ORDER BY id")
        return [dict(row) for row in cur.fetchall()]


def events():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_events')} ORDER BY id")
        return [dict(row) for row in cur.fetchall()]


def snapshot():
    return {"operation_tasks": tasks(), "operation_runs": runs(), "operation_events": events()}


def registration_sources(source_ids):
    require_isolated()
    return records.list_rows(records.JOBS, where="id=ANY(%s)", params=(source_ids,), order_by="id")


def all_registration_jobs():
    require_isolated()
    return records.list_rows(records.JOBS)


def accounts():
    require_isolated()
    return records.list_rows(records.ACCOUNTS)


@contextmanager
def admitted_in_caller_transaction(spec):
    require_isolated()
    with store._connect() as conn:
        reply = api.admit([spec], conn=conn)[spec.source["id"]]
        yield reply["accepted"]


def prepare_without_locked_parent(spec):
    require_isolated()
    from psycopg.errors import SerializationFailure

    failure = None
    with store._connect() as conn:
        try:
            api.prepare_followups(conn, [spec], locked_parent_contexts={})
        except SerializationFailure as error:
            failure = error
    return failure


def prepare_after_parent_generation_changed(spec):
    require_isolated()
    with store._connect() as conn:
        contexts = api.resolve_followup_context_task_ids(conn, [spec])
        parents = lock_retry_parents_many(conn, [], additional_parent_task_ids=contexts)
        with conn.cursor() as cur:
            cur.execute(f"UPDATE {store._table('operation_tasks')} SET last_run_id=NULL WHERE id=ANY(%s)", (contexts,))
        try:
            return api.prepare_followups(conn, [spec], locked_parent_contexts=parents)
        finally:
            conn.rollback()


def commit_with_second_event_chunk_failure(specs, event_inserts):
    require_isolated()
    from tests.storage_support import (
        registration_retry_followups_store_registrationretryfollowupsstoretests_cases3_observer9 as observer,
    )

    failure = None
    with store._connect() as conn:
        prepared = api.prepare_followups(conn, specs)
        records.patch_row(records.ACCOUNTS, 1, {"note": "caller survives"}, conn=conn)
        with observer.observe_fail_second_event_chunk(event_inserts):
            try:
                api.commit_followups(conn, prepared, winner_source_ids=[spec.source["id"] for spec in specs])
            except RuntimeError as error:
                failure = error
    return failure
