"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from core.storage.teams import repository as fixture_store
from datetime import timedelta
from unittest.mock import patch
from core.storage import postgres, records
from core.storage.teams.joins import _occupancy_sql
from tests.storage_support.isolation import require_isolated


def facts_external_invitation_normalizes_and_reuses_without_creating_managed_account_1():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f'SELECT count(*) FROM {postgres.qualified(records.ACCOUNTS.name)}')

        observed_1_1 = cur.fetchone()[0]
    return observed_1_1


def facts_external_retry_keeps_invite_only_after_email_becomes_managed_2(linked):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_account_ownership')} WHERE account_id=%s", (linked,))

        observed_2_1 = cur.fetchone()[0]
    return observed_2_1


def facts_concurrent_external_requests_reuse_one_target_and_exact_execution_3():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_outbox')} WHERE kind='team_join_target'")

        observed_3_1 = cur.fetchone()[0]
    return observed_3_1


def facts_positive_member_snapshot_confirms_external_join_without_auth_context_4():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_auth_contexts')}")

        observed_4_1 = cur.fetchone()[0]
    return observed_4_1


def facts_managed_invitation_does_not_project_member_rejected_as_stale_5(at, fixture_accounts, team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_members')}\n                (team_id,identity_key,remote_user_id,account_id,email,membership_state,last_verified_at)\n                VALUES (%s,'remote:known','known',%s,'person-2@example.test','joined',%s)\n            ", (team['id'], fixture_accounts[2], at + timedelta(seconds=1)))


def facts_late_member_verify_cannot_undo_confirmed_departure_but_newer_verification_can_rejoin_6(old):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT facts FROM {postgres.qualified('team_execution_receipts')} WHERE id=%s", (old['id'],))

        observed_6_1 = cur.fetchone()[0]['membership_state']
    return observed_6_1


def facts_concurrent_cross_team_acceptance_claims_account_once_7(fixture_accounts):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_account_ownership')} WHERE account_id=%s", (fixture_accounts[2],))
        observed_7_0 = cur.fetchone()[0]

    return observed_7_0


def facts_global_request_receipt_conflicts_across_paths_and_replays_old_response_8():
    require_isolated()
    with fixture_store.transaction() as conn:
        observed_8_0 = fixture_store.request_receipt('same-key', path='/one', fingerprint='first', conn=conn)
        fixture_store.save_request_receipt('same-key', path='/one', fingerprint='first', response={'saved': True}, status_code=201, conn=conn)
    return observed_8_0


def facts_outbox_stale_token_cannot_ack_reclaimed_work_9(job):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_outbox')} SET lease_until=now()-interval '1 second' WHERE id=%s", (job['id'],))


def facts_same_team_external_invitation_is_linked_to_exact_local_account_on_acceptance_10(team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')}\n                (team_id,target_key,email_snapshot,remote_invitation_id,invitation_state)\n                VALUES (%s,'external:2','person-2@example.test','external-2','pending')", (team['id'],))


def facts_member_receipt_without_remote_user_id_reuses_existing_identity_11(fixture_accounts, team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')}\n              (team_id,target_key,account_id,email_snapshot,execution_fence)\n              VALUES (%s,'account:2',%s,'person-2@example.test',1) RETURNING id", (team['id'], fixture_accounts[2]))
        invitation_id = cur.fetchone()[0]
    return invitation_id


def facts_continue_external_invitation_uses_frozen_unique_local_identity_12(team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')}\n                (team_id,target_key,email_snapshot,invitation_state)\n                VALUES (%s,'external-continue','person-2@example.test','pending') RETURNING id", (team['id'],))
        invitation_id = cur.fetchone()[0]
    return invitation_id


def facts_capacity_reads_only_team_identity_emails_instead_of_grouping_all_accounts_13(team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('registered_accounts')}(email,created_at,updated_at) SELECT 'capacity-'||n||'@example.test','2026-11-27','2026-11-27' FROM generate_series(1,10000) n")
        cur.execute(f"ANALYZE {postgres.qualified('registered_accounts')}")
        cur.execute('EXPLAIN (ANALYZE,FORMAT JSON) ' + _occupancy_sql(), (team['id'], team['id']))
        plan = cur.fetchone()[0][0]['Plan']
    return plan


def facts_selection_consumption_respects_independent_operation_schema_14(operation_schema):
    from tools.test_isolated import _validate_schema
    _validate_schema(operation_schema)
    qualified = postgres.quote_identifier(operation_schema) + '."operation_selections"'
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f'CREATE SCHEMA {postgres.quote_identifier(operation_schema)}')
        cur.execute(f'CREATE TABLE {qualified}(id BIGINT PRIMARY KEY,status TEXT,updated_at TIMESTAMPTZ)')
        cur.execute(f"INSERT INTO {qualified}(id,status) VALUES (1,'ready')")


def facts_selection_consumption_respects_independent_operation_schema_15(operation_schema):
    from tools.test_isolated import _validate_schema
    _validate_schema(operation_schema)
    qualified = postgres.quote_identifier(operation_schema) + '."operation_selections"'
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f'SELECT status FROM {qualified} WHERE id=1')
        observed_15_0 = cur.fetchone()[0]

    return observed_15_0


def facts_capacity_reuses_current_transaction_team_snapshot_without_reloading_16(team):
    original_one = fixture_store._one
    queries = []
    def observed_one(conn, sql, values=()):
        queries.append(True)
        return original_one(conn, sql, values)
    require_isolated()
    with fixture_store.transaction() as conn:
        current = fixture_store.get_team(team['id'], conn=conn)
        with patch.object(fixture_store, '_one', side_effect=observed_one):
            result = fixture_store.get_capacity(team['id'], team=current, conn=conn)
    return result, queries


def facts_acceptance_uses_captured_operation_schema_for_parent_cancellation_17(operation_schema):
    from tools.test_isolated import _validate_schema
    _validate_schema(operation_schema)
    prefix = postgres.quote_identifier(operation_schema)
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f'CREATE SCHEMA {prefix}')
        cur.execute(f'CREATE TABLE {prefix}.operation_tasks (id BIGINT PRIMARY KEY,parent_task_id BIGINT,last_run_id BIGINT)')
        cur.execute(f'CREATE TABLE {prefix}.operation_runs (id BIGINT PRIMARY KEY,status TEXT,cancel_requested_at TIMESTAMPTZ)')
        cur.execute(f'INSERT INTO {prefix}.operation_tasks VALUES(101,NULL,201)')
        cur.execute(f"INSERT INTO {prefix}.operation_runs VALUES(201,'cancelled',now())")
