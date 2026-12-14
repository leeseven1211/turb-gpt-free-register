"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage.operations import common, store
from core.storage.operations import diagnostic_revisions as revisions
from core.storage.operations.diagnostics import prepare_diagnostic_cur
from psycopg import sql
from core.storage.operations import diagnostic_schema
from tests.storage_support.isolation import require_isolated


def proposal_facts_1(observation, run_id, value):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        return revisions.prepare_diagnostic_proposal_cur(
            cur, run_id=run_id, observation=value or observation(), rule_id="test_rule", reason="隔离回归"
        )


def apply_facts_2(key, proposal):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        return revisions.apply_diagnostic_correction_cur(cur, proposal=proposal, change_key=key)


def apply_replay_and_outer_rollback_preserve_all_business_fields_facts_3(replacement):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        revisions.apply_diagnostic_correction_cur(cur, proposal=replacement, change_key="rollback")
        raise RuntimeError("外层回滚")


def audit_insert_failure_rolls_back_run_update_and_final_basis_cas_facts_4():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"ALTER TABLE {common._table('operation_diagnostic_revisions')} ADD CONSTRAINT test_reject_change CHECK(change_key<>'reject')"
        )


def verify_rejects_wrong_nullable_audit_column_facts_5():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"ALTER TABLE {common._table('operation_diagnostic_revisions')} ALTER COLUMN rule_version DROP NOT NULL"
        )


def prepared_diagnostic_keeps_same_observation_under_storage_revalidation_facts_6(proposal, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        run = store.get_run(run_id)
        checked = prepare_diagnostic_cur(cur, run=run, observation=proposal["after_diagnostic"], legacy=run)
    return checked


def native_revision_does_not_require_legacy_account_source_table_facts_7():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"ALTER TABLE {common._table('account_action_tasks')} RENAME TO diagnostic_hidden_accounts")


def state_matches_foreign_targets_when_schema_is_on_search_path_facts_8(case_schema):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(sql.SQL("SET LOCAL search_path TO {}, public").format(sql.Identifier(case_schema)))
        observed_1 = diagnostic_schema.state(cur)
    return observed_1
