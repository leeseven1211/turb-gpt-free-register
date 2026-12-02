"""把提链、支付与销售的结构化事实转成独立任务诊断。"""
from __future__ import annotations

import logging
from collections.abc import Mapping
from urllib.error import HTTPError

from ..catalog import get_reason
from ..contracts import DiagnosticValidationError, _public_id, serialize_observation, validate_observation
from ..legacy import evidence_fields, identifier, issue_from_code, mapping, operation_name

logger = logging.getLogger(__name__)
_GAP = "task_failure_diagnostics_missing"
_EXTRACT_STEPS = {"extraction": "extract_link", "extract_link": "extract_link"}


def issue(code, *, stage, operation, component, provider=None, upstream_code=None, exception=None,
          http_status=None, transport_kind=None, request_id=None, resolution=None, source="structured"):
    ref = {"kind": "request", "request_id": request_id} if request_id else {"kind": "run_result"}
    fields = {
        "upstream_code": identifier(upstream_code), "http_status": http_status, "transport_kind": transport_kind,
        "exception_type": getattr(exception, "diagnostic_exception_type", None) or (type(exception).__name__ if exception else None),
    }
    return issue_from_code(
        identifier(code) or _GAP, source=source, provider=provider, authored={"component": component, "resolution": resolution},
        location={"step_id": _EXTRACT_STEPS.get(stage, stage), "stage": stage, "operation": operation,
                  "request_id": request_id, "route_attempt_no": None, "evidence_ref": ref},
        refs=[ref], fields=fields,
    )


def action(operation, *, request_id=None, submission="unobserved", response="unobserved",
           business_result="unconfirmed", local_result="unobserved"):
    return {
        "operation": operation, "request_id": request_id, "submission": submission, "response": response,
        "business_result": business_result, "local_result": local_result,
        "evidence_ref": {"kind": "request", "request_id": request_id} if request_id else {"kind": "run_result"},
    }


def observation(*, primary=None, issues=(), actions=(), related=(), stage=None):
    return {"primary": primary, "issues": list(issues), "actions": list(actions), "related_causes": list(related),
            "last_observed_stage": stage}


def related_cause(problem, relation, *, run_id=None):
    ref = (problem.get("location") or {}).get("evidence_ref")
    if ref is None:
        ref = next(iter((problem.get("evidence") or {}).get("refs", [])), None)
    if run_id is not None:
        ref = {**(ref or {"kind": "run_result"}), "run_id": str(run_id)}
    return {
        "relation": relation, "task_id": None, "run_id": str(run_id) if run_id is not None else None, "execution_id": None,
        "reason_code": problem["reason_code"],
        "resolution": problem.get("resolution") or get_reason(problem["reason_code"]).specificity,
        "evidence_ref": ref,
    }


def record_observation(context, *, stage, message, diagnostic):
    """独立观察失败时保留原业务轨迹。"""
    writer = getattr(context, "record_observation", None)
    if not callable(writer):
        return
    try:
        writer(stage=stage, message=message, diagnostic=diagnostic)
    except Exception as error:
        logger.warning("交易任务诊断观察写入失败，异常类型 %s", type(error).__name__)


def inline_issues(result, *, step_id):
    """内联操作在父 Run 内只提供子步骤问题。"""
    raw = result.get("diagnostic") if isinstance(result, Mapping) else None
    diagnostic = serialize_observation(raw) if isinstance(raw, Mapping) else None
    if not diagnostic:
        return []
    issues = (diagnostic.get("primary"), *diagnostic.get("issues", ()))
    return [{**issue, "location": {**(issue.get("location") or {}), "step_id": step_id}}
            for issue in issues if issue][:5]


def sale_issue(code, *, stage, operation, error=None):
    cause = getattr(error, "__cause__", None)
    status = cause.code if isinstance(cause, HTTPError) else None
    if operation in {"sales_source_archive", "sales_source_read", "sales_history_read"}:
        component = "sales_source"
    elif operation in {"sales_listing_save", "sales_history_save"}:
        component = "postgres"
    elif operation == "sales_preflight":
        component = "sales"
    else:
        component = "sales_shop"
    return issue(code, stage=stage, operation=operation, component=component, exception=cause or error,
                 http_status=status, transport_kind="timeout" if code in {"shop_timeout", "source_timeout"} else None)


def provider_issue(provider, code, *, stage, operation, exception=None, upstream_code=None,
                   http_status=None, request_id=None, resolution=None, source="structured"):
    component = provider if provider in {"legacy", "lumen_flow", "huanguang", "anguang", "xxsyun"} else "extract_link"
    return issue(code, stage=stage, operation=operation, component=component, provider=provider,
                 upstream_code=upstream_code, exception=exception, http_status=http_status, request_id=request_id,
                 transport_kind=getattr(exception, "diagnostic_transport_kind", None), resolution=resolution, source=source)


def outcome(state):
    return {"succeeded": "confirmed_success", "failed": "confirmed_failure"}.get(state, "unconfirmed")


def plus_outcome(state):
    return {"confirmed": "confirmed_success", "not_applicable": "not_applicable"}.get(state, "unconfirmed")


_HISTORICAL_FAILURES = {"failed", "partial_success", "attention_required", "request_unknown", "unknown", "unconfirmed"}
_HISTORICAL_PROVIDERS = {"legacy", "lumen_flow", "huanguang", "anguang"}
_ACTION_AXES = ("submission", "response", "business_result", "local_result")


def _historical_id(value):
    try:
        return _public_id(value, "历史交易编号")
    except DiagnosticValidationError:
        return None


def _historical_request(run, summary, evidence, reason, provider, raw_code, ref):
    expected_request = identifier(summary.get("request_id")) or identifier(run.get("request_id"))
    failure_states = (None, "failed", "failure", "error", "rejected", "timeout")

    def explicit_operation(record):
        if record.get("provider") not in (None, provider) or record.get("upstream_code") != raw_code:
            return None
        if (record.get("relation") not in (None, "current") or record.get("recovered") is True
                or any(record.get(key) is not None for key in ("child_task_id", "child_run_id", "child_execution_id"))
                or any(record.get(key) not in failure_states for key in ("status", "step_state", "state_after", "outcome"))
                or record.get("business_result") in ("confirmed_success", "not_applicable")):
            return None
        for scope in (record, mapping(record.get("scope"))):
            if any(scope.get(key) is not None and str(scope[key]) != ref.get(key)
                   for key in ("run_id", "task_id", "execution_id")):
                return None
            if expected_request and scope.get("request_id") not in (None, expected_request):
                return None
        if expected_request and record.get("request_id") != expected_request:
            return None
        operation = operation_name(record)
        return operation if operation and (not reason.allowed_operations or operation in reason.allowed_operations) else None

    failure_id = _historical_id(summary.get("failure_event_id") or run.get("failure_event_id"))
    execution_id = identifier(run.get("execution_id"))
    if failure_id and ref.get("run_id"):
        for event in evidence:
            event = mapping(event)
            details = mapping(event.get("detail"))
            if (event.get("event_type") not in {"request.failed", "stage.failed"}
                    or _historical_id(event.get("id")) != failure_id
                    or _historical_id(event.get("run_id")) != ref["run_id"]
                    or (event.get("task_id") is not None and _historical_id(event["task_id"]) != ref.get("task_id"))
                    or (execution_id and (details.get("execution_id") or event.get("execution_id")) != execution_id)
                    or event.get("relation") not in (None, "current")):
                continue
            operation = explicit_operation(details)
            if operation and details.get("provider") == provider:
                return details, operation, identifier(details.get("raw_stage") or event.get("stage")), {
                    **ref, "kind": "event", "event_id": failure_id,
                }
    for key in ("cause_diagnostics", "request_diagnostics"):
        details = mapping(summary.get(key))
        operation = explicit_operation(details)
        if operation:
            return details, operation, identifier(details.get("raw_stage") or details.get("stage")), ref
    return {}, None, None, ref


def historical_observation(run, evidence):
    """补充旧历史中明确持久的 provider 失败码与销售归档事实。"""
    if run.get("status") not in _HISTORICAL_FAILURES:
        return None
    summary = mapping(run.get("result_summary"))
    ref = {"kind": "run_result"}
    if run_id := _historical_id(run.get("id") or run.get("run_id")):
        ref["run_id"] = run_id
    if task_id := _historical_id(run.get("task_id")):
        ref["task_id"] = task_id
    if execution_id := identifier(run.get("execution_id")):
        ref["execution_id"] = execution_id
    if run.get("task_type") == "sales_sync":
        if not all(type(summary.get(key)) is int and summary[key] > 0 for key in ("failed_count", "archive_failed_count")):
            return None
        groups = summary.get("item_results")
        if not isinstance(groups, (list, tuple)):
            return None
        causes = {}
        for group in groups:
            if not isinstance(group, (list, tuple)):
                continue
            for row in group:
                code = identifier(mapping(row).get("archive_error_code"))
                if code and code not in causes and len(causes) < 20:
                    reason = get_reason(code)
                    if reason.specificity != "missing":
                        causes[code] = {"relation": "cleanup", "reason_code": reason.reason_code, "resolution": reason.specificity,
                                        "run_id": run_id, "task_id": task_id, "execution_id": execution_id, "evidence_ref": ref}
        return observation(related=causes.values()) if causes else None
    if run.get("task_type") != "extract_link":
        return None
    raw_code = identifier(summary.get("failure_code"))
    if not raw_code:
        return None
    extraction_failed = summary.get("extraction_status") == "failed"
    payment_failed = summary.get("payment_status") == "failed" or (
        summary.get("payment_status") == "not_started" and summary.get("extraction_status") == "succeeded"
        and raw_code in {"MATERIAL_UNSUPPORTED", "MATERIAL_MISSING"}
    )
    if not (extraction_failed or payment_failed):
        return None
    data = mapping(run.get("data"))
    summary_provider = identifier(summary.get("provider_id"))
    data_provider = identifier(data.get("provider_id"))
    if summary_provider and data_provider and summary_provider != data_provider:
        return None
    source = summary.get("payment_source")
    if source and data.get("payment_source") not in (None, source):
        return None
    independent_payment_failed = payment_failed and not extraction_failed and (source or data.get("payment_source")) == "xxsyun"
    provider = "xxsyun" if independent_payment_failed else summary_provider or data_provider
    if not independent_payment_failed and provider not in _HISTORICAL_PROVIDERS:
        return None
    reason = get_reason(raw_code, provider=provider)
    if reason.reason_code == raw_code or reason.specificity == "missing":
        return None
    request, operation, stage, evidence_ref = _historical_request(run, summary, evidence, reason, provider, raw_code, ref)
    request_id = identifier(request.get("request_id"))
    if request_id:
        evidence_ref = {**evidence_ref, "request_id": request_id}
    location = {"step_id": _EXTRACT_STEPS.get(stage, stage), "stage": stage, "operation": operation,
                "request_id": request_id, "evidence_ref": evidence_ref} if operation else None
    refs = [evidence_ref, ref] if evidence_ref["kind"] == "event" else [evidence_ref]
    problem = issue_from_code(reason.reason_code, source="legacy_code", authored={"component": provider},
                              location=location, refs=refs, fields={**evidence_fields(request), "upstream_code": raw_code})
    actions = []
    axes = {key: request[key] for key in _ACTION_AXES if key in request}
    if operation and axes:
        try:
            facts = {"operation": operation, "request_id": request_id, "evidence_ref": evidence_ref, **axes}
            actions = validate_observation({"actions": [facts]})["actions"]
        except DiagnosticValidationError:
            pass
    return observation(primary=problem, actions=actions)
