"""套餐冻结的固定会话、锁探针和并发写入；数据库句柄始终留在夹具内。"""
from contextlib import contextmanager
import threading
import uuid
from unittest.mock import patch

from core.storage import records
from core.storage.operations import bulk_common as common, bulk_selections
from tests.storage_support.isolation import require_isolated


@contextmanager
def _bounded_connection():
    require_isolated()
    with common.connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SET LOCAL lock_timeout='20s'")
            cur.execute("SET LOCAL statement_timeout='30s'")
        yield conn


class FreezeGate:
    def __init__(self, connection, key):
        self.__connection = connection
        self.key = key
        self.held = True
        self.backend_pid = connection.info.backend_pid

    def release(self):
        with self.__connection.cursor() as cur:
            cur.execute("SELECT pg_advisory_unlock(%s,%s) AS released", self.key)
            released = cur.fetchone()["released"]
        self.held = False
        return released

    def prepare_release_after_failure(self):
        self.__connection.rollback()
        with self.__connection.cursor() as cur:
            cur.execute("SET LOCAL statement_timeout='30s'")

    def waiting(self, worker_pid, *, key=None, blocker_pid=None):
        with self.__connection.cursor() as cur:
            if key is not None:
                cur.execute("""SELECT EXISTS(SELECT 1 FROM pg_locks WHERE pid=%s
                    AND locktype='advisory' AND NOT granted AND classid=%s::oid
                    AND objid=%s::oid AND objsubid=2) AS waiting""", (worker_pid, *key))
            else:
                cur.execute("SELECT %s=ANY(pg_blocking_pids(%s)) AS waiting", (blocker_pid, worker_pid))
            return cur.fetchone()["waiting"]


@contextmanager
def insert_gate(selection_id):
    require_isolated()
    suffix = uuid.uuid4().hex[:12]
    function_name = f"policy_insert_gate_{suffix}"
    trigger_name = f"policy_insert_gate_{suffix}"
    key = (uuid.uuid4().int % 2147483647, uuid.uuid4().int % 2147483647)
    with _bounded_connection() as conn, conn.cursor() as cur:
        cur.execute(f"""CREATE FUNCTION {common.table(function_name)}()
            RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
            IF NEW.selection_id={int(selection_id)} THEN
                PERFORM pg_advisory_xact_lock({key[0]},{key[1]});
            END IF;
            RETURN NEW; END $$""")
        cur.execute(f"""CREATE TRIGGER {trigger_name} BEFORE INSERT
            ON {common.table('operation_selection_targets')} FOR EACH ROW
            EXECUTE FUNCTION {common.table(function_name)}()""")
    try:
        with _bounded_connection() as controller:
            with controller.cursor() as cur:
                cur.execute("SELECT pg_advisory_lock(%s,%s)", key)
            gate = FreezeGate(controller, key)
            try:
                yield gate
            finally:
                if gate.held:
                    gate.prepare_release_after_failure()
                    gate.release()
    finally:
        with _bounded_connection() as conn, conn.cursor() as cur:
            cur.execute(f"DROP TRIGGER {trigger_name} ON {common.table('operation_selection_targets')}")
            cur.execute(f"DROP FUNCTION {common.table(function_name)}()")


class FreezeWorkers:
    def __init__(self, selected, freeze):
        self.selected, self.freeze = selected, freeze
        self.states = []
        self.__connections = {}
        self.__lock = threading.Lock()
        self.__local = threading.local()

    @contextmanager
    def __connection(self):
        state = self.__local.state
        with _bounded_connection() as conn:
            with self.__lock:
                self.__connections[id(state)] = conn
                state["pid"] = conn.info.backend_pid
            state["started"].set()
            try:
                yield conn
            finally:
                with self.__lock:
                    self.__connections.pop(id(state), None)

    def start(self):
        state = {"started": threading.Event(), "done": threading.Event(),
                 "pid": None, "result": None, "error": None}

        def run():
            self.__local.state = state
            try:
                state["result"] = self.freeze(self.selected)
            except BaseException as exc:
                state["error"] = exc
            finally:
                state["done"].set()

        state["thread"] = threading.Thread(target=run, name=f"policy-freeze-{uuid.uuid4().hex[:8]}")
        self.states.append(state)
        state["thread"].start()
        return state

    def close(self):
        with self.__lock:
            for state in self.states:
                conn = self.__connections.get(id(state))
                if not state["done"].is_set() and conn is not None:
                    conn.cancel()
        for state in self.states:
            state["thread"].join(timeout=35)

    def any_alive(self):
        return any(state["thread"].is_alive() for state in self.states)


@contextmanager
def freeze_workers(selected, freeze):
    require_isolated()
    workers = FreezeWorkers(selected, freeze)
    with patch.object(bulk_selections, "connect", workers._FreezeWorkers__connection):
        try:
            yield workers
        finally:
            workers.close()


class FreezeWriter:
    def __init__(self, connection):
        self.__connection = connection
        self.backend_pid = connection.info.backend_pid

    def remove_token(self, account_id):
        with self.__connection.cursor() as cur:
            cur.execute(f"""UPDATE {records._qualified(records.ACCOUNTS)}
                SET data=jsonb_set(data,'{{access_token}}','\"\"'::jsonb) WHERE id=%s""", (account_id,))
            return cur.rowcount

    def add_waiting_run(self, account_id, identity):
        with self.__connection.cursor() as cur:
            cur.execute(f"""INSERT INTO {common.table('operation_tasks')}
                (task_uuid,source_system,source_id,task_type,target_type,account_id,requested_action)
                VALUES (%s,'policy-test',%s,'plan_check','account',%s,'plan_check') RETURNING id""",
                (identity, identity, account_id))
            task_id = cur.fetchone()["id"]
            cur.execute(f"""INSERT INTO {common.table('operation_runs')}
                (run_uuid,task_id,run_no,source_system,source_id,status,account_id,next_attempt_at)
                VALUES (%s,%s,1,'policy-test',%s,'waiting',%s,'2099-01-01T00:00:00Z') RETURNING id""",
                (identity, task_id, identity, account_id))
            return cur.fetchone()["id"]

    def add_registration(self, account_id):
        records.insert_row(records.JOBS, {
            "job_uuid": uuid.uuid4().hex, "account_id": account_id, "email": "",
            "status": "pending", "job_type": "registration",
            "created_at": "2026-10-15T10:00:00", "updated_at": "2026-10-15T10:00:00",
        }, conn=self.__connection)


@contextmanager
def concurrent_writer():
    with _bounded_connection() as conn:
        yield FreezeWriter(conn)


@contextmanager
def bounded_freeze_sessions():
    require_isolated()
    with patch.object(bulk_selections, "connect", _bounded_connection):
        yield


def selection_allocations():
    with _bounded_connection() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS total FROM {common.table('operation_selection_targets')}")
        count = cur.fetchone()["total"]
        cur.execute(f"SELECT last_value FROM {common.table('operation_selection_targets_id_seq')}")
        return count, cur.fetchone()["last_value"]
