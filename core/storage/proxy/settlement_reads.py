"""结算期间对已初始化代理租约的读取。"""

from psycopg.rows import dict_row

from core.storage import postgres


def original_lease(lease_id: str, *, deadline: float | None = None) -> dict | None:
    """在调用方结算域中核对指定租约，沿用读取期限。"""
    with postgres.connect(row_factory=dict_row, deadline=deadline) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT lease_id, state FROM {postgres.qualified('proxy_leases')} WHERE lease_id=%s",
            (lease_id,),
        )
        return cur.fetchone()
