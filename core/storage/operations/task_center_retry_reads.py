"""任务中心重试波次的账号行锁及资源占用读取。"""
from __future__ import annotations

from core.storage import records
from core.storage.operations import store


def lock_accounts(conn, account_ids: set[int]) -> tuple[dict[int, dict], bool]:
    """按账号 ID 锁定可用行，并确认跳过的行中是否有仍存在的账号。"""
    with conn.cursor() as cur:
        cur.execute(f"""SELECT * FROM {records._qualified(records.ACCOUNTS)}
            WHERE id=ANY(%s) ORDER BY id FOR UPDATE SKIP LOCKED""", (sorted(account_ids - {0}),))
        accounts = {int(row["id"]): records.merge_row(records.ACCOUNTS, row) for row in cur.fetchall()}
        unlocked = account_ids - {0} - accounts.keys()
        if unlocked:
            cur.execute(f"SELECT id FROM {records._qualified(records.ACCOUNTS)} WHERE id=ANY(%s)",
                (sorted(unlocked),))
            return accounts, cur.fetchone() is not None
    return accounts, False


def read_accounts(conn, account_ids: list[int]) -> dict[int, dict]:
    if not account_ids:
        return {}
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {records._qualified(records.ACCOUNTS)} WHERE id=ANY(%s) ORDER BY id",
            (account_ids,),
        )
        return {row["id"]: records.merge_row(records.ACCOUNTS, row) for row in cur.fetchall()}


def active_codex_runs(conn, account_ids: list[int]) -> dict[int, dict]:
    active = {}
    if account_ids:
        with conn.cursor() as cur:
            cur.execute(f"""SELECT id,task_id,account_id,status FROM {store._table('operation_runs')}
                WHERE account_id=ANY(%s) AND resource_family='openai_interactive'
                  AND status IN ('queued','running','cancelling','settling','stopping')
                ORDER BY id DESC""", (account_ids,))
            for row in cur.fetchall():
                active.setdefault(row["account_id"], dict(row))
    return active
