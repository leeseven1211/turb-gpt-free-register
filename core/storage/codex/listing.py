"""Codex 凭证分页、导出状态与列表统计。"""
from __future__ import annotations

from typing import Any
from sqlalchemy import func, literal_column, select
from sqlalchemy.orm import aliased

from core.storage import postgres as postgres_store, records as record_store
from core.storage.query_support import PageRequest, _connect, _facet_dict, _q, _revision, _text
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.session import orm_session


_SUB2API_ID_SQL = """
COALESCE(NULLIF(BTRIM(CASE
    WHEN jsonb_typeof(a.data->'extra_json') = 'object'
        THEN (a.data->'extra_json')->>'sub2api_account_id'
    WHEN jsonb_typeof(a.data->'extra_json') = 'string'
         AND LEFT(BTRIM(a.data->>'extra_json'), 1) = '{'
        THEN ((a.data->>'extra_json')::jsonb)->>'sub2api_account_id'
    ELSE NULL
END), ''), NULLIF(BTRIM(c.data->>'sub2api_account_id'), ''))
"""

# 沿用历史导出语义：下载、已确认上传或远端关联任一事实成立即计入。
_CODEX_EXPORTED_SQL = f"""
(
    c.exported_count > 0
    OR COALESCE(NULLIF(c.data->>'sub2_uploaded_count', '')::BIGINT, 0) > 0
    OR NULLIF(BTRIM({_SUB2API_ID_SQL}), '') IS NOT NULL
)
"""


def _codex_account_join_sql(codex: str, accounts: str) -> str:
    return (
        f"{codex} c LEFT JOIN {accounts} a "
        "ON LOWER(BTRIM(COALESCE(c.email, ''))) = LOWER(BTRIM(COALESCE(a.email, '')))"
    )


def _codex_item(row: dict) -> dict:
    from core.codex.token_refresh_metadata import (
        oauth_metadata,
        refresh_error_requires_reauth,
        sub2api_status_requires_reauth,
    )

    merged = record_store.merge_row(record_store.CODEX_CREDENTIALS, row)
    # 列表查询刻意不取 content（里面含完整 token）。用写入时保存的生命周期元数据
    # 重新计算时间状态，过期倒计时仍准确，又不会让秘密进入普通 GET 的内存/日志。
    synthetic = {
        "expired": merged.get("expired") or merged.get("oauth_expires_at") or "",
        "access_token": "present" if merged.get("access_token_preview") else "",
        "refresh_token": "present" if merged.get("oauth_refreshable") else "",
    }
    oauth = oauth_metadata(synthetic)
    oauth["oauth_reauth_required"] = (
        refresh_error_requires_reauth(merged.get("oauth_refresh_error"))
        or sub2api_status_requires_reauth(merged.get("sub2api_http_status"))
    )
    if str(merged.get("oauth_account_status") or "").strip().lower() == "deactivated":
        oauth["oauth_status"] = "deactivated"
        oauth["oauth_reauth_required"] = True
    sub2api_account_id = row.get("sub2api_account_id")
    if sub2api_account_id not in (None, "") and str(sub2api_account_id).strip():
        try:
            sub2api_account_id = int(sub2api_account_id)
        except (TypeError, ValueError):
            sub2api_account_id = str(sub2api_account_id)
    else:
        sub2api_account_id = None
    exported_count = int(merged.get("exported_count") or 0)
    sub2_uploaded_count = int(merged.get("sub2_uploaded_count") or 0)
    workspace_name = merged.get("workspace_name")
    return {
        "filename": merged.get("filename"),
        "email": merged.get("email") or "",
        "plan": merged.get("plan") or "",
        "account_id": merged.get("account_id") or "",
        "workspace_name": workspace_name if isinstance(workspace_name, str) else None,
        "sub2api_account_id": sub2api_account_id,
        "type": merged.get("type") or "codex",
        "last_refresh": merged.get("last_refresh") or "",
        "expired": merged.get("expired") or "",
        # 普通列表只表达“已保存”，不返回 token 前缀；短 token 的所谓 preview
        # 很可能就是完整秘密。
        "access_token_preview": "已保存" if merged.get("access_token_preview") else "",
        "size": int(merged.get("size") or 0),
        "mtime": merged.get("mtime") or merged.get("updated_at"),
        "exported_at": merged.get("exported_at"),
        "exported_count": exported_count,
        "exported": exported_count > 0 or sub2_uploaded_count > 0 or sub2api_account_id is not None,
        "sub2_uploaded_at": merged.get("sub2_uploaded_at"),
        "sub2_uploaded_count": sub2_uploaded_count,
        "sub2_sync_error": merged.get("sub2_sync_error"),
        "sub2api_status": merged.get("sub2api_status"),
        "sub2api_http_status": merged.get("sub2api_http_status"),
        "oauth_refresh_attempted_at": merged.get("oauth_refresh_attempted_at"),
        "oauth_refresh_error": merged.get("oauth_refresh_error"),
        "oauth_account_status": merged.get("oauth_account_status"),
        "oauth_account_status_reason": merged.get("oauth_account_status_reason"),
        "oauth_account_status_at": merged.get("oauth_account_status_at"),
        "archived": bool(merged.get("archived")),
        "archived_at": merged.get("archived_at"),
        **oauth,
    }


def _decode_codex_statistics(rows: list[dict]) -> tuple[dict, dict]:
    """保留各原始分组，只接受完整的全局统计结果。"""
    groups = {3: ("plan", "plan_value"), 5: ("status", "status_value"),
              6: ("oauth_status", "oauth_value")}
    facet_rows = []
    summary = None
    for row in rows:
        mask = row["grouping_mask"]
        if mask == 7:
            if summary is not None:
                raise RuntimeError("Codex 全局统计返回了重复总计")
            summary = {"total": row["active_total"], "exported": row["active_exported"]}
        elif mask in groups:
            facet, column = groups[mask]
            facet_rows.append({"facet": facet, "value": row[column], "count": row["count"]})
        else:
            raise RuntimeError("Codex 全局统计返回了未知分组")
    if summary is None:
        raise RuntimeError("Codex 全局统计缺少总计")
    return _facet_dict(facet_rows), summary


def list_codex(request: PageRequest) -> dict:
    table = _q(record_store.CODEX_CREDENTIALS)
    accounts_table = _q(record_store.ACCOUNTS)
    from_clause = _codex_account_join_sql(table, accounts_table)
    filters = request.filters
    where: list[str] = []
    params: list[Any] = []
    archived = _text(filters.get("archived")).lower()
    if archived in {"1", "true", "yes", "only"}:
        where.append("c.archived IS TRUE")
    elif archived not in {"all", "include"}:
        where.append("c.archived IS FALSE")
    q = _text(filters.get("q"))
    if q:
        where.append(
            "(c.filename ILIKE %s OR COALESCE(c.email, '') ILIKE %s "
            f"OR COALESCE(c.account_id, '') ILIKE %s OR COALESCE({_SUB2API_ID_SQL}, '') ILIKE %s)"
        )
        params.extend((f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%"))
    for key, column in (("plan", "plan"), ("oauth_status", "oauth_status")):
        value = _text(filters.get(key)).lower()
        if value:
            where.append(f"LOWER(COALESCE(c.{column}, '')) = %s")
            params.append(value)
    status = _text(filters.get("status")).lower()
    if status == "exported":
        where.append(_CODEX_EXPORTED_SQL)
    elif status == "unexported":
        where.append(f"NOT {_CODEX_EXPORTED_SQL}")
    account_id = _text(filters.get("account_id"))
    if account_id:
        where.append("COALESCE(c.account_id, '') ILIKE %s")
        params.append(f"%{account_id}%")
    sub2api_id = _text(filters.get("sub2api_id"))
    if sub2api_id:
        where.append(f"COALESCE({_SUB2API_ID_SQL}, '') = %s")
        params.append(sub2api_id)
    expired = _text(filters.get("expired_date"))
    if expired:
        where.append("LEFT(COALESCE(c.oauth_expires_at, c.data->>'expired', ''), 10) = %s")
        params.append(expired[:10])
    date_from = _text(filters.get("date_from"))
    if date_from:
        where.append("LEFT(COALESCE(c.mtime, c.updated_at), 10) >= %s")
        params.append(date_from[:10])
    date_to = _text(filters.get("date_to"))
    if date_to:
        where.append("LEFT(COALESCE(c.mtime, c.updated_at), 10) <= %s")
        params.append(date_to[:10])
    credential = aliased(record_model(record_store.CODEX_CREDENTIALS), name='c')
    account = aliased(record_model(record_store.ACCOUNTS), name='a')
    promoted = ["id", *record_store.CODEX_CREDENTIALS.promoted]
    join = func.lower(func.btrim(func.coalesce(credential.email, ''))) == func.lower(
        func.btrim(func.coalesce(account.email, '')))
    predicate = trusted_clause(' AND '.join(where), params) if where else True
    aggregate_statement = select(func.count().label('total'), func.max(credential.updated_at).label('latest')).select_from(
        credential).outerjoin(account, join).where(predicate)
    selected = [getattr(credential, column) for column in promoted]
    selected.extend((credential.data.op('-')('content').label('data'),
        literal_column(_SUB2API_ID_SQL).label('sub2api_account_id')))
    page_statement = select(*selected).outerjoin(account, join).where(predicate).order_by(
        func.coalesce(credential.mtime, credential.updated_at).desc(), credential.id.desc()).limit(
            request.limit).offset(request.offset)
    with _connect() as conn, conn.cursor() as cur:
        with orm_session(conn) as session:
            aggregate = session.execute(aggregate_statement).mappings().one()
            rows = [_codex_item(dict(row)) for row in session.execute(page_statement).mappings()]
        cur.execute(
            f"""
            WITH joined AS (
                SELECT LOWER(COALESCE(c.plan, '')) AS plan_value,
                    CASE WHEN c.archived THEN 'archived' WHEN {_CODEX_EXPORTED_SQL}
                         THEN 'exported' ELSE 'unexported' END AS status_value,
                    LOWER(COALESCE(c.oauth_status, 'unknown')) AS oauth_value, c.archived
                FROM {from_clause}
            )
            SELECT GROUPING(plan_value, status_value, oauth_value) AS grouping_mask,
                plan_value, status_value, oauth_value, COUNT(*) AS count,
                COUNT(*) FILTER (WHERE archived IS FALSE) AS active_total,
                COUNT(*) FILTER (WHERE archived IS FALSE AND status_value = 'exported') AS active_exported
            FROM joined GROUP BY GROUPING SETS ((plan_value), (status_value), (oauth_value), ())
            """
        )
        facets, summary_row = _decode_codex_statistics(cur.fetchall())
    total = int(aggregate["total"] or 0)
    summary_total = int(summary_row["total"] or 0)
    summary_exported = int(summary_row["exported"] or 0)
    return {
        "ok": True,
        "accounts": rows,
        "total": total,
        "page": max(1, int(request.page or 1)),
        "page_size": request.limit,
        "offset": request.offset,
        "limit": request.limit,
        "revision": _revision(total, aggregate["latest"], rows),
        "facets": facets,
        "summary": {"total": summary_total, "exported": summary_exported, "pending": summary_total - summary_exported},
    }
