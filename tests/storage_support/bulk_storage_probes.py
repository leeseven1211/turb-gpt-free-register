"""批量固定名单、JIT基线和回滚场景的有限数据库探针。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage import records
from core.storage.operations import bulk, bulk_common as common, bulk_selections
from core.storage.operations.bulk_execution_work import BulkExecutionWork
from tests.storage_support.isolation import require_isolated

_active = ContextVar("bulk_baseline_probe_connection", default=None)


@contextmanager
def baseline_scope():
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        token = _active.set(cur)
        try:
            yield
        finally:
            _active.reset(token)


def plan_collection_baseline(payload):
    require_isolated()
    cur = _active.get()
    cur.execute(f"""WITH a AS (SELECT 'synthetic@example.test'::text AS email,'2026-10-15'::text AS created_at,
      'none'::text AS account_promotion_value,'free'::text AS plan_type,'free'::text AS current_plan_type,
      false AS deactivated,false AS archived,false AS account_has_password,false AS account_totp_enabled,
      false AS account_has_access_token,NULL::text AS codex_credential_state,'success'::text AS plan_check_status,
      true AS plan_check_ok,NULL::text AS plan_last_success_at,'none'::text AS plus_promo_kind,%s::jsonb AS data)
      SELECT {bulk_selections._account_select(plan_baseline=True)} FROM a""", (payload,))
    return cur.fetchone()["plan_comparison"]


def invalid_second_preflight(account_id, sizes):
    require_isolated()

    def callback(targets, work):
        sizes.append(len(targets))
        if len(sizes) == 2:
            return []
        connection = work._BulkExecutionWork__connection if isinstance(work, BulkExecutionWork) else work
        records.patch_row(records.ACCOUNTS, account_id, {"email": "rollback@example.test"}, conn=connection)
        return [{"target_id": item["id"], "status": "ready"} for item in targets]

    return callback


@contextmanager
def partial_handoff(target):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common.table('operation_runs')} SET status='partial_success',result_summary=%s::jsonb WHERE id=%s",
                    (common.dumps({"awaiting_steps": ["account_setup"]}), target["run_id"]))
        bulk.record_managed_change(conn, target["target_round_id"])
        cur.execute(f"SELECT chain_state FROM {common.table('operation_batch_target_rounds')} WHERE id=%s", (target["target_round_id"],))
        yield cur.fetchone()["chain_state"]
