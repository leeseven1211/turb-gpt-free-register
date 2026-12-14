"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage.operations import common
from core.storage.operations import diagnostic_revisions
from tests.storage_support.isolation import require_isolated


def legacy_registration_source_change_keeps_snapshot_until_explicit_maintenance_facts_1(proposal):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        applied = diagnostic_revisions.apply_diagnostic_correction_cur(
            cur, proposal=proposal, change_key="registration-old"
        )
    return applied
