"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage.operations import common
from core.storage.operations.diagnostic_undo import undo_diagnostic_correction_cur
from tests.storage_support.isolation import require_isolated


def undo_restores_exact_existing_diagnostic_and_outer_rollback_is_atomic_facts_1(applied, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        undo_diagnostic_correction_cur(
            cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key="undo-existing"
        )
        raise RuntimeError("回滚撤销")
