"""从历史错误字段和独立请求记录读取诊断。"""

from __future__ import annotations

from collections.abc import Callable, Mapping

from core.operations.errors import classify_task_error

from .catalog import DIAGNOSTIC_COMPONENTS, DIAGNOSTIC_OPERATIONS, REASONS, get_reason
from .contracts import DiagnosticValidationError, _identifier


_ACTION_COMPONENTS = {
    "email_otp": "email_butler",
    "mfa_activate": "openai_auth",
    "mfa_issue_challenge": "openai_auth",
    "mfa_verify": "openai_auth",
    "network_preflight": "openai_auth",
    "plan_check": "openai",
    "twofa_candidate_check": "openai_auth",
}
_REASON_COMPONENTS = {
    "internal.storage": "postgres",
    "plan_http_rate_limited": "openai",
}
_TRANSPORT_KINDS = {
    "Timeout": "timeout",
    "ReadTimeout": "timeout",
    "ConnectTimeout": "timeout",
    "TimeoutError": "timeout",
    "SSLCertVerificationError": "certificate",
    "SSLError": "tls",
    "ProxyError": "proxy",
    "ConnectionError": "connection",
    "ConnectionResetError": "connection",
    "ConnectionAbortedError": "connection",
}
_CURL_KINDS = {
    5: "proxy_dns", 6: "dns", 7: "connect", 18: "partial_response", 28: "timeout",
    35: "tls", 52: "empty_response", 55: "send", 56: "connection", 60: "certificate", 97: "proxy",
}
# 旧通报码与其可被细化的请求动作。
_GENERIC_REQUEST_OPERATIONS = {
    "mfa_verify_failed": "mfa_verify", "mfa_network_error": "mfa_verify",
    "plan_http_error": "plan_check",
}
_RATE_LIMIT_REASONS = {"plan_check": "plan_http_rate_limited"}
_RECEIPT_ONLY_CODES = frozenset({"request_unknown", "account_action_request_unknown"})


def mapping(value: object) -> Mapping:
    return value if isinstance(value, Mapping) else {}


def identifier(value: object) -> str | None:
    try:
        return _identifier(value, "diagnostic")
    except DiagnosticValidationError:
        return None


def operation_name(record: Mapping) -> str | None:
    name = identifier(record.get("cause_operation") or record.get("operation") or record.get("action"))
    return name if name in DIAGNOSTIC_OPERATIONS else None


def evidence_fields(record: Mapping) -> dict:
    fields = {
        key: value for key in ("exception_type", "upstream_code", "transport_kind", "country")
        if (value := identifier(record.get(key))) is not None
    }
    status = record.get("http_status")
    if type(status) is int and 100 <= status <= 599:
        fields["http_status"] = status
    return fields


def issue_from_code(
    code: str, *, source: str, provider: str | None = None, authored: Mapping | None = None,
    location: dict | None = None, refs: list[dict] | None = None, fields: Mapping | None = None,
) -> dict:
    reason = get_reason(code, provider=provider)
    authored = authored or {}
    operation = (location or {}).get("operation")
    if reason.allowed_operations and operation not in (*reason.allowed_operations, None):
        return issue_from_code("task_failure_diagnostics_missing", source=source, location=location, refs=refs)
    specificity = reason.specificity
    if specificity in {"identified", "coarse"} and authored.get("resolution") in {"coarse", "missing", "conflict"}:
        specificity = authored["resolution"]
    component = authored.get("component")
    if reason.category == "diagnostics":
        kind, component = "diagnostic_gap", "diagnostics"
    elif reason.category == "control":
        kind = "control"
    else:
        kind = "blocked" if authored.get("kind") == "blocked" or code == "twofa_prior_activation_unconfirmed" else "error"
    return {
        "kind": kind,
        "category": reason.category,
        "reason_code": reason.reason_code,
        "resolution": specificity,
        "component": (component if component in DIAGNOSTIC_COMPONENTS else None)
        or _REASON_COMPONENTS.get(reason.reason_code) or _ACTION_COMPONENTS.get(operation) or "unknown",
        "location": location,
        "evidence": {"source": source, "refs": refs or [], **evidence_fields(fields or {})},
    }


def request_observation(record: Mapping) -> tuple[str | None, str | None, dict]:
    """只解读一份请求记录中出现的操作、错误和证据。"""
    operation = operation_name(record)
    fields = evidence_fields(record)
    failure_kind = identifier(record.get("cause_failure_kind") or record.get("failure_kind"))
    status = fields.get("http_status")
    if status == 429:
        code = _RATE_LIMIT_REASONS.get(operation, f"{operation}_http_rate_limited")
        if code in REASONS:
            return code, operation, fields
        if operation:
            return "http_rate_limited", operation, fields
    if type(status) is int and 400 <= status <= 599:
        code = f"{operation}_http_error"
        if code in REASONS:
            return code, operation, fields
    if failure_kind == "transport_error" or fields.get("transport_kind"):
        curl = record.get("curl_error_code")
        transport = fields.get("transport_kind") or (
            _CURL_KINDS.get(curl) if type(curl) is int else None
        ) or _TRANSPORT_KINDS.get(fields.get("exception_type")) or "error"
        code = f"{operation}_transport_{transport}"
        if code in REASONS:
            return code, operation, {**fields, "transport_kind": transport}
    return None, operation, fields


def issue_operations(issue: Mapping) -> tuple[str, ...]:
    reason = get_reason(issue["reason_code"])
    current_op = (issue.get("location") or {}).get("operation")
    if current_op:
        return (current_op,)
    historic = _GENERIC_REQUEST_OPERATIONS.get(reason.reason_code)
    return reason.allowed_operations or ((historic,) if historic else ())


def can_refine(issue: Mapping, *, operation: str | None) -> bool:
    return operation is not None and (
        operation in issue_operations(issue) or issue["reason_code"] in _RECEIPT_ONLY_CODES
    )


def _legacy_result_ref(scope: Mapping) -> dict:
    return {"kind": "run_result", **{
        key: scope[key] for key in ("task_id", "run_id", "run_uuid", "execution_id", "attempt_id", "request_id")
        if scope.get(key)
    }}


def adapt_legacy(
    legacy: Mapping, *, scope: Mapping, terminal_status: str | None,
    resolve_identity: Callable[..., dict | None],
) -> list[tuple[dict, dict]]:
    """读取历史白名单。历史正文仅在没有更强记录时补充原因。"""
    summary = mapping(legacy.get("result_summary"))
    provider = identifier(legacy.get("provider") or summary.get("provider"))
    ref = _legacy_result_ref(scope)
    candidates = []
    for parent in (legacy, summary):
        containers = (legacy, summary) if parent is summary else (legacy,)
        # 内层可以补齐父级缺少的身份。每份记录和祖先合并后独立校验。
        saved_info = mapping(parent.get("error_info"))
        for source, lineage in ((parent, containers), (saved_info, (*containers, saved_info))):
            resolved_ids = resolve_identity(*lineage) if source else None
            if resolved_ids is None:
                continue
            source_ref = _legacy_result_ref({**scope, **resolved_ids})
            for key in ("cause_code", "error_code", "cause_display_code", "code", "display_code"):
                if code := identifier(source.get(key)):
                    candidates.append((issue_from_code(code, source="legacy_code", provider=provider, refs=[source_ref]),
                                       resolved_ids))
        for key in ("auth_diagnostics", "cause_diagnostics", "request_diagnostics"):
            record = mapping(parent.get(key))
            request_ids = resolve_identity(*containers, record) if record else None
            if request_ids is None:
                continue
            code, operation, fields = request_observation(record)
            if code is None:
                continue
            request_id = request_ids.get("request_id")
            request_ref = _legacy_result_ref({**scope, **request_ids})
            location = {
                "step_id": None, "stage": None, "operation": operation, "request_id": request_id,
                "route_attempt_no": request_ids.get("route_attempt_no"), "evidence_ref": request_ref,
            }
            candidates.append((issue_from_code(code, source="legacy_request", location=location,
                                               refs=[request_ref], fields=fields), request_ids))
    if candidates:
        return candidates

    # 不传进度阶段或整份结果摘要，分类器的猜测位置也不进入诊断。
    raw = legacy.get("error_message")
    cancel_reason = legacy.get("cancel_reason")
    if type(raw) is str and raw.strip() or type(cancel_reason) is str and cancel_reason.strip():
        info = classify_task_error(
            raw if type(raw) is str else "", task_type=scope["task_type"], task_status=terminal_status or "",
            cancel_reason=cancel_reason if type(cancel_reason) is str else "",
        ) or {}
        for key in ("cause_display_code", "cause_code", "display_code", "code"):
            code = identifier(info.get(key))
            reason = get_reason(code, provider=provider) if code else None
            if reason and reason.reason_code in REASONS and reason.category != "diagnostics":
                return [(issue_from_code(code, source="legacy_text", provider=provider, refs=[ref]), {})]
    return []
