"""批量账号选择范围的匹配数量与分面。"""
from __future__ import annotations

from core.storage import records as record_store
from core.storage.accounts.query import (
    _account_facet_expressions,
    _account_facet_predicates,
    _dynamic_offer_filter_values,
    _latest_account_drivers_cte_sql,
    _offer_legacy_values,
    _promotion_dynamic_facet_sql,
    _promotion_offer_values,
    _selected_promotion_match,
    compile_account_predicates as _compile_account_predicates,
)
from core.storage.query_support import _connect, _facet_dict, _q
from sqlalchemy import func, select
from sqlalchemy.orm import aliased
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.session import orm_session


def account_query_facets(spec: dict, *, exclude_sales: bool = False) -> dict:
    """批量创建页按需读取窄列选项，共用列表的自排除列语义。"""
    from core.accounts.query import normalize_query
    normalized = normalize_query(spec)
    from core.storage.accounts.query_scope import resolve_query_scope
    query_scope = resolve_query_scope(normalized, exclude_sales=exclude_sales)
    filters = {key: ",".join(value) if isinstance(value, list) else value for key, value in normalized["filters"].items()}
    where, params = _compile_account_predicates(normalized["archived"], "", normalized["q"],
        normalized["date_from"], normalized["date_to"], {key: filters.get(key, "") for key in ("id", "email")},
        team_scope=normalized["team_scope"], plus_scope=normalized["plus_scope"], exclude_sales=exclude_sales,
        scope=query_scope)
    use_driver_cte = not (normalized["q"] or filters.get("id") or filters.get("email"))
    expressions = _account_facet_expressions(
        fallback_driver_sql="__lad.driver" if use_driver_cte else None,
    )
    predicates = ["NULLIF(f.value, '') IS NOT NULL"]
    predicate_specs = _account_facet_predicates(
        ",".join(normalized["plan"]), filters, {key: f"b.{key}" for key in expressions},
        account_ref="b.__account_id",
        snapshot_presence_ref="b.__snapshot_presence",
    )
    for key, predicate, values in predicate_specs:
        if key == "promotion":
            predicates.append("(f.facet = %s OR b.__promotion_matches)")
            params.append(key)
        else:
            predicates.append(f"(f.facet = %s OR ({predicate}))")
            params.extend((key, *values))
    promotion_match, promotion_params = _selected_promotion_match(
        filters, expressions, "a.id",
    )
    columns = ", ".join(f"{expression} AS {key}" for key, expression in expressions.items())
    columns += f", ({promotion_match}) AS __promotion_matches"
    columns += ", a.id AS __account_id, a.account_snapshot_presence AS __snapshot_presence"
    facet_values = ", ".join(f"('{key}',b.{key})" for key in expressions)
    dynamic_predicates = [
        predicate for key, predicate, _values in predicate_specs if key != "promotion"
    ]
    dynamic_params = [
        value for key, _predicate, values in predicate_specs if key != "promotion" for value in values
    ]
    dynamic_sql, dynamic_offer_params = _promotion_dynamic_facet_sql(
        selected_values=_dynamic_offer_filter_values(filters),
        selected_legacy_values=[
            value for value in _promotion_offer_values(filters)
            if value in _offer_legacy_values()
        ],
        other_predicates=dynamic_predicates,
        other_params=dynamic_params,
    )
    static_columns = (
        "NULL::text AS offer_plan, NULL::text AS offer_kind, "
        "NULL::numeric AS offer_percentage, NULL::numeric AS offer_periods, "
        "NULL::text AS offer_period"
    )
    driver_cte_prefix = f"{_latest_account_drivers_cte_sql()}, " if use_driver_cte else ""
    driver_join = " LEFT JOIN __latest_account_drivers __lad ON __lad.account_id = a.id" if use_driver_cte else ""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL jit = off")
        cur.execute(f"""WITH {driver_cte_prefix}base AS MATERIALIZED (SELECT {columns}
            FROM {_q(record_store.ACCOUNTS)} a{driver_join}
            WHERE {' AND '.join(where) or 'TRUE'})
            SELECT f.facet,f.value,COUNT(*) AS count,{static_columns} FROM base b
            CROSS JOIN LATERAL (VALUES {facet_values}) AS f(facet,value)
            WHERE {' AND '.join(predicates)} GROUP BY f.facet,f.value
            {dynamic_sql}""", (*promotion_params, *params, *dynamic_offer_params))
        return _facet_dict(cur.fetchall())


def account_query_count(spec: dict, *, exclude_sales: bool = False) -> int:
    """与列表同一套谓词，只返回命中总数，供批量创建页显示实时范围。"""
    from core.storage.accounts.query import compile_query
    try:
        sql, params = compile_query(spec, strict=False, exclude_sales=exclude_sales)
    except Exception:
        return 0
    account = aliased(record_model(record_store.ACCOUNTS), name='a')
    statement = select(func.count()).select_from(account).where(trusted_clause(sql, params))
    with _connect() as conn, orm_session(conn) as session:
        return int(session.scalar(statement) or 0)


def account_query_cache_identity() -> str:
    """返回当前账号查询事实域的不可逆缓存标识，不向调用方返回连接配置。"""
    import hashlib
    import json
    from core.storage import postgres
    identity = json.dumps([postgres.database_url(), postgres.schema_name()], ensure_ascii=False)
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()
