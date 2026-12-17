"""在借用事务中注入单条代理释放作业的过渡状态，检查完成后回滚。"""
from time import monotonic

from psycopg.rows import dict_row

from core.storage import postgres
from core.storage.operations import common, settlements
from tests.storage_support.isolation import require_isolated


def probe_release_job(ticket, domain, account, proof, state):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        try:
            cur.execute(f"""UPDATE {common._table('operation_settlement_cleanup')}
                SET state=%s, attempts=%s, claim_token=%s,
                    claim_until=CASE WHEN %s THEN clock_timestamp() + %s * interval '1 minute' END,
                    last_error_code=%s, completed_at=CASE WHEN %s THEN clock_timestamp() END,
                    payload=CASE WHEN %s THEN '{{}}'::jsonb ELSE payload END,
                    blocks_permit=%s
                WHERE permit_id=%s AND execution_id=%s AND action_kind='resource_release'""",
                (state.get("state", "pending"), state.get("attempts", 0), state.get("claim_token"),
                 "minutes" in state, state.get("minutes", 0), state.get("last_error_code"),
                 state.get("completed", False), state.get("changed_payload", False),
                 state.get("blocks_permit", True), ticket["permit_id"], ticket["execution_id"]))
            assert cur.rowcount == 1
            return settlements.account_tail_isolated(
                ticket, domain=domain, account_id=account, resource_family="route-test",
                route_proof=proof, conn=conn, deadline=monotonic() + 3,
            )
        finally:
            conn.rollback()
