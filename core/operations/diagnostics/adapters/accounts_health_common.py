"""账号健康诊断共享的定位、原因和取消投影。"""
from __future__ import annotations

from ..legacy import issue_from_code


def location(stage, operation, *, ref=None):
    return {"step_id": stage, "stage": stage, "operation": operation,
            "request_id": None, "route_attempt_no": None, "evidence_ref": ref}


def issue(code, *, stage, operation, component, fields=None, exception=None, ref=None, kind=None,
          source="structured"):
    ref = ref or {"kind": "run_result"}
    fields = dict(fields or {})
    if exception is not None:
        fields["exception_type"] = type(exception).__name__
    return issue_from_code(code, source=source, authored={"component": component, "kind": kind},
                           location=location(stage, operation, ref=ref), refs=[ref], fields=fields)


def stopped(stage, operation):
    return {"primary": issue("user.interrupted", stage=stage, operation=operation, component="operator"),
            "last_observed_stage": stage}
