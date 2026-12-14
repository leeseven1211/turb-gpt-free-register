"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from core.storage.teams import repository as fixture_store
from core.teams import execution as fixture_execution
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def facts_enqueue_shares_callers_transaction_and_indexes_team_identity_1(fixture_accounts, team):
    require_isolated()
    with fixture_store.transaction() as conn:
        submitted = fixture_execution.enqueue_operation(conn, 'team_sync', {'team_id': team['id'], 'manager_account_id': fixture_accounts[0], 'request_key': 'execution-sync-request-0001'})
    return submitted


def facts_enqueue_shares_callers_transaction_and_indexes_team_identity_2():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('operation_tasks')} WHERE task_type='team_sync'")

        observed_2_1 = cur.fetchone()[0]
    return observed_2_1


def facts_enqueue_shares_callers_transaction_and_indexes_team_identity_3(fixture_accounts, team):
    require_isolated()
    with fixture_store.transaction() as conn:
        fixture_execution.enqueue_operation(conn, 'team_sync', {'team_id': team['id'], 'manager_account_id': fixture_accounts[0], 'request_key': 'execution-sync-rollback-0001'})
        raise RuntimeError('测试回滚')


def facts_binding_outbox_recovers_task_once_after_consumer_restart_4(team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id,team_id FROM {postgres.qualified('operation_tasks')} WHERE task_type='team_sync'")
        rows = cur.fetchall()

        observed_4_1 = len(rows)

        observed_4_3 = rows[0][1]
    return (observed_4_1, observed_4_3)


def facts_external_join_only_invites_and_succeeds_without_member_auth_or_accept_task_5():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('operation_tasks')} WHERE task_type='team_accept'")

        observed_5_1 = cur.fetchone()[0]
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_auth_contexts')}")

        observed_5_3 = cur.fetchone()[0]
    return (observed_5_1, observed_5_3)


def facts_capacity_wait_and_cancel_keep_business_ownership_and_reservation_6(fixture_accounts, team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT team_id FROM {postgres.qualified('team_account_ownership')} WHERE account_id=%s", (fixture_accounts[1],))

        observed_6_1 = cur.fetchone()[0]
    return observed_6_1


def facts_restart_recovers_interrupted_parent_and_preserves_business_ownership_7(fixture_accounts, team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT team_id FROM {postgres.qualified('team_account_ownership')} WHERE account_id=%s", (fixture_accounts[1],))

        observed_7_1 = cur.fetchone()[0]
    return observed_7_1


def facts_cancelled_parent_prevents_late_acceptance_and_drains_cancelled_outbox_8(fixture_accounts):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_account_ownership')} WHERE account_id=%s", (fixture_accounts[1],))

        observed_8_1 = cur.fetchone()[0]
    return observed_8_1


def facts_restart_after_unknown_write_reconciles_snapshot_before_new_invite_9(original):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""UPDATE {postgres.qualified('operation_runs')} SET status='attention_required',completed_at=now(),result_summary='{{"cause_code":"worker_interrupted","outcome":"request_unknown"}}'::jsonb WHERE id=%s""", (original['last_run_id'],))
        cur.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET status='attention_required' WHERE id=%s", (original['id'],))


def facts_reverify_switching_manager_keeps_old_receipt_and_checks_current_identity_10(fixture_accounts, team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_execution_receipts')} WHERE team_id=%s AND manager_account_id=%s AND kind='reverify'", (team['id'], fixture_accounts[0]))

        observed_10_1 = cur.fetchone()[0]
    return observed_10_1


def facts_sync_batch_links_reused_tasks_without_reassigning_original_batch_11(team):
    require_isolated()
    with fixture_store.transaction() as conn:
        first = fixture_execution.enqueue_sync_batch(conn, [team['id']])
        refs = fixture_execution.enqueue_team_action(conn, 'team_sync', team['id'])
        fixture_execution.attach_sync_batch(conn, first['batch_id'], [{'team_id': team['id'], **refs}])
        second = fixture_execution.enqueue_sync_batch(conn, [team['id']])
        reused = fixture_execution.enqueue_team_action(conn, 'team_sync', team['id'])
        fixture_execution.attach_sync_batch(conn, second['batch_id'], [{'team_id': team['id'], **reused}])
    return first, refs, reused, second


def facts_sync_batch_links_reused_tasks_without_reassigning_original_batch_12(first, refs, second):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT batch_id FROM {postgres.qualified('operation_batch_items')} WHERE task_id=%s ORDER BY batch_id", (refs['task_id'],))

        observed_12_1 = cur.fetchall()
    return observed_12_1


def facts_sync_batch_links_reused_tasks_without_reassigning_original_batch_13(second):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT status FROM {postgres.qualified('operation_batches')} WHERE id=%s", (second['batch_id'],))

        observed_13_1 = cur.fetchone()[0]
    return observed_13_1


def facts_interrupt_14(run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET status='interrupted',completed_at=now() WHERE id=%s", (int(run_id),))
        cur.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET status='interrupted' WHERE last_run_id=%s", (int(run_id),))


def facts_ready_15(run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET next_attempt_at=NULL WHERE id=%s", (int(run_id),))


def latest_child(parent_task_id, task_type):
    require_isolated()
    from psycopg.rows import dict_row
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {postgres.qualified('operation_tasks')} "
                    "WHERE parent_task_id=%s AND task_type=%s ORDER BY id DESC LIMIT 1",
                    (int(parent_task_id), task_type))
        return dict(cur.fetchone())
