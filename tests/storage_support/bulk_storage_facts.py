"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage import records
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("bulk_storage_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def paused_batch_can_still_cancel_and_upgrade_old_schema_facts_1(batch):
    require_isolated()
    cur = _cursor.get()
    cur.execute(
                f"SELECT * FROM {common.table('operation_batch_controls')} WHERE batch_id=%s FOR UPDATE",
                (batch["id"],), prepare=True,
            )
    return cur.fetchone()


def paused_batch_can_still_cancel_and_upgrade_old_schema_facts_2():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"ALTER TABLE {common.table('operation_batch_controls')} DROP COLUMN is_paused")


def paused_batch_can_still_cancel_and_upgrade_old_schema_facts_3():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"ALTER TABLE {common.table('operation_batch_control_commands')} DROP CONSTRAINT ck_bulk_control_command_action_v2")


def paused_batch_can_still_cancel_and_upgrade_old_schema_facts_4():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"ALTER TABLE {common.table('operation_batch_control_commands')} ADD CONSTRAINT operation_batch_control_commands_action_check CHECK (action IN ('cancel_not_started','request_stop'))")




def snapshot_idempotency_and_missing_identity_facts_6():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS count FROM {common.table('operation_batch_target_rounds')}")
    return cur.fetchone()




def cancel_unmaterialized_is_constant_execution_cost_facts_8():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS count FROM {common.table('operation_runs')}")
    return cur.fetchone()




def cancel_queued_and_preserve_owned_history_facts_10(batch):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""SELECT status,diagnostic_revision,diagnostic FROM {common.table('operation_runs')}
                            WHERE batch_id=%s ORDER BY id""", (batch["id"],))
    return cur.fetchall()




def identity_preflight_crosses_chunks_and_preserves_complete_evidence_facts_12():
    require_isolated()
    cur = _cursor.get()
    cur.execute(
                f"""INSERT INTO {records._qualified(records.ACCOUNTS)}
                (email,created_at,updated_at,plan_type,current_plan_type,plan_check_status,plan_check_ok,
                 plus_promo_kind,data)
                SELECT 'preflight-'||n||'@example.test','2026-10-15T10:00:00','2026-10-15T10:00:00',
                  'free','free','success',true,'none','{{"access_token":"synthetic"}}'::jsonb
                FROM generate_series(1,5001) n RETURNING id,email"""
            )
    return cur.fetchall()




def manual_retry_keeps_root_task_and_owns_new_run_facts_14():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS total FROM {common.table('operation_tasks')}")
    return cur.fetchone()


def manual_retry_keeps_root_task_and_owns_new_run_facts_15():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS total FROM {common.table('operation_runs')}")
    return cur.fetchone()




def late_old_result_does_not_overwrite_current_round_or_metrics_facts_17():
    require_isolated()
    cur = _cursor.get()
    cur.execute(
                f"SELECT count(*) AS total FROM {common.table('operation_events')} WHERE event_type='bulk.result_revised'"
            )
    return cur.fetchone()




def statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_facts_19():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"DROP TRIGGER bulk_frozen_target ON {common.table('operation_selection_targets')}")


def statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_facts_20():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""CREATE FUNCTION {common.table('bulk_legacy_guard_fixture')}()
              RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RETURN NEW; END $$""")


def statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_facts_21():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""CREATE TRIGGER bulk_frozen_target BEFORE UPDATE
              ON {common.table('operation_selection_targets')} FOR EACH ROW
              EXECUTE FUNCTION {common.table('bulk_legacy_guard_fixture')}()""")




def statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_facts_23():
    require_isolated()
    cur = _cursor.get()
    cur.execute("SELECT tgtype,tgoldtable,tgnewtable FROM pg_trigger WHERE tgrelid=%s::regclass AND tgname='bulk_frozen_target'",
                        (common.table('operation_selection_targets'),))
    return cur.fetchone()




def unchanged_waiting_backoff_does_not_emit_projection_storm_facts_25(target):
    require_isolated()
    cur = _cursor.get()
    cur.execute(
                f"SELECT source_revision FROM {common.table('operation_batch_target_rounds')} WHERE id=%s",
                (target["target_round_id"],),
            )
    return cur.fetchone()


def unchanged_waiting_backoff_does_not_emit_projection_storm_facts_26(target):
    require_isolated()
    cur = _cursor.get()
    cur.execute(
                f"UPDATE {common.table('operation_batch_target_rounds')} SET next_prepare_at=now() WHERE id=%s",
                (target["target_round_id"],),
            )




def unchanged_waiting_backoff_does_not_emit_projection_storm_facts_28(target):
    require_isolated()
    cur = _cursor.get()
    cur.execute(
                f"""SELECT source_revision,prepare_attempts,next_prepare_at>=now()+interval '4 seconds' AS backed_off
              FROM {common.table("operation_batch_target_rounds")} WHERE id=%s""",
                (target["target_round_id"],),
            )
    return cur.fetchone()


def unchanged_waiting_backoff_does_not_emit_projection_storm_facts_29():
    require_isolated()
    cur = _cursor.get()
    cur.execute(
                f"SELECT count(*) AS total FROM {common.table('operation_projection_outbox')} WHERE processed_at IS NULL"
            )
    return cur.fetchone()
