"""Codex 凭据、本地回执与 Sub2API 同步的诊断事实。"""

from ..catalog import get_reason
from ..legacy import identifier, issue_from_code, mapping


def issue(code, stage, operation, component, *, exception=None, http_status=None, upstream_code=None,
          request_id=None, blocked=False, step=None, identity=None):
    ref = _ref(request_id, identity)
    return issue_from_code(
        identifier(code) or "task_failure_diagnostics_missing",
        source="structured",
        authored={"component": component, "kind": "blocked" if blocked else "error"},
        location={"step_id": step or stage, "stage": stage, "operation": operation,
                  "request_id": request_id, "evidence_ref": ref,
                  "route_attempt_no": (identity or {}).get("route_attempt_no")},
        refs=[ref],
        fields={
            "http_status": http_status if http_status is not None else getattr(exception, "diagnostic_http_status", None),
            "upstream_code": upstream_code,
            "exception_type": getattr(exception, "diagnostic_exception_type", None)
            or (type(exception).__name__ if exception is not None else None),
            "transport_kind": getattr(exception, "diagnostic_transport_kind", None),
        },
    )


def _ref(request_id, identity=None):
    ref = {"kind": "request", "request_id": request_id} if request_id else {"kind": "run_result"}
    if identity:
        ref.update({key: identity[key] for key in ("run_id", "task_id", "run_uuid", "execution_id", "attempt_id")
                    if key in identity})
    return ref


def action(operation, *, submission="unobserved", response="unobserved", business="unconfirmed",
           local="unobserved", request_id=None, identity=None):
    return {
        "operation": operation, "request_id": request_id, "submission": submission, "response": response,
        "business_result": business, "local_result": local, "evidence_ref": _ref(request_id, identity),
    }


def observation(*, primary=None, issues=(), actions=(), related=(), aggregate=None, stage=None):
    return {"primary": primary, "issues": list(issues), "actions": list(actions),
            "related_causes": list(related), "aggregate": aggregate, "last_observed_stage": stage}


def local_action(operation, confirmed, *, request_id=None):
    return action(operation, response="not_applicable", request_id=request_id,
                  business="confirmed_success" if confirmed else "unconfirmed",
                  local="saved" if confirmed else "save_failed")


def readback_action(operation, confirmed, *, request_id=None):
    return action(operation, response="not_applicable", request_id=request_id,
                  business="confirmed_success" if confirmed else "unconfirmed", local="not_applicable")


_SUB2API_PRE_UPLOAD_STAGES = {"configuration", "read_credential", "resolve_account", "queue_sync"}
_SUB2API_ENABLE_STAGES = {"enable", "enable_scheduling", "reset_error", "confirm"}
_SUB2API_REJECTION = {"sub2api_auth_rejected", "sub2api_upload_rejected", "sub2api_operation_rejected"}
_SUB2API_SKIP_REASONS = {
    "disabled": "sub2api_sync_disabled",
    "not_previously_uploaded": "sub2api_sync_no_prior_upload",
    "deferred_to_original_targets": "sub2api_sync_deferred",
}


def sub2api_operation(stage, upload_operation="sub2api_upload"):
    if stage in {"persist_metadata", "local_writeback"}:
        return "sub2api_metadata_writeback"
    if stage in _SUB2API_ENABLE_STAGES:
        return "sub2api_enable"
    if stage == "queue_sync":
        return "sub2api_sync_queue"
    if stage in {"configuration", "read_credential", "resolve_account"}:
        return {"configuration": "sub2api_configuration", "read_credential": "sub2api_credential_read",
                "resolve_account": "sub2api_resolve"}[stage]
    return upload_operation


def sub2api_facts(result, *, upload_operation="sub2api_upload", started=None, exception=None, identity=None):
    """远端上传、启用、入队和本地回执各自读取已有证据。"""
    result = mapping(result)
    status = identifier(result.get("status"))
    stage = identifier(result.get("stage"))
    code = identifier(result.get("error_code") or result.get("reason_code")) or _SUB2API_SKIP_REASONS.get(status)
    if code == "sub2api_sync_enqueue_failed":
        stage = "queue_sync"
        actual_code = identifier(getattr(exception, "code", None))
        if actual_code and get_reason(actual_code).specificity != "missing":
            code = actual_code
    upload_result = result.get("uploaded")
    operation = sub2api_operation(stage, upload_operation)
    request_id = (identity or {}).get("request_id")
    upload_identity = identity if operation == upload_operation else None
    upload_request_id = (upload_identity or {}).get("request_id")
    actions, issues = [], []
    if status == "pending" or operation == "sub2api_sync_queue":
        actions.append(action("sub2api_sync_queue", response="not_applicable",
                              business="confirmed_success" if status == "pending" else "unconfirmed"))
    if upload_result is True:
        actions.append(action(upload_operation, submission="submitted", response="received",
                              business="confirmed_success", local="not_applicable", request_id=upload_request_id,
                              identity=upload_identity))
    elif code or upload_result is False or started is not None:
        if started is False or stage in _SUB2API_PRE_UPLOAD_STAGES or status in _SUB2API_SKIP_REASONS or status == "pending":
            actions.append(action(upload_operation, submission="not_submitted", response="not_applicable",
                                  business="not_applicable", local="not_attempted", request_id=upload_request_id,
                                  identity=upload_identity))
        else:
            confirmed_failure = code in _SUB2API_REJECTION and operation == upload_operation
            http_status = getattr(exception, "diagnostic_http_status", None)
            response_observed = operation == upload_operation and (confirmed_failure or type(http_status) is int)
            actions.append(action(upload_operation, submission="submitted" if response_observed else "unobserved",
                                  response="received" if response_observed else "unobserved",
                                  business="confirmed_failure" if confirmed_failure else "unconfirmed",
                                  request_id=upload_request_id,
                                  identity=upload_identity))
    if result.get("enabled") is True:
        actions.append(action("sub2api_enable", submission="submitted", response="received",
                              business="confirmed_success", local="not_applicable",
                              request_id=request_id if operation == "sub2api_enable" else None,
                              identity=identity if operation == "sub2api_enable" else None))
    elif operation == "sub2api_enable" and code:
        received = code in _SUB2API_REJECTION or type(getattr(exception, "diagnostic_http_status", None)) is int
        actions.append(action("sub2api_enable",
                              submission="submitted" if received else "unobserved",
                              response="received" if received else "unobserved",
                              business="confirmed_failure" if code in _SUB2API_REJECTION else "unconfirmed",
                              request_id=request_id, identity=identity))
    if type(result.get("local_confirmation")) is bool:
        actions.append(local_action("sub2api_metadata_writeback", result["local_confirmation"]))
    if code:
        issues.append(issue(code, "sub2api_sync", operation, "sub2api", exception=exception,
                            http_status=result.get("status_code"), blocked=status in {"skipped", "blocked"}
                            or result.get("blocked") is True, request_id=request_id, identity=identity))
    elif status == "failed":
        issues.append(issue("sub2api_sync_execution_error", "sub2api_sync", operation, "sub2api",
                            exception=exception))
    for key in ("metadata_error_code", "retry_error_code"):
        if secondary := identifier(result.get(key)):
            issues.append(issue(secondary, "sub2api_sync", "sub2api_metadata_writeback", "sub2api"))
    return actions, issues


def sub2api_result(result, *, upload_operation="sub2api_upload", started=None, exception=None):
    actions, issues = sub2api_facts(result, upload_operation=upload_operation, started=started, exception=exception)
    failed = result.get("status") == "failed"
    return observation(primary=issues[0] if failed and issues else None,
                       issues=issues[1:] if failed else issues, actions=actions, stage="sub2api_sync")


def refresh_observation(summary, *, known_actions=(), sync=None, sync_error=None, error=None):
    actions = list(known_actions)
    details = mapping(getattr(error, "diagnostic_facts", None))
    request_id = identifier(summary.get("remote_request_id")) or next(
        (action["request_id"] for action in actions if action.get("request_id")), None,
    )
    code = details.get("code") or summary.get("error_code") or summary.get("reason")
    operation = details.get("operation") or "codex_token_refresh"
    submitted = details.get("submitted", summary.get("action_dispatched", summary.get("remote_request_started")))
    response = summary.get("remote_response_received")
    stage = "refresh_token" if request_id or submitted is True else "preflight"
    business = (
        "confirmed_success" if summary.get("credential_persisted") is True and summary.get("status") == "success"
        else "confirmed_failure" if code in {"reauth_required", "refresh_rejected"} and response is True
        else "not_applicable" if submitted is False else "unconfirmed"
    )
    if not actions and (type(submitted) is bool or type(response) is bool):
        actions.append(action(
            "codex_token_refresh", request_id=request_id,
            submission="submitted" if submitted is True else "not_submitted" if submitted is False else "unobserved",
            response="received" if response is True else "not_received" if response is False else "unobserved",
            business=business, local="not_attempted" if submitted is False else "unobserved",
        ))
    for key, action_name in (("saved", "codex_credential_save"), ("readback", "codex_credential_readback")):
        observed = details.get(key)
        if type(observed) is bool:
            fact = local_action if key == "saved" else readback_action
            actions.append(fact(action_name, observed, request_id=request_id))
    if operation in {"codex_refresh_marker", "codex_refresh_receipt"}:
        actions.append(local_action(operation, False, request_id=request_id))
    sync_actions, problems = sub2api_facts(sync, exception=sync_error)
    actions.extend(sync_actions)
    primary = issue(code, stage, operation, "codex", request_id=request_id, exception=error,
                    http_status=details.get("http_status")) if code else None
    return observation(primary=primary, actions=actions, issues=problems, stage=stage)
