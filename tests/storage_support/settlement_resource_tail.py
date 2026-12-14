"""资源归还后的账号尾部隔离：固定原事务状态与独立快照。"""
from contextlib import contextmanager
import time
from psycopg.rows import dict_row
from core.storage import postgres
from core.storage.operations import common, settlements
from tests.storage_support.isolation import require_isolated


def isolated(execution, *, ticket=None, account_id=None, family=None):
    require_isolated()
    return settlements.account_tail_isolated(ticket or execution.settlement_ticket,
        domain=execution.settlement_domain,
        account_id=execution.claimed_run["account_id"] if account_id is None else account_id,
        resource_family=execution.claimed_run["resource_family"] if family is None else family,
        deadline=time.monotonic() + 2)


class ResourceTailProbe:
    def __init__(self, connection, execution):
        self.__connection, self.execution = connection, execution

    def isolated(self):
        e = self.execution
        return settlements.account_tail_isolated(e.settlement_ticket, domain=e.settlement_domain,
            account_id=e.claimed_run["account_id"], resource_family=e.claimed_run["resource_family"], conn=self.__connection)

    def rollback(self):
        self.__connection.rollback()

    def add_foreign_scope(self):
        with self.__connection.cursor() as cur:
            cur.execute(f"INSERT INTO {postgres.qualified('operation_execution_permit_scopes')} "
                        "(permit_id,scope_kind,scope_key,units,limit_snapshot) VALUES (%s,'account',%s,1,1)",
                        (self.execution.permit_id, f"{self.execution.claimed_run['account_id']}:other"))

    def requeue_without_receipt(self, run_id):
        with self.__connection.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_runs')} SET status='queued',execution_id=NULL WHERE id=%s", (run_id,))

    def run_identity(self, run_id):
        with self.__connection.cursor() as cur:
            cur.execute(f"SELECT status,execution_id FROM {common._table('operation_runs')} WHERE id=%s", (run_id,))
            return cur.fetchone()

    def foreign_ticket(self):
        with self.__connection.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_settlement_receipts')} SET ticket_id='other' WHERE permit_id=%s", (self.execution.permit_id,))
            return cur.rowcount

    def successor(self, run_id):
        with self.__connection.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_runs')} SET status='running',execution_id='successor' WHERE id=%s", (run_id,))

    def cleanup_state(self, state):
        with self.__connection.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_settlement_cleanup')} SET state=%s WHERE permit_id=%s AND "
                        "execution_id=%s AND action_kind='resource_release'", (state, self.execution.permit_id, self.execution.execution_id))
            return cur.rowcount


@contextmanager
def scope(execution, *, dictionary_rows=False):
    require_isolated()
    kwargs = {"row_factory": dict_row} if dictionary_rows else {}
    with postgres.connect(**kwargs) as conn:
        yield ResourceTailProbe(conn, execution)
