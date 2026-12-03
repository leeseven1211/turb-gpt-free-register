"""Run 诊断的事务内证据核验、来源指纹和首版写入。"""
from __future__ import annotations

from collections.abc import Mapping
import json

from core.operations.diagnostics import (
    DiagnosticValidationError, normalize_diagnostic, serialize_observation, validate_observation,
)
from core.storage.operations import common, diagnostic_domain_sources as domain_sources
from core.storage.operations.diagnostic_correction_source import historical_correction_source_sql
from core.operations.errors import REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES


_IDENTITY_FIELDS = ("task_id", "run_id", "run_uuid", "execution_id", "attempt_id",
                    "request_id", "step_instance_id", "route_attempt_no")
_RELATION_FIELDS = ("relation", "recovered", "child_task_id", "child_run_id", "child_execution_id")
_REQUEST_FIELDS = (
    *_IDENTITY_FIELDS, "cause_operation", "operation", "action", "exception_type", "upstream_code",
    "transport_kind", "country", "http_status", "cause_failure_kind", "failure_kind", "curl_error_code",
)
_REQUEST_KEYS = ("request_diagnostics", "auth_diagnostics", "cause_diagnostics")
_DETAIL_FIELDS = (
    *_REQUEST_FIELDS, "step_state", "state_after", "outcome", "raw_stage", "reason_code", "cause_code",
    "error_code", "provider", "main_step_id", "step_id", "relation", "child_task_id", "child_run_id",
    "child_execution_id",
)
_LEGACY_REASON_FIELDS = (*_IDENTITY_FIELDS, "cause_code", "error_code", "cause_display_code", "code", "display_code")
_SUMMARY_FIELDS = (
    *_LEGACY_REASON_FIELDS, "provider", "failure_event_id", "failure_stage",
    "failure_evidence", "outcome", "requested_status",
)


def _scalar_fields_sql(value: str, fields: tuple[str, ...]) -> str:
    # 仅读取命名标量；某个旧字段意外变为对象时不会卷入其中的凭据或配置。
    keys = ", ".join(f"'{key}'" for key in fields)
    return (
        "(SELECT COALESCE(jsonb_object_agg(k, v), '{}'::jsonb) "
        f"FROM unnest(ARRAY[{keys}]) k CROSS JOIN LATERAL (SELECT ({value})->k AS v) item "
        "WHERE jsonb_typeof(v) IN ('string','boolean','number'))"
    )


def _input_projection_sql(value: str, fields: tuple[str, ...], *, summary=False) -> str:
    nested = {key: _REQUEST_FIELDS for key in _REQUEST_KEYS}
    if summary:
        nested["error_info"] = _LEGACY_REASON_FIELDS
    items = []
    for key, keys in nested.items():
        record = f"({value})->'{key}'"
        projected = _scalar_fields_sql(record, (*keys, *_RELATION_FIELDS))
        scope = _scalar_fields_sql(f"({record})->'scope'", (*_IDENTITY_FIELDS, *_RELATION_FIELDS))
        projected = f"({projected} || CASE WHEN {scope}<>'{{}}'::jsonb THEN jsonb_build_object('scope',{scope}) ELSE '{{}}'::jsonb END)"
        items.append(f"'{key}', {projected}")
    scope = _scalar_fields_sql(f"({value})->'scope'", (*_IDENTITY_FIELDS, *_RELATION_FIELDS))
    if not summary:
        items.append(f"'scope', {scope}")
    legacy = f"({_scalar_fields_sql(value, (*fields, *_RELATION_FIELDS))} || jsonb_build_object({', '.join(items)}))"
    if summary:
        legacy = f"({legacy} || CASE WHEN {scope}<>'{{}}'::jsonb THEN jsonb_build_object('scope',{scope}) ELSE '{{}}'::jsonb END)"
    return legacy


def _event_detail_sql(event: str) -> str:
    fields = _input_projection_sql(f"{event}.detail", _DETAIL_FIELDS)
    # 专用观察事件只保存已受控的 diagnostic，普通事件不采用同名自定义字段。
    return (f"({fields} || {domain_sources.event_source_sql(f'{event}.detail')} || CASE WHEN {event}.event_type='diagnostic.observation' "
            f"THEN jsonb_build_object('diagnostic', {event}.detail->'diagnostic') ELSE '{{}}'::jsonb END)")


def diagnostic_event_token_sql(*, event_alias: str) -> str:
    """计算主事件指纹；归档和读模型均按编号定位同一行。"""
    event = common._quote(event_alias)
    detail = _event_detail_sql(event)
    return (
        f"({event}.id::text || ':' || md5(jsonb_build_array({event}.id, {event}.event_uuid, "
        f"{event}.task_id, {event}.run_id, {event}.event_type, {event}.stage, "
        f"{event}.message, {event}.error_code, {detail})::text))"
    )


def registration_run_source_sql(cur) -> str:
    """解析可选注册事实表，旧表缺少 P13 身份列时仍可提供原摘要。"""
    relation = common._table('registration_runs')
    cur.execute("""WITH source AS (SELECT to_regclass(%s) AS relation)
                   SELECT relation, (SELECT count(*)=3 FROM pg_attribute
                       WHERE attrelid=source.relation AND NOT attisdropped
                         AND attname IN ('id','attempt_id','execution_id')) AS has_identity
                   FROM source""", (relation,))
    shape = cur.fetchone()
    empty_identity = "NULL::bigint AS id,NULL::bigint AS attempt_id,NULL::text AS execution_id"
    if shape['relation']:
        identity = "id,attempt_id,execution_id" if shape['has_identity'] else empty_identity
        return f'SELECT job_id,status,result_summary,{identity} FROM {relation}'
    return f'SELECT NULL::bigint AS job_id,NULL::text AS status,NULL::jsonb AS result_summary,{empty_identity} WHERE FALSE'


def _registration_evidence_sql(summary: str) -> str:
    facts = f"({summary})->'registration_diagnostics'"
    route = f"({summary})->'route_failure'"
    fact_fields = _scalar_fields_sql(facts, (
        "operation", "failure_kind", "failure_stage", "last_confirmed_stage", "http_status", "exception_type",
        "otp_received", "profile_confirmed", "mailbox_error_code", "request_method", "request_host_class",
        "request_path_class",
    ))
    chain = f"({facts})->'exception_chain'"
    chain_fields = f"""jsonb_path_query_array(
        CASE WHEN jsonb_typeof({chain})='array' THEN {chain} ELSE '[]'::jsonb END,
        '$[0 to 7] ? (@.type() == "string")')"""
    auth_fields = _scalar_fields_sql(f"({facts})->'auth_error'", ("code", "type", "param"))
    route_fields = _scalar_fields_sql(route, ("operation", "http_status", "transport_kind", "response_received", "replay_safe"))
    return f"jsonb_build_array({fact_fields},{chain_fields},{auth_fields},{route_fields})"


def diagnostic_source_join_sql(*, run_alias: str, source_alias: str, registration_source: str | None = None,
                               registration_table: str | None = None, account_table: str | None = None) -> str:
    """投影当前兼容来源的窄字段，供更正和读模型共享。"""
    run = common._quote(run_alias)
    source = common._quote(source_alias)
    fields = common._compatibility_run_projection_sql(
        run_alias=run, fields=("effective_status", "effective_completed_at", "effective_error_message"),
    )
    joins = common._compatibility_run_joins_sql(run_alias=run, registration_table=registration_table, account_table=account_table)
    overlay = common._registration_completion_overlay_sql(run, "registration_job")
    source_summary = "registration_job.data->'result_summary'"
    diagnostic_identity = "NULL::jsonb"
    if registration_source is not None:
        joins += f" LEFT JOIN ({registration_source}) archived_run ON archived_run.job_id=registration_job.id"
        codes = ','.join(repr(code) for code in sorted(REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES))
        archive = "archived_run.result_summary"
        source_summary = f"""CASE WHEN registration_job.status IN ('failed','request_unknown')
            AND (archived_run.status='request_unknown' OR (archived_run.status='failed'
                AND {archive}->>'outcome'='request_unknown')) THEN
            COALESCE({source_summary}, '{{}}'::jsonb) || jsonb_strip_nulls(jsonb_build_object(
                'outcome','request_unknown', 'cause_code', CASE WHEN {archive}->>'cause_code' IN ({codes})
                    THEN {archive}->>'cause_code' END,
                'register_response_confirmed', CASE WHEN jsonb_typeof({archive}->'register_response_confirmed')='boolean'
                    THEN {archive}->'register_response_confirmed' END)) ELSE {source_summary} END"""
        marker = f"{archive}->'registration_diagnostic_source'"
        # 两种归档都采用同一受控字段树；marker 摘要不能绕过身份和关系字段。
        marker_fields = _scalar_fields_sql(marker, ("version", "driver", "digest"))
        summary_fields = _scalar_fields_sql(
            archive, ("outcome", "cause_code", "register_response_confirmed", "route_recovery_blocked"),
        )
        email_order_fields = _scalar_fields_sql(
            f"{archive}->'safe_details'", ("cause_code", "http_status", "operation_phase", "order_known"),
        )
        recovery = f"{archive}->'registration_recovery_audit'"
        recovery_array = f"CASE WHEN jsonb_typeof({recovery})='array' THEN {recovery} ELSE '[]'::jsonb END"
        recovery_fields = f"""(SELECT COALESCE(jsonb_agg({_registration_evidence_sql("audit.value")}
            ORDER BY audit.position), '[]'::jsonb)
            FROM jsonb_array_elements({recovery_array}) WITH ORDINALITY AS audit(value,position)
            WHERE audit.position > jsonb_array_length({recovery_array}) - 4)"""
        diagnostic_identity = f"""CASE WHEN archived_run.id IS NOT NULL AND ({marker})->'version'='1'::jsonb
            THEN jsonb_build_array(archived_run.id,archived_run.attempt_id,archived_run.execution_id,archived_run.status,
                {marker_fields},{summary_fields},{_registration_evidence_sql(archive)},{email_order_fields},{recovery_fields},
                {domain_sources.registration_source_sql(archive)})
            WHEN archived_run.job_id IS NOT NULL AND archived_run.attempt_id IS NOT DISTINCT FROM registration_job.attempt_id
              AND (registration_job.execution_id IS NULL OR registration_job.execution_id=archived_run.execution_id)
            THEN (SELECT jsonb_build_array(archived_run.id,archived_run.attempt_id,archived_run.execution_id,
                    archived_run.status,legacy.fields)
                  FROM (SELECT {domain_sources.registration_source_sql(archive)} AS fields) legacy
                  WHERE legacy.fields <> '{{}}'::jsonb) END"""
    return f"""LEFT JOIN LATERAL (
        SELECT {fields}, COALESCE(registration_job.id, account_task.id) AS source_row_id,
               CASE WHEN registration_job.id IS NOT NULL THEN jsonb_build_array(
                   registration_job.id, registration_job.job_uuid, registration_job.execution_id,
                   registration_job.attempt_id)::text END AS registration_identity,
               {diagnostic_identity} AS registration_diagnostic_identity,
               COALESCE(registration_job.id, account_task.id) IS NULL OR {overlay} AS use_run_time,
               CASE WHEN account_task.id IS NOT NULL THEN account_task.result_summary
                    WHEN registration_job.id IS NOT NULL AND NOT {overlay}
                    THEN {source_summary} END AS source_summary
        FROM (SELECT 1) diagnostic_seed {joins}
    ) {source} ON TRUE"""


def _summary_basis_sql(summary: str, fields: tuple[str, ...]) -> str:
    old = f"({_input_projection_sql(summary, fields, summary=True)} || {historical_correction_source_sql(summary)})"
    return f"""(SELECT base.old || {domain_sources.summary_source_sql("base.input","base.old")}
        FROM (SELECT {summary} AS input,{old} AS old OFFSET 0) base)"""


def diagnostic_basis_sql(*, run_alias: str, source_alias: str | None = None) -> str:
    """计算 Run 和已关联旧来源的窄指纹，原生 Run 可直接省略来源关联。"""
    run = common._quote(run_alias)
    status = f"{run}.status"
    completed = f"extract(epoch FROM {run}.completed_at)::text"
    error = f"{run}.error_message"
    source_id = extra = "NULL::text"
    if source_alias is not None:
        source = common._quote(source_alias)
        status = f"{source}.effective_status"
        completed = f"CASE WHEN {source}.use_run_time THEN {completed} ELSE {source}.effective_completed_at END"
        error = f"{source}.effective_error_message"
        previous_source_id = f"COALESCE({source}.registration_identity, {source}.source_row_id::text)"
        source_id = f"""CASE WHEN {source}.registration_diagnostic_identity IS NULL THEN {previous_source_id}
            ELSE jsonb_build_array({previous_source_id}, {source}.registration_diagnostic_identity)::text END"""
        summary = f"{source}.source_summary"
        extra = f"CASE WHEN {summary} IS NOT NULL THEN {_summary_basis_sql(summary, (*_SUMMARY_FIELDS, 'register_response_confirmed'))} END"
    run_summary = _summary_basis_sql(f"{run}.result_summary", _SUMMARY_FIELDS)
    old_failure = _scalar_fields_sql(f"{run}.data", (
        "failure_stage", "failure_event_id", "failure_evidence", "provider_id", "payment_source",
    ))
    return (
        f"md5(jsonb_build_array({run}.source_system, {run}.source_id, {source_id}, {run}.id, {run}.task_id, "
        f"{run}.run_uuid, {run}.execution_id, {status}, {completed}, {run}.error_code, {error}, "
        f"{run}.cancel_reason, {run}.progress_stage, {run_summary}, {old_failure}, {extra})::text)"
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
    cur.execute(f"""UPDATE {common._table("operation_runs")}
                    SET diagnostic=%s::jsonb, diagnostic_revision=1, diagnostic_updated_at=now()
                    WHERE id=%s AND diagnostic IS NULL AND diagnostic_revision=0
                    RETURNING *""", (json.dumps(diagnostic, ensure_ascii=False, allow_nan=False), run["id"]))
    saved = cur.fetchone()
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
