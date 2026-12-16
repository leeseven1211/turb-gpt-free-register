"""任务列表计数、分页和分面读取。"""
from __future__ import annotations

from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations import common as _common
from core.storage.operations.task_reads_common import (
    _task_read_connection,
)
from core.storage.operations.task_read_filters import (
    _diagnostic_label_codes,
    _operation_task_where,
    _operation_facet_label,
)
from core.storage.operations.task_read_run_selection import (
    _TASK_LIST_RUN_FIELDS,
    _operation_task_run_columns_sql,
    _operation_task_indexed_run_join_sql,
    _operation_task_running_candidates_cte_sql,
    _operation_task_current_run_relation_sql,
    _operation_task_current_run_join_sql,
    _operation_task_query_base,
)
from core.storage.operations.task_read_facets import (
    _prepare_facets,
    _load_facets,
)
from core.storage.operations.task_read_page import (
    _project_page,
    _attach_plan_failure_summaries,
)


def list_tasks(
    *, page: int = 1, page_size: int = 50, task_type: str = "", status: str = "",
    source: str = "", q: str = "", batch_id: int | None = None, team_id: int | None = None, task_id: str = "",
    target: str = "", target_status: str = "", batch: str = "", run_count: str = "",
    stage: str = "", created_from: str = "", created_to: str = "", result: str = "",
    include_facets: bool = True, public_status: bool = False,
) -> dict:
    page = max(1, int(page or 1))
    page_size = max(1, min(200, int(page_size or 50)))
    check_diagnostics = bool(
        _diagnostic_label_codes(q) or _diagnostic_label_codes(result))
    running_candidates = (
        public_status
        and status == "running"
        and not include_facets and not check_diagnostics
        and batch_id is None
        and team_id is None
        and not any((
            task_type, source, q, task_id, target, target_status, batch,
            run_count, stage, created_from, created_to, result,
        ))
    )
    running_candidates_cte = (
        _operation_task_running_candidates_cte_sql() if running_candidates else ""
    )
    count_cte = f"WITH {running_candidates_cte} " if running_candidates else ""
    requested_status_expression = "r.requested_status" if public_status and not (q or result) else None
    run_count_expression = "COALESCE(r.run_count, 0)"
    filters = dict(
        task_type=task_type, status=status, source=source, q=q, batch_id=batch_id, team_id=team_id,
        task_id=task_id, target=target, target_status=target_status, batch=batch,
        run_count=run_count, stage=stage, created_from=created_from,
        created_to=created_to, result=result,
        run_count_expression=run_count_expression,
        public_status=public_status,
        requested_status_expression=requested_status_expression,
    )
    where, params = _operation_task_where(**filters)
    clause = f" WHERE {' AND '.join(where)}" if where else ""

    def uses_current_run(*, exclude: str = "", facet_name: str = "") -> bool:
        return bool(
            check_diagnostics or q
            or result
            or (status and exclude != "status")
            or (stage and exclude != "stage")
            or (public_status and target_status and exclude != "target_status")
            or (public_status and facet_name == "target_status")
            or facet_name in {"status", "stage"}
        )

    filter_run_fields = ("task_id", "effective_status", "effective_progress_stage")
    if check_diagnostics:
        filter_run_fields += ('diagnostic_check',)
    if q or result:
        filter_run_fields += ("result_summary", "effective_error_message")
    elif requested_status_expression:
        filter_run_fields += ("requested_status",)
    combined_filtered_query = bool(uses_current_run() or run_count)
    page_select_columns = """t.*, b.batch_uuid, b.title AS batch_title, b.batch_type,
                   r.id AS __current_run_id, r.effective_status AS __current_run_status,
                   r.effective_progress_stage AS __current_run_stage,
                   r.effective_created_at AS __current_run_created_at,
                   r.effective_completed_at AS __current_run_completed_at,
                   r.effective_debug_pause AS __current_run_debug_pause,
                   r.error_category AS __current_run_error_category,
                   r.error_code AS __current_run_error_code,
                   r.diagnostic, r.diagnostic_revision, r.diagnostic_check, r.legacy_failure_fields,
                   r.effective_error_message AS __current_run_error_message,
                   r.run_no AS last_run_no, r.duration_ms, r.result_summary,
                   r.source_system AS run_source_system, r.source_id AS run_source_id"""
    (
        facets, facet_columns, facet_values, facet_counts, facet_rows,
        facet_query_params, shared_where, shared_params,
    ) = _prepare_facets(
        filters=filters, include_facets=include_facets, public_status=public_status,
        requested_status_expression=requested_status_expression, run_count_expression=run_count_expression,
    )
    unified_filtered_facets = bool(combined_filtered_query and facet_rows)
    if not combined_filtered_query:
        count_from_sql = _operation_task_query_base(
            include_current_run=False,
            include_run_count=False,
            current_run_fields=filter_run_fields,
            running_candidates=running_candidates,
            prefer_latest=public_status,
        )
        # 先确定当前页任务ID，再加载这些任务的Run/次数/结果。原生任务按任务创建时间，
        # 兼容任务仍按所选 Run 的来源时间排序，选择规则与筛选/分面共用。
        candidate_from = (
            f"FROM {_common._table('operation_tasks')} t "
            if len(where) == 1 else
            f"FROM {_common._table('operation_tasks')} t "
            f"LEFT JOIN {_common._table('operation_batches')} b ON b.id=t.batch_id "
        )
        ordinary_clause = (clause + " AND " if clause else " WHERE ") + "t.source_system NOT IN ('registration_jobs','registration_chains','account_action_tasks')"
        legacy_clause = (clause + " AND " if clause else " WHERE ") + "t.source_system IN ('registration_jobs','registration_chains','account_action_tasks')"
        if len(where) == 1:
            # 仅有软删除条件的分页仅扫描兼容任务的 Run，避免把数万条原生任务 Run 混入归并。
            legacy_run_join = _operation_task_current_run_join_sql(
                fields=("task_id", "effective_status", "effective_created_at_sort"),
                legacy_only=True,
                prefer_latest=public_status,
            )
            legacy_sort = "r.effective_created_at_sort"
        else:
            legacy_run_join = _operation_task_indexed_run_join_sql(sort_only=True, prefer_latest=public_status)
            legacy_sort = "sort_run.effective_created_at_sort"
        offset = (page - 1) * page_size
        branch_limit = page_size + offset
        # 两个分支各自先取 Top-(limit+offset)，再归并取当前页，避免对全量任务联合排序。
        page_cte = (
            f"WITH page_ids AS MATERIALIZED (SELECT * FROM ("
            f"(SELECT t.id,t.created_at AS sort_at {candidate_from}{ordinary_clause} "
            f"ORDER BY t.created_at DESC,t.id DESC LIMIT %s) "
            f"UNION ALL "
            f"(SELECT t.id,COALESCE({legacy_sort},t.created_at) AS sort_at "
            f"{candidate_from}{legacy_run_join}{legacy_clause} "
            f"ORDER BY COALESCE({legacy_sort},t.created_at) DESC,t.id DESC LIMIT %s)"
            f") candidates ORDER BY sort_at DESC,id DESC LIMIT %s OFFSET %s) "
        )
        page_params = (*params, branch_limit, *params, branch_limit, page_size, offset)
        page_from_sql = (f"FROM page_ids selected JOIN {_common._table('operation_tasks')} t ON t.id=selected.id "
                         f"LEFT JOIN {_common._table('operation_batches')} b ON b.id=t.batch_id "
                         + _operation_task_indexed_run_join_sql(prefer_latest=public_status))
    elif unified_filtered_facets:
        # 筛选+分面共用同一份 facet_current_runs 物化投影，避免对 5 万+ Run 做两次全量 DISTINCT ON 归并。
        candidate_fields = tuple(dict.fromkeys((*filter_run_fields, "id", "effective_created_at_sort")))
        shared_from = _operation_task_query_base(
            include_current_run=True, include_run_count=False, facet_cte=True,
            running_candidates=running_candidates,
            prefer_latest=public_status,
        )
        page_cte_prefix = f"{running_candidates_cte}, " if running_candidates else ""
        combined_sql = (
            f"WITH {page_cte_prefix}facet_current_runs AS MATERIALIZED ("
            f"{_operation_task_current_run_relation_sql(fields=candidate_fields, running_candidates=running_candidates, include_run_count=True, prefer_latest=public_status)}), "
            f"matched AS MATERIALIZED ("
            f"SELECT t.id,r.id AS current_run_id,"
            f"COALESCE(r.effective_created_at_sort,t.created_at) AS sort_at,"
            f"{run_count_expression} AS run_count "
            f"{shared_from}{clause}), "
            f"totals AS (SELECT COUNT(*) AS n FROM matched), "
            f"page_ids AS MATERIALIZED ("
            f"SELECT * FROM matched ORDER BY sort_at DESC,id DESC LIMIT %s OFFSET %s), "
            f"page_rows AS ("
            f"SELECT {page_select_columns}, selected.run_count AS run_count, selected.sort_at AS __sort_at "
            f"FROM page_ids selected JOIN {_common._table('operation_tasks')} t ON t.id=selected.id "
            f"LEFT JOIN {_common._table('operation_batches')} b ON b.id=t.batch_id "
            f"LEFT JOIN LATERAL (SELECT {_operation_task_run_columns_sql(_TASK_LIST_RUN_FIELDS)} "
            f"FROM {_common._table('operation_runs')} rr {_common._compatibility_run_joins_sql(use_source_bigint_col=True)} "
            f"WHERE rr.id=selected.current_run_id LIMIT 1) r ON TRUE), "
            f"facet_candidates AS MATERIALIZED (SELECT {','.join(facet_columns)} "
            f"{shared_from} WHERE {' AND '.join(shared_where)}), "
            f"facet_groups AS (SELECT {','.join(facet_values)},{','.join(facet_counts)} "
            f"FROM facet_candidates GROUP BY {','.join(facet_values)}), "
            f"facet_expanded AS ("
            f"SELECT expanded.facet,expanded.value,SUM(expanded.count)::bigint AS count "
            f"FROM facet_groups candidate CROSS JOIN LATERAL "
            f"(VALUES {','.join(facet_rows)}) expanded(facet,value,count) "
            f"WHERE expanded.count > 0 AND NULLIF(expanded.value,'') IS NOT NULL "
            f"GROUP BY 1,2) "
            f"SELECT 'total' AS __row_kind, NULL::timestamptz AS __ord_time, NULL::bigint AS __ord_id, "
            f"NULL::text AS __facet, NULL::text AS __value, n::bigint AS __count, NULL::jsonb AS __payload FROM totals "
            f"UNION ALL "
            f"SELECT 'page', __sort_at, id, NULL, NULL, NULL, to_jsonb(page_rows) FROM page_rows "
            f"UNION ALL "
            f"SELECT 'facet', NULL, NULL, facet, value, count, NULL FROM facet_expanded "
            f"ORDER BY __row_kind, __ord_time DESC NULLS LAST, __ord_id DESC NULLS LAST, __facet, __value"
        )
        page_params = (*params, page_size, (page - 1) * page_size, *facet_query_params, *shared_params)
    else:
        # 单条查询一次完成当前胜出 Run 选择、条件过滤、总数统计与分页切片，
        # 避免对全量历史重复执行两次 DISTINCT ON (task_id) 归并；空页仍返回精确总数。
        candidate_fields = (*filter_run_fields, "id", "effective_created_at_sort")
        candidate_from = _operation_task_query_base(
            include_current_run=True, include_run_count=False,
            current_run_fields=candidate_fields,
            running_candidates=running_candidates,
            current_run_include_run_count=bool(run_count),
            prefer_latest=public_status,
        )
        page_cte_prefix = f"{running_candidates_cte}, " if running_candidates else ""
        combined_sql = (
            f"WITH {page_cte_prefix}matched AS MATERIALIZED ("
            f"SELECT t.id,r.id AS current_run_id,"
            f"COALESCE(r.effective_created_at_sort,t.created_at) AS sort_at,"
            f"{run_count_expression if run_count else 'NULL::bigint'} AS run_count "
            f"{candidate_from}{clause}), "
            f"totals AS (SELECT COUNT(*) AS n FROM matched), "
            f"page_ids AS MATERIALIZED ("
            f"SELECT * FROM matched ORDER BY sort_at DESC,id DESC LIMIT %s OFFSET %s), "
            f"page_rows AS ("
            f"SELECT {page_select_columns}, selected.run_count AS run_count, selected.sort_at AS __sort_at "
            f"FROM page_ids selected JOIN {_common._table('operation_tasks')} t ON t.id=selected.id "
            f"LEFT JOIN {_common._table('operation_batches')} b ON b.id=t.batch_id "
            f"LEFT JOIN LATERAL (SELECT {_operation_task_run_columns_sql(_TASK_LIST_RUN_FIELDS)} "
            f"FROM {_common._table('operation_runs')} rr {_common._compatibility_run_joins_sql(use_source_bigint_col=True)} "
            f"WHERE rr.id=selected.current_run_id LIMIT 1) r ON TRUE) "
            f"SELECT totals.n AS __total_count, page_rows.* "
            f"FROM totals LEFT JOIN page_rows ON TRUE "
            f"ORDER BY page_rows.__sort_at DESC, page_rows.id DESC"
        )
        page_params = (*params, page_size, (page - 1) * page_size)
    with _task_read_connection() as conn, conn.cursor() as cur:
        if public_status and _common._SETTLEMENT_CONNECTION.get() is None:
            # 公开列表的兼容 Run 投影和筛选统计会触发秒级 JIT 编译。
            # 只作用于本次独立读取事务，结算事务沿用调用方的设置。
            cur.execute("SET LOCAL jit = off")
        if unified_filtered_facets:
            cur.execute(combined_sql, page_params)
            total = 0
            raw_page_rows = []
            for row in cur.fetchall():
                kind = row["__row_kind"]
                if kind == "total":
                    total = int(row["__count"] or 0)
                elif kind == "page":
                    payload = dict(row["__payload"] or {})
                    payload.pop("__sort_at", None)
                    if payload.get("id") is not None:
                        raw_page_rows.append(payload)
                elif kind == "facet":
                    name = str(row["__facet"])
                    facets[name].append({"value": str(row["__value"] or ""), "count": int(row["__count"] or 0),
                                         **_operation_facet_label(name, row['__value'])})
        elif combined_filtered_query:
            cur.execute(combined_sql, page_params)
            fetched_rows = cur.fetchall()
            total = int(fetched_rows[0]["__total_count"]) if fetched_rows else 0
            raw_page_rows = []
            for raw_row in fetched_rows:
                row_copy = dict(raw_row)
                row_copy.pop("__total_count", None)
                row_copy.pop("__sort_at", None)
                if row_copy.get("id") is not None:
                    raw_page_rows.append(row_copy)
        else:
            cur.execute(f"{count_cte}SELECT COUNT(*) AS n {count_from_sql}{clause}", params)
            total = int(cur.fetchone()["n"])
            cur.execute(f"""
                {page_cte}
                SELECT {page_select_columns}, NULL::bigint AS run_count
                {page_from_sql}
                ORDER BY selected.sort_at DESC,t.id DESC
                """,
                page_params,
            )
            raw_page_rows = [dict(raw_row) for raw_row in cur.fetchall()]
        items = _project_page(cur, raw_page_rows, public_status=public_status, run_count=run_count,
                              unified_filtered_facets=unified_filtered_facets)
        if facet_rows and not unified_filtered_facets:
            facets = _load_facets(
                cur, facets, filters=filters, public_status=public_status,
                filter_run_fields=filter_run_fields, facet_columns=facet_columns,
                facet_values=facet_values, facet_counts=facet_counts, facet_rows=facet_rows,
                facet_query_params=facet_query_params, shared_where=shared_where, shared_params=shared_params,
            )
        _attach_plan_failure_summaries(items, conn=conn)
        _common._attach_admission_wait(items, conn=conn)
        from core.storage.operations.team_wait_reads import attach_team_waiting_reason
        attach_team_waiting_reason(items, conn=conn)
        bulk_execution.attach_context(bulk_fact_work(conn), items)
    return {"ok": True, "items": items, "total": total, "page": page, "page_size": page_size,
            **({"facets": facets} if include_facets else {})}
