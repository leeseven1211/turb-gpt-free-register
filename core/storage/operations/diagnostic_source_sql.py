"""Run 诊断来源的字段投影、兼容关联和证据指纹。"""
from __future__ import annotations

from core.operations.errors import REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES
from core.storage.operations import common, diagnostic_domain_sources as domain_sources
from core.storage.operations.diagnostic_correction_source import historical_correction_source_sql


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
        "failure_stage", "failure_event_id", "failure_evidence",
    ))
    return (
        f"md5(jsonb_build_array({run}.source_system, {run}.source_id, {source_id}, {run}.id, {run}.task_id, "
        f"{run}.run_uuid, {run}.execution_id, {status}, {completed}, {run}.error_code, {error}, "
        f"{run}.cancel_reason, {run}.progress_stage, {run_summary}, {old_failure}, {extra})::text)"
    )
