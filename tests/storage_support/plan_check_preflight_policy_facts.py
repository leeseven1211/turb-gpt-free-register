"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage import records
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("plan_check_preflight_policy_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def active_run_facts_1(account_id, identity):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""INSERT INTO {common.table('operation_tasks')}
                (task_uuid,source_system,source_id,task_type,target_type,account_id,requested_action)
                VALUES (%s,'policy-test',%s,'plan_check','account',%s,'plan_check') RETURNING id""",
                        (identity, identity, account_id))
    return cur.fetchone()


def active_run_facts_2(account_id, identity, status, task_id):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""INSERT INTO {common.table('operation_runs')}
                (run_uuid,task_id,run_no,source_system,source_id,status,account_id,next_attempt_at)
                VALUES (%s,%s,1,'policy-test',%s,%s,%s,'2099-01-01T00:00:00Z') RETURNING id""",
                        (identity, task_id, identity, status, account_id))
    return cur.fetchone()




def eligibility_and_baseline_share_the_insert_statement_snapshot_facts_4():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""CREATE OR REPLACE FUNCTION {common.table('policy_source_change')}()
                RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
                UPDATE {records._qualified(records.ACCOUNTS)}
                SET data=jsonb_set(data,'{{access_token}}','\"\"'::jsonb)
                WHERE id=NEW.target_id;
                RETURN NEW; END $$""")


def eligibility_and_baseline_share_the_insert_statement_snapshot_facts_5():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""CREATE TRIGGER policy_source_change BEFORE INSERT
                ON {common.table('operation_selection_targets')} FOR EACH ROW
                EXECUTE FUNCTION {common.table('policy_source_change')}()""")
