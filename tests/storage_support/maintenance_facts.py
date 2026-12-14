"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage.teams import repository
from tests.storage_support.isolation import require_isolated



def pending_and_expired_lease_use_database_time_fixture():
    require_isolated()
    with repository.transaction() as conn:
        conn.execute(f"UPDATE {repository.table('team_outbox')} SET lease_until = now() - interval '1 second'")


def admission_closed_before_processing_leaves_claim_for_lease_recovery_fixture():
    require_isolated()
    with repository.transaction() as conn:
        conn.execute(f"UPDATE {repository.table('team_outbox')} SET lease_until = now() - interval '1 second'")


def legacy_terminal_skips_existing_history_and_retry_writes_once_facts(old):
    require_isolated()
    with repository.transaction() as conn:
        row = conn.execute(f"""SELECT * FROM {repository.table('operation_settlement_cleanup')}
            WHERE run_id=%s AND action_kind='run_log'""", (old['run_id'],)).fetchone()
    return row
