"""将账号安全设置已有的步骤、异常和回执转成独立诊断。"""

from collections.abc import Mapping

from ..catalog import DIAGNOSTIC_OPERATIONS, REASONS, REASON_ALIASES
from ..legacy import identifier, issue_from_code, mapping, request_observation
from ..normalize import _SCOPE_IDS, _current_record_identity, _merge_identity

_STEP_LOCATION = {
    "password": ("set_password", "set_password", "password_setup", "openai_auth"),
    "plan_check": ("plan_check", "plan_check", "plan_check", "openai"),
    "twofa": ("set_twofa", "twofa", None, "openai_auth"),
    "account_setup": ("account_setup", None, "account_setup", "account_setup"),
}
_RESET_LOCAL_STAGES = frozenset({
    "credential_writeback", "credential_readback", "private_session_readback", "credential_completion",
})
_TRANSPORT_TYPES = {
    "TimeoutError": "timeout", "Timeout": "timeout", "ReadTimeout": "timeout", "ConnectTimeout": "timeout",
    "ConnectionError": "connection", "ConnectionResetError": "connection", "ConnectionAbortedError": "connection",
    "ProxyError": "proxy", "SSLError": "tls", "SSLCertVerificationError": "certificate",
}
_MFA_OPERATION_ALIASES = {
    "enroll": "mfa_enroll", "activate": "mfa_activate", "mfa_challenge": "mfa_issue_challenge",
}
_MFA_HTTP_OPERATIONS = frozenset({"mfa_enroll", "mfa_activate", "mfa_issue_challenge", "mfa_verify"})
_GENERIC_REQUEST_FAILURES = frozenset({
    "account_action_request_unknown", "twofa_protocol_failed", "twofa_setup_failed",
})
_EMAIL_BEGIN = "change_email.begin"
_EMAIL_VERIFY = "change_email.verify"
_SETUP_RESULT_KEYS = {"password": "password_setup", "plan_check": "plan_check", "twofa": "twofa_setup"}
_SINGLE_STEP_TASKS = {
    "password_setup": "password", "password_change": "password", "password_reset_required": "password",
    "twofa_retry": "twofa", "twofa_setup": "twofa", "twofa_change": "twofa",
}
_LOGIN_RESET_BOUNDARIES = {
    "password_reset_login_page_unconfirmed": "browser_navigation",
    "password_reset_login_sentinel_failed": "password_sentinel",
    "password_reset_login_request_unknown": "password_verify",
    "password_reset_not_required": "password_verify",
    "password_reset_login_rejected": "password_verify",
}


def action(operation, *, request_id=None, submission="unobserved", response="unobserved",
           business="unconfirmed", local="unobserved"):
    return {
        "operation": operation, "request_id": request_id, "evidence_ref": {"kind": "run_result"},
        "submission": submission, "response": response, "business_result": business, "local_result": local,
    }


def _not_submitted(operation, *, request_id=None):
    return action(operation, request_id=request_id, submission="not_submitted", response="not_applicable",
                  business="not_applicable", local="not_attempted")


def failure(code, *, step, stage, operation=None, component=None, fields=None, request_id=None):
    ref = {"kind": "run_result"}
    location = {
        "step_id": step, "stage": stage, "operation": operation, "request_id": request_id, "evidence_ref": ref,
    }
    return issue_from_code(identifier(code) or "task_failure_diagnostics_missing", source="structured",
                           authored={"component": component}, location=location, fields=fields, refs=[ref])


def _exception_fields(exc, detail=None):
    detail = mapping(detail)
    if exc is None:
        return dict(detail)
    upstream = getattr(exc, "remote_error_code", None) or getattr(exc, "error_code", None) or getattr(exc, "code", None)
    status = getattr(exc, "http_status", None) or getattr(exc, "status_code", None)
    cause_type = identifier(getattr(exc, "cause_type", None))
    exception_type = type(exc).__name__
    transport = _TRANSPORT_TYPES.get(cause_type or exception_type)
    if transport is None and exc.__cause__ is not None:
        transport = _TRANSPORT_TYPES.get(type(exc.__cause__).__name__)
    return {
        **detail,
        "exception_type": exception_type,
        "http_status": detail.get("http_status") or status,
        "upstream_code": detail.get("upstream_code") or upstream,
        "transport_kind": detail.get("transport_kind") or transport,
        **({"transport_exception": cause_type} if cause_type else {}),
    }


def _request_operation(value):
    name = identifier(value)
    name = _MFA_OPERATION_ALIASES.get(name, name)
    return name if name in DIAGNOSTIC_OPERATIONS else None


def _request_cause(code, operation, fields):
    if code is not None and code not in _GENERIC_REQUEST_FAILURES:
        return code, fields
    detailed, _, evidence = request_observation({**fields, "operation": operation})
    return detailed or code, {**fields, **evidence}


def _mfa_request_action(operation, fields, *, unknown=False):
    if operation not in _MFA_HTTP_OPERATIONS:
        return None
    status = fields.get("http_status")
    received = type(status) is int and 100 <= status <= 599
    transport = fields.get("transport_kind")
    if not (received or transport or unknown):
        return None
    return action(
        operation, submission="submitted" if received else "unobserved",
        response="received" if received else "not_received" if transport else "unobserved",
        business="confirmed_failure" if received and 400 <= status < 500 else "unconfirmed",
    )


def setup_exception(exc, *, code, component, stage=None, operation=None):
    """外层异常以实际到达的边界定位，无阶段时保持为空。"""
    return {"primary": failure(
        code, step=stage, stage=stage, operation=operation, component=component, fields=_exception_fields(exc),
    )}


def step_diagnostic(step, result, *, stage=None, operation=None, exc=None):
    """从单个实际步骤结果取可证实字段；旧结果和重试判断继续由调用者使用。"""
    if existing := mapping(result.get("diagnostic")):
        return dict(existing)
    step_id, default_stage, default_operation, component = _STEP_LOCATION[step]
    stage = identifier(stage or result.get("failure_stage") or result.get("stage")) or default_stage
    code = identifier(result.get("cause_code") or result.get("error_code") or result.get("error"))
    fields = _exception_fields(exc, result.get("cause_diagnostics") or result.get("route_failure"))
    request_operation = _request_operation(fields.get("operation"))
    mutation_operation = operation or default_operation
    operation = request_operation or mutation_operation
    no_execution = result.get("status") == "not_executed"
    if no_execution:
        stage = None
        code = "account_setup_step_not_executed"
    if operation == "plan_check" and not result.get("ok") and not no_execution:
        from core.accounts.plans.errors import classify_plan_failure

        detail = classify_plan_failure(dict(result), local_check_observed=True)
        primary = failure(detail["code"], step=step_id, stage=stage, operation=operation,
                          component=component, fields={**detail, **fields})
    elif result.get("ok"):
        primary = None
    else:
        code, fields = _request_cause(code, request_operation, fields)
        primary = failure(code, step=step_id, stage=stage, operation=operation if not no_execution else None,
                          component=component, fields=fields)
    observation = {"primary": primary}
    submitted = result.get("mutation_submitted")
    receipt = result.get("remote_receipt_state")
    if mutation_operation in {"password_setup", "password_reset", "mfa_activate"}:
        if submitted is False or receipt == "not_submitted":
            observation["actions"] = [_not_submitted(mutation_operation)]
        elif submitted is True:
            mutation_http_status = fields.get("http_status") if request_operation == mutation_operation else None
            response = "received" if receipt in {"confirmed", "rejected"} or mutation_http_status else "unobserved"
            business = {"confirmed": "confirmed_success", "rejected": "confirmed_failure"}.get(receipt, "unconfirmed")
            observation["actions"] = [
                action(mutation_operation, submission="submitted", response=response, business=business,
                       local="saved" if receipt == "confirmed" else "unobserved"),
            ]
    if request_operation != mutation_operation and (request := _mfa_request_action(request_operation, fields)):
        observation.setdefault("actions", []).append(request)
    return observation


def _login_reset_diagnostic(result, *, submitted=None):
    """固定前置边界区分旧密码验证和尚未执行的新密码重置。"""
    code = next((value for key in ("error_code", "error", "cause_code")
                 if (value := identifier(result.get(key))) in _LOGIN_RESET_BOUNDARIES), None)
    if (code is None or result.get("ok") is True or result.get("status") == "not_executed"
            or submitted is True or result.get("mutation_submitted", result.get("action_dispatched")) is True
            or result.get("password_confirmed") is True or result.get("password_reset") == "confirmed"):
        return None
    operation = _LOGIN_RESET_BOUNDARIES[code]
    detail = mapping(result.get("cause_diagnostics"))
    request_id = identifier(detail.get("request_id"))
    fields = {**detail, "upstream_code": identifier(result.get("cause_code")) or code}
    if operation != "password_verify":
        verify = _not_submitted("password_verify")
    elif code == "password_reset_not_required":
        # 原固定分支只在密码验证返回 2xx 时生成；不补猜未保存的具体状态码。
        verify = action("password_verify", request_id=request_id, submission="submitted", response="received",
                        business="confirmed_success", local="not_attempted")
    else:
        status = detail.get("http_status")
        received = type(status) is int and 100 <= status <= 599
        verify = action("password_verify", request_id=request_id,
                        submission="submitted" if received else "unobserved",
                        response="received" if received else "unobserved",
                        business="confirmed_failure" if received and 400 <= status < 500 else "unconfirmed",
                        local="not_attempted")
    return {"primary": failure(code, step="authenticate", stage="login_password", operation=operation,
                               component="openai_auth", fields=fields, request_id=request_id),
            "actions": [_not_submitted("password_reset"), verify]}


def _checkpoint_reset_diagnostic(result):
    """检查点本地失败保留稳定分类，底层恢复原因作为独立证据。"""
    if ("password_reset_checkpoint_failed" not in (result.get("error"), result.get("error_code"))
            or result.get("ok") is True or result.get("status") == "not_executed"):
        return None
    return {"primary": failure(
        "password_reset_checkpoint_failed", step="set_password",
        stage=identifier(result.get("failure_stage") or result.get("stage")),
        operation="password_reset", component="postgres",
        fields={**mapping(result.get("cause_diagnostics")), "upstream_code": identifier(result.get("cause_code"))},
    )}


def reset_diagnostic(result, *, submitted=None, accepted=False):
    if login := _login_reset_diagnostic(result, submitted=submitted):
        return login
    stage = result.get("failure_stage") or result.get("stage")
    confirmed = result.get("password_confirmed") is True or result.get("password_reset") == "confirmed"
    if submitted is None:
        submitted = result.get("mutation_submitted")
    checkpoint = _checkpoint_reset_diagnostic(result)
    observation = step_diagnostic("password", result, operation="password_reset")
    if checkpoint:
        observation["primary"] = checkpoint["primary"]
    elif confirmed and not result.get("ok"):
        fields = mapping(result.get("cause_diagnostics"))
        code = result.get("cause_code") or result.get("error")
        operation = "local_writeback" if stage in _RESET_LOCAL_STAGES else "password_reset"
        observation["primary"] = failure(
            code, step="set_password", stage=identifier(stage), operation=operation,
            component="postgres" if operation == "local_writeback" else "openai_auth", fields=fields,
        )
    if submitted is False:
        observation["actions"] = [_not_submitted("password_reset")]
    elif confirmed and submitted is True:
        local = "save_failed" if stage in _RESET_LOCAL_STAGES else "saved" if result.get("ok") else "unobserved"
        observation["actions"] = [action(
            "password_reset", submission="submitted", response="received" if accepted else "unobserved",
            business="confirmed_success", local=local,
        )]
    return observation


def twofa_exception(exc, *, protocol, code=None):
    """保留原异常及其包装已确认的结构化事实。"""
    if existing := mapping(getattr(exc, "setup_diagnostic", None)):
        return dict(existing)
    route = getattr(exc, "failure", None)
    operation = _request_operation(getattr(route, "operation", None) or getattr(exc, "operation", None))
    route_fields = {
        "http_status": getattr(route, "http_status", None),
        "transport_kind": getattr(route, "transport_kind", None),
    }
    fields = _exception_fields(exc, route_fields)
    if route is not None and exc.__cause__ is not None:
        fields.pop("upstream_code", None)
        fields = _exception_fields(exc.__cause__, fields)
    transport = fields.get("transport_kind")
    if fields.get("transport_exception") and not transport and type(exc).__name__ == "TwofaProtocolTransportError":
        transport = fields["transport_kind"] = "error"
    original_code = identifier(getattr(exc, "code", None) or getattr(exc, "error_code", None))
    declared = code or (original_code if original_code in REASONS else None)
    reason, fields = _request_cause(declared, operation, fields)
    if reason is None or reason == "twofa_protocol_failed":
        reason = "twofa_protocol_transport_failed" if transport else "twofa_setup_failed"
    primary = failure(reason, step="set_twofa", stage="twofa", operation=operation,
                      component="openai_auth" if protocol else "browser", fields=fields)
    observation = {"primary": primary}
    if request := _mfa_request_action(operation, fields, unknown=getattr(exc, "request_unknown", False)):
        observation["actions"] = [request]
    return observation


def twofa_writeback_failure(exc, *, protocol=False):
    return {
        "primary": failure("twofa_local_writeback_failed", step="set_twofa", stage="twofa_result",
                           operation="local_writeback", component="postgres", fields=_exception_fields(exc)),
        "actions": [action("mfa_activate", submission="submitted" if protocol else "unobserved",
                           response="received" if protocol else "unobserved", business="confirmed_success",
                           local="save_failed")],
    }


def _related(problem, relation):
    return {
        "relation": relation, "task_id": None, "run_id": None, "execution_id": None,
        "reason_code": problem["reason_code"], "resolution": problem["resolution"],
        "evidence_ref": mapping(problem.get("location")).get("evidence_ref"),
    }


def with_protocol_failure(current, protocol, *, recovered):
    result = {"primary": None, **mapping(current)}
    if recovered:
        result["related_causes"] = [*result.get("related_causes", ()), _related(protocol["primary"], "recovered")]
    else:
        result["issues"] = [*result.get("issues", ()), protocol["primary"]]
    if protocol.get("actions"):
        result["actions"] = [*protocol["actions"], *result.get("actions", ())]
    return result


def merge_step_diagnostics(result, *, select_primary=True):
    """终态诊断汇总，逐项列表只留在生产者返回的临时载荷。"""
    explicit = mapping(result.get("diagnostic"))
    steps = result.get("step_diagnostics") or ()
    if not isinstance(steps, (list, tuple)) or not steps:
        return explicit or None
    observations = [mapping(item.get("diagnostic")) for item in steps if isinstance(item, Mapping)]
    merged = dict(explicit)
    candidates = [value["primary"] for value in observations if value.get("primary")]
    primary = merged.get("primary")
    if select_primary and not primary and not result.get("ok") and result.get("status") not in {"success", "completed"}:
        primary = next((issue for issue in candidates if issue["reason_code"] != "account_setup_step_not_executed"), None)
    merged["primary"] = primary
    issues = []
    for issue in (*merged.get("issues", ()), *candidates, *(issue for item in observations for issue in item.get("issues", ()))):
        if issue != primary and issue not in issues:
            issues.append(issue)
    if issues:
        merged["issues"] = issues
    for key in ("actions", "related_causes"):
        values = list(merged.get(key, ()))
        for observation in observations:
            values.extend(value for value in observation.get(key, ()) if value not in values)
        if values:
            merged[key] = values
    return merged if any(merged.values()) else None


def _historical_results(summary, single_step):
    results = {}
    keyed = mapping(summary.get("step_results"))
    for step, alias in _SETUP_RESULT_KEYS.items():
        if value := (mapping(keyed.get(step)) or mapping(summary.get(alias))):
            results[step] = ({}, value)
    listed = summary.get("setup_step_results")
    if isinstance(listed, (list, tuple)):
        for value in listed:
            item = mapping(value)
            step = identifier(item.get("step"))
            if step in _SETUP_RESULT_KEYS and (saved := mapping(item.get("result"))) and step not in keyed:
                results[step] = (item, saved)
    if single_step and single_step not in results and any(
        key in summary for key in ("mutation_submitted", "action_dispatched", "failure_stage", "stage", "password_reset")
    ):
        results[single_step] = ({}, summary)
    return results


def _historical_identity(owner, *records):
    source = _current_record_identity(*records)
    if source is None or _merge_identity(owner, source) is None:
        return None
    # 旧字段声称的执行身份必须可与目标 Run 核对，不能用缺省值默认为当前。
    if any(key in source and key not in owner for key in _SCOPE_IDS):
        return None
    return source


def _historical_ref(identity, request_id):
    return {"kind": "run_result", **{key: identity[key] for key in _SCOPE_IDS if key in identity},
            **({"request_id": request_id} if request_id else {})}


def _historical_actions(step, task_type, saved, detail, operation, request_id):
    raw_submitted = saved.get("mutation_submitted", saved.get("action_dispatched"))
    mutation = operation if step == "twofa" and operation == "mfa_activate" else None
    if step == "password":
        mutation = "password_reset" if task_type in {"password_change", "password_reset_required"} or saved.get("password_reset") == "confirmed" else "password_setup"
    actions = []
    if request := _mfa_request_action(operation, detail):
        request["request_id"] = request_id
        actions.append(request)
    if mutation is None or type(raw_submitted) is not bool:
        return actions
    if raw_submitted is False:
        if mutation == operation and actions:
            # 旧明确未提交字段与同一动作的请求证据冲突，保留原因但不猜动作各轴。
            return []
        actions.append(_not_submitted(mutation, request_id=request_id if mutation == operation else None))
        return actions
    receipt = saved.get("remote_receipt_state")
    business = "unconfirmed"
    if receipt == "confirmed" or saved.get("password_confirmed") is True:
        business = "confirmed_success"
    elif receipt == "rejected":
        business = "confirmed_failure"
    local = "saved" if saved.get("credentials_saved") is True or saved.get("local_readback_confirmed") is True else "unobserved"
    if actions and mutation == operation:
        actions[0].update(submission="submitted", local_result=local)
        if business != "unconfirmed":
            actions[0]["business_result"] = business
    else:
        response_observed = saved.get("response_observed")
        response = "received" if response_observed is True else "not_received" if response_observed is False else "unobserved"
        actions.append(action(
            mutation, request_id=request_id if mutation == operation else None,
            submission="submitted", response=response, business=business, local=local,
        ))
    return actions


def historical_observation(run, evidence):
    """旧步骤只提供真实保存的结果；普通事件交由规范化层判断归属。"""
    task_type = identifier(run.get("task_type"))
    if task_type not in _SINGLE_STEP_TASKS and task_type != "account_setup_retry":
        return None
    owner = _current_record_identity(run, {"run_id": run.get("id")})
    if owner is None:
        return None
    summary = mapping(run.get("result_summary"))
    root_code = identifier(summary.get("cause_code") or summary.get("error_code"))
    steps = []
    candidates = []
    for step, (envelope, saved) in _historical_results(summary, _SINGLE_STEP_TASKS.get(task_type)).items():
        status = identifier(saved.get("status"))
        code = identifier(saved.get("cause_code")) or identifier(saved.get("error_code"))
        legacy_error = identifier(saved.get("error"))
        if not code and (legacy_error in REASONS or legacy_error in REASON_ALIASES):
            code = legacy_error
        detail = mapping(saved.get("route_failure") or saved.get("cause_diagnostics"))
        login = _login_reset_diagnostic(saved) if step == "password" and task_type == "password_reset_required" else None
        checkpoint = _checkpoint_reset_diagnostic(saved) if step == "password" else None
        # 固定边界诊断实际读取 cause_diagnostics；存在 route_failure 时也必须校验这份来源。
        boundary_detail = mapping(saved.get("cause_diagnostics")) if login or checkpoint else {}
        identity = _historical_identity(owner, summary, envelope, saved, detail, boundary_detail)
        if identity is None:
            continue
        request_id = identity.get("request_id")
        operation = _request_operation(detail.get("operation") or saved.get("operation"))
        stage = identifier(saved.get("failure_stage") or saved.get("stage"))
        ok = saved.get("ok") is True or status in {"success", "completed"}
        observed = login or checkpoint or step_diagnostic(step, {
            "status": status, "ok": ok, "error_code": code, "route_failure": {**detail, "operation": operation},
        })
        if boundary := login or checkpoint:
            code = boundary["primary"]["reason_code"]
            operation = boundary["primary"]["location"]["operation"]
            stage = boundary["primary"]["location"]["stage"]
        problem = observed.get("primary")
        if problem and code and code not in REASONS and code not in REASON_ALIASES and status != "not_executed":
            # 某些步骤适配会把旧未登记码概括成通报名，历史仍保留原码与缺口精度。
            problem = failure(code, step=_STEP_LOCATION[step][0], stage=stage, operation=operation, fields=detail)
        if problem and (code or status == "not_executed" or problem["reason_code"] in REASONS
                        and problem["resolution"] in {"identified", "coarse"} and operation):
            ref = _historical_ref(identity, request_id)
            problem["location"].update(stage=stage, operation=operation, request_id=request_id,
                                       route_attempt_no=identity.get("route_attempt_no"), evidence_ref=ref)
            problem["evidence"].update(source="legacy_step_result", refs=[ref])
            if status != "not_executed":
                candidates.append((code, problem))
        else:
            problem = None
        actions = login["actions"] if login else _historical_actions(step, task_type, saved, detail, operation, request_id)
        for fact in actions:
            if login and fact["operation"] == "password_verify" and operation == "password_verify":
                fact["request_id"] = request_id
            fact["evidence_ref"] = _historical_ref(identity, fact["request_id"])
        if problem or actions:
            steps.append({"step": step, "diagnostic": {"primary": problem, "actions": actions}})
    if not steps:
        return None
    known = [(code, problem) for code, problem in candidates if problem["resolution"] != "missing"]
    identified = [problem for code, problem in known if root_code and root_code in {code, problem["reason_code"]}]
    options = identified or [problem for _, problem in (known or candidates)]
    primary = options[0] if len(options) == 1 else None
    if run.get("status") in {"success", "succeeded", "completed"}:
        primary = None
    return merge_step_diagnostics({
        "diagnostic": {"origin": "legacy_adapter", "primary": primary},
        "step_diagnostics": steps,
    }, select_primary=False)


def email_change_diagnostic(boundary, *, request_id=None, exc=None):
    fields = _exception_fields(exc)
    code, step, stage, operation, component = {
        "otp": ("email_change_otp_timeout" if fields.get("transport_kind") == "timeout" else "email_otp_failed",
                "email_otp", "email_otp", "email_otp", "email_butler"),
        "verify_prepare": ("email_change_verify_prepare_failed", "submit_email", "submit_email", _EMAIL_VERIFY, "runtime"),
        "verify_reject": ("email_otp_rejected", "submit_email", "submit_email", _EMAIL_VERIFY, "openai"),
        "verify_unknown": ({
            "timeout": "email_change_verify_transport_timeout",
            "connection": "email_change_verify_transport_connection",
        }.get(fields.get("transport_kind"), "email_change_verify_result_unconfirmed"),
            "submit_email", "submit_email", _EMAIL_VERIFY, "openai"),
        "writeback": ("email_change_local_writeback_unconfirmed", "submit_email", "writeback", "local_writeback", "postgres"),
        "readback": ("email_change_local_readback_unconfirmed", "submit_email", "writeback", "local_readback", "postgres"),
        "material_prepare": ("email_change_material_prepare_failed", "submit_email", "complete", "email_change", "runtime"),
        "writeback_prepare": ("email_change_writeback_prepare_failed", "submit_email", "complete", "email_change", "runtime"),
        "begin_reject": ("external.openai.email_change_rejected", "submit_email", "submit_email", _EMAIL_BEGIN, "openai"),
        "begin_unknown": ("email_change_begin_result_unconfirmed", "submit_email", "submit_email", _EMAIL_BEGIN, "openai"),
        "closeout": ("email_change_closeout_failed", "complete", "complete", "email_change", "email_butler"),
    }[boundary]
    primary = failure(code, step=step, stage=stage, operation=operation,
                      component=component, fields=fields, request_id=request_id if boundary != "otp" else None)
    if boundary in {"begin_reject", "begin_unknown"}:
        response = ("received" if fields.get("http_status") or getattr(exc, "remote_response_observed", False)
                    else "not_received" if fields.get("transport_kind") else "unobserved")
        return {"primary": primary, "actions": [
            action(_EMAIL_BEGIN, submission="submitted", response=response,
                   business="confirmed_failure" if boundary == "begin_reject" else "unconfirmed"),
        ]}
    started = action(_EMAIL_BEGIN, submission="submitted", response="received", business="confirmed_success")
    if boundary in {"otp", "verify_prepare"}:
        verify = _not_submitted(_EMAIL_VERIFY, request_id=request_id)
    elif boundary == "verify_reject":
        verify = action(_EMAIL_VERIFY, request_id=request_id, submission="submitted", response="received",
                        business="confirmed_failure", local="not_attempted")
    elif boundary == "verify_unknown":
        response = "received" if fields.get("http_status") else "not_received" if fields.get("transport_kind") else "unobserved"
        verify = action(_EMAIL_VERIFY, request_id=request_id, submission="submitted", response=response,
                        local="not_attempted")
    else:
        local = {
            "closeout": "saved", "writeback": "save_failed", "readback": "unobserved",
            "material_prepare": "not_attempted", "writeback_prepare": "not_attempted",
        }[boundary]
        verify = action(_EMAIL_VERIFY, request_id=request_id, submission="submitted", response="received",
                        business="confirmed_success", local=local)
    if boundary == "closeout":
        return {"primary": None, "actions": [started, verify], "related_causes": [_related(primary, "cleanup")]}
    return {"primary": primary, "actions": [started, verify]}
