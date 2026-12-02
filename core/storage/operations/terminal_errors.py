"""原生任务终态的旧错误字段，供历史和现有控制消费者读取。"""
from __future__ import annotations

from collections.abc import Mapping

from core.operations.errors import TaskErrorCode, classify_task_error
from core.operations.stages import is_task_lifecycle_stage, normalize_stage, normalize_step_state, resolve_step
from core.storage.operations import common


_CLOSED_STAGES = {"queued", "complete", "result"}
_INFERRED_FAILURE_STATUSES = {
    "failed", "deactivated", "unsupported", "request_unknown", "unknown",
    "manual_reconcile", "password_confirmation_pending", "attention_required",
}
_FAILED_CHILD_STATUSES = {"failed", "error", "attention_required", "request_unknown"}
_CHILD_FAILURE_WRAPPERS = {"plan", "result", "refresh_dispatch", "account_setup_dispatch", "codex_dispatch"}


def _mapping(value):
    return value if isinstance(value, Mapping) else {}


def _positive_route(*owners: Mapping) -> int | None:
    for owner in owners:
        for key in ("selected_route_attempt_no", "route_attempt_no"):
            try:
                route = int(owner.get(key))
            except (TypeError, ValueError):
                continue
            if route > 0:
                return route
    return None


def _failed_child(*owners: Mapping) -> Mapping:
    """直接使用终态已保存的一个子结果，不读取其它 Run。"""
    for owner in owners:
        children = owner.get("child_tasks")
        direct = _mapping(owner.get("child_result"))
        values = children.values() if isinstance(children, Mapping) else children if isinstance(children, list) else ()
        # 旧摘要允许标量 ID，补全直接结果时保留该 ID 的原有顺序。
        child_tasks = [dict(child) if isinstance(child, Mapping) else {"task_id": child}
                       for child in values if isinstance(child, (Mapping, int, str))]
        known_ids = {str(child.get("task_id")) for child in child_tasks}
        for key, task_type in (("refresh_token", "token_refresh"), ("refresh_at", "token_refresh"),
                               ("account_setup", "account_setup_retry"), ("codex", "codex_retry")):
            named = _mapping(owner.get(key))
            if named.get("task_id") and str(named["task_id"]) not in known_ids:
                child_tasks.append({"task_type": task_type, **named})
                known_ids.add(str(named["task_id"]))
        if direct.get("task_id"):
            direct_payload = {"status": owner.get("child_status"), **direct}
            for index, child in enumerate(child_tasks):
                if str(child.get("task_id")) == str(direct["task_id"]):
                    child_tasks[index] = {**child, **direct_payload}
                    break
            else:
                child_tasks.append(direct_payload)
        other = owner.get("child_results")
        other = other.values() if isinstance(other, Mapping) else other if isinstance(other, list) else ()
        for group in (other, child_tasks, ({**direct, "status": direct.get("status") or owner.get("child_status")},)):
            for raw in group:
                child = _mapping(raw)
                if str(child.get("status") or child.get("state") or "").lower() in _FAILED_CHILD_STATUSES:
                    return child
    return {}


def read_legacy_stage_context(cur, run: Mapping, summary: Mapping) -> dict:
    """只读取 Run 已知阶段的最近一次状态，和规范诊断证据分开。"""
    data = _mapping(common._decode(run.get("data")))
    progress = _mapping(common._decode(run.get("progress_steps")))
    stage = run.get("progress_stage")
    task_type = run.get("task_type")
    has_business_stage = stage and stage not in _CLOSED_STAGES and not is_task_lifecycle_stage(task_type, stage)
    stages = set(progress)
    if has_business_stage:
        stages.add(stage)
    stages = sorted(name for name in stages if name not in _CLOSED_STAGES
                    and not is_task_lifecycle_stage(task_type, name))
    events = []
    if stages:
        route = _positive_route(run, data)
        # 旧持久列按 Run 和线路选取。规范诊断的 execution 核验由诊断存储单独负责。
        route_value = "CASE WHEN btrim(detail->>'route_attempt_no') ~ '^[+]?[0-9]{1,19}$' " \
            "THEN NULLIF(btrim(detail->>'route_attempt_no')::numeric, 0) END"
        cur.execute(
            f"""
            WITH effective_route AS (
                SELECT COALESCE(%s::numeric, (
                    SELECT MAX({route_value}) FROM {common._table('operation_events')}
                    WHERE run_id=%s AND event_type<>'diagnostic.observation'
                )) AS selected
            )
            SELECT id, stage, event_type, jsonb_build_object(
                'raw_stage', detail->'raw_stage', 'step_state', detail->'step_state',
                'evidence', detail->'evidence', 'child_task_id', detail->'child_task_id',
                'main_step_id', detail->'main_step_id', 'step_id', detail->'step_id',
                'failure_stage', detail->'failure_stage', 'failure_event_id', detail->'failure_event_id'
            ) AS detail FROM (
                SELECT DISTINCT ON (stage, event_type IN ('stage.failed', 'stage.success'))
                    id, stage, event_type, detail, created_at
                FROM {common._table('operation_events')} CROSS JOIN effective_route
                WHERE run_id=%s AND stage=ANY(%s) AND event_type LIKE 'stage.%%'
                  AND (selected IS NULL OR ({route_value})=selected OR (
                    ({route_value}) IS NULL AND (detail->'job_level'='true'::jsonb
                    OR lower(btrim(COALESCE(NULLIF(detail->>'scope',''), detail->>'route_scope'))) IN ('job','task'))
                  ))
                ORDER BY stage, event_type IN ('stage.failed', 'stage.success'), created_at DESC, id DESC
            ) as latest_stage ORDER BY created_at DESC, id DESC
            """,
            (str(route) if route else None, int(run["id"]), int(run["id"]), stages),
        )
        events = cur.fetchall()
    return {
        "progress_stage": stage,
        "saved_stage": run.get("failure_stage") or data.get("failure_stage") or summary.get("failure_stage"),
        "saved_event_id": run.get("failure_event_id") or data.get("failure_event_id") or summary.get("failure_event_id"),
        "child_failure": _failed_child(summary, data, run),
        "events": events,
    }


def legacy_terminal_error_fields(
    error: str | None, task_type: str, status: str, summary: dict, stage_context: Mapping,
) -> tuple[tuple[str | None, str | None, str | None], dict]:
    """用历史原文和有界上下文计算旧列，规范诊断不参与计算。"""
    current_stage = stage_context.get("progress_stage")
    saved_stage = stage_context.get("saved_stage") or summary.get("failure_stage")
    saved_event_id = stage_context.get("saved_event_id") or summary.get("failure_event_id")
    events = stage_context.get("events", ())
    stage = event_id = evidence = None
    detail = {}
    for event in events:
        detail = _mapping(event.get("detail"))
        if normalize_step_state(detail.get("step_state") or event["event_type"].removeprefix("stage.")) != "failed":
            continue
        if detail.get("evidence") in {"inferred", "unobserved", "not_executed"}:
            continue
        stage = normalize_stage(detail.get("raw_stage") or event["stage"])
        event_id = str(event["id"])
        evidence = detail.get("evidence") or "explicit"
        if detail.get("child_task_id") and detail.get("failure_stage"):
            stage = detail["failure_stage"]
            event_id = detail.get("failure_event_id") or event_id
        break
    child = stage_context.get("child_failure") or _failed_child(summary)
    if child and (stage is None or detail.get("child_task_id")
                  or resolve_step(task_type, stage, dict(detail)) in _CHILD_FAILURE_WRAPPERS):
        stage = (child.get("failure_stage") or child.get("stage") or child.get("raw_stage")
                 or child.get("task_type") or "child_task")
        event_id = child.get("event_id") or child.get("failure_event_id")
        evidence = "inferred"
    infer = status in _INFERRED_FAILURE_STATUSES or (
        status == "partial_success"
        and any((error, summary.get("error_code"), summary.get("error_message"), summary.get("plan_check_error")))
    )
    if stage is None and infer:
        activity = next(iter(events), None)
        if (task_type == "extract_link" and saved_stage == "payment"
                and summary.get("mode") == "extract_only" and summary.get("extraction_status") == "failed"
                and summary.get("payment_status") == "not_started" and (error or "").strip() == "平台提链失败"):
            stage = "extraction"
        elif saved_stage or saved_event_id:
            stage = saved_stage or current_stage or "result"
            event_id = saved_event_id
        elif activity:
            stage = normalize_stage(_mapping(activity.get("detail")).get("raw_stage") or activity["stage"])
            event_id = str(activity["id"])
        else:
            stage = current_stage or "result"
        evidence = "inferred"
    if stage is None and status != "success" and error:
        stage = current_stage
    if task_type == "codex_retry" and not child and evidence == "inferred" and stage in {"network", "network_route"}:
        info = classify_task_error(error, stage=stage, task_type=task_type,
                                   result_summary=summary, task_status=status) or {}
        if info.get("stage") == "login" and info.get("code") == TaskErrorCode.CONFIGURATION.value:
            # 本地认证配置失败的旧阶段独立于已完成的线路领取。
            stage, event_id = "login", None
    if task_type == "plan_check" and status in {"failed", "partial_success"}:
        refresh = _mapping(summary.get("auto_refresh_at"))
        if refresh.get("attempted") is True and refresh.get("ok") is False and (
            evidence != "explicit" or stage in {None, "plan_check", "refresh_token", "nested_live_check"}
        ):
            info = classify_task_error(error, stage=stage or "", task_type=task_type,
                                       result_summary=summary, task_status=status) or {}
            if info.get("auto_refresh_at_failed"):
                stage = info.get("stage") or "refresh_token"
    failure_context = (
        {"failure_stage": stage, "failure_event_id": event_id, "failure_evidence": evidence}
        if stage and stage not in {"complete", "queued"} else {}
    )
    fields = common._error_fields(error or "", stage=str(stage or "complete"), task_type=task_type,
                                  result_summary={**summary, **failure_context}, task_status=status)
    return fields, failure_context
