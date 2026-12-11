"""构造运行列表的兼容来源 SQL，沿用调用方的仓储作用域。"""
from __future__ import annotations

from typing import Iterable


def _compatibility_run_status_sql(
    owner, *, run_alias: str = "rr", registration_alias: str = "registration_job",
    account_alias: str = "account_task", completion_overlay_alias: str | None = None,
) -> str:
    """Read the source status for compatibility runs before trusting projection rows."""
    return (
        f"CASE "
        f"WHEN {owner._registration_completion_overlay_sql(run_alias, registration_alias, completion_overlay_alias=completion_overlay_alias)} "
        f"THEN {run_alias}.status "
        f"WHEN {run_alias}.source_system='registration_jobs' AND {registration_alias}.id IS NOT NULL "
        f"THEN CASE WHEN {registration_alias}.status='pending' THEN 'queued' ELSE {registration_alias}.status END "
        f"WHEN {run_alias}.source_system='account_action_tasks' AND {account_alias}.id IS NOT NULL "
        f"THEN CASE WHEN {account_alias}.status='pending' THEN 'queued' ELSE {account_alias}.status END "
        f"ELSE {run_alias}.status END"
    )


def _registration_completion_overlay_sql(
    owner, run_alias: str, registration_alias: str, *, completion_overlay_alias: str | None = None,
) -> str:
    """注册主体终态后，已关联子任务的执行汇总优先于旧 Job 状态。"""
    if completion_overlay_alias:
        return (
            f"({run_alias}.source_system='registration_jobs' "
            f"AND {registration_alias}.status IN ('success','partial_success') "
            f"AND {completion_overlay_alias}.id IS NOT NULL)"
        )
    return (
        f"({run_alias}.source_system='registration_jobs' "
        f"AND {registration_alias}.status IN ('success','partial_success') "
        f"AND {run_alias}.data ? 'completion_handoff' "
        f"AND {run_alias}.result_summary ? 'completion_handoff' "
        f"AND NOT EXISTS (SELECT 1 FROM {owner._table('operation_runs')} completion_newer "
        f"WHERE completion_newer.task_id={run_alias}.task_id "
        f"AND (completion_newer.run_no,completion_newer.id)>({run_alias}.run_no,{run_alias}.id)))"
    )


def _completion_handoff_runs_join_sql(
    owner, *, run_alias: str = "rr", alias: str = "completion_overlay",
) -> str:
    """利用部分索引 idx_operation_runs_completion_child 预筛交接 Run，避免全表解压 data。"""
    runs_table = owner._table("operation_runs")
    return (
        f"LEFT JOIN ("
        f"SELECT ch.id FROM {runs_table} ch "
        f"WHERE ch.source_system='registration_jobs' "
        f"AND ch.data ? 'completion_handoff' "
        f"AND ch.result_summary ? 'completion_handoff' "
        f"AND NOT EXISTS (SELECT 1 FROM {runs_table} completion_newer "
        f"WHERE completion_newer.task_id=ch.task_id "
        f"AND (completion_newer.run_no,completion_newer.id)>(ch.run_no,ch.id))"
        f") {alias} ON {alias}.id={run_alias}.id"
    )


def _compatibility_created_at_sort_sql(owner, value_sql: str) -> str:
    """将兼容来源的时间文本按原时区约定转换成排序时间。"""
    local_offset = owner.datetime.now().astimezone().utcoffset() or owner.timedelta(0)
    offset_seconds = int(local_offset.total_seconds())
    offset_sign = "+" if offset_seconds >= 0 else "-"
    offset_seconds = abs(offset_seconds)
    offset_hours, offset_remainder = divmod(offset_seconds, 3600)
    offset_minutes = offset_remainder // 60
    local_timezone_sql = f"INTERVAL '{offset_sign}{offset_hours:02d}:{offset_minutes:02d}'"
    text_sql = f"NULLIF(({value_sql})::text, '')"
    return (
        f"CASE WHEN {text_sql} IS NULL THEN NULL "
        f"WHEN {text_sql} ~* '(Z|[+-][0-9]{{2}}:?[0-9]{{2}})$' "
        f"THEN {text_sql}::timestamptz "
        f"ELSE ({text_sql}::timestamp AT TIME ZONE {local_timezone_sql}) END"
    )


def _compatibility_run_projection_sql(
    owner, *, run_alias: str = "rr", registration_alias: str = "registration_job",
    account_alias: str = "account_task", fields: Iterable[str] | None = None,
    completion_overlay_alias: str | None = None,
) -> str:
    """Project requested source-backed fields, keeping one definition per field."""
    status_sql = owner._compatibility_run_status_sql(
        run_alias=run_alias, registration_alias=registration_alias, account_alias=account_alias,
        completion_overlay_alias=completion_overlay_alias,
    )
    stage_sql = (
        f"CASE WHEN ({status_sql})='queued' THEN 'queued' "
        f"WHEN ({status_sql}) IN ({owner._TERMINAL_STATUS_SQL}) THEN 'complete' "
        f"ELSE {run_alias}.progress_stage END"
    )
    created_at_sql = (
        f"CASE "
        f"WHEN {run_alias}.source_system='registration_jobs' AND {registration_alias}.id IS NOT NULL "
        f"THEN {registration_alias}.created_at "
        f"WHEN {run_alias}.source_system='account_action_tasks' AND {account_alias}.id IS NOT NULL "
        f"THEN {account_alias}.queued_at "
        f"ELSE NULL END"
    )
    overlay_sql = owner._registration_completion_overlay_sql(
        run_alias, registration_alias, completion_overlay_alias=completion_overlay_alias,
    )
    expressions = {
        "effective_status": status_sql,
        "effective_progress_stage": stage_sql,
        "effective_created_at": created_at_sql,
        "effective_started_at": (
            f"CASE "
            f"WHEN {run_alias}.source_system='registration_jobs' AND {registration_alias}.id IS NOT NULL "
            f"THEN COALESCE(NULLIF({registration_alias}.data->>'started_at', ''), {run_alias}.started_at::text) "
            f"WHEN {run_alias}.source_system='account_action_tasks' AND {account_alias}.id IS NOT NULL "
            f"THEN COALESCE(NULLIF({account_alias}.started_at, ''), {run_alias}.started_at::text) "
            f"ELSE {run_alias}.started_at::text END"
        ),
        "effective_completed_at": (
            f"CASE "
            f"WHEN {overlay_sql} "
            f"THEN {run_alias}.completed_at::text "
            f"WHEN {run_alias}.source_system='registration_jobs' AND {registration_alias}.id IS NOT NULL "
            f"THEN NULLIF({registration_alias}.data->>'completed_at', '') "
            f"WHEN {run_alias}.source_system='account_action_tasks' AND {account_alias}.id IS NOT NULL "
            f"THEN NULLIF({account_alias}.finished_at, '') "
            f"ELSE {run_alias}.completed_at::text END"
        ),
        "effective_created_at_sort": owner._compatibility_created_at_sort_sql(created_at_sql),
        "effective_error_message": (
            f"CASE "
            f"WHEN {overlay_sql} "
            f"THEN {run_alias}.error_message "
            f"WHEN {run_alias}.source_system='registration_jobs' AND {registration_alias}.id IS NOT NULL "
            f"THEN {registration_alias}.data->>'error_message' "
            f"WHEN {run_alias}.source_system='account_action_tasks' AND {account_alias}.id IS NOT NULL "
            f"THEN {account_alias}.error "
            f"ELSE {run_alias}.error_message END"
        ),
        "effective_debug_pause": (
            f"CASE WHEN {run_alias}.source_system='registration_jobs' "
            f"AND {registration_alias}.data->>'debug_state'='paused' "
            f"THEN jsonb_build_object('state', 'paused', "
            f"'paused_at', {registration_alias}.data->>'debug_paused_at', "
            f"'hold_until', {registration_alias}.data->>'debug_hold_until') "
            f"ELSE NULL END"
        ),
    }
    selected = expressions if fields is None else dict.fromkeys(fields)
    return ", ".join(f"{expressions[name]} AS {name}" for name in selected)


def _compatibility_source_bigint_sql(run_alias: str, source_system: str) -> str:
    """将兼容来源 ID 安全转为 BIGINT，保持主键索引可用且与文本精确匹配等价。"""
    return (
        f"CASE WHEN {run_alias}.source_system='{source_system}' "
        f"AND {run_alias}.source_id ~ '^-?(0|[1-9][0-9]{{0,18}})$' "
        f"AND pg_input_is_valid({run_alias}.source_id, 'bigint') "
        f"THEN ({run_alias}.source_id)::bigint END"
    )


def _compatibility_run_joins_sql(
    owner, *, run_alias: str = "rr", completion_overlay_alias: str | None = None,
    use_source_bigint_col: bool = False,
    registration_table: str | None = None, account_table: str | None = None,
) -> str:
    if use_source_bigint_col:
        registration_id_sql = f"CASE WHEN {run_alias}.source_system='registration_jobs' THEN {run_alias}.run_source_bigint END"
        account_task_id_sql = f"CASE WHEN {run_alias}.source_system='account_action_tasks' THEN {run_alias}.run_source_bigint END"
    else:
        registration_id_sql = owner._compatibility_source_bigint_sql(run_alias, "registration_jobs")
        account_task_id_sql = owner._compatibility_source_bigint_sql(run_alias, "account_action_tasks")
    overlay_join = (
        f" {owner._completion_handoff_runs_join_sql(run_alias=run_alias, alias=completion_overlay_alias)}"
        if completion_overlay_alias else ""
    )
    return (
        f"LEFT JOIN {registration_table or owner.postgres_store.qualified(owner.record_store.JOBS.name)} registration_job "
        f"ON registration_job.id={registration_id_sql} "
        f"LEFT JOIN {account_table or owner._table('account_action_tasks')} account_task "
        f"ON account_task.id={account_task_id_sql}{overlay_join}"
    )
