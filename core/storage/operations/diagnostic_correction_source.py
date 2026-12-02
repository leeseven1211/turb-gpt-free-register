"""历史更正规则采用的固定结果字段与事件证据读取。"""
from __future__ import annotations

from collections.abc import Mapping

from core.storage.operations import common

_FIELDS = ("message", "error_message", "reason_code", "status", "ok", "mutation_submitted", "remote_receipt_state")
_STEP_FIELDS = (*_FIELDS, "error_code", "cause_code", "task_id", "run_id",
    "run_uuid", "execution_id", "attempt_id")


def historical_correction_source_sql(value: str) -> str:
    """无规则输入时返回空对象，使旧来源指纹保持原值。"""
    from .diagnostics import _scalar_fields_sql

    direct = _scalar_fields_sql(value, _FIELDS)
    steps = []
    for key, fields in (("twofa", _STEP_FIELDS), ("password", ("status", "ok")), ("plan_check", ("status", "ok"))):
        projected = _scalar_fields_sql(f"({value})->'step_results'->'{key}'", fields)
        steps.append(f"('{key}',{projected})")
    combined = ("(SELECT jsonb_object_agg(step_name,fields) FROM (VALUES " + ",".join(steps)
        + ") correction_steps(step_name,fields) WHERE fields<>'{}'::jsonb)")
    return f"({direct} || jsonb_strip_nulls(jsonb_build_object('step_results',{combined})))"


def _failure_predicate_sql(event: str) -> str:
    return (f"({event}.event_type IN ('stage.failed','stage.failure','stage.error','request.failed') "
        f"OR ({event}.event_type='remote.receipt_received' AND {event}.detail->>'outcome'='rejected') "
        f"OR {event}.detail->>'step_state' IN ('failed','failure','error') "
        f"OR {event}.detail->>'state_after' IN ('failed','failure','error'))")


def rule_event_predicate_sql(*, run_alias: str, event_alias: str) -> str:
    """数据库内重选全部规则候选，新增失败事件也参加同快照 CAS。"""
    run, event = common._quote(run_alias), common._quote(event_alias)
    evidence = f"{run}.diagnostic#>'{{primary,evidence,refs}}'"
    refs = (f"(jsonb_build_array(jsonb_build_object('kind','event','event_id',{run}.data->'failure_event_id'),"
        f"jsonb_build_object('kind','event','event_id',{run}.result_summary->'failure_event_id'),"
        f"{run}.diagnostic#>'{{primary,location,evidence_ref}}') || "
        f"CASE WHEN jsonb_typeof({evidence})='array' THEN {evidence} ELSE '[]'::jsonb END)")
    rows = f"jsonb_array_elements({refs}) AS correction_ref(value)"
    raw_id = "correction_ref.value->>'event_id'"
    trimmed = f"ltrim({raw_id},'0')"
    valid_id = (f"CASE WHEN {raw_id} ~ '^[0-9]+$' AND length({trimmed}) BETWEEN 1 AND 19 "
        f"THEN CASE WHEN {trimmed}::numeric<=9223372036854775807 "
        f"THEN {trimmed}::bigint::text END END")
    return (f"({event}.task_id={run}.task_id AND {event}.run_id={run}.id AND ("
        f"{_failure_predicate_sql(event)} OR {event}.id::text IN (SELECT {valid_id} FROM {rows} "
        "WHERE correction_ref.value->>'kind'='event') "
        f"OR {event}.event_uuid IN (SELECT correction_ref.value->>'event_uuid' FROM {rows} "
        "WHERE correction_ref.value->>'kind'='event' AND jsonb_typeof(correction_ref.value->'event_uuid')='string')))" )


def rule_input_fingerprint_sql(*, run_alias: str) -> str:
    """与只读清单相同的有序事件 token 集合指纹。"""
    from .diagnostics import diagnostic_event_token_sql

    event = common._quote("rule_event")
    token = diagnostic_event_token_sql(event_alias="rule_event")
    predicate = rule_event_predicate_sql(run_alias=run_alias, event_alias="rule_event")
    return (f"(SELECT md5(COALESCE(jsonb_agg({token} ORDER BY {event}.id),'[]'::jsonb)::text) "
        f"FROM {common._table('operation_events')} {event} WHERE {predicate})")


def read_rule_events_cur(cur, run: Mapping) -> list[dict]:
    """只读失败候选及原错误引用，不将普通成功历史逐行带入清单。"""
    from .diagnostics import _event_detail_sql, diagnostic_event_token_sql

    cur.execute(f"""SELECT e.id,e.event_uuid,e.task_id,e.run_id,e.event_type,e.stage,e.message,e.error_code,
            {_event_detail_sql('e')} AS detail,{diagnostic_event_token_sql(event_alias='e')} AS token
        FROM {common._table('operation_runs')} r JOIN {common._table('operation_events')} e
            ON e.run_id=r.id AND e.task_id=r.task_id
        WHERE r.id=%s AND r.task_id=%s AND {rule_event_predicate_sql(run_alias='r', event_alias='e')}
        ORDER BY e.id""", (int(run["id"]), int(run["task_id"])))
    return [dict(row) for row in cur.fetchall()]
