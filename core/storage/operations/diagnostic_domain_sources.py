"""历史适配器采用的 JSONB 窄投影。数据库读模型、写入和 CAS 共用这些表达式。"""
from __future__ import annotations

import json


_SCOPE = ("task_id", "run_id", "run_uuid", "execution_id", "attempt_id",
          "request_id", "step_instance_id", "route_attempt_no", "job_id")
_AXES = ("submission", "response", "business_result", "local_result")
_RELATION = ("relation", "recovered", "child_task_id", "child_run_id", "child_execution_id",
             "outcome", "status", "step_state", "state_after")
_REQUEST = (*_SCOPE, *_RELATION, *_AXES, "cause_operation", "operation", "action", "exception_type",
            "upstream_code", "transport_kind", "country", "http_status", "cause_failure_kind",
            "failure_kind", "curl_error_code", "provider", "stage", "raw_stage")
_STEP = (*_SCOPE, *_RELATION, "status", "ok", "cause_code", "error_code", "error", "failure_stage", "stage", "operation",
         "mutation_submitted", "action_dispatched", "remote_receipt_state", "password_reset", "password_confirmed",
         "credentials_saved", "local_readback_confirmed", "response_observed")
_COUNTRY = ("country", "code", "error_code", "stage", "event_id", "http_status", "error",
            "ok", "status", "token_expired")
_COUNTS = ("updated_count", "success_count", "failed_count", "skipped_count", "partial_count", "pending_count",
           "requested_count", "duplicate_count", "unique_count", "command_id", "team_id", "join_request_id")
_CODEX = ("credential_saved", "credential_confirmed", "callback_submitted", "account_unusable_error_code",
          "remote_write_rejected", "remote_request_started", "remote_response_received", "remote_request_id",
          "credential_persisted", "checkpoint", "sub2_sync", "sub2_sync_reason_code", "reason", "action",
          "created", "updated", "remote_import_confirmed", "remote_update_confirmed", "uploaded", "synced",
          "refresh_queued", "reauth_queued", "sync_queued")
_COMMERCE = ("provider_id", "payment_source", "extraction_status", "payment_status", "failure_code",
             "archive_failed_count", "plus_status", "payment_confirmation_source", "payment_confirmed_plan_checked_at")
_REGISTRATION = ("cause_code", "error_code", "driver", "success", "route_recovery_blocked", "core_persisted",
                 "request_unknown", "current_password_not_submitted", "error")
_REGISTRATION_FACTS = ("operation", "failure_kind", "failure_stage", "last_confirmed_stage", "http_status",
                       "exception_type", "otp_received", "profile_confirmed", "mailbox_error_code",
                       "request_method", "request_host_class", "request_path_class")


def _fields(*keys, **nested):
    return {**dict.fromkeys(keys, "scalar"), **nested}


# #rows 保留数组顺序，#head/#tail 与领域读取上限一致；#counts 只读原因码及其数值。
_IDENTITY = _fields(*_SCOPE, *_RELATION, "operation")
_REQUEST_RULE = _fields(*_REQUEST, scope=_IDENTITY)
_ROUTE = {**_REQUEST_RULE, **_fields("response_received", "replay_safe")}
_STEP_RULE = _fields(*_STEP, scope=_IDENTITY, route_failure=_REQUEST_RULE, cause_diagnostics=_REQUEST_RULE)
_COUNTRY_RULE = {"#rows": _fields(*_COUNTRY, http_status="nullable")}
_REG_FACTS = _fields(*_REGISTRATION_FACTS, *_SCOPE, *_RELATION, scope=_IDENTITY,
                     auth_error=_fields(*_SCOPE, *_RELATION, "code", "type", "param", scope=_IDENTITY),
                     exception_chain={"#rows": "scalar", "#head": 8})
_REG_AUDIT = _fields(*_SCOPE, *_RELATION, "success", "cause_code", "route_recovery_blocked", scope=_IDENTITY,
                     route_failure=_ROUTE, registration_diagnostics=_REG_FACTS)
_POSTPROCESS = _fields(*_SCOPE, *_RELATION, "status", "error_code", "cause_code", scope=_IDENTITY)
_REG_RULE = _fields(*_REGISTRATION, *_SCOPE, *_RELATION, "operation", scope=_IDENTITY,
                    registration_diagnostics=_REG_FACTS, route_failure=_ROUTE,
                    registration_recovery_audit={"#rows": _REG_AUDIT, "#tail": 4},
                    registration_diagnostic_source=_fields("version", "driver"),
                    cause_diagnostics={**_REQUEST_RULE, **_fields("auth_endpoint", "response_kind")},
                    codex=_POSTPROCESS, twofa=_POSTPROCESS, plan_check=_POSTPROCESS)
_SUMMARY_RULE = {
    **_REG_RULE,
    **_fields(*_STEP, *_COUNTS, *_CODEX, *_COMMERCE, "live_ok", "plan_ok", "plan_error", "plan_http_status",
              "checkout_failed_count", "relation"),
    "scope": _IDENTITY,
    "step_results": dict.fromkeys(("password", "plan_check", "twofa"), _STEP_RULE),
    "setup_step_results": {"#rows": _fields("step", *_SCOPE, *_RELATION, scope=_IDENTITY, result=_STEP_RULE)},
    "password_setup": _STEP_RULE, "twofa_setup": _STEP_RULE, "plan_check": _STEP_RULE,
    "request_diagnostics": _REQUEST_RULE,
    "error_info": _fields(*_SCOPE, *_RELATION, "cause_code", "error_code", "cause_display_code", "code", "display_code",
                          scope=_IDENTITY),
    "auth_diagnostics": {**_REQUEST_RULE, **_fields("response_received", "server_code")},
    "country_failures": _COUNTRY_RULE, "plan_check_country_results": _COUNTRY_RULE, "promotion_query_history": _COUNTRY_RULE,
    "sub2api_sync": _fields(*_SCOPE, *_RELATION, "stage", "error_code", "reason_code", "uploaded", "enabled",
                            "local_confirmation", "status_code", "metadata_error_code", "retry_error_code",
                            "blocked", scope=_IDENTITY),
    "child_tasks": {"#rows": _fields(*_SCOPE, "status", "reason_code", "error_code", "task_type", "relation")},
    "completion_handoff": _fields("task_id", "run_id", "status"),
    "reason_groups": {"#rows": _fields("reason_code", "count")},
    "reasons": {"#rows": _fields("code", "count"), "#counts": True},
    "item_results": {"#rows": {"#rows": _fields("archive_error_code")}},
    "item_pages": "present",
    "required_steps": {"#rows": "scalar"}, "planned_steps": {"#rows": "scalar"},
    "completed_steps": {"#rows": "scalar"}, "pending_steps": {"#rows": "scalar"},
    "awaiting_steps": {"#rows": "scalar"}, "continuation_steps": {"#rows": "scalar"},
    "blocked": {"#rows": _fields("step", "reason_code", *_SCOPE, *_RELATION, scope=_IDENTITY)},
}


def _domain_sql(value, rule, previous):
    # 只遍历允许的 JSON 路径；每行先裁去未采用的字段，再让 PostgreSQL 的公共 basis 计算 md5。
    # 路径和值一起保存，数组元素间移动、外壳身份变化均会失效。旧投影已有相同事实时没有增量。
    # 顶层只有旧 basis 已覆盖的标量时，沿用旧指纹且不启动递归。
    # 例外是作为独立来源读入的注册档案，其 previous 始终为空。
    previous_keys = {
        "status", "ok", "error_code", "cause_code", "failure_stage", "mutation_submitted", "remote_receipt_state",
        *_SCOPE,
    } if rule is _SUMMARY_RULE else set()
    # job_id 被领域适配器采用，但旧公共身份投影不包含它，必须启动领域树。
    previous_keys.discard("job_id")
    seed_keys = ",".join(f"'{key}'" for key in rule if key not in previous_keys)
    spec = json.dumps(rule, separators=(",", ":"))
    return f"""CASE WHEN ({value}) ?| ARRAY[{seed_keys}] THEN (WITH RECURSIVE source_nodes(path, val, old, rule) AS (
        SELECT ARRAY[]::text[], {value}, {previous}, '{spec}'::jsonb
        UNION ALL
        SELECT n.path || child.key, child.val, child.old, child.rule
        FROM source_nodes n CROSS JOIN LATERAL (
            SELECT item.key, item.value AS val, n.old->item.key AS old,
                   CASE WHEN n.rule ? '#counts' THEN '"count"'::jsonb ELSE n.rule->item.key END AS rule
            FROM jsonb_each(CASE WHEN jsonb_typeof(n.val)='object' AND jsonb_typeof(n.rule)='object'
                                 THEN n.val ELSE '{{}}'::jsonb END) item
            WHERE (n.rule ? item.key AND left(item.key,1) <> '#')
                OR (n.rule ? '#counts' AND item.key ~ '^[A-Za-z0-9_.:-]{{1,160}}$'
                    AND jsonb_typeof(item.value)='number')
            UNION ALL
            SELECT (a.pos-1)::text, a.entry, n.old->((a.pos-1)::int), n.rule->'#rows'
            FROM jsonb_array_elements(CASE WHEN n.rule ? '#rows' AND jsonb_typeof(n.val)='array'
                                           THEN n.val ELSE '[]'::jsonb END) WITH ORDINALITY a(entry,pos)
            WHERE (NOT n.rule ? '#head' OR a.pos <= (n.rule->>'#head')::int)
              AND (NOT n.rule ? '#tail' OR a.pos > jsonb_array_length(n.val)-(n.rule->>'#tail')::int)
        ) child
    ), facts AS (
        SELECT path, CASE
            WHEN rule='"present"' THEN to_jsonb(val NOT IN ('null','false','0','""','[]','{{}}'))
            WHEN rule IN ('"scalar"','"count"','"nullable"') AND jsonb_typeof(val) IN ('number','string','boolean') THEN val
            WHEN rule='"nullable"' AND val='null' THEN val
            WHEN rule ? '#rows' AND jsonb_typeof(val)='array' THEN to_jsonb(jsonb_array_length(val))
            END AS observed
        FROM source_nodes WHERE cardinality(path)>0 AND val IS DISTINCT FROM old
    ) SELECT CASE WHEN count(observed)=0 THEN '{{}}'::jsonb
        ELSE jsonb_build_object('domain_inputs',jsonb_agg(jsonb_build_array(path,observed) ORDER BY path)
            FILTER (WHERE observed IS NOT NULL)) END FROM facts) ELSE '{{}}'::jsonb END"""


def summary_source_sql(value, previous="'{}'::jsonb"):
    return _domain_sql(value, _SUMMARY_RULE, previous)


def registration_source_sql(value):
    return _domain_sql(value, _REG_RULE, "'{}'::jsonb")


def event_source_sql(value):
    from .diagnostics import _scalar_fields_sql

    # 旧套餐分类区分无 http_status 与显式 null，保留 null 不会携带对象中的未准入数据。
    fields = _scalar_fields_sql(value, ("ok", "error", "token_expired", *_RELATION, *_AXES))
    return f"""({fields} || CASE WHEN ({value})->'http_status'='null'::jsonb THEN
        jsonb_build_object('http_status',null) ELSE '{{}}'::jsonb END)"""
