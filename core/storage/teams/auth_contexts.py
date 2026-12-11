"""Team 工作区认证上下文存取。"""
from __future__ import annotations


def put_auth_context(team_id, account_id, *, workspace_id, identity_ref, encrypted_context, verified_at=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id)
        if workspace_id != team["workspace_id"]:
            r._error("team_workspace_mismatch", "认证工作区不符")
        return r._one(db, f"""
            INSERT INTO {r.table('team_auth_contexts')}
              (team_id,account_id,workspace_id,identity_ref,encrypted_context,verified_at)
            VALUES (%s,%s,%s,%s,%s,%s)
            ON CONFLICT(account_id,team_id) DO UPDATE SET
              identity_ref=EXCLUDED.identity_ref,encrypted_context=EXCLUDED.encrypted_context,
              verified_at=EXCLUDED.verified_at,revision={r.table('team_auth_contexts')}.revision+1,updated_at=now()
            RETURNING *
        """, (int(team_id), int(account_id), workspace_id, identity_ref, encrypted_context, verified_at))


def get_auth_context(team_id, account_id, *, conn=None):
    from core.storage.teams import repository as r

    with r._connection(conn) as db:
        return r._one(db, f"SELECT * FROM {r.table('team_auth_contexts')} WHERE team_id=%s AND account_id=%s",
                    (int(team_id), int(account_id)))


def find_auth_context(account_id, workspace_id, *, conn=None):
    from core.storage.teams import repository as r

    with r._connection(conn) as db:
        return r._one(db, f"SELECT * FROM {r.table('team_auth_contexts')} WHERE account_id=%s AND workspace_id=%s",
                    (int(account_id), workspace_id))
