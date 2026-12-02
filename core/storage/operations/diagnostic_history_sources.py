"""历史领域适配的有界正式回执与注册来源，不推进原任务投影。"""
from core.storage.operations import common
from core.storage.operations.diagnostics import _event_detail_sql, diagnostic_event_token_sql, registration_run_source_sql


def domain_event_ids_sql(*, run_alias: str) -> str:
    run = common._quote(run_alias)
    return f"""SELECT latest.id FROM (
        SELECT DISTINCT ON (upper(candidate.detail->>'country')) candidate.id
        FROM {common._table('operation_events')} candidate
        WHERE candidate.run_id={run}.id AND candidate.task_id={run}.task_id
            AND EXISTS (SELECT FROM {common._table('operation_tasks')} task
                WHERE task.id={run}.task_id AND task.task_type='plan_check')
            AND candidate.detail->>'country' ~ '^[A-Za-z]{{2}}$'
            AND COALESCE(candidate.detail->>'raw_stage',candidate.stage) IN ('plan_check','plan_check_result')
            AND ((candidate.event_type='promotion.query.recorded' AND jsonb_typeof(candidate.detail->'ok')='boolean')
                OR (candidate.event_type='note.warning' AND candidate.detail->'ok'='false'::jsonb
                    AND candidate.message=upper(candidate.detail->>'country') || ' 套餐查询失败，继续其他国家'))
        ORDER BY upper(candidate.detail->>'country'),(candidate.event_type='promotion.query.recorded') DESC,candidate.id DESC
        LIMIT 20) latest"""


def read_domain_events_cur(cur, run):
    if run.get("task_type") != "plan_check":
        return []
    # 每国只取最终正式结果；没有正式结果时才采用 warning。
    cur.execute(f"""SELECT e.id,e.event_uuid,e.task_id,e.run_id,e.event_type,e.stage,e.message,e.error_code,
            {_event_detail_sql('e')} AS detail,{diagnostic_event_token_sql(event_alias='e')} AS token
        FROM {common._table('operation_runs')} r JOIN {common._table('operation_events')} e
            ON e.run_id=r.id AND e.task_id=r.task_id
        WHERE r.id=%s AND r.task_id=%s AND e.id IN ({domain_event_ids_sql(run_alias='r')})
        ORDER BY e.id""", (run["id"], run["task_id"]))
    return [dict(row) for row in cur.fetchall()]


def history_input_fingerprint_sql(*, run_alias: str) -> str:
    """预览、块重验和最终 UPDATE 共用同一数据库证据集合表达式。"""
    from .diagnostic_correction_source import rule_event_predicate_sql

    run = common._quote(run_alias)
    token = diagnostic_event_token_sql(event_alias="history_event")
    predicate = rule_event_predicate_sql(run_alias=run_alias, event_alias="history_event")
    return f"""(SELECT md5(COALESCE(jsonb_agg({token} ORDER BY history_event.id),'[]'::jsonb)::text)
        FROM {common._table('operation_events')} history_event
        WHERE history_event.run_id={run}.id AND history_event.task_id={run}.task_id
            AND ({predicate} OR history_event.id IN ({domain_event_ids_sql(run_alias=run_alias)})))"""


def attach_registration_source_cur(cur, run):
    if run.get("source_system") != "registration_jobs":
        return run
    source = registration_run_source_sql(cur)
    cur.execute(f"""SELECT rr.*,j.execution_id AS registration_execution_id
        FROM ({source}) rr JOIN {common._table('registration_jobs')} j ON j.id=rr.job_id
        WHERE j.id::text=%s AND rr.attempt_id IS NOT DISTINCT FROM j.attempt_id
            AND (j.execution_id IS NULL OR j.execution_id=rr.execution_id)""", (run["source_id"],))
    row = cur.fetchone()
    if row:
        result = dict(row)
        run["registration_execution_id"] = result.pop("registration_execution_id")
        run["registration_source"] = result
    return run
