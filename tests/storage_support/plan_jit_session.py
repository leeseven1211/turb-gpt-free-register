"""套餐预检 JIT 的固定会话探针；SQL、原始句柄和保存点留在测试数据层。"""
from contextlib import contextmanager
from unittest.mock import patch
import psycopg
from psycopg.pq import TransactionStatus
from core.storage.operations import bulk_common as common, bulk_selections
from core.storage.operations.bulk_execution_work import BulkExecutionWork
from tests.storage_support.isolation import require_isolated

IDLE = TransactionStatus.IDLE
DivisionByZero = psycopg.errors.DivisionByZero


class JitSession:
    def __init__(self, connection):
        self.__connection = connection

    @property
    def transaction_status(self):
        return self.__connection.info.transaction_status

    def state(self):
        with self.__connection.cursor() as cur:
            cur.execute("SELECT current_setting('jit') AS jit, pg_backend_pid() AS pid")
            return dict(cur.fetchone())

    def prepared_counts(self):
        with self.__connection.cursor() as cur:
            cur.execute("""SELECT COALESCE(sum(generic_plans),0)::bigint AS generic,
                COALESCE(sum(custom_plans),0)::bigint AS custom
                FROM pg_prepared_statements WHERE statement LIKE %s AND statement LIKE %s""",
                ("%policy_input AS MATERIALIZED%",
                 "%INSERT INTO " + common.table("operation_selection_targets") + "%"))
            return dict(cur.fetchone())

    def commit(self):
        self.__connection.commit()

    @contextmanager
    def transaction(self):
        with self.__connection.transaction():
            yield

    def enable_local_jit(self):
        with self.__connection.cursor() as cur:
            cur.execute("SET LOCAL jit=on")

    def target_count(self, selection_id):
        with self.__connection.cursor() as cur:
            cur.execute(f"SELECT count(*) AS total FROM {common.table('operation_selection_targets')} "
                        "WHERE selection_id=%s", (selection_id,))
            return cur.fetchone()["total"]

    @contextmanager
    def freeze_savepoint(self):
        @contextmanager
        def savepoint_connection():
            with self.__connection.transaction():
                yield self.__connection
        with patch.object(bulk_selections, "connect", savepoint_connection):
            yield

    @contextmanager
    def observe_writes(self, *, abort_after_write=False):
        original_execute = psycopg.Cursor.execute
        observations = []
        target_table = common.table("operation_selection_targets")
        conn = self.__connection

        def execute(cur, query, *args, **kwargs):
            target_write = (cur.connection is conn and isinstance(query, str)
                            and "INSERT INTO " + target_table in query)
            if target_write:
                with conn.cursor() as probe:
                    original_execute(probe, "SELECT current_setting('jit') AS jit, pg_backend_pid() AS pid")
                    before = dict(probe.fetchone())
            result = original_execute(cur, query, *args, **kwargs)
            if target_write:
                with conn.cursor() as probe:
                    original_execute(probe, "SELECT current_setting('jit') AS jit, pg_backend_pid() AS pid")
                    after = dict(probe.fetchone())
                observations.append((before, after))
                if abort_after_write:
                    with conn.cursor() as probe:
                        original_execute(probe, "SELECT 1 / 0")
            return result

        with patch.object(psycopg.Cursor, "execute", execute):
            yield observations

    def callback_receipts(self, states):
        def callback(targets, active_work):
            # 仅固定回调在测试数据层内观察被测入口实际传入的同一物理会话。
            active_conn = (active_work._BulkExecutionWork__connection
                           if isinstance(active_work, BulkExecutionWork) else active_work)
            states.append(JitSession(active_conn).state())
            return [{"target_id": target["id"], "status": "ready", "reason_code": None,
                     "blocker_run_id": None, "checked_at": "2026-11-14T00:00:00"}
                    for target in targets]
        return callback


@contextmanager
def session(initial, *, plan_mode="auto", assert_idle):
    require_isolated()
    with common.connect() as conn:
        probe = JitSession(conn)
        original = probe.state()
        with conn.cursor() as cur:
            cur.execute("SELECT current_setting('plan_cache_mode') AS mode")
            original_mode = cur.fetchone()["mode"]
            cur.execute("SELECT set_config('jit', %s, false), "
                        "set_config('plan_cache_mode', %s, false)", (initial, plan_mode))
        conn.commit()
        threshold = conn.prepare_threshold
        conn.prepare_threshold = 0

        @contextmanager
        def transaction():
            assert_idle(conn.info.transaction_status)
            with conn.transaction():
                yield conn

        try:
            with patch.object(bulk_selections, "connect", transaction):
                yield probe, original["pid"]
        finally:
            conn.rollback()
            with conn.cursor() as cur:
                cur.execute("SELECT set_config('jit', %s, false), "
                            "set_config('plan_cache_mode', %s, false)",
                            (original["jit"], original_mode))
            conn.commit()
            conn.prepare_threshold = threshold


@contextmanager
def separate_backend():
    require_isolated()
    with common.connect() as conn:
        probe = JitSession(conn)
        probe.enable_local_jit()
        yield probe
