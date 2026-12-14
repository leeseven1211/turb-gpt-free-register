"""凭据元数据并发守卫，直接在调用者事务内读锁定的真实行。"""
from __future__ import annotations

from core.storage import postgres as pg


def raw_credential_row(conn, account_id: int) -> dict | None:
    with conn.cursor() as cur:
        cur.execute(f"SELECT token_revision, data->>'access_token' AS access_token "
                    f"FROM {pg.qualified('registered_accounts')} WHERE id=%s FOR UPDATE", (account_id,))
        row = cur.fetchone()
        if row is None:
            return None
        if isinstance(row, dict):
            return row
        return {"token_revision": row[0], "access_token": row[1]}
