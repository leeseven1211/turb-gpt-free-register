"""从固定子执行提取父任务旧错误分类所需的有限诊断字段。"""
from collections.abc import Mapping

from core.operations.diagnostics.adapters.aggregates import GAP, known_code
from core.operations.diagnostics.legacy import identifier


def _request_details(value):
    if not isinstance(value, Mapping):
        return {}
    details = {key: text for key in (
        "operation", "cause_operation", "failure_kind", "cause_failure_kind", "exception_type", "remote_code",
    ) if (text := identifier(value.get(key))) is not None}
    method = value.get("request_method")
    if isinstance(method, str) and method in {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"}:
        details["request_method"] = method
    path = value.get("request_path")
    if (isinstance(path, str) and path.startswith("/") and len(path) <= 300
            and not any(char in path for char in ("?", "#", "\n", "\r", "://"))):
        details["request_path"] = path
    for key in ("http_status", "curl_error_code"):
        number = value.get(key)
        if type(number) is int and (100 <= number <= 599 if key == "http_status" else 0 <= number <= 999):
            details[key] = number
    if type(value.get("response_observed")) is bool:
        details["response_observed"] = value["response_observed"]
    return details


def child_failure_details(child, fallback_stage):
    """只转交已保存的原因与阶段，不复制账号材料、异常原文或子事件编号。"""
    summary = child.get("result_summary") or {}
    info = summary.get("error_info")
    info = info if isinstance(info, Mapping) else {}
    code = known_code(summary.get("error_code"), info.get("code"), child.get("error_code"))
    values = {"failure_stage": identifier(summary.get("failure_stage") or child.get("failure_stage")
                                         or summary.get("stage")) or fallback_stage}
    if code != GAP:
        values["error_code"] = code
    cause = known_code(summary.get("cause_code"), info.get("cause_code"), code)
    if cause != GAP:
        values["cause_code"] = cause
    auth_stage = identifier(summary.get("auth_stage") or info.get("auth_stage"))
    if auth_stage:
        values["auth_stage"] = auth_stage
    for key in ("auth_diagnostics", "request_diagnostics"):
        details = _request_details(summary.get(key) or info.get(key))
        if details:
            values[key] = details
    return values
