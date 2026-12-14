"""Team 候选的同事务场景与远端邀请合成事实。"""
from core.storage import postgres
from core.storage.teams import repository
from core.teams.queries import candidates, resolve
from tests.storage_support.isolation import require_isolated


def candidates_and_archived_resolution(account_id):
    require_isolated()
    with repository.transaction() as conn:
        result = candidates(999, {'page': 1, 'page_size': 20}, conn=conn)
        resolved = resolve(999, [str(account_id), str(account_id)], conn=conn)
    return result, resolved


def ambiguous_and_missing_resolution():
    require_isolated()
    with repository.transaction() as conn:
        return resolve(999, ['DUPLICATE@example.test', 'missing@example.test'], conn=conn)


def unassigned_candidates_with_remote_invitation(manager_account_id):
    require_isolated()
    with repository.transaction() as conn:
        conn.execute(f"INSERT INTO {postgres.qualified('team_workspaces')}"
                     "(workspace_id,manager_account_id) VALUES ('test-existing-team',%s) RETURNING id",
                     (manager_account_id,))
        team_id = conn.execute(f"SELECT id FROM {postgres.qualified('team_workspaces')} "
                               "WHERE workspace_id='test-existing-team'").fetchone()['id']
        conn.execute(f"INSERT INTO {postgres.qualified('team_invitations')}"
                     "(team_id,target_key,email_snapshot,invitation_state,active)"
                     " VALUES (%s,'remote:one','archived@example.test','pending',false)", (team_id,))
        return candidates(999, {'scope': 'unassigned', 'archived': 'all'}, conn=conn)


def preview_join_read_only(team_id, payload):
    require_isolated()
    from core.teams import service

    with postgres.connect() as conn:
        conn.execute('SET TRANSACTION READ ONLY')
        return service._preview_join(team_id, payload, conn=conn)
