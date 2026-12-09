"""从最终注册结果和维护结果提取诊断证据。"""
from __future__ import annotations

import hashlib
import json

from core.operations.errors import (
    _BUTLER_RECIPIENT_CAUSES, registration_diagnostic_cause_code, safe_registration_diagnostics,
)
from core.registration.route_recovery import RegistrationRouteFailure, result_route_failure

from ..contracts import serialize_observation
from ..legacy import identifier, issue_from_code, mapping


_DRIVERS = frozenset({"roxy", "protocol_oss_2", "sentinel_rs"})
_SUCCESS = {"success", "succeeded"}
_CONTROL = {"stopped": "user.interrupted", "cancelled": "user.interrupted", "interrupted": "worker_interrupted"}
_GENERIC = {"registration_failed", "request_unknown", "manual_reconcile", "protocol_failure_evidence_missing",
            "otp_page_network_error", "post_register_failure"}
_TRANSPORT = {"proxy", "connection", "tls", "dns", "timeout"}
_REQUEST_STAGES = {
    "preauth": "auth_redirect", "email_submit": "submit_email", "password_submit": "password",
    "password_create": "password", "password_verify": "login_password",
    "otp_send": "email_otp", "otp_validate": "email_otp", "mailbox_wait": "email_otp",
    "profile_submit": "profile", "callback": "token", "session": "token", "auth_session": "auth_redirect",
    "twofa_enroll": "twofa", "twofa_activate": "twofa",
}
_STEP_IDS = {
    "network": "network", "email": "email", "browser": "browser", "profile": "profile", "token": "token",
    "submit_email": "authenticate", "auth_redirect": "authenticate", "password": "authenticate",
    "login_password": "authenticate", "email_otp": "authenticate", "twofa": "set_twofa",
}
_POSTPROCESS = {"codex": "codex", "twofa": "openai_auth", "plan_check": "openai"}
_POSTPROCESS_INCOMPLETE = {"failed", "stopped", "interrupted", "request_unknown", "attention_required",
                           "manual_reconcile", "unsupported"}
_REASON_LOCATIONS = {
    "registration_checkpoint_failed": ("token", "registration_core_save", "postgres"),
    "registration_completion_dispatch_failed": (None, "registration_completion_dispatch", "scheduler"),
    "registration_route_close_failed": ("network", "registration_route_close", "registration"),
    "cf_proxy_new_ip_unverified": ("network", "network_preflight", "proxy_pool"),
    "sentinel_rs_twofa_failed": ("twofa", None, "sentinel_rs"),
    "sentinel_rs_otp_timeout": ("email_otp", "mailbox_wait", "sentinel_rs"),
    "email_butler_claim_unconfirmed": ("email", "registration_email_acquire", "email_butler"),
    "email_resource_invalid": ("email_otp", "mailbox_wait", "generic_api"),
}
_SENTINEL_DOWNLOAD = frozenset({
    "download_timeout", "unexpected_transport_redirect", "too_many_redirects", "invalid_redirect",
    "unexpected_http_status",
})
_SENTINEL_VALIDATE = frozenset({
    "invalid_resource_url", "invalid_content_type", "unsupported_content_encoding", "invalid_content_length",
    "response_too_large", "content_length_mismatch", "empty_script", "invalid_script_encoding",
    "invalid_script_content", "ambiguous_loader", "sdk_url_not_found", "sdk_marker_missing",
})
_SENTINEL_CACHE_READ = frozenset({"cache_lock_unsupported", "cache_lock_timeout", "corrupt_cache"})
_SENTINEL_OTHER = frozenset({"cache_io_failed", "check_failed", "fetch_or_cache_failed", "worker_start_failed",
                             "scheduler_store_unavailable", "maintenance_cancelled"})


def _location(stage, operation, *, route_attempt_no=None):
    if not stage and not operation:
        return None
    return {
        "step_id": _STEP_IDS.get(stage, stage),
        "stage": stage,
        "operation": operation,
        "request_id": None,
        "route_attempt_no": route_attempt_no,
        "evidence_ref": {"kind": "run_result"},
    }


def _issue(code, *, stage=None, operation=None, component=None, route_attempt_no=None,
           source="structured", fields=None):
    return issue_from_code(
        code, source=source, authored={"component": component},
        location=_location(stage, operation, route_attempt_no=route_attempt_no),
        refs=[{"kind": "run_result"}], fields=fields,
    )


def _reason_code(value):
    # 未登记的结构化原因仍交目录输出原码及诊断缺口。
    return identifier(value)


def _response_status(value):
    return value if type(value) is int and 100 <= value <= 599 else None


def _typed_route(result):
    raw = result.get("route_failure")
    if isinstance(raw, RegistrationRouteFailure):
        raw = {"operation": raw.operation, "transport_kind": raw.transport_kind, "http_status": raw.http_status,
               "response_received": raw.response_received, "replay_safe": raw.replay_safe}
    if (not isinstance(raw, dict) or not isinstance(raw.get("operation"), str)
            or not isinstance(raw.get("transport_kind"), str)):
        return None
    return result_route_failure({
        "success": result.get("success"),
        "cause_code": result.get("cause_code"),
        "route_recovery_blocked": result.get("route_recovery_blocked"),
        "route_failure": raw,
    })


def _related_recovery(result):
    related = []
    audit = result.get("registration_recovery_audit")
    for entry in audit[-4:] if isinstance(audit, list) else ():
        if not isinstance(entry, dict):
            continue
        code = _reason_code(entry.get("cause_code")) or registration_diagnostic_cause_code(entry.get("registration_diagnostics"))
        if not code or code in _GENERIC:
            route = _typed_route(entry)
            if route is not None:
                code = "protocol_auth_http_failed" if route.response_received else "protocol_auth_transport_failed"
        if not code or code in _GENERIC:
            continue
        item = _issue(code)
        related.append({
            "relation": "historical", "task_id": None, "run_id": None, "execution_id": None,
            "reason_code": item["reason_code"], "resolution": item["resolution"],
            "evidence_ref": {"kind": "run_result"},
        })
    return related


def _exception_reason(error):
    if isinstance(error, ModuleNotFoundError):
        return "python_module_missing"
    error_type = type(error).__name__
    if error_type == "EmailButlerClaimUnknown":
        return "email_butler_claim_unconfirmed"
    specific = next((code for key in ("cause_code", "error_code", "code")
                     if (code := _reason_code(getattr(error, key, None)))), None)
    if specific is None and error_type == "RemailOrderUncertain":
        return "remail_order_request_unknown"
    if specific is None and isinstance(error, TimeoutError):
        return "timeout"
    return specific


def _postprocess_issues(result):
    issues = []
    for stage, component in _POSTPROCESS.items():
        detail = mapping(result.get(stage))
        if identifier(detail.get("status")) not in _POSTPROCESS_INCOMPLETE:
            continue
        code = _reason_code(detail.get("cause_code")) or _reason_code(detail.get("error_code"))
        issues.append(_issue(code or "task_failure_diagnostics_missing", stage=stage, component=component))
    return issues


def registration_observation(result, *, status, driver=None, route_attempt_no=None, error=None):
    """归纳一次终态，过滤早期线路、原文和未关联的响应。"""
    result = mapping(result)
    exit_verification_failed = result.get("cause_code") == "cf_proxy_new_ip_unverified"
    facts = safe_registration_diagnostics(
        getattr(error, "registration_diagnostics", None) if error else result.get("registration_diagnostics"),
    ) if not exit_verification_failed else {}
    observed = facts.get("failure_stage")
    last_success = _location(facts.get("last_confirmed_stage"), None)
    related = _related_recovery(result)
    observation = {"primary": None, "issues": [], "related_causes": related,
                   "actions": [], "last_success": last_success, "last_observed_stage": observed}
    if status in _SUCCESS:
        observation["issues"] = _postprocess_issues(result)
        return observation
    typed_code = _exception_reason(error)
    if status in _CONTROL and (status != "interrupted" or not (typed_code or facts)):
        return {**observation, "primary": _issue(_CONTROL[status], component="operator" if status != "interrupted" else "runtime")}
    if type(error).__name__ == "StopRequested":
        observation["issues"].append(_issue("user.interrupted", component="operator"))

    operation = facts.get("operation")
    if operation not in _REQUEST_STAGES:
        operation = None
    http_status = facts.get("http_status")
    failure_kind = facts.get("failure_kind")
    auth = mapping(facts.get("auth_error"))
    if error is not None:
        result = {"route_failure": getattr(error, "route_failure", None)}
    cause = _reason_code(result.get("cause_code"))
    error_code = _reason_code(result.get("error_code"))
    route = None if exit_verification_failed else _typed_route(result)
    inferred = result_route_failure({"registration_diagnostics": facts})
    transport = (inferred.transport_kind if inferred and inferred.transport_kind in _TRANSPORT else None)
    response = "received" if operation and http_status is not None else "unobserved"
    password_operation = operation == "password_submit" and route and route.operation in {"password_create", "password_verify"}
    if (route is not None and (not operation or operation == route.operation or password_operation)
            and (http_status is None or http_status == route.http_status)):
        operation = route.operation
        http_status = _response_status(route.http_status)
        transport = route.transport_kind if route.transport_kind in _TRANSPORT else None
        if route.response_received and http_status:
            response = "received"
        elif transport:
            response = "not_received"

    native = mapping(result.get("cause_diagnostics"))
    if (cause == "auth_cloudflare_challenge" and native.get("http_status") == 403
            and native.get("response_kind") == "cloudflare_challenge"):
        endpoint = native.get("auth_endpoint")
        if endpoint in ("nextauth_signin", "nextauth_csrf"):
            operation = "email_submit" if endpoint == "nextauth_signin" else "preauth"
            http_status, response = 403, "received"

    derived = registration_diagnostic_cause_code(facts)
    if http_status == 429 and (not cause or cause in _GENERIC or cause == "protocol_auth_http_failed"):
        derived = "http_rate_limited"
    elif http_status == 403 and not derived:
        derived = "protocol_auth_http_failed"
    elif transport and not derived:
        derived = "protocol_auth_transport_failed"
    code = typed_code or cause or error_code
    if derived == "http_rate_limited" and (code in _GENERIC or code == "protocol_auth_http_failed"):
        code = derived
    elif not code or code in _GENERIC:
        code = (error_code if error_code and error_code not in _GENERIC else None) or derived or code
    if not code:
        code = "request_unknown" if status == "request_unknown" or result.get("request_unknown") is True else None
    source = "structured"
    if driver == "sentinel_rs" and code == "sentinel_rs_registration_failed":
        from core.operations.errors import _sentinel_rs_error_cause

        # 旧 Rust 结果仅在原错误中包含已脱敏内核尾部。它只细化原内核泛码。
        legacy = _sentinel_rs_error_cause(result.get("error")) if isinstance(result.get("error"), str) else None
        if legacy and legacy["cause_code"] != "sentinel_rs_registration_failed":
            # 2FA 仍要求核心账号已保存；其余细化码只依赖内核原文证据。
            if (legacy["cause_code"] != "sentinel_rs_twofa_failed"
                    or result.get("core_persisted") is True):
                code, source = legacy["cause_code"], "legacy_adapter"

    if code:
        stage, named_op, component = _REASON_LOCATIONS.get(code, (None, None, None))
        if code.startswith("otp_network_") or code == "otp_page_network_error":
            stage, component = "email_otp", "roxy"
        if code.startswith("remail_"):
            stage, named_op, component = "email", "registration_email_acquire", "remail"
            http_status = http_status or _response_status(getattr(error, "http_status", None))
        elif code == "email_butler_claim_unconfirmed":
            http_status = http_status or _response_status(getattr(error, "status_code", None))
        elif operation == "mailbox_wait" and code in _BUTLER_RECIPIENT_CAUSES:
            component = "email_butler"
        if stage is None and operation:
            stage = observed or _REQUEST_STAGES[operation]
        if component is None:
            component = ("sentinel_rs" if driver == "sentinel_rs" and code.startswith("sentinel_rs_")
                         else "openai_auth" if operation and operation != "mailbox_wait"
                         else "registration")
        exception_type = facts.get("exception_type") or (type(error).__name__ if error is not None else None)
        observation["primary"] = _issue(
            code, stage=stage, operation=named_op or operation, component=component,
            route_attempt_no=route_attempt_no if stage or operation else None, source=source,
            fields={"http_status": http_status, "upstream_code": auth.get("code"),
                    "exception_type": exception_type, "transport_kind": transport},
        )
    if result.get("core_persisted") is True:
        observation["actions"].append({
            "operation": "registration_core_save", "submission": "unobserved", "response": "not_applicable",
            "business_result": "not_applicable", "local_result": "saved", "evidence_ref": {"kind": "run_result"},
        })
        issues = _postprocess_issues(result)
        if status == "partial_success" and observation["primary"] is None and issues:
            identified = [item for item in issues if item["resolution"] in {"identified", "coarse"}]
            primary = (identified or issues)[0]
            observation["primary"] = primary
            issues.remove(primary)
        observation["issues"].extend(issues)
    if result.get("current_password_not_submitted") is True:
        observation["actions"].append({
            "operation": "password_submit", "submission": "not_submitted", "response": "not_applicable",
            "business_result": "not_applicable", "local_result": "not_attempted",
            "evidence_ref": {"kind": "run_result"},
        })
    elif operation and response != "unobserved" and failure_kind not in {"no_mail", "mailbox_error"}:
        observation["actions"].append({
            "operation": operation, "submission": "unobserved", "response": response,
            "business_result": "unconfirmed", "local_result": "unobserved",
            "evidence_ref": {"kind": "run_result"},
        })
    return observation


def completion_observation(child, *, status, completed):
    """保留父收口步骤和关联子 Run 各自的原因。"""
    if status == "waiting":
        return None
    primary = None
    if status == "partial_success":
        code = "post_register_failure" if completed else "registration_completion_incomplete" if child else None
        primary = _issue(code or "task_failure_diagnostics_missing", component="registration")
    related = []
    if child and not completed and child.get("status") not in _SUCCESS:
        task_id = child.get("id")
        run_id = child.get("run_id")
        code = _reason_code(child.get("error_code"))
        if code and type(task_id) is int and task_id > 0 and type(run_id) is int and run_id > 0:
            issue = _issue(code)
            related.append({
                "relation": "child", "task_id": str(task_id), "run_id": str(run_id), "execution_id": None,
                "reason_code": issue["reason_code"], "resolution": issue["resolution"],
                "evidence_ref": {"kind": "run_result", "task_id": str(task_id), "run_id": str(run_id)},
            })
    return {"primary": primary, "related_causes": related}


def resume_dispatch_observation(result=None, *, source_missing=False, exception=None):
    """旧续跑包装只说明入队结果，不代替真实注册子任务的结果。"""
    result = mapping(result)
    if source_missing:
        code = "registration_resume_source_missing"
    elif exception is not None:
        code = "registration_resume_dispatch_failed"
    elif result.get("ok"):
        code = "registration_resume_handoff_pending"
    else:
        code = _reason_code(result.get("cause_code")) or _reason_code(result.get("error_code"))
        code = code or "registration_resume_dispatch_rejected"
    primary = _issue(code, stage="preflight", operation="registration_resume_dispatch", component="scheduler",
                     fields={"exception_type": type(exception).__name__} if exception else None)
    observation = {"primary": primary}
    if result.get("ok"):
        primary["kind"] = "blocked"
        observation["aggregate"] = {
            "observed_outcome": "waiting", "counts": {"total": 1, "succeeded": 0, "failed": 0, "pending": 1},
            "reason_groups": [], "detail_ref": None,
        }
    return observation


def _owned_historical_record(owner, record, *parents, historical=False):
    from ..normalize import _merge_identity

    records = [part for item in (*parents, record) for part in (item, mapping(item.get("scope")))]
    relations = (None, "current", "historical", "recovered") if historical else (None, "current")
    if any(item.get("relation") not in relations for item in records):
        return False
    declared = _merge_identity(*records)
    if declared is None or _merge_identity(owner, declared) is None:
        return False
    if any(key in declared and key not in owner
           for key in ("task_id", "run_id", "run_uuid", "execution_id", "attempt_id")):
        return False
    return all(item.get("job_id") is None or str(item["job_id"]) == str(owner.get("job_id"))
               for item in records)


def _historical_summary(owner, value):
    summary = mapping(value)
    if not _owned_historical_record(owner, summary):
        return {}
    selected = dict(summary)
    for key in ("registration_diagnostics", "route_failure", "cause_diagnostics", *_POSTPROCESS):
        record = mapping(summary.get(key))
        current_facts = mapping(selected.get("registration_diagnostics")) if key in {"route_failure", "cause_diagnostics"} else {}
        if record and not _owned_historical_record(owner, record, summary, current_facts):
            selected.pop(key, None)
        elif key == "registration_diagnostics" and record:
            auth = mapping(record.get("auth_error"))
            if auth and not _owned_historical_record(owner, auth, summary, record):
                selected[key] = {field: item for field, item in record.items() if field != "auth_error"}
    audit = summary.get("registration_recovery_audit")
    if isinstance(audit, list):
        selected["registration_recovery_audit"] = []
        for entry in audit[-4:]:
            if not isinstance(entry, dict) or not _owned_historical_record(owner, entry, summary, historical=True):
                continue
            kept = dict(entry)
            for key in ("registration_diagnostics", "route_failure"):
                record = mapping(entry.get(key))
                if record and not _owned_historical_record(owner, record, summary, entry, historical=True):
                    kept.pop(key, None)
                elif key == "registration_diagnostics" and record:
                    auth = mapping(record.get("auth_error"))
                    if auth and not _owned_historical_record(owner, auth, summary, entry, record, historical=True):
                        kept[key] = {field: item for field, item in record.items() if field != "auth_error"}
            selected["registration_recovery_audit"].append(kept)
    return selected


def _historical_request(summary):
    from ..normalize import _merge_identity

    requests = [mapping(summary.get(key)) for key in
                ("registration_diagnostics", "route_failure", "cause_diagnostics")]
    records = [part for record in (summary, *requests) for part in (record, mapping(record.get("scope")))]
    # 两个来源的 Run/execution 属于不同命名域，只比较请求级声明。
    identity = _merge_identity(*({key: record[key] for key in
                                 ("request_id", "route_attempt_no", "step_instance_id") if key in record}
                                for record in records))
    operations = {operation for record in records if (operation := identifier(record.get("operation")))}
    endpoint = mapping(summary.get("cause_diagnostics")).get("auth_endpoint")
    if endpoint in {"nextauth_signin", "nextauth_csrf"}:
        operations.add("email_submit" if endpoint == "nextauth_signin" else "preauth")
    specific_reason = any(code not in _GENERIC for key in ("cause_code", "error_code")
                          if (code := identifier(summary.get(key))))
    return bool(any(requests) or identity or operations or specific_reason), identity, operations


def _merge_historical_summaries(current, source):
    current_has_request, current_identity, current_operations = _historical_request(current)
    source_has_request, source_identity, source_operations = _historical_request(source)
    if current_has_request and source_has_request:
        from ..normalize import _merge_identity

        operations = current_operations | source_operations
        same_operation = (len(operations) <= 1 or operations in (
            {"password_submit", "password_create"}, {"password_submit", "password_verify"},
        ))
        if (current_identity is None or source_identity is None
                or not current_identity.get("request_id")
                or current_identity["request_id"] != source_identity.get("request_id")
                or _merge_identity(current_identity, source_identity) is None or not same_operation):
            # 不把另一请求的原因、位置或响应拼到当前摘要；缺身份也不推定同请求。
            return current
    return {**current, **source}


def historical_observation(run, evidence=()):
    """只适配历史 Run 已持久的结果。事件由统一裁决器独立核验。"""
    from ..normalize import _merge_identity

    status = run.get("status")
    owner = _merge_identity(run, {"run_id": run.get("id")})
    if owner is None:
        return None
    if run.get("source_system") == "registration_jobs":
        owner["job_id"] = run.get("source_id")
    summary = _historical_summary(owner, run.get("result_summary"))
    if run.get("task_type") == "sentinel_maintenance_check":
        code = identifier(summary.get("error_code"))
        if code == "maintenance_cache_changed":
            return sentinel_maintenance_observation(code, preflight=True)
        if code in _SENTINEL_OTHER | _SENTINEL_DOWNLOAD | _SENTINEL_VALIDATE | _SENTINEL_CACHE_READ:
            return sentinel_maintenance_observation(
                code if status not in _SUCCESS else None, cache_save_failed=code == "cache_io_failed" and status in _SUCCESS,
            )
        return None
    source = mapping(run.get("registration_source"))
    if source and (
        run.get("source_system") == "registration_jobs"
        and source.get("job_id") is not None and str(source["job_id"]) == str(run.get("source_id"))
        and (run.get("attempt_id") is None or str(run["attempt_id"]) == str(source.get("attempt_id")))
        and (run.get("registration_execution_id") is None or run["registration_execution_id"] == source.get("execution_id"))
        and (status == source.get("status") or (status == "failed" and source.get("status") == "request_unknown"))
    ):
        # 注册 Run 的 execution_id 和 id 属于注册执行域，不是 Operation Run 的编号。
        source_owner = _merge_identity({key: source.get(key) for key in ("attempt_id", "execution_id")},
                                       {"run_id": source.get("id")})
        if source_owner is not None:
            source_owner["job_id"] = source["job_id"]
            summary = _merge_historical_summaries(
                summary, _historical_summary(source_owner, source.get("result_summary")),
            )
    if not any(summary.get(key) is not None for key in (
        "cause_code", "error_code", "registration_diagnostics", "cause_diagnostics", "route_failure",
        "registration_recovery_audit", "current_password_not_submitted",
    )):
        return None
    marker = mapping(summary.get("registration_diagnostic_source"))
    driver = marker.get("driver") if marker.get("version") == 1 else summary.get("driver")
    return registration_observation(summary, status=status, driver=driver)


def registration_diagnostic_source(observation, driver):
    """生成窄来源版本，供既有 Operation Run 初版写入核对。"""
    observation = serialize_observation(observation)
    payload = json.dumps(observation, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    return {"version": 1, "driver": driver if isinstance(driver, str) and driver in _DRIVERS else None,
            "digest": hashlib.sha256(payload).hexdigest()}


def sentinel_maintenance_observation(reason, *, preflight=False, cache_save_failed=False):
    """按本轮候选检查的原结果区分预检、资源、缓存与诊断缺口。"""
    primary = None
    if preflight:
        primary = _issue(reason, stage="preflight", operation="sentinel_maintenance_preflight", component="sentinel_cache")
    elif reason:
        code = _reason_code(reason) or "check_failed"
        if code in _SENTINEL_DOWNLOAD:
            operation, component = "sentinel_resource_download", "sentinel_assets"
        elif code in _SENTINEL_VALIDATE:
            operation, component = "sentinel_resource_validate", "sentinel_assets"
        elif code in _SENTINEL_CACHE_READ:
            operation, component = "sentinel_cache_read", "sentinel_cache"
        elif code == "cache_io_failed":
            operation, component = "sentinel_resource_check", "sentinel_cache"
        else:
            operation, component = "sentinel_resource_check", "sentinel_assets"
        primary = _issue(code, stage="sentinel_check", operation=operation, component=component)
    issues = []
    if cache_save_failed:
        issues.append(_issue("cache_io_failed", stage="sentinel_check",
                             operation="sentinel_cache_write", component="sentinel_cache"))
    return {"primary": primary, "issues": issues}
