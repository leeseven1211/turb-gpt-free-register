"""Team固定名单消费锁与销售范围的有限数据库夹具。"""
from contextlib import contextmanager
from psycopg.errors import LockNotAvailable
from core.storage import postgres
from core.storage.operations import bulk_common
from core.storage.teams import schema
from core.teams.selection import read_team_selection
from tests.storage_support.isolation import require_isolated


def initialize_teams():
    require_isolated()
    schema.init()


def initialize_sales_and_teams():
    require_isolated()
    from core.sales import store as sales
    sales.reset_ready()
    sales.init()
    schema.reset_ready()
    schema.init()


class ConsumptionProbe:
    def __init__(self, connection, selection_id):
        self.__connection = connection
        self.selection_id = selection_id

    def try_conflicting_lock(self):
        with bulk_common.connect() as other, other.cursor() as cur:
            cur.execute(f"SELECT id FROM {bulk_common.table('operation_selections')} WHERE id=%s FOR UPDATE NOWAIT", (self.selection_id,))

    def create_request(self):
        with self.__connection.cursor() as cur:
            cur.execute(f"""INSERT INTO {bulk_common.table('team_join_requests')}
                (team_id,selection_id,selection_revision,requested_count,unique_count)
                VALUES (7,%s,1,2,2) RETURNING id""", (self.selection_id,))
            return cur.fetchone()["id"]


@contextmanager
def consumption_scope(manager_id, selection_id):
    require_isolated()
    with bulk_common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {bulk_common.table('team_workspaces')} "
                    "(id,workspace_id,manager_account_id) VALUES (7,'consumed-workspace',%s)", (manager_id,))
        read_team_selection(str(selection_id), 1, "7", for_consumption=True, conn=conn)
        yield ConsumptionProbe(conn, selection_id)


def read_consumed_selection(selection_id, *, for_consumption):
    require_isolated()
    with bulk_common.connect() as conn:
        return read_team_selection(str(selection_id), 1, "7", for_consumption=for_consumption, conn=conn)


def sales_team_members(manager_id, member_ids):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_workspaces')} (workspace_id,name,manager_account_id) "
                    "VALUES ('bulk-sales-team','批量范围测试',%s) RETURNING id", (manager_id,))
        team_id = cur.fetchone()[0]
        for account_id in member_ids:
            cur.execute(f"INSERT INTO {postgres.qualified('team_members')} "
                        "(team_id,account_id,identity_key,role,membership_state) "
                        "VALUES (%s,%s,%s,'member','joined')", (team_id, account_id, str(account_id)))
