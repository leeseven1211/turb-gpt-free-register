"""统一任务列表与分面的筛选条件。"""
from __future__ import annotations

from typing import Any
from core.operations.diagnostics.catalog import REASONS
from core.storage.operations.result_projection import public_result_status_sql
from core.operations.presentation import UNCONFIRMED_RESULT_STATUSES, public_result_status
from core.operations.stages import stage_label
from core.storage.operations import common as _common


_UNCONFIRMED_RESULT_STATUS_SQL = ",".join(
    repr(value) for value in sorted(UNCONFIRMED_RESULT_STATUSES)
)


def _diagnostic_label_codes(value: str) -> list[str]:
    """可见标签解析为有界目录键；原文匹配与原因匹配在数据库中并列。"""
    needle = str(value or '').strip().casefold()
    if not needle:
        return []
    return sorted(code for code, reason in REASONS.items()
                  if needle in reason.short_label.casefold() or needle == code.casefold())


def _team_target_match_sql() -> str:
    """主任务匹配固定成员或同 Team 后代的账号、邮箱，不递归读取执行树。"""
    return (
        "(t.source_system='team_management' AND ("
        f"EXISTS (SELECT 1 FROM {_common._table('operation_tasks')} child "
        "WHERE (child.root_task_id=t.id OR child.parent_task_id=t.id) "
        "AND child.id<>t.id AND child.source_system='team_management' "
        "AND child.task_deleted_by_user IS FALSE "
        "AND (child.team_id IS NOT DISTINCT FROM t.team_id OR t.team_id IS NULL) "
        "AND (COALESCE(child.email_snapshot,'') ILIKE %s OR CAST(child.account_id AS TEXT) ILIKE %s "
        "OR CAST(child.attempt_id AS TEXT) ILIKE %s OR CAST(child.target_id AS TEXT) ILIKE %s)) "
        "OR EXISTS (SELECT 1 FROM jsonb_each(CASE WHEN jsonb_typeof(t.data->'member_pages')='object' "
        "THEN t.data->'member_pages' ELSE '{}'::jsonb END) member_page "
        "CROSS JOIN LATERAL jsonb_array_elements(CASE WHEN jsonb_typeof(member_page.value)='array' "
        "THEN member_page.value ELSE '[]'::jsonb END) member "
        "WHERE member->>'email' ILIKE %s OR member->>'account_id' ILIKE %s) "
        "OR t.data->>'manager_account_id' ILIKE %s))"
    )


def _operation_task_where(
    *, task_type: str = "", status: str = "", source: str = "", q: str = "",
    batch_id: int | None = None, team_id: int | None = None, task_id: str = "", target: str = "",
    target_status: str = "", batch: str = "", run_count: str = "",
    stage: str = "", created_from: str = "", created_to: str = "", result: str = "",
    exclude: str = "", run_count_expression: str | None = None, public_status: bool = False,
    requested_status_expression: str | None = None, only: frozenset[str] | None = None,
) -> tuple[list[str], list[Any]]:
    """Build the shared task-list predicate, optionally leaving one facet unfiltered."""
    where: list[str] = []
    params: list[Any] = []

    def add(name: str, expression: str, *values: Any) -> None:
        if exclude != name and (only is None or name in only):
            where.append(expression)
            params.extend(values)

    visibility = "t.task_deleted_by_user IS FALSE"
    if public_status:
        # 公开列表按 Team 操作展示。父任务失联或已删除时保留子任务入口，
        # 内部读取仍能获得完整父子任务集合，详情也继续使用原任务 ID。
        visibility += (
            " AND (t.source_system<>'team_management' OR t.parent_task_id IS NULL "
            f"OR NOT EXISTS (SELECT 1 FROM {_common._table('operation_tasks')} main_task "
            "WHERE main_task.id=t.parent_task_id AND main_task.id<>t.id "
            "AND main_task.source_system='team_management' "
            "AND main_task.task_deleted_by_user IS FALSE "
            "AND (main_task.team_id IS NOT DISTINCT FROM t.team_id OR main_task.team_id IS NULL)))"
        )
    add("visibility", visibility)
    if task_type:
        selected_types = list(dict.fromkeys(part.strip() for part in str(task_type).split(",") if part.strip()))
        if selected_types:
            add("task_type", "t.task_type = ANY(%s)", selected_types)
    # ``r`` is the current run selected by the list query below.  Filtering on
    # it keeps a logical task out of terminal facets while a retry is active.
    status_expression = "COALESCE(r.effective_status, t.status)"
    target_expression = "t.target_status"
    if public_status:
        status_expression = public_result_status_sql(
            status_expression, "r.result_summary", requested_status_expression=requested_status_expression,
        )
        target_expression = public_result_status_sql(
            target_expression, "r.result_summary", requested_status_expression=requested_status_expression,
        )
    add("status", f"({status_expression})=%s", public_result_status(status) if public_status else str(status)) if status else None
    add("source", "t.source_system=%s", str(source)) if source else None
    if batch_id:
        add(
            "batch_id",
            f"(t.batch_id=%s OR EXISTS (SELECT 1 FROM {_common._table('operation_batch_items')} item "
            "WHERE item.batch_id=%s AND item.task_id=t.id))",
            int(batch_id), int(batch_id),
        )
    if team_id is not None:
        add("team_id", "t.team_id=%s", int(team_id))

    if q:
        needle = f"%{str(q).strip()}%"
        reason_codes = _diagnostic_label_codes(q)
        team_match = f" OR {_team_target_match_sql()}" if public_status else ""
        add(
            "q",
            "("
            "t.email_snapshot ILIKE %s OR CAST(t.account_id AS TEXT) ILIKE %s "
            "OR CAST(t.attempt_id AS TEXT) ILIKE %s OR CAST(t.target_id AS TEXT) ILIKE %s "
            "OR CAST(t.id AS TEXT) ILIKE %s OR COALESCE(t.error_message, '') ILIKE %s "
            "OR COALESCE(b.title, '') ILIKE %s OR COALESCE(t.trigger, '') ILIKE %s "
            "OR COALESCE(r.effective_error_message, '') ILIKE %s "
            "OR CONCAT_WS(' ', r.result_summary->>'error', r.result_summary->>'message', "
            "r.result_summary->>'summary', r.result_summary->>'reason', "
            "r.result_summary->>'email', r.result_summary->>'cause_code', "
            "r.result_summary->>'marker') ILIKE %s"
            + (" OR r.diagnostic_check #>> '{primary,reason_code}' = ANY(%s)" if reason_codes else "") + team_match +
            ")",
            needle, needle, needle, needle, needle, needle, needle, needle, needle, needle,
            *([reason_codes] if reason_codes else []),
            *([needle] * 7 if public_status else []),
        )
    if task_id:
        value = str(task_id).strip().lstrip("#")
        add("task_id", "CAST(t.id AS TEXT) ILIKE %s", f"%{value}%") if value else None
    if target:
        needle = f"%{str(target).strip()}%"
        team_match = f" OR {_team_target_match_sql()}" if public_status else ""
        add(
            "target",
            "("
            "COALESCE(t.email_snapshot, '') ILIKE %s OR CAST(t.account_id AS TEXT) ILIKE %s "
            "OR CAST(t.attempt_id AS TEXT) ILIKE %s OR CAST(t.target_id AS TEXT) ILIKE %s"
            + team_match + ")",
            needle, needle, needle, needle,
            *([needle] * 7 if public_status else []),
        )
    if target_status:
        add("target_status", f"({target_expression})=%s", public_result_status(target_status) if public_status else str(target_status))
    if batch:
        needle = f"%{str(batch).strip()}%"
        add(
            "batch",
            "(COALESCE(b.title, '') ILIKE %s OR COALESCE(b.batch_uuid, '') ILIKE %s OR COALESCE(t.trigger, '') ILIKE %s)",
            needle, needle, needle,
        )
    if run_count:
        value = str(run_count).strip().lower()
        run_count_expr = run_count_expression or (
            f"(SELECT COUNT(*) FROM {_common._table('operation_runs')} rr WHERE rr.task_id=t.id)"
        )
        if value in {"4+", "4plus", "4_plus"}:
            add("run_count", f"{run_count_expr} >= %s", 4)
        elif value.isdigit():
            add("run_count", f"{run_count_expr} = %s", int(value))
    if stage:
        add(
            "stage",
            "LOWER(COALESCE(r.effective_progress_stage, CASE WHEN r.effective_status='queued' THEN 'queued' ELSE t.current_stage END, ''))=%s",
            str(stage).lower(),
        )
    if created_from:
        add("created_from", "t.created_at::date >= %s", str(created_from)[:10])
    if created_to:
        add("created_to", "t.created_at::date <= %s", str(created_to)[:10])
    if result:
        needle = f"%{str(result).strip()}%"
        reason_codes = _diagnostic_label_codes(result)
        add(
            "result",
            "(COALESCE(t.error_message, '') ILIKE %s OR COALESCE(r.effective_error_message, '') ILIKE %s "
            "OR CONCAT_WS(' ', r.result_summary->>'error', r.result_summary->>'message', "
            "r.result_summary->>'summary', r.result_summary->>'reason', "
            "r.result_summary->>'email', r.result_summary->>'cause_code', "
            "r.result_summary->>'marker') ILIKE %s"
            + (" OR r.diagnostic_check #>> '{primary,reason_code}' = ANY(%s)" if reason_codes else "") + ")",
            needle, needle, needle, *([reason_codes] if reason_codes else []),
        )
    return where, params


def _operation_facet_label(name: str, value: str) -> dict:
    if name == 'stage':
        return {'label': stage_label(value)}
    return {}
