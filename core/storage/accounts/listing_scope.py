"""账号列表与状态轮询共用的范围、分页和 Team 归属。"""
from __future__ import annotations

from core.storage.query_support import PageRequest, _text


_ACCOUNT_MAIL_DETECTED = """CASE
    WHEN a.data->'deactivation_mail_detected' IS NULL
      OR a.data->'deactivation_mail_detected' = 'null'::jsonb THEN NULL::boolean
    ELSE a.account_deactivation_detected END"""


def _account_where(archived, plan, q, date_from, date_to, filters, *, team_scope="all", plus_scope="all"):
    """旧 URL 参数与批量选择统一到同一个查询契约。"""
    from core.accounts.query import from_legacy
    from core.storage.accounts.query import compile_query
    spec = from_legacy(archived=archived, team_scope=team_scope, plus_scope=plus_scope, plan=plan, q=q, date_from=date_from,
                       date_to=date_to, filters=filters)
    sql, params = compile_query(spec, strict=False)
    return [sql], params


def _account_page_sql(
    accounts: str,
    selected: str,
    clause: str,
    request: PageRequest,
    *,
    total: int,
    plan: str,
    q: str,
    date_from: str,
    date_to: str,
) -> str:
    # 仅大集合的无业务筛选深页使用窄 ID；过滤首页等场景保留原查询计划。
    # total 复用本次精确统计，归档范围由原 clause 保留，不增加查询或缓存。
    narrow_page = (
        total >= 100000
        and request.offset > 0
        and request.offset * 10 >= total
        and not any((plan, q, date_from, date_to))
        and not any(_text(value) for value in request.filters.values())
    )
    if narrow_page:
        # MATERIALIZED 保证宽 JSON/历史注册信息只在 LIMIT 后投影。
        return (
            f"WITH account_page_ids AS MATERIALIZED (SELECT a.id FROM {accounts} a{clause}"
            " ORDER BY a.id DESC LIMIT %s OFFSET %s) "
            f"SELECT {selected} FROM {accounts} a"
            " JOIN account_page_ids AS page_ids ON page_ids.id = a.id ORDER BY a.id DESC"
        )
    return f"SELECT {selected} FROM {accounts} a{clause} ORDER BY a.id DESC LIMIT %s OFFSET %s"


def _read_account_memberships(account_ids, *, conn):
    """只读当前确认关系；尚未部署 Team 表时保持旧列表可读。"""
    from core.storage.teams.repository import get_account_memberships
    return get_account_memberships(account_ids, conn=conn)


def _attach_account_memberships(rows, *, conn):
    memberships = _read_account_memberships([row["id"] for row in rows], conn=conn)
    for row in rows:
        row["team_memberships"] = memberships.get(int(row["id"]), [])


def _account_password_shared_page_eligible(request: PageRequest, *, plan: str, q: str,
                                  date_from: str, date_to: str) -> bool:
    """仅密码列筛选复用匹配基集，不改变其他筛选的分页计划。"""
    return (
        not any((plan, q, date_from, date_to))
        and bool(_text(request.filters.get("password")))
        and all(key == "password" or not _text(value)
                for key, value in request.filters.items())
    )


def _account_password_page_sql(accounts: str, selected: str, clause: str) -> str:
    return f"""WITH matched AS MATERIALIZED (
        SELECT a.id, a.updated_at FROM {accounts} a{clause}
    ), summary AS (
        SELECT COUNT(*) AS __matched_total, MAX(updated_at) AS __matched_latest FROM matched
    ), page_ids AS MATERIALIZED (
        SELECT id FROM matched ORDER BY id DESC LIMIT %s OFFSET %s
    )
    SELECT page.*, summary.__matched_total, summary.__matched_latest
      FROM summary LEFT JOIN (
        SELECT {selected} FROM page_ids JOIN {accounts} a ON a.id=page_ids.id
      ) page ON TRUE ORDER BY page.id DESC NULLS LAST"""


def _account_password_page_result(result_rows: list[dict]) -> tuple[dict, list[dict]]:
    summary = result_rows[0]
    aggregate = {"total": summary["__matched_total"], "latest": summary["__matched_latest"]}
    rows = [{key: value for key, value in row.items()
             if key not in {"__matched_total", "__matched_latest"}}
            for row in result_rows if row["id"] is not None]
    return aggregate, rows
