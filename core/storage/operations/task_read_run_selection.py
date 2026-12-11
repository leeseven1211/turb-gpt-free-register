"""任务中心当前 Run 的选择与兼容连接 SQL。"""
from __future__ import annotations

from core.storage.operations import common as _common
from core.storage.operations.diagnostic_reads import stored_diagnostic_sql
from core.storage.operations.task_read_filters import _UNCONFIRMED_RESULT_STATUS_SQL


_TASK_LIST_RUN_FIELDS = (
    "id", "task_id", "run_no", "source_system", "source_id", "result_summary",
    "duration_ms", "error_category", "error_code", "effective_status",
    "effective_progress_stage", "effective_created_at", "effective_completed_at",
    "effective_created_at_sort", "effective_error_message", "effective_debug_pause",
    "diagnostic", "diagnostic_revision", "diagnostic_check", "legacy_failure_fields",
)


def _operation_task_run_columns_sql(
    fields: tuple[str, ...] | None = None, *, completion_overlay_alias: str | None = None,
    use_generated_cols: bool = False,
) -> str:
    """Only internal callers supply field names; source expressions stay shared."""
    if fields is None:
        return (
            f"rr.*, "
            f"{_common._compatibility_run_projection_sql(completion_overlay_alias=completion_overlay_alias)}"
        )
    if use_generated_cols:
        # 使用已落盘的生成列，避免在覆盖索引扫描中回表解压 result_summary JSONB。
        requested_status_sql = "NULLIF(rr.run_requested_status, '') AS requested_status"
    else:
        status_sql = _common._compatibility_run_status_sql(
            completion_overlay_alias=completion_overlay_alias,
        )
        # 仅在有效状态属于未确认回执集合时读取 result_summary，避免常规状态行解压 JSONB。
        requested_status_sql = (
            f"CASE WHEN LOWER(BTRIM(COALESCE(({status_sql})::text, ''))) "
            f"IN ({_UNCONFIRMED_RESULT_STATUS_SQL}) "
            f"THEN rr.result_summary->>'requested_status' END AS requested_status"
        )
    raw_fields = []
    for field in fields:
        if field.startswith('effective_'):
            continue
        if field == 'diagnostic_check':
            raw_fields.append(f"{stored_diagnostic_sql(run_alias='rr')} AS diagnostic_check")
        elif field == 'legacy_failure_fields':
            raw_fields.append("jsonb_build_object('failure_stage',rr.data->'failure_stage',"
                              "'failure_event_id',rr.data->'failure_event_id') AS legacy_failure_fields")
        else:
            raw_fields.append(requested_status_sql if field == 'requested_status' else f'rr.{field}')
    projected_fields = tuple(field for field in fields if field.startswith("effective_"))
    if projected_fields:
        raw_fields.append(_common._compatibility_run_projection_sql(
            fields=projected_fields, completion_overlay_alias=completion_overlay_alias,
        ))
    return ", ".join(raw_fields)


def _operation_task_indexed_run_join_sql(*, sort_only: bool = False, prefer_latest: bool = False) -> str:
    """仅在候选任务/当前页内按索引取Run，排序口径与历史查询相同。"""
    # 原生任务的有效排序时间恒为task.created_at；兼容任务才读取来源时间。
    predicate = " AND t.source_system IN ('registration_jobs','registration_chains','account_action_tasks')" if sort_only else ""
    fields = ("effective_created_at_sort",) if sort_only else _TASK_LIST_RUN_FIELDS
    active_order = ("" if prefer_latest else
                    f"CASE WHEN ({_common._compatibility_run_status_sql()}) IN ({_common._ACTIVE_RUN_STATUS_SQL}) "
                    "THEN 0 ELSE 1 END, ")
    return (
        f"LEFT JOIN LATERAL ("
        f"SELECT {_operation_task_run_columns_sql(fields)} "
        f"FROM {_common._table('operation_runs')} rr {_common._compatibility_run_joins_sql()} "
        f"WHERE rr.task_id=t.id{predicate} "
        f"ORDER BY {active_order}rr.run_no DESC, rr.id DESC LIMIT 1"
        f") {'sort_run' if sort_only else 'r'} ON TRUE "
    )


def _operation_task_running_candidates_cte_sql() -> str:
    """保守收集可能公开显示running的任务，再按原规则选其全部Run。"""
    return (
        "running_task_candidates AS MATERIALIZED ("
        f"SELECT rr.task_id AS id FROM {_common._table('operation_runs')} rr "
        f"WHERE rr.status IN ({_common._ACTIVE_RUN_STATUS_SQL}) OR "
        "LOWER(BTRIM(COALESCE(rr.status::text,'')))='running' OR "
        "rr.source_system IN ('registration_jobs','account_action_tasks') "
        f"UNION SELECT t.id FROM {_common._table('operation_tasks')} t WHERE "
        "LOWER(BTRIM(COALESCE(t.status::text,'')))='running')"
    )


def _operation_task_current_run_relation_sql(
    *, fields: tuple[str, ...] | None = None, running_candidates: bool = False,
    legacy_only: bool = False, include_run_count: bool = False,
    prefer_latest: bool = False,
) -> str:
    """Run 筛选和分面共享展示选择；内部查询仍保留活动运行优先。"""
    if fields and 'diagnostic_check' in fields:
        base_fields = tuple(dict.fromkeys((*[f for f in fields if f != 'diagnostic_check'], 'id')))
        winners = _operation_task_current_run_relation_sql(fields=base_fields, running_candidates=running_candidates,
                                                          legacy_only=legacy_only, include_run_count=include_run_count,
                                                          prefer_latest=prefer_latest)
        return (f"SELECT winner.*, {stored_diagnostic_sql(run_alias='selected_run')} AS diagnostic_check "
                f"FROM ({winners}) winner JOIN {_common._table('operation_runs')} selected_run ON selected_run.id=winner.id")
    candidate_join = (
        "JOIN running_task_candidates running_runs ON running_runs.id=rr.task_id "
        if running_candidates else ""
    )
    legacy_join = (
        f"JOIN {_common._table('operation_tasks')} legacy_tasks ON legacy_tasks.id=rr.task_id "
        "AND legacy_tasks.source_system IN ('registration_jobs','registration_chains','account_action_tasks') "
        if legacy_only else ""
    )
    overlay_alias = "completion_overlay"
    run_source = (
        f"FROM {_common._table('operation_runs')} rr {candidate_join}{legacy_join}"
        f"{_common._compatibility_run_joins_sql(completion_overlay_alias=overlay_alias, use_source_bigint_col=True)}"
    )
    run_count_select = ", COUNT(*) OVER (PARTITION BY task_id) AS run_count" if include_run_count else ""
    if fields and "effective_status" in fields:
        sort_by_legacy_time = "effective_created_at_sort" in fields
        derive_stage = "effective_progress_stage" in fields
        inner_fields = []
        for field in fields:
            if field == "effective_created_at_sort":
                inner_fields.append("effective_created_at")
            elif field == "effective_progress_stage":
                inner_fields.append("progress_stage")
            else:
                inner_fields.append(field)
        winner_fields = tuple(dict.fromkeys(inner_fields))
        projected = tuple(dict.fromkeys((*winner_fields, "run_no", "id")))
        active_order = ("" if prefer_latest else
                        f"CASE WHEN effective_status IN ({_common._ACTIVE_RUN_STATUS_SQL}) THEN 0 ELSE 1 END, ")
        # 先计算兼容状态和所需列。OFFSET 0 保留投影边界，避免将宽 JSON 送入排序；
        # 同一趟 task_id 排序内顺带用窗口函数统计 run_count，省去二次全表聚合。
        winner_query = (
            f"SELECT DISTINCT ON (task_id) {','.join(winner_fields)}{run_count_select} "
            f"FROM (SELECT {_operation_task_run_columns_sql(projected, completion_overlay_alias=overlay_alias, use_generated_cols=True)} "
            f"{run_source} OFFSET 0) projected_run "
            f"ORDER BY task_id, {active_order}run_no DESC, id DESC"
        )
        if sort_by_legacy_time or derive_stage:
            # 兼容时间与有效阶段仅在当前胜出 Run 上计算，避免废弃历史执行重复求值。
            time_expression = _common._compatibility_created_at_sort_sql("effective_created_at")
            stage_expression = (
                f"CASE WHEN effective_status='queued' THEN 'queued' "
                f"WHEN effective_status IN ({_common._TERMINAL_STATUS_SQL}) THEN 'complete' "
                f"ELSE progress_stage END"
            )
            columns = ",".join(
                f"{time_expression} AS {field}" if field == "effective_created_at_sort"
                else f"{stage_expression} AS {field}" if field == "effective_progress_stage"
                else field
                for field in fields
            )
            if include_run_count:
                columns += ", run_count"
            return f"SELECT {columns} FROM ({winner_query}) current_run"
        return winner_query
    raw_run_count_select = ", COUNT(*) OVER (PARTITION BY rr.task_id) AS run_count" if include_run_count else ""
    active_order = ("" if prefer_latest else
                    f"CASE WHEN ({_common._compatibility_run_status_sql(completion_overlay_alias=overlay_alias)}) "
                    f"IN ({_common._ACTIVE_RUN_STATUS_SQL}) THEN 0 ELSE 1 END, ")
    return (
        f"SELECT DISTINCT ON (rr.task_id) "
        f"{_operation_task_run_columns_sql(fields, completion_overlay_alias=overlay_alias)}{raw_run_count_select} "
        f"{run_source} "
        f"ORDER BY rr.task_id, {active_order}rr.run_no DESC, rr.id DESC"
    )


def _operation_task_current_run_join_sql(
    *, fields: tuple[str, ...] | None = None, running_candidates: bool = False,
    legacy_only: bool = False, include_run_count: bool = False,
    prefer_latest: bool = False,
) -> str:
    relation = _operation_task_current_run_relation_sql(
        fields=fields, running_candidates=running_candidates,
        legacy_only=legacy_only, include_run_count=include_run_count,
        prefer_latest=prefer_latest,
    )
    return f"LEFT JOIN ({relation}) r ON r.task_id=t.id"


def _operation_task_query_base(
    *, include_current_run: bool, include_run_count: bool, facet_cte: bool = False,
    current_run_fields: tuple[str, ...] | None = None, running_candidates: bool = False,
    current_run_include_run_count: bool = False,
    prefer_latest: bool = False,
) -> str:
    """Build the read-only task-list relation with only needed derived joins."""
    candidate_join = (
        "JOIN running_task_candidates running_tasks ON running_tasks.id=t.id "
        if running_candidates else ""
    )
    query = (
        f"FROM {_common._table('operation_tasks')} t "
        f"{candidate_join}"
        f"LEFT JOIN {_common._table('operation_batches')} b ON b.id=t.batch_id "
    )
    if include_run_count:
        if facet_cte:
            query += "LEFT JOIN facet_run_counts run_counts ON run_counts.task_id=t.id "
        else:
            query += (
                f"LEFT JOIN (SELECT rr.task_id, COUNT(*) AS run_count "
                f"FROM {_common._table('operation_runs')} rr GROUP BY rr.task_id"
                f") run_counts ON run_counts.task_id=t.id "
            )
    if include_current_run:
        query += (
            "LEFT JOIN facet_current_runs r ON r.task_id=t.id "
            if facet_cte else _operation_task_current_run_join_sql(
                fields=current_run_fields, running_candidates=running_candidates,
                include_run_count=current_run_include_run_count,
                prefer_latest=prefer_latest,
            )
        )
    return query
