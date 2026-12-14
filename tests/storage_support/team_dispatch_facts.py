"""Team 网关执行围栏、快照与账号锁竞争的固定测试能力。"""
from contextlib import contextmanager
from core.storage import records
from core.storage.teams import repository
from core.teams import execution
from tests.storage_support.isolation import require_isolated


@contextmanager
def accept_execution_fence(context):
    require_isolated()
    with repository.transaction() as conn:
        execution._validate_gateway_fence(context, conn)
        yield


def observe_invitation_and_snapshot(team, invitation_id, email):
    require_isolated()
    with repository.transaction() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL lock_timeout = '1s'")
        cur.execute(f"UPDATE {repository.table('team_invitations')} SET remote_invitation_id=%s WHERE id=%s",
                    ('initial-remote-invite', invitation_id))
    with repository.transaction() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL lock_timeout = '1s'")
        repository.apply_sync_snapshot(
            team['id'], workspace_id=team['workspace_id'], manager_account_id=team['manager_account_id'],
            manager_revision=team['manager_revision'],
            invitations=[{'email': email, 'remote_invitation_id': 'observed-remote-invite'}],
            invitations_complete=True, conn=conn)


def update_account_while_fenced(account_id):
    require_isolated()
    with repository.transaction() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL lock_timeout = '250ms'")
        cur.execute(f"UPDATE {records._qualified(records.ACCOUNTS)} SET data=data || %s::jsonb WHERE id=%s",
                    ('{"account_status":"deactivated"}', account_id))


def delete_account_while_fenced(account_id):
    require_isolated()
    with repository.transaction() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL lock_timeout = '250ms'")
        cur.execute(f'DELETE FROM {records._qualified(records.ACCOUNTS)} WHERE id=%s', (account_id,))


def validate_gateway_fence(context):
    require_isolated()
    with repository.transaction() as conn:
        execution._validate_gateway_fence(context, conn)
