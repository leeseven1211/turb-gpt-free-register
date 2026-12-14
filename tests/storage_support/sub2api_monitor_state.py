"""Sub2API 巡检固定事务准备、快照变化与账号行锁。"""

from contextlib import contextmanager
from core.storage import records, sub2api, sub2api_monitor
from core.storage.operations import store as operations
from tests.storage_support.isolation import require_isolated


@contextmanager
def hold_account(account_id):
    require_isolated()
    with records.transaction() as conn:
        records.get_row(records.ACCOUNTS, account_id, conn=conn, for_update=True)
        yield


def queue_sync_intents(backend, intents):
    require_isolated()
    with records.transaction() as conn:
        return sub2api_monitor.queue_sync_many(conn, backend, intents)


def save_repair_states(backend, states):
    require_isolated()
    with records.transaction() as conn:
        return sub2api_monitor.save_repairs(conn, backend, states)


def mark_job_superseded(job_id):
    require_isolated()
    with records.transaction() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {sub2api._table()} SET status='superseded',stage='superseded',"
            "dispatch_requested=FALSE,error_code='sub2api_target_replaced' WHERE id=%s",
            (job_id,),
        )


def mark_cancelled_associated_job(credential_id, backend, remote_id):
    require_isolated()
    with records.transaction() as conn:
        conn.execute(
            f"UPDATE {sub2api._table()} SET status='cancelled',stage='cancelled',dispatch_requested=FALSE "
            "WHERE credential_id=%s AND backend=%s AND remote_account_id=%s",
            (credential_id, backend, remote_id),
        )


def mutate_diagnostic_fact(changed, run_id, event_id):
    require_isolated()
    with operations._connect() as conn:
        if changed == "summary":
            conn.execute(
                f"UPDATE {operations._table('operation_runs')} SET "
                "result_summary=jsonb_build_object('cause_code','sub2api_account_missing') "
                "WHERE id=%s",
                (run_id,),
            )
        else:
            conn.execute(
                f"UPDATE {operations._table('operation_events')} SET message='证据更新' WHERE id=%s",
                (event_id,),
            )
