"""账号列表及分面统计缓存。"""
from __future__ import annotations

import threading
import time
from copy import deepcopy

from core.storage import postgres as postgres_store, records as record_store
from core.storage.accounts.listing_facets import _list_account_facet_query
from core.storage.accounts.listing_scope import (
    _ACCOUNT_MAIL_DETECTED,
    _account_page_sql,
    _account_password_page_result,
    _account_password_page_sql,
    _account_password_shared_page_eligible,
    _account_where,
    _attach_account_memberships,
)
from core.storage.accounts.projection import decorate_account
from core.storage.accounts.credential_presentation import public_token_projection
from core.storage.accounts.query import (
    _ACCOUNT_ACCESS_TOKEN_PRESENT,
    _ACCOUNT_PASSWORD_PRESENT,
    _ACCOUNT_TOTP_PRESENT,
    _account_registration_driver_sql,
)
from core.storage.query_support import PageRequest, _connect, _facet_dict, _q, _revision, _text


_ACCOUNT_FACET_CACHE: dict[tuple, tuple[float, tuple[int, str, int, str, str], dict]] = {}
_ACCOUNT_FACET_CACHE_LOCK = threading.RLock()
_ACCOUNT_FACET_CACHE_MAX = 128
_ACCOUNT_FACET_CACHE_TTL = 15.0


def clear_account_facet_cache() -> None:
    """清空账号列表分面统计缓存。"""
    with _ACCOUNT_FACET_CACHE_LOCK:
        _ACCOUNT_FACET_CACHE.clear()


def list_accounts(
    request: PageRequest,
    *,
    archived: str = "0",
    team_scope: str = "all",
    plus_scope: str = "all",
    plan: str = "",
    q: str = "",
    date_from: str = "",
    date_to: str = "",
    include_facets: bool = True,
) -> dict:
    accounts = _q(record_store.ACCOUNTS)
    where, params = _account_where(archived, plan, q, date_from, date_to, request.filters,
                                 team_scope=team_scope, plus_scope=plus_scope)
    clause = f" WHERE {' AND '.join(where)}" if where else ""
    # chatgpt_session 是恢复用的敏感完整响应，不进入管理列表查询。
    promoted = [
        "id",
        *(column for column in record_store.ACCOUNTS.promoted if column != "chatgpt_session"),
    ]
    selected = ", ".join(f"a.{postgres_store.quote_identifier(column)}" for column in promoted)
    safe_data = (
        "a.data - ARRAY['access_token','id_token','refresh_token','password','login_password',"
        "'registration_password','totp_secret','extra_json','copy_line','original_email_line']::text[] "
        f"|| jsonb_build_object('has_access_token', {_ACCOUNT_ACCESS_TOKEN_PRESENT}, "
        f"'has_account_password', {_ACCOUNT_PASSWORD_PRESENT}, 'totp_enabled', {_ACCOUNT_TOTP_PRESENT}, "
        f"'registration_driver', {_account_registration_driver_sql()})"
    )
    safe_data += (" || CASE WHEN a.data ? 'deactivation_mail_detected' THEN "
                  f"jsonb_build_object('deactivation_mail_detected', {_ACCOUNT_MAIL_DETECTED}) "
                  "ELSE '{}'::jsonb END")
    page_projection = f"{selected}, ({safe_data}) AS data"
    facets = {}
    if include_facets:
        facet_sql, facet_params, share_search_scope = _list_account_facet_query(
            accounts, request, archived=archived, plan=plan, q=q, date_from=date_from,
            date_to=date_to, clause=clause, params=params, page_projection=page_projection,
            team_scope=team_scope, plus_scope=plus_scope,
        )
    else:
        share_search_scope = False
    with _connect() as conn, conn.cursor() as cur:
        # 复杂投影的 JIT 编译成本较高，仅关闭当前账号读取事务的 JIT。
        cur.execute("SET LOCAL jit = off")
        if share_search_scope:
            cur.execute(facet_sql, facet_params)
            result_rows = cur.fetchall()
            page_rows = [row for row in result_rows if row["id"] is not None]
            summary_rows = [row for row in result_rows if row["id"] is None]
            aggregate = next(row for row in summary_rows if row["facet"] is None)
            total = int(aggregate["count"])
            facets = _facet_dict(summary_rows)
        elif _account_password_shared_page_eligible(
            request, plan=plan, q=q, date_from=date_from, date_to=date_to,
        ):
            cur.execute(_account_password_page_sql(accounts, page_projection, clause),
                        (*params, request.limit, request.offset))
            aggregate, page_rows = _account_password_page_result(cur.fetchall())
            total = int(aggregate["total"] or 0)
        else:
            cur.execute(f"SELECT COUNT(*) AS total, MAX(a.updated_at) AS latest, "
                        f"SUM(a.xmin::text::bigint) AS version FROM {accounts} a{clause}", params)
            aggregate = cur.fetchone()
            total = int(aggregate["total"] or 0)
            page_rows = []
            if total:
                cur.execute(
                    _account_page_sql(
                        accounts, page_projection, clause, request,
                        total=total, plan=plan, q=q, date_from=date_from, date_to=date_to,
                    ),
                    (*params, request.limit, request.offset),
                )
                page_rows = cur.fetchall()
        rows = [decorate_account(record_store.merge_row(record_store.ACCOUNTS, row)) for row in page_rows]
        for row in rows:
            row.update(public_token_projection(row))
        _attach_account_memberships(rows, conn=conn)
        if include_facets and not share_search_scope:
            facet_cache_key = (
                postgres_store.schema_name(),
                str(archived),
                str(team_scope),
                str(plus_scope),
                str(plan or ""),
                str(q or ""),
                str(date_from or ""),
                str(date_to or ""),
                tuple(sorted(
                    (str(k), str(v))
                    for k, v in (request.filters or {}).items()
                    if str(v or "").strip()
                )),
            )
            # 自排除统计包括未命中当前列的账号；基础范围变化也必须失效。
            # xmin 版本合计覆盖同秒写入以及显式保留 updated_at 的修改。
            scope = aggregate
            if plan or any(_text(value) for key, value in request.filters.items()
                           if key not in {"id", "email"}):
                base_where, base_params = _account_where(
                    archived, "", q, date_from, date_to,
                    {key: request.filters.get(key, "") for key in ("id", "email")},
                    team_scope=team_scope, plus_scope=plus_scope,
                )
                base_clause = f" WHERE {' AND '.join(base_where)}" if base_where else ""
                cur.execute(f"SELECT COUNT(*) AS total, MAX(a.updated_at) AS latest, "
                            f"SUM(a.xmin::text::bigint) AS version FROM {accounts} a{base_clause}", base_params)
                scope = cur.fetchone()
            # 自然过期不写账号，仍需用当前匹配总数和时间戳识别筛选结果变化。
            watermark = (
                total, str(aggregate["latest"] or ""),
                int(scope["total"] or 0), str(scope["latest"] or ""), str(scope.get("version") or ""),
            )
            now_mono = time.monotonic()
            cached_facets = None
            with _ACCOUNT_FACET_CACHE_LOCK:
                entry = _ACCOUNT_FACET_CACHE.get(facet_cache_key)
                if entry and entry[1] == watermark and (now_mono - entry[0]) < _ACCOUNT_FACET_CACHE_TTL:
                    cached_facets = deepcopy(entry[2])
            if cached_facets is not None:
                facets = cached_facets
            else:
                cur.execute(facet_sql, facet_params)
                facets = _facet_dict(cur.fetchall())
                with _ACCOUNT_FACET_CACHE_LOCK:
                    if len(_ACCOUNT_FACET_CACHE) >= _ACCOUNT_FACET_CACHE_MAX:
                        _ACCOUNT_FACET_CACHE.pop(next(iter(_ACCOUNT_FACET_CACHE)))
                    _ACCOUNT_FACET_CACHE[facet_cache_key] = (now_mono, watermark, deepcopy(facets))
    return {
        "ok": True,
        "items": rows,
        "total": total,
        "page": max(1, int(request.page or 1)),
        "page_size": request.limit,
        "offset": request.offset,
        "limit": request.limit,
        "revision": _revision(total, aggregate["latest"], rows),
        "facets": facets,
    }
