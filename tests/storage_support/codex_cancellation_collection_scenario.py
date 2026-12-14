"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage.operations import cancellation, common
from tests.storage_support.isolation import require_isolated


def mixed_queued_and_active_preserves_remote_evidence_and_flags_existing_leases_database_12():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT cancel_requested_at,lease_token FROM {common._table('account_operation_leases')}"
        )
        lease = cur.fetchone()
        observed_1 = lease['cancel_requested_at']
        observed_2 = lease['lease_token']
        cur.execute(
            f"SELECT run_id,detail FROM {common._table('operation_events')} "
            "WHERE event_type='run.cancel_requested' ORDER BY run_id"
        )
        events = cur.fetchall()
    return events, observed_1, observed_2


def status_changes_and_late_runs_are_skipped_without_new_cancel_events_database_9():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT count(*) AS n FROM {common._table('operation_events')} "
            "WHERE event_type='run.cancel_requested'"
        )
        observed_1 = cur.fetchone()['n']
    return observed_1


def shared_cancel_preserves_per_run_reasons_and_terminal_idempotence_database_6():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT message FROM {common._table('operation_events')} "
            "WHERE event_type='run.cancel_requested' ORDER BY run_id"
        )
        observed_1 = [row['message'] for row in cur.fetchall()]
    return observed_1


def shared_cancel_uses_native_event_source_for_empty_historical_source_database_2(run):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET source_system='' WHERE id=%s",
            (run["run_id"],),
        )
        cancellation.cancel_runs_many(
            conn,
            [
                {"id": run["run_id"], "expected_status": "queued", "reason": "fixture"},
            ],
        )
        cur.execute(
            f"SELECT source_system FROM {common._table('operation_events')} "
            "WHERE event_type='run.cancel_requested'"
        )
        observed_1 = cur.fetchone()['source_system']
    return observed_1
