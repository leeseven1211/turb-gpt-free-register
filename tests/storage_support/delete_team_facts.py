"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from contextlib import contextmanager
from core.storage.teams import repository
from core.storage import postgres
from tests.storage_support.isolation import require_isolated



def bind_fixture(bound):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('team_outbox')} SET status='completed' WHERE id=%s",
                     (bound["outbox"]["id"],))


def recovery_does_not_restart_interrupted_tasks_for_deleted_team_fixture(task):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET status='interrupted' WHERE id=%s",
                     (task["id"],))
        conn.execute(f"UPDATE {postgres.qualified('operation_runs')} SET status='interrupted' WHERE id=%s",
                     (task["run"]["id"],))


def projection_cleanup_holds_team_lock_before_updating_invitation_fixture(task, team):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"INSERT INTO {postgres.qualified('team_invitations')} "
                     "(team_id,target_key,execution_status,last_run_id) VALUES (%s,'projection','queued',%s)",
                     (team["id"], task["run"]["id"]))


def prepare_related_rows(team, member_account_id, manager_account_id):
    require_isolated()
    table = postgres.qualified
    with postgres.connect() as conn:
        invitation_id = conn.execute(
            f"INSERT INTO {table('team_invitations')} (team_id,target_key,account_id,active) "
            "VALUES (%s,'account:member',%s,FALSE) RETURNING id", (team["id"], member_account_id),
        ).fetchone()[0]
        conn.execute(f"INSERT INTO {table('team_account_ownership')} (account_id,team_id,kind,invitation_id) "
                     "VALUES (%s,%s,'invitation',%s)", (member_account_id, team["id"], invitation_id))
        conn.execute(f"INSERT INTO {table('team_members')} (team_id,identity_key,account_id) "
                     "VALUES (%s,'account:member',%s)", (team["id"], member_account_id))
        request_id = conn.execute(
            f"INSERT INTO {table('team_join_requests')} (team_id,status,requested_count,unique_count) "
            "VALUES (%s,'cancelled',1,1) RETURNING id", (team["id"],),
        ).fetchone()[0]
        conn.execute(f"INSERT INTO {table('team_join_request_items')} (request_id,ordinal,invitation_id) "
                     "VALUES (%s,0,%s)", (request_id, invitation_id))
        conn.execute(f"INSERT INTO {table('team_execution_receipts')} "
                     "(team_id,invitation_id,request_key,workspace_id,manager_account_id,"
                     "manager_revision,execution_fence,kind) VALUES (%s,%s,'delete-test',%s,%s,1,1,'member_verify')",
                     (team["id"], invitation_id, team["workspace_id"], manager_account_id))
    return request_id


def deletion_relation_counts(team_id, request_id, other_team_id, batch_id):
    require_isolated()
    deleted = {}
    table = postgres.qualified
    with postgres.connect() as conn:
        for name, column, identity in (
            ('team_members', 'team_id', team_id), ('team_invitations', 'team_id', team_id),
            ('team_join_requests', 'team_id', team_id), ('team_join_request_items', 'request_id', request_id),
            ('team_account_ownership', 'team_id', team_id), ('team_auth_contexts', 'team_id', team_id),
            ('team_execution_receipts', 'team_id', team_id), ('team_outbox', 'aggregate_id', team_id),
        ):
            deleted[name] = conn.execute(f'SELECT count(*) FROM {table(name)} WHERE {column}=%s',
                                         (identity,)).fetchone()[0]
        other = conn.execute(f"SELECT count(*) FROM {table('team_outbox')} WHERE aggregate_id=%s",
                             (other_team_id,)).fetchone()[0]
        items = conn.execute(f"SELECT count(*) FROM {table('operation_batch_items')} WHERE batch_id=%s",
                             (batch_id,)).fetchone()[0]
        probes = conn.execute(f"SELECT count(*) FROM {table('team_binding_probes')}").fetchone()[0]
    return {'deleted': deleted, 'other_outbox': other, 'batch_items': items, 'probes': probes}


@contextmanager
def locked_team_deletion(team_id, expected_revision):
    require_isolated()
    with repository.transaction() as conn:
        repository.get_team(team_id, for_update=True, conn=conn)
        def delete():
            return repository.delete_team(team_id, expected_revision=expected_revision, conn=conn)
        yield delete
