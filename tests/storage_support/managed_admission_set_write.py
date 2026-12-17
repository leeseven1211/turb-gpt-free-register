"""受管组写的真实失败注入与独立事实断言；只使用隔离测试域。"""
from contextlib import contextmanager
from unittest.mock import patch
from uuid import uuid4

from core.storage.operations import managed_admission, permits, store
from tests.storage_support.isolation import require_isolated


def complete_facts(runs):
    require_isolated()
    ids = [int(run["id"]) for run in runs]
    keys = [f"operation_run:{run_id}" for run_id in ids]
    with store._connect() as conn:
        events = conn.execute(f"SELECT run_id,count(*) AS n FROM {store._table('operation_events')} "
                              "WHERE run_id=ANY(%s) AND event_type='run.running' GROUP BY run_id", (ids,)).fetchall()
        scopes = conn.execute(f"SELECT p.run_id,count(s.permit_id) AS n FROM {permits._permit_table()} p "
                              f"LEFT JOIN {store._table('operation_execution_permit_scopes')} s ON s.permit_id=p.permit_id "
                              "WHERE p.run_id=ANY(%s) AND p.released_at IS NULL GROUP BY p.run_id", (ids,)).fetchall()
        requests = conn.execute(f"SELECT count(*) AS n FROM {store._table('operation_execution_requests')} "
                                "WHERE execution_key=ANY(%s)", (keys,)).fetchone()["n"]
    return {"events": [next((int(row["n"]) for row in events if row["run_id"] == run_id), 0) for run_id in ids],
            "scopes": [next((int(row["n"]) for row in scopes if row["run_id"] == run_id), 0) for run_id in ids],
            "requests": int(requests)}


@contextmanager
def scalar_grants():
    require_isolated()
    actual, seen = managed_admission._grant, []

    def grant(conn, request, *args, **kwargs):
        seen.append(int(request["run_id"]))
        return actual(conn, request, *args, **kwargs)

    with patch.object(managed_admission, "_grant", grant):
        yield seen


@contextmanager
def skip_first_sink(table):
    """序列不会随保存点回滚，仅抑制一次真实写入，核验整事务失败时没有部分事实。"""
    require_isolated()
    actions = {"operation_tasks": "UPDATE", "operation_events": "INSERT",
               "operation_batch_target_rounds": "UPDATE", "operation_projection_outbox": "INSERT",
               "operation_execution_permits": "INSERT",
               "operation_execution_permit_scopes": "INSERT", "operation_execution_requests": "DELETE"}
    if table not in actions:
        raise ValueError(table)
    with store._connect() as conn:
        conn.execute(f"CREATE SEQUENCE {store._table('test_group_sink_seq')}")
        conn.execute(f"CREATE FUNCTION {store._table('test_group_sink_skip')}() RETURNS trigger LANGUAGE plpgsql AS "
                     "$$ BEGIN IF nextval('" + store._table('test_group_sink_seq') + "')=1 THEN RETURN NULL; "
                     "END IF; IF TG_OP='DELETE' THEN RETURN OLD; END IF; RETURN NEW; END $$")
        conn.execute(f"CREATE TRIGGER test_group_sink_skip BEFORE {actions[table]} ON {store._table(table)} "
                     f"FOR EACH ROW EXECUTE FUNCTION {store._table('test_group_sink_skip')}()")
    try:
        yield
    finally:
        with store._connect() as conn:
            conn.execute(f"DROP TRIGGER test_group_sink_skip ON {store._table(table)}")
            conn.execute(f"DROP FUNCTION {store._table('test_group_sink_skip')}()")
            conn.execute(f"DROP SEQUENCE {store._table('test_group_sink_seq')}")


def new_accounts(count=2):
    require_isolated()
    from tests.storage_support.bulk_record_facts import seed_accounts
    marker = uuid4().hex
    return seed_accounts([{"email": f"managed-set-{marker}-{index}@example.test"} for index in range(count)])
