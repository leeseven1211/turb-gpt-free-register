"""固定 Team 子 Run 的诊断读取。"""

from core.storage.operations import common
from core.storage.operations.diagnostic_reads import diagnostic_validity_sql, selected_diagnostic_source_cur


def read_selected_runs(ids: list[int]) -> dict[int, dict]:
    """按当前任务仓储连接读取聚合所需的诊断字段。"""
    with common._connect() as conn, conn.cursor() as cur:
        sources = selected_diagnostic_source_cur(cur, run_alias="r", source_systems={"team_management"})
        query = f"""SELECT r.id,r.task_id,r.status,r.execution_id,r.diagnostic_revision,
               t.parent_task_id,t.team_id,t.task_type,t.source_system,
               jsonb_build_object('parent_run_id',r.data->'parent_run_id','team_id',r.data->'team_id',
                   'invitation_id',r.data->'invitation_id','intent_fence',r.data->'intent_fence',
                   'coordinator_run_id',r.data->'coordinator_run_id','member_id',r.data#>'{{member,member_id}}') AS data,
               r.error_code,jsonb_build_object('cause_code',r.result_summary->'cause_code',
                   'error_code',r.result_summary->'error_code') AS result_summary,
               {diagnostic_validity_sql(run_alias='r', sources=sources)} AS diagnostic_check,
               r.diagnostic->'issues' AS diagnostic_issues
               FROM {common._table('operation_runs')} r JOIN {common._table('operation_tasks')} t ON t.id=r.task_id
               WHERE r.id=ANY(%s) AND t.source_system='team_management' AND r.source_system=t.source_system"""
        cur.execute(query, (ids,))
        selected = {}
        for raw in cur.fetchall():
            row = dict(raw)
            check = row.pop("diagnostic_check") or {}
            issues = row.pop("diagnostic_issues") or []
            row["diagnostic_state"] = check.get("state")
            if row["diagnostic_state"] == "ready":
                row["diagnostic"] = {"primary": check.get("primary"), "issues": issues}
            selected[int(row["id"])] = row
        return selected
