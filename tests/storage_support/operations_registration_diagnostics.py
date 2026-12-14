"""注册诊断回归的独立来源事实与修订审计。"""
from psycopg.types.json import Jsonb
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def change_source_http_status(source_run_id, http_status):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('registration_runs')} "
                     "SET result_summary=jsonb_set(result_summary,'{registration_diagnostics,http_status}',%s::jsonb) "
                     "WHERE id=%s", (str(http_status), source_run_id))


def diagnostic_revision_audits(run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT before_diagnostic,after_diagnostic FROM {common._table('operation_diagnostic_revisions')} "
                    "WHERE run_id=%s", (run_id,))
        return list(cur.fetchall())


def apply_verified_manual_diagnostic(run_id):
    require_isolated()
    from core.storage.operations.diagnostic_revisions import prepare_diagnostic_proposal_cur, apply_diagnostic_correction_cur
    with common._connect() as conn, conn.cursor() as cur:
        manual = prepare_diagnostic_proposal_cur(
            cur, run_id=run_id, observation={"origin": "correction", "issues": [{"reason_code": "account.deactivated"}]},
            rule_id="verified_manual", reason="已核验人工补充")
        return apply_diagnostic_correction_cur(cur, proposal=manual, change_key="registration-manual-proof")


def mark_projected_task_running(task_id, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_runs')} SET status='running' WHERE id=%s", (run_id,))
        cur.execute(f"UPDATE {common._table('operation_tasks')} SET status='running' WHERE id=%s", (task_id,))


def replace_source_summary(source_run_id, summary):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('registration_runs')} SET result_summary=%s WHERE id=%s",
                    (Jsonb(summary), source_run_id))
