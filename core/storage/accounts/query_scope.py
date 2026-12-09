"""账号读取边界的可选表探测，和纯 SQL 编译分开。"""
from core.storage import postgres
from core.storage.accounts.query import AccountQueryScope


def resolve_query_scope(spec, *, exclude_sales: bool = False, conn=None) -> AccountQueryScope:
    """兼容尚未安装 Team/销售表的 schema；已有连接可以直接复用。"""
    team = spec.get("team_scope", "all") != "all"
    active = (spec.get("archived", "0") == "0"
              and spec.get("team_scope") == "non_team" and spec.get("plus_scope") == "non_plus")
    sales = exclude_sales or active
    if not team and not sales:
        return AccountQueryScope()

    def read(connection):
        names = [name for needed, name in ((team, "team_members"), (sales, "sales_items")) if needed]
        with connection.cursor() as cur:
            cur.execute("SELECT " + ", ".join(f"to_regclass(%s) AS {name}" for name in names),
                        [postgres.qualified(name) for name in names])
            row = cur.fetchone()
            values = list(row.values()) if isinstance(row, dict) else list(row)
        available = {name: value is not None for name, value in zip(names, values, strict=True)}
        return AccountQueryScope(team_available=available.get("team_members", True),
                                 sales_available=available.get("sales_items", True))

    if conn is not None:
        return read(conn)
    with postgres.connect() as connection:
        return read(connection)
