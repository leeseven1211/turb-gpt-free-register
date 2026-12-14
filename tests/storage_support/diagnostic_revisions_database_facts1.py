"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def seed_run_facts_1(task):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_tasks')} SET completed_at=now()-interval '8 days' WHERE id=%s",
            (task["id"],),
        )


def source_revision_identity_and_proposal_conflicts_are_skipped_facts_2(field, run_id, value):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_runs')} SET {field}=%s WHERE id=%s", (value, run_id))


def audit_insert_failure_rolls_back_run_update_and_final_basis_cas_facts_3():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"ALTER TABLE {common._table('operation_diagnostic_revisions')} DROP CONSTRAINT test_reject_change")


def verify_rejects_wrong_nullable_audit_column_facts_4():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"ALTER TABLE {common._table('operation_diagnostic_revisions')} ALTER COLUMN rule_version SET NOT NULL"
        )


def native_revision_does_not_require_legacy_account_source_table_facts_5():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"ALTER TABLE {common._table('diagnostic_hidden_accounts')} RENAME TO account_action_tasks")
