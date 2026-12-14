"""套餐冻结的有限失败阶段、不可变字段和Unicode回退探针。"""
from contextlib import contextmanager
from unittest.mock import patch
from core.storage.operations import bulk, bulk_common as common, plan_preflight
from tests.storage_support.isolation import require_isolated


@contextmanager
def reject_freeze(phase):
    require_isolated()
    table, event = {"insert": ("operation_selection_targets", "BEFORE INSERT"),
                    "summary": ("operation_selections", "BEFORE UPDATE")}[phase]
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""CREATE OR REPLACE FUNCTION {common.table('policy_freeze_reject')}()
            RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
            RAISE EXCEPTION 'synthetic freeze failure' USING ERRCODE='23514'; END $$""")
        cur.execute(f"CREATE TRIGGER policy_freeze_reject {event} ON {common.table(table)} "
                    f"FOR EACH ROW EXECUTE FUNCTION {common.table('policy_freeze_reject')}()")
    try:
        yield
    finally:
        with common.connect() as conn, conn.cursor() as cur:
            cur.execute(f"DROP TRIGGER policy_freeze_reject ON {common.table(table)}")


def mutate_frozen_evidence(selection_id, mutation):
    require_isolated()
    assignment = {"baseline": "baseline='{}'::jsonb", "evidence": "match_evidence='{}'::jsonb",
                  "identity": "target_id=999999"}[mutation]
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common.table('operation_selection_targets')} SET {assignment} WHERE selection_id=%s", (selection_id,))


def freeze_query_matches(selection_id, *, matches):
    require_isolated()
    return bulk.freeze_selection(selection_id, preflight_policy="plan_check_db_v1",
                                 where_sql="TRUE" if matches else "FALSE")


@contextmanager
def observe_unicode_fallback(selection_id, inspect):
    require_isolated()
    original = plan_preflight.freeze

    def observe(cur, **kwargs):
        result = original(cur, **kwargs)
        cur.execute(f"SELECT * FROM {common.table('operation_selections')} WHERE id=%s", (selection_id,))
        parent = dict(cur.fetchone())
        cur.execute(f"SELECT * FROM {common.table('operation_selection_targets')} WHERE selection_id=%s", (selection_id,))
        targets = cur.fetchall()
        cur.execute(f"SELECT last_value FROM {common.table('operation_selection_targets_id_seq')}")
        last_id = cur.fetchone()["last_value"]
        inspect(result, parent, targets, last_id)
        return result

    with patch.object(plan_preflight, "freeze", side_effect=observe) as attempted:
        yield attempted
