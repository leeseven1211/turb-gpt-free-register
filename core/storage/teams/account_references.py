"""团队账号引用的有限读取入口，兼容原 conn= 参数。"""
from core.storage.teams.work_unit import unit


def account_refs(account_ids, *, conn=None):
    if conn is not None:
        return unit(conn).account_refs(account_ids)
    from core.storage.teams.snapshots import read_snapshot

    with read_snapshot() as work:
        return work.account_refs(account_ids)
