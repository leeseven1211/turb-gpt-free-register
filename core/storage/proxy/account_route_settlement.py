"""账号代理租约的原始行读回和释放补写。"""
from __future__ import annotations

from psycopg.rows import dict_row

from core.storage import postgres


def read_original(lease_id: str | None, *, deadline=None) -> dict | None:
    """使用结算域中的独立连接读回原租约行。"""
    with postgres.connect(row_factory=dict_row, deadline=deadline) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT * FROM {postgres.qualified('proxy_leases')} WHERE lease_id=%s",
                (lease_id,),
            )
            return cur.fetchone()


def retry_original_release(lease_id: str, *, recent_until, reason, deadline=None) -> None:
    """只补写原租约的释放，保留冷却期限和已终态的记录。"""
    with postgres.connect(deadline=deadline) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""UPDATE {postgres.qualified('proxy_leases')}
                    SET state=%s, recent_until=%s, released_at=now(),
                        release_reason=%s
                    WHERE lease_id=%s AND state IN
                      ('leased','shared_leased','pool_leased','recent')""",
                (
                    "recent" if recent_until else "released",
                    recent_until,
                    str(reason or "account-route-release")[:120],
                    lease_id,
                ),
            )
        conn.commit()
