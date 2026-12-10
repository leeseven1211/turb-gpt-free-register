"""把销售结构化事实转成独立任务诊断。"""
from __future__ import annotations

from urllib.error import HTTPError

from ..catalog import get_reason
from ..contracts import DiagnosticValidationError, _public_id
from ..legacy import identifier, issue_from_code, mapping

_GAP = "task_failure_diagnostics_missing"


def issue(code, *, stage, operation, component, provider=None, upstream_code=None, exception=None,
          http_status=None, transport_kind=None, request_id=None, resolution=None, source="structured"):
    ref = {"kind": "request", "request_id": request_id} if request_id else {"kind": "run_result"}
    fields = {
        "upstream_code": identifier(upstream_code), "http_status": http_status, "transport_kind": transport_kind,
        "exception_type": getattr(exception, "diagnostic_exception_type", None) or (type(exception).__name__ if exception else None),
    }
    return issue_from_code(
        identifier(code) or _GAP, source=source, provider=provider, authored={"component": component, "resolution": resolution},
        location={"step_id": stage, "stage": stage, "operation": operation,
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


_HISTORICAL_FAILURES = {"failed", "partial_success", "attention_required", "request_unknown", "unknown", "unconfirmed"}


def _historical_id(value):
    try:
        return _public_id(value, "历史交易编号")
    except DiagnosticValidationError:
        return None


def historical_observation(run, evidence):
    """补充旧历史中明确持久的销售归档事实。"""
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
    return None
