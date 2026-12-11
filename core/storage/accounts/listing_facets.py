"""账号列表的自排除分面及共享分页投影。"""
from __future__ import annotations

from typing import Any

from core.storage.accounts.listing_scope import _account_password_shared_page_eligible, _account_where
from core.storage.accounts.query import (
    _account_facet_expressions,
    _account_facet_predicates,
    _dynamic_offer_filter_values,
    _filter_values,
    _latest_account_drivers_cte_sql,
    _offer_legacy_values,
    _promotion_dynamic_facet_sql,
    _promotion_offer_values,
    _selected_promotion_match,
)
from core.storage.query_support import PageRequest


def _account_list_grouped_facets_eligible(
    *, archived: str, plan: str, q: str, date_from: str, date_to: str,
    filters: dict[str, str],
) -> bool:
    """Use the measured shape only for canonical unfiltered list scopes."""
    return (
        archived in {"0", "all"}
        and not any((plan, q, date_from, date_to))
        and not any(filters.values())
    )


def _account_list_grouped_facets_sql(
    accounts: str, base_clause: str, base_params: list[Any],
) -> tuple[str, list[Any]]:
    """Aggregate unchanged unfiltered facet projections without VALUES fanout."""
    expressions = _account_facet_expressions(
        fallback_driver_sql="__lad.driver",
    )
    dimensions = tuple(expressions)
    columns = ", ".join(
        f"{expression} AS {key}" for key, expression in expressions.items()
    )
    columns += ", a.id AS __account_id, a.account_snapshot_presence AS __snapshot_presence"
    gated = ", ".join(
        f"CASE WHEN TRUE THEN NULLIF(m.{dimension}, '') END AS __a2_dim_{index}"
        for index, dimension in enumerate(dimensions)
    )
    facet_cases = " ".join(
        f"WHEN GROUPING(__a2_dim_{index}) = 0 THEN '{dimension}'::text"
        for index, dimension in enumerate(dimensions)
    )
    value_cases = " ".join(
        f"WHEN GROUPING(__a2_dim_{index}) = 0 THEN __a2_dim_{index}"
        for index in range(len(dimensions))
    )
    grouping_sets = ", ".join(
        f"(__a2_dim_{index})" for index in range(len(dimensions))
    )
    sql = f"""WITH {_latest_account_drivers_cte_sql()}, base AS MATERIALIZED (
        SELECT {columns} FROM {accounts} a
          LEFT JOIN __latest_account_drivers __lad ON __lad.account_id = a.id
          {base_clause}
    ), __a2_matches AS NOT MATERIALIZED (
        SELECT b.* FROM base b
    ), __a2_gated AS NOT MATERIALIZED (
        SELECT {gated} FROM __a2_matches m
    ), __a2_grouped AS (
        SELECT CASE {facet_cases} END AS facet,
               CASE {value_cases} END AS value,
               COUNT(*) AS count
          FROM __a2_gated
         GROUP BY GROUPING SETS ({grouping_sets})
    )
    SELECT facet, value, count FROM __a2_grouped WHERE value IS NOT NULL"""
    sql = sql.replace(
        "SELECT facet, value, count FROM __a2_grouped WHERE value IS NOT NULL",
        """SELECT facet, value, count,
                      NULL::text AS offer_plan, NULL::text AS offer_kind,
                      NULL::numeric AS offer_percentage, NULL::numeric AS offer_periods,
                      NULL::text AS offer_period
                 FROM __a2_grouped WHERE value IS NOT NULL""",
    )
    dynamic_sql, dynamic_params = _promotion_dynamic_facet_sql(
        selected_values=[],
        selected_legacy_values=[],
        other_predicates=[],
        other_params=[],
    )
    return sql + dynamic_sql, [*base_params, *dynamic_params]


def _list_account_facet_query(
    accounts: str, request: PageRequest, *, archived: str, plan: str, q: str,
    date_from: str, date_to: str, clause: str, params: list[Any],
    page_projection: str = "",
    team_scope: str = "all",
    plus_scope: str = "all",
) -> tuple[str, list[Any], bool]:
    base_where, facet_params = _account_where(
        archived, "", q, date_from, date_to,
        {key: request.filters.get(key, "") for key in ("id", "email")},
        team_scope=team_scope, plus_scope=plus_scope,
    )
    base_clause = f" WHERE {' AND '.join(base_where)}" if base_where else ""
    if page_projection and _account_password_combined_facets_eligible(
        request, plan=plan, q=q, date_from=date_from, date_to=date_to,
    ):
        sql, values = _account_password_combined_facets_sql(
            accounts, request, base_clause, facet_params, page_projection,
        )
        return sql, values, True
    # 搜索结果与分面基集相同时，共用已物化的匹配账号，避免再次运行搜索谓词。
    share_search_scope = bool(q) and clause == base_clause and params == facet_params
    if _account_list_grouped_facets_eligible(
        archived=archived, plan=plan, q=q, date_from=date_from, date_to=date_to,
        filters=request.filters,
    ):
        facet_sql, facet_params = _account_list_grouped_facets_sql(
            accounts, base_clause, facet_params,
        )
    else:
        use_driver_cte = not (q or request.filters.get("id") or request.filters.get("email"))
        expressions = _account_facet_expressions(
            fallback_driver_sql="__lad.driver" if use_driver_cte else None,
        )
        facet_columns = ", ".join(f"{expression} AS {key}" for key, expression in expressions.items())
        promotion_match, promotion_params = _selected_promotion_match(
            request.filters, expressions, "a.id",
        )
        facet_columns += f", ({promotion_match}) AS __promotion_matches"
        facet_columns += ", a.id AS __account_id, a.account_snapshot_presence AS __snapshot_presence"
        latest_column = ""
        if share_search_scope:
            facet_columns += ", a.updated_at"
            latest_column = ", NULL::text AS latest"
            if page_projection:
                facet_columns += ", a.id"
        facet_values = ", ".join(f"('{key}', b.{key})" for key in expressions)
        facet_where = ["NULLIF(f.value, '') IS NOT NULL"]
        predicate_specs = _account_facet_predicates(
            plan, request.filters, {key: f"b.{key}" for key in expressions},
            account_ref="b.__account_id",
            snapshot_presence_ref="b.__snapshot_presence",
        )
        for key, predicate, values in predicate_specs:
            if key == "promotion":
                facet_where.append("(f.facet = %s OR b.__promotion_matches)")
                facet_params.append(key)
            else:
                facet_where.append(f"(f.facet = %s OR ({predicate}))")
                facet_params.extend((key, *values))
        dynamic_predicates = [
            predicate for key, predicate, _values in predicate_specs if key != "promotion"
        ]
        dynamic_params = [
            value for key, _predicate, values in predicate_specs if key != "promotion"
            for value in values
        ]
        dynamic_sql, dynamic_offer_params = _promotion_dynamic_facet_sql(
            selected_values=_dynamic_offer_filter_values(request.filters),
            selected_legacy_values=[
                value for value in _promotion_offer_values(request.filters)
                if value in _offer_legacy_values()
            ],
            other_predicates=dynamic_predicates,
            other_params=dynamic_params,
            include_latest=share_search_scope,
        )
        facet_params[:0] = promotion_params
        facet_params.extend(dynamic_offer_params)
        # 旧写法用 9 段 UNION ALL 重复扫描账号表，生产数据里的 extra_json 较大时，
        # facets 一项就要约 200 ms。这里先物化一次轻量投影，再展开各个维度聚合；
        # 复杂 JSON/正则表达式只计算一遍。每列统计保留其他列条件，仅忽略自身筛选；
        # 搜索、日期、ID、邮箱与归档范围始终生效，且不受当前页限制。
        driver_cte_prefix = f"{_latest_account_drivers_cte_sql()}, " if use_driver_cte else ""
        driver_join = " LEFT JOIN __latest_account_drivers __lad ON __lad.account_id = a.id" if use_driver_cte else ""
        facet_base = f"""WITH {driver_cte_prefix}base AS MATERIALIZED (
            SELECT {facet_columns} FROM {accounts} a{driver_join}
            {base_clause}
        )"""
        facet_summary = f"""
            SELECT f.facet, f.value, COUNT(*) AS count{latest_column},
                   NULL::text AS offer_plan, NULL::text AS offer_kind,
                   NULL::numeric AS offer_percentage, NULL::numeric AS offer_periods,
                   NULL::text AS offer_period
              FROM base b
              CROSS JOIN LATERAL (VALUES {facet_values}) AS f(facet, value)
             WHERE {' AND '.join(facet_where)}
             GROUP BY f.facet, f.value
        """
        if share_search_scope:
            facet_summary += (
                " UNION ALL SELECT NULL, NULL, COUNT(*), MAX(updated_at), "
                "NULL::text, NULL::text, NULL::numeric, NULL::numeric, NULL::text FROM base"
            )
        facet_summary += dynamic_sql
        facet_sql = f"{facet_base} {facet_summary}"
        if share_search_scope and page_projection:
            # 分页先从基集选取 ID，再读取宽字段和列表展示的历史注册驱动。
            # FULL JOIN 同时保留分页行与统计行，越界页也能收到完整统计。
            facet_sql = f"""{facet_base}, summary AS ({facet_summary}),
            page_ids AS MATERIALIZED (
                SELECT id FROM base ORDER BY id DESC LIMIT %s OFFSET %s
            )
            SELECT page.*, summary.*
              FROM (
                SELECT {page_projection}
                  FROM page_ids JOIN {accounts} a ON a.id = page_ids.id
              ) page
              FULL JOIN summary ON FALSE
             ORDER BY page.id DESC NULLS LAST
            """
            facet_params.extend((request.limit, request.offset))
    return facet_sql, facet_params, share_search_scope


def _account_password_combined_facets_eligible(request: PageRequest, **scope) -> bool:
    """仅需改密单列复用全范围密码事实，避免扩大高命中率筛选的投影。"""
    return (_filter_values(request.filters.get("password")) == ["change_required"]
            and _account_password_shared_page_eligible(request, **scope))


def _account_password_combined_facets_sql(
    accounts: str, request: PageRequest, base_clause: str, base_params: list[Any],
    page_projection: str,
) -> tuple[str, list[Any]]:
    """密码自排除统计读取全范围，其余分面只投影已匹配账号。"""
    password = _account_facet_expressions()["password"]
    expressions = {
        key: value for key, value in _account_facet_expressions().items()
        if key != "password"
    }
    columns = ", ".join(f"{value} AS {key}" for key, value in expressions.items())
    columns += ", a.id AS __account_id, a.account_snapshot_presence AS __snapshot_presence"
    values = ", ".join(f"('{key}', b.{key})" for key in expressions)
    static = ("NULL::text AS latest, NULL::text AS offer_plan, NULL::text AS offer_kind, "
              "NULL::numeric AS offer_percentage, NULL::numeric AS offer_periods, NULL::text AS offer_period")
    dynamic, dynamic_params = _promotion_dynamic_facet_sql(
        selected_values=[], selected_legacy_values=[], other_predicates=[],
        other_params=[], include_latest=True,
    )
    sql = f"""WITH password_seed AS MATERIALIZED (
        SELECT a.id, a.updated_at, {password} AS password FROM {accounts} a
        {base_clause}
    ), matched AS MATERIALIZED (
        SELECT id, updated_at FROM password_seed
         WHERE string_to_array(password, ',') && %s::text[]
    ), base AS MATERIALIZED (
        SELECT {columns} FROM matched m JOIN {accounts} a ON a.id=m.id
    ), summary AS (
        SELECT 'password'::text AS facet, password AS value, COUNT(*) AS count, {static}
          FROM password_seed GROUP BY password
        UNION ALL
        SELECT f.facet, f.value, COUNT(*) AS count, {static} FROM base b
        CROSS JOIN LATERAL (VALUES {values}) AS f(facet,value)
         WHERE NULLIF(f.value, '') IS NOT NULL GROUP BY f.facet, f.value
        {dynamic}
        UNION ALL SELECT NULL, NULL, COUNT(*), MAX(updated_at),
                         NULL, NULL, NULL::numeric, NULL::numeric, NULL FROM matched
    ), page_ids AS MATERIALIZED (
        SELECT id FROM matched ORDER BY id DESC LIMIT %s OFFSET %s
    )
    SELECT page.*, summary.* FROM (
        SELECT {page_projection} FROM page_ids JOIN {accounts} a ON a.id=page_ids.id
    ) page FULL JOIN summary ON FALSE ORDER BY page.id DESC NULLS LAST"""
    return sql, [*base_params, ["change_required"], *dynamic_params, request.limit, request.offset]
