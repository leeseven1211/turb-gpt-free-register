"""步骤观察回归的同事务人工诊断修订。"""
from core import operation_task_store
from tests.storage_support.isolation import require_isolated


def apply_legacy_observation_correction(run_id):
    require_isolated()
    from core.storage.operations.diagnostic_revisions import prepare_diagnostic_proposal_cur, apply_diagnostic_correction_cur
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        manual = prepare_diagnostic_proposal_cur(
            cur, run_id=run_id, observation={"origin": "correction", "primary": {"reason_code": "internal.storage"}},
            rule_id="verified_manual", reason="已核验人工诊断")
        return apply_diagnostic_correction_cur(cur, proposal=manual, change_key="legacy-observation-manual")
