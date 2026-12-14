"""Run 诊断的事务内证据核验和写入。"""
from __future__ import annotations

from collections.abc import Mapping
import json

from core.operations.diagnostics import (
    DiagnosticValidationError, normalize_diagnostic, serialize_observation, validate_observation,
)
from core.storage.operations import common
from core.storage.operations.diagnostic_source_sql import (
    _IDENTITY_FIELDS,
    _REQUEST_KEYS,
    _SUMMARY_FIELDS,
    _event_detail_sql,
    _input_projection_sql,
    _scalar_fields_sql as _scalar_fields_sql,
    diagnostic_basis_sql as diagnostic_basis_sql,
    diagnostic_event_token_sql,
    diagnostic_source_join_sql as diagnostic_source_join_sql,
    registration_run_source_sql as registration_run_source_sql,
)


def _event_refs(value):
    if isinstance(value, dict):
        if value.get("kind") == "event" or value.get("event_id") or value.get("event_uuid"):
            yield value
        else:
            for child in value.values():
                yield from _event_refs(child)
    elif isinstance(value, list):
        for child in value:
            yield from _event_refs(child)


def _matches_ref(ref, event, context):
    if ref.get("event_id") and str(event["id"]) != ref["event_id"]:
        return False
    if ref.get("event_uuid") and event["event_uuid"] != ref["event_uuid"]:
        return False
    detail = event["detail"]
    base = {key: str(context[key]) for key in _IDENTITY_FIELDS if context.get(key) is not None}
    for record in (detail.get("scope", {}), detail):
        for key in _IDENTITY_FIELDS:
            if record.get(key) is not None:
                value = str(record[key])
                if key in base and base[key] != value:
                    return False
                base[key] = value
    declared = {key: str(ref[key]) for key in _IDENTITY_FIELDS if ref.get(key) is not None}
    if all(base.get(key) == value for key, value in declared.items()):
        return True
    # 请求身份可能只记于子记录；必须有一份子记录同时满足引用和已知 Run 身份。
    for key in _REQUEST_KEYS:
        sub = {field: str(value) for field, value in detail[key].items() if field in _IDENTITY_FIELDS}
        if any(field in base and base[field] != value for field, value in sub.items()):
            continue
        identity = {**base, **sub}
        if all(identity.get(field) == value for field, value in declared.items()):
            return True
    return False


def _read_events(cur, context, refs):
    ids = sorted({int(ref["event_id"]) for ref in refs if ref.get("event_id")})
    uuids = sorted({ref["event_uuid"] for ref in refs if ref.get("event_uuid") and not ref.get("event_id")})
    detail = _event_detail_sql("e")
    cur.execute(f"""SELECT e.id, e.event_uuid, e.task_id, e.run_id, e.event_type, e.stage, e.error_code,
                           e.message, {detail} AS detail, {diagnostic_event_token_sql(event_alias="e")} AS token
                    FROM {common._table("operation_events")} e WHERE e.task_id=%s AND e.run_id=%s
                      AND (e.id=ANY(%s::bigint[]) OR e.event_uuid=ANY(%s::text[])) ORDER BY e.id""",
                (context["task_id"], context["run_id"], ids, uuids))
    return cur.fetchall()


def _verified_observation(cur, observation, context):
    scope = observation.get("scope") or {}
    if any(value is not None and str(value) != str(context.get(key)) for key, value in scope.items()):
        return {}, []
    refs = list(_event_refs(observation))
    # 只有 event 可携带事件定位符。类型不符的引用不能靠声称来自 Run 或请求跳过核验。
    event_refs = [ref for ref in refs if ref.get("kind") == "event"]
    events = _read_events(cur, context, event_refs) if event_refs else []
    by_id = {str(event["id"]): event for event in events}
    by_uuid = {event["event_uuid"]: event for event in events}
    valid = set()
    verified_events = {}
    for ref in event_refs:
        event = by_id.get(ref["event_id"]) if ref.get("event_id") else by_uuid.get(ref.get("event_uuid"))
        if event and _matches_ref(ref, event, context):
            valid.add(id(ref))
            verified_events[event["id"]] = event

    def supported(value):
        return all(id(ref) in valid for ref in _event_refs(value))

    def verified_issue(issue):
        if not issue:
            return issue
        evidence = issue.get("evidence") or {}
        refs_before = evidence.get("refs") or []
        refs_after = [ref for ref in refs_before if supported(ref)]
        if "refs" in evidence:
            evidence["refs"] = refs_after
        location_ref = (issue.get("location") or {}).get("evidence_ref")
        if location_ref and not supported(location_ref):
            issue["location"] = None
        location_after = (issue.get("location") or {}).get("evidence_ref")
        if (refs_before or location_ref) and not (refs_after or location_after):
            return None
        if evidence.get("source") in {"failure_event", "legacy_event"} and not (refs_after or location_after):
            return None
        return issue

    # 新写入只能采用实表引用。部分观察失去引用时保留其它独立事实。
    if observation.get("primary"):
        observation["primary"] = verified_issue(observation["primary"])
    if "issues" in observation:
        observation["issues"] = [issue for item in observation["issues"] if (issue := verified_issue(item))]
    for key in ("last_success", "aggregate"):
        if not supported(observation.get(key)):
            observation.pop(key, None)
    for key in ("actions", "related_causes"):
        if key in observation:
            observation[key] = [item for item in observation[key] if supported(item)]
    return observation, list(verified_events.values())


def _bind_adopted_events(diagnostic, events):
    """按语义裁决保留的引用绑定来源；只有主原因引用进入有效性指纹。"""
    tokens = {str(event["id"]): event["token"] for event in events}
    primary = diagnostic["primary"]
    for issue in (primary, *diagnostic["issues"]):
        if issue is None:
            continue
        used = {ref["event_id"] for ref in _event_refs(issue)
                if ref.get("kind") == "event" and ref.get("event_id") in tokens}
        if not used and issue["evidence"]["source"] in {"failure_event", "legacy_event"}:
            # 成功或不相关事件已被裁决排除；独立 Run/请求结果仍支持此原因。
            issue["evidence"]["source"] = "structured"
            if issue is primary and diagnostic["origin"] == "legacy_adapter":
                diagnostic["origin"] = "structured"
        if issue is primary:
            diagnostic["basis"]["evidence_tokens"] = [tokens[key] for key in sorted(used, key=int)]


def prepare_diagnostic_cur(cur, *, run: Mapping, observation: Mapping | None, legacy: Mapping,
                           include_legacy: bool = True) -> dict:
    """使用调用方的事务和实际 Run，准备可原子写入的规范诊断。"""
    if include_legacy:
        native = run["source_system"] not in {"registration_jobs", "account_action_tasks"}
        from core.storage.operations.diagnostic_reads import selected_diagnostic_source_cur

        join, basis = selected_diagnostic_source_cur(cur, run_alias="r", source_systems=(run["source_system"],))
        summary = "r.result_summary" if native else "COALESCE(s.source_summary, r.result_summary)"
        error = "r.error_message" if native else "s.effective_error_message"
        source_fields = f", {error} AS error_message, {_input_projection_sql(summary, _SUMMARY_FIELDS, summary=True)} AS summary"
    else:
        # 父任务兼容字段可能复制未绑定子代的原因；仅用于来源指纹。
        from core.storage.operations.diagnostic_reads import selected_diagnostic_source_cur

        join, basis = selected_diagnostic_source_cur(cur, run_alias="r", source_systems=(run["source_system"],))
        source_fields = ""
    cur.execute(f"""SELECT {basis} AS token, t.task_type, t.attempt_id {source_fields}
                    FROM {common._table("operation_runs")} r
                    JOIN {common._table("operation_tasks")} t ON t.id=r.task_id {join} WHERE r.id=%s""",
                (run["id"],))
    source = cur.fetchone()
    context = {
        "task_type": source["task_type"], "task_id": run["task_id"], "run_id": run["id"],
        "run_uuid": run["run_uuid"], "execution_id": run.get("execution_id"), "attempt_id": source["attempt_id"],
        "status": run["status"], "completed_at": run.get("completed_at"), "source_token": source["token"],
    }
    observation = serialize_observation(observation) or {}
    observation, events = _verified_observation(cur, observation, context)
    historical = {}
    if include_legacy:
        historical = {key: legacy.get(key) for key in ("error_code", "cancel_reason", "progress_stage", "failure_event_id")}
        historical.update(result_summary=source["summary"], error_message=source["error_message"])
    try:
        normalized = normalize_diagnostic(context=context, observation=observation, evidence=events, legacy=historical)
        _bind_adopted_events(normalized, events)
        return validate_observation(normalized)
    except DiagnosticValidationError:
        # 上游旧身份或合并后的摘要超限时仍结算业务；保留可确认的身份和时点。
        for key in ("run_uuid", "execution_id", "task_type"):
            try:
                validate_observation({"scope": {key: context[key]}})
            except DiagnosticValidationError:
                context[key] = "unknown" if key == "task_type" else None
        gap = {"primary": {"reason_code": "task_failure_diagnostics_missing", "resolution": "missing"}}
        return normalize_diagnostic(context=context, observation=gap, evidence=[], legacy={})


def write_terminal_diagnostic_cur(cur, *, run: Mapping, observation: Mapping | None, legacy: Mapping,
                                 include_legacy: bool = True) -> dict:
    """首次终态在同一 execution fence 和事务中写入 revision 1。"""
    if observation is None or run.get("diagnostic_revision", 0) != 0:
        return dict(run)
    diagnostic = prepare_diagnostic_cur(cur, run=run, observation=observation, legacy=legacy, include_legacy=include_legacy)
    from sqlalchemy import func, update
    from core.storage.orm.operation_entities import OperationRun
    from core.storage.orm.operation_commands import columns, first

    saved = first(cur.connection, update(OperationRun).values(
        diagnostic=diagnostic, diagnostic_revision=1, diagnostic_updated_at=func.now(),
    ).where(OperationRun.id == run["id"], OperationRun.diagnostic.is_(None),
            OperationRun.diagnostic_revision == 0).returning(*columns(OperationRun)))
    if saved is None:
        raise RuntimeError("已锁定的任务终态 Run 诊断版本与预期不符")
    return dict(saved)


def maintain_terminal_diagnostic_cur(
    cur, *, run: Mapping, observation: Mapping | None, legacy: Mapping,
    rule_id: str, reason: str, include_legacy: bool = True,
    only_if_source_changed: bool = False,
) -> dict:
    """正式结果写入时维护快照；有效投影重放保留原诊断和人工修订。"""
    from core.storage.operations import diagnostic_revisions as revisions

    if not revisions.terminal_run(run):
        return dict(run)
    if only_if_source_changed:
        if run.get("diagnostic") is None:
            return dict(run)
        from core.storage.operations.diagnostic_reads import diagnostic_validity_sql, selected_diagnostic_source_cur

        sources = selected_diagnostic_source_cur(cur, run_alias="r", source_systems=(run["source_system"],))
        cur.execute(f"SELECT {diagnostic_validity_sql(run_alias='r', sources=sources)} AS checked "
                    f"FROM {common._table('operation_runs')} r WHERE r.id=%s", (run["id"],))
        if cur.fetchone()["checked"]["state"] == "ready":
            return dict(run)
    if observation is None and include_legacy:
        from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic
        from core.storage.operations.diagnostic_history_sources import attach_registration_source_cur

        current = revisions._run(cur, run["id"])
        observation = adapt_historical_diagnostic(attach_registration_source_cur(cur, current))
    if not run.get("diagnostic_revision") and run.get("diagnostic") is None:
        return write_terminal_diagnostic_cur(
            cur, run=run, observation=observation or {}, legacy=legacy, include_legacy=include_legacy,
        )
    proposal = revisions.prepare_diagnostic_proposal_cur(
        cur, run_id=run["id"], observation=observation or {"primary": None},
        rule_id=rule_id, reason=reason, include_legacy=include_legacy,
    )
    if proposal["after_diagnostic"] == proposal["before_diagnostic"]:
        return dict(run)
    receipt = revisions.apply_diagnostic_correction_cur(
        cur, proposal=proposal, include_legacy=include_legacy,
        change_key=f"{rule_id}:{run['id']}:{proposal['expected_revision']}:{revisions.proposal_digest(proposal)}",
    )
    if receipt["status"] not in {"applied", "replayed"}:
        raise RuntimeError("正式结果诊断维护发生来源冲突")
    return revisions._run(cur, run["id"])
