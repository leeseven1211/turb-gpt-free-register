"""将账号维护完成时已有的事实转成规范观察。"""
from __future__ import annotations

from core.accounts.plans.errors import classify_plan_failure, country_plan_event, country_failures_from_summary

from ..catalog import DIAGNOSTIC_OPERATIONS, REASONS, get_reason
from ..legacy import identifier, issue_from_code, mapping

_GAP = "task_failure_diagnostics_missing"
_PLAN_BEFORE_REQUEST = {
    "token_local_expired": "preflight", "token_missing": "preflight", "proxy_supply_exhausted": "network",
    "proxy_country_mismatch": "network", "at_refresh_failed": "refresh_token",
}
_AUTH_STAGES = {
    "email_otp": "email_otp", "email_otp_send": "email_otp", "email_otp_validate": "email_otp",
    "mfa_issue_challenge": "mfa_challenge", "mfa_verify": "mfa_challenge", "password_verify": "login_password",
    "password_login": "login_password", "password_sentinel": "login_password", "network_preflight": "network",
    "session_fetch": "token", "roxy_session": "token", "roxy_open": "browser", "roxy_driver": "browser",
    "roxy_navigation": "page",
}
_CURL_TRANSPORT = {
    5: ("network_dns_failed", "proxy_dns"), 6: ("network_dns_failed", "dns"),
    7: ("network_connection_failed", "connection"), 28: ("timeout", "timeout"),
    35: ("network_tls_failed", "tls"), 56: ("network_connection_failed", "connection"),
    60: ("network_tls_failed", "certificate"),
}
_TRANSPORT_REASONS = {
    "dns": "network_dns_failed", "tls": "network_tls_failed", "certificate": "network_tls_failed",
    "timeout": "timeout", "connection": "network_connection_failed", "proxy": "proxy_connect_failed",
}
_COARSE_AUTH_CODES = {
    "email_otp_failed", "mfa_verify_failed", "mfa_issue_challenge_failed", "network_preflight_failed",
    "protocol_network_error", "oauth_callback_failed", "roxy_login_failed", "session_fetch_failed",
    "password_verify_failed", "password_rejected_email_fallback_failed",
}
_RECEIPT_ACTIONS = {
    "not_submitted": ("not_submitted", "not_applicable", "not_applicable", "not_attempted"),
    "rejected": ("submitted", "received", "confirmed_failure", "unobserved"),
    "response_received": ("submitted", "received", "unconfirmed", "unobserved"),
    "local_commit_required": ("submitted", "received", "unconfirmed", "unobserved"),
    "confirmed": ("submitted", "received", "confirmed_success", "saved"),
}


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


def _country_issue(row, *, owned_run_id=None):
    code = row["code"]
    stage = _PLAN_BEFORE_REQUEST.get(code)
    if stage is None:
        stage = identifier(row.get("stage"))
    if stage is None and code not in {"country_deadline_exhausted", "country_attempts_exhausted"}:
        stage = "plan_check"
    component = "proxy_pool" if stage == "network" else "openai"
    problem = issue(code, stage=stage, operation="plan_check", component=component, fields=row)
    event_id = str(row.get("event_id") or "")
    if owned_run_id is not None and event_id.isascii() and event_id.isdecimal() and len(event_id) <= 19:
        if 0 < int(event_id) < 2**63:
            problem["evidence"]["refs"].append({"kind": "event", "event_id": str(int(event_id)), "run_id": owned_run_id})
    return problem


def country_issues(rows, *, owned_run_id=None):
    return [_country_issue(row, owned_run_id=owned_run_id) for row in rows]


def plan_issue(result, *, stage=None, exception=None):
    detail = classify_plan_failure(result, local_check_observed=True)
    code = detail["code"]
    stage = stage or _PLAN_BEFORE_REQUEST.get(code, "plan_check")
    component = "proxy_pool" if stage == "network" else "openai"
    return issue(code, stage=stage, operation="plan_check", component=component, fields=detail, exception=exception)


def _related(problem, relation):
    return {"relation": relation, "task_id": None, "run_id": None, "execution_id": None,
            "reason_code": problem["reason_code"], "resolution": problem["resolution"],
            "evidence_ref": problem["location"]["evidence_ref"]}


def plan_observation(result, *, summary, status, stage=None, exception=None, recovery=None, run_id=None, writeback=None):
    if status == "cancelled":
        return stopped(stage, "plan_check")
    issues = country_issues(country_failures_from_summary(dict(summary)), owned_run_id=run_id)
    result_stage = stage or "plan_check"
    found_success = status in {"success", "partial_success"}
    query_succeeded = found_success or bool(writeback and result.get("ok"))
    if issues and not query_succeeded:
        reasons = {item["reason_code"] for item in issues}
        if len(reasons) > 1:
            primary = issue("plan_country_mixed_failures", stage=None, operation="plan_check", component="openai")
        else:
            code = next(iter(reasons))
            common_stage, *other_stages = [item["location"]["stage"] for item in issues]
            primary = issue(code, stage=common_stage if all(s == common_stage for s in other_stages) else None,
                            operation="plan_check", component=issues[0]["component"])
    else:
        primary = None if query_succeeded else plan_issue(result, stage=stage, exception=exception)
    auto = mapping(result.get("auto_refresh_at"))
    related = []
    if recovery:
        problem = recovery.get("primary")
        if problem:
            related.append(_related(problem, "child"))
    history = result.get("promotion_query_history") or []
    failed_checks = [item for item in history if isinstance(item, dict) and item.get("ok") is False]
    if auto.get("ok") and result.get("ok"):
        successful_countries = {item.get("country") for item in history
                                if isinstance(item, dict) and item.get("ok") is True}
        for item in failed_checks:
            if item.get("http_status") == 401 and item.get("country") in successful_countries:
                related.append(_related(plan_issue(item), "recovered"))
                break
    if query_succeeded and not result.get("plan_check_countries"):
        issues.extend(plan_issue(item) for item in failed_checks if item.get("phase") == "registration_recheck")
    if summary.get("checkout_failed_count"):
        issues.append(issue("plan_checkout_failed", stage="plan_check", operation="plan_check", component="openai"))
    if writeback:
        write_error = writeback["exception"]
        problem = issue("plan_local_commit_failed", stage="plan_check", operation="plan_writeback", component="postgres",
                        exception=write_error)
        if write_error is not None and not found_success:
            if primary:
                issues.append(primary)
            primary = problem
        else:
            issues.append(problem)
    if status == "partial_success" and primary is None and issues:
        primary = issue("plan_partial_failures", stage=None, operation="plan_check", component="openai")
    actions = list(mapping(recovery).get("actions") or [])
    if primary and primary["reason_code"] in {"token_missing", "token_local_expired", "at_refresh_failed"} and not issues:
        actions.append({
            "operation": "plan_check", "request_id": None, "submission": "not_submitted",
            "response": "not_applicable", "business_result": "not_applicable",
            "local_result": "not_attempted", "evidence_ref": {"kind": "run_result"},
        })
    return {"primary": primary, "issues": issues, "related_causes": related,
            "actions": actions,
            "last_success": location("plan_check", "plan_check") if query_succeeded else None,
            "last_observed_stage": result_stage}


def refresh_action(boundary, diagnostics, result):
    receipt = boundary.get("receipt_outcome")
    detail = mapping(boundary.get("diagnostic_receipt_detail"))
    fields = _RECEIPT_ACTIONS.get(receipt)
    if fields is None:
        response = detail.get("response_observed", diagnostics.get("response_observed", result.get("response_observed")))
        submitted = result.get("mutation_submitted") is True or result.get("action_dispatched") is True
        fields = ("submitted" if submitted else "unobserved",
                  "received" if response is True else "not_received" if response is False else "unobserved",
                  "unconfirmed", "unobserved")
    submission, response, business_result, local_result = fields
    if detail.get("remote_result_confirmed") is True:
        business_result = "confirmed_success"
    if detail.get("local_business_writeback_confirmed") is False:
        local_result = "save_failed"
    elif detail.get("local_business_writeback_confirmed") is True:
        local_result = "saved"
    request_id = identifier(boundary.get("request_id"))
    return {"operation": "token_refresh", "request_id": request_id, "submission": submission,
            "response": response, "business_result": business_result, "local_result": local_result,
            "evidence_ref": {"kind": "request", "request_id": request_id} if request_id else {"kind": "run_result"}}


def liveness_observation(result, *, status, refresh, diagnostics=None, boundary=None, stage=None, exception=None,
                         writeback_ok=False, probe=None, upstream_cause=None):
    diagnostics = mapping(diagnostics)
    boundary = mapping(boundary)
    root_operation = "token_refresh" if refresh else "live_check"
    explicit_not_submitted = result.get("mutation_submitted") is False and result.get("action_dispatched") is False
    if explicit_not_submitted and not boundary:
        boundary = {"receipt_outcome": "not_submitted"}
    actions = [refresh_action(boundary, diagnostics, result)] if refresh and boundary else []
    if status in {"success", "cancelled"}:
        final_stage = ("token" if refresh else "access_token") if status == "success" else stage
        if status == "cancelled":
            return {**stopped(final_stage, root_operation), "actions": actions}
        return {"primary": None, "actions": actions, "last_observed_stage": final_stage,
                "last_success": location(final_stage, root_operation) if writeback_ok else None}
    operation = diagnostics.get("cause_operation") or diagnostics.get("operation")
    operation = operation if isinstance(operation, str) and operation in DIAGNOSTIC_OPERATIONS else root_operation
    structured_codes = tuple(dict.fromkeys(filter(None, map(identifier, (
        upstream_cause or diagnostics.get("cause_code"), result.get("cause_code"), result.get("error_code"),
    )))))
    unknown_codes = [value for value in structured_codes if get_reason(value).reason_code not in REASONS]
    reported_codes = (*structured_codes, result.get("error"))
    upstream = next((value for value in reported_codes
                     if isinstance(value, str) and get_reason(value).reason_code in REASONS), None)
    code = upstream or _GAP
    if status == "deactivated":
        code = "account.deactivated"
    elif not refresh and probe is not None:
        code = classify_plan_failure(probe, local_check_observed=True)["code"]
    elif result.get("reconcile_required") and code == _GAP:
        code = "request_unknown"
    transport_kind = diagnostics.get("transport_kind")
    transport_code = _TRANSPORT_REASONS.get(transport_kind)
    curl = diagnostics.get("curl_error_code")
    if type(curl) is int and curl in _CURL_TRANSPORT and not transport_code:
        transport_code, transport_kind = _CURL_TRANSPORT[curl]
    if transport_code and (code == _GAP or code in _COARSE_AUTH_CODES):
        code = transport_code
    http_status = diagnostics.get("http_status", result.get("http_status"))
    if http_status == 429 and (code == _GAP or code in _COARSE_AUTH_CODES):
        operation_limited = f"{operation}_http_rate_limited"
        code = operation_limited if operation_limited in REASONS else "http_rate_limited"
    if diagnostics.get("mailbox_error_code") == "inbound_code_timeout" and code in {"email_otp_failed", _GAP}:
        code = "email_otp_no_mail"
    mailbox_code = diagnostics.get("mailbox_error_code")
    if mailbox_code == "email_resource_invalid" and (code == _GAP or code in _COARSE_AUTH_CODES):
        code = mailbox_code
    if mailbox_code in {"butler_transport_connection", "butler_transport_timeout", "butler_transport_failed"}:
        code = mailbox_code
    failure_stage = _AUTH_STAGES.get(operation) or stage
    fields = {"http_status": http_status, "transport_kind": transport_kind,
              "exception_type": diagnostics.get("exception_type"),
              "upstream_code": mailbox_code or mapping(diagnostics.get("auth_error")).get("code") or upstream}
    component = "email_butler" if mailbox_code else "roxy" if operation in {
        "roxy_callback", "roxy_driver", "roxy_email_otp", "roxy_login", "roxy_navigation", "roxy_open", "roxy_session",
    } else "openai_auth" if refresh else "openai"
    if mailbox_code == "email_resource_invalid":
        component = "generic_api"
    if get_reason(code).specificity == "missing" and unknown_codes:
        if code not in {_GAP, unknown_codes[0]}:
            unknown_codes.append(code)
        code = unknown_codes[0]
        fields["upstream_code"] = code
    unknown_issues = [
        issue(value, stage=None, operation=None, component=component, fields={"upstream_code": value})
        for value in unknown_codes if value != code
    ]
    return {"primary": issue(code, stage=failure_stage, operation=operation, component=component,
                             fields=fields, exception=exception),
            "issues": unknown_issues, "actions": actions, "last_observed_stage": failure_stage}


def scan_observation(*, status, stage, source, code=None, exception=None, counts=None, encountered=None):
    component = source if source in {"email_butler", "icloud_hide", "cloudflare"} else "account"
    if status == "cancelled":
        observation = stopped(stage, "mailbox_scan")
    else:
        primary = issue(code, stage=stage, operation="mailbox_scan", component=component,
                        exception=exception, fields={
                            "http_status": getattr(exception, "status_code", None),
                            "upstream_code": getattr(exception, "error_code", None),
                        }) if code else None
        issues = [issue(reason, stage=stage, operation="mailbox_scan", component=component)
                  for reason in (encountered or {}) if reason != code]
        observation = {"primary": primary, "issues": issues, "last_observed_stage": stage}
        if status == "success":
            observation["last_success"] = location(stage, "mailbox_scan")
    if counts is not None:
        observation["aggregate"] = {
            "counts": counts, "observed_outcome": status, "detail_ref": None,
            "reason_groups": [{"reason_code": get_reason(reason).reason_code, "count": count, "samples": []}
                              for reason, count in (encountered or {}).items()],
        }
    return observation


def historical_observation(run, evidence):
    """从同一旧 Run 补充通用原因分类无法表达的独立结果。"""
    summary = mapping(run.get("result_summary"))
    task_type, status = run.get("task_type"), run.get("status")
    if task_type == "plan_check" and status in {"failed", "partial_success"}:
        from core.accounts.plans.errors import country_failures_from_events

        country_rows = country_failures_from_summary(dict(summary))
        run_id = str(run.get("run_id") or run.get("id") or "")
        task_id = str(run.get("task_id") or "")
        actual_rows = {}
        if not isinstance(summary.get("country_failures"), list) and run_id:
            owned_events = [
                dict(item) for item in evidence
                if str(item.get("run_id") or "") == run_id
                and (not task_id or str(item.get("task_id") or "") in ("", task_id))
            ]
            if all(type(event.get("id")) is int for event in owned_events):
                owned_events.sort(key=lambda event: int(event["id"]))
            event_rows = country_failures_from_events(owned_events)
            recovered = {row["country"]: row for row in country_rows}
            # 正式结果可撤销早期失败；概要回填仅用于没有正式结果的国家。
            for event in owned_events:
                result = country_plan_event(event)
                if result and result[1]:
                    recovered.pop(result[0], None)
            recovered.update((row["country"], row) for row in event_rows)
            actual_rows = {row["country"]: row.get("event_id") for row in event_rows}
            country_rows = list(recovered.values())
        if country_rows:
            observation = plan_observation(
                {}, summary={**summary, "country_failures": country_rows}, status=status,
            )
            event_ref_by_country = {}
            for country, raw_id in actual_rows.items():
                event_id = str(raw_id or "")
                if event_id.isascii() and event_id.isdecimal() and len(event_id) <= 19 and 0 < int(event_id) < 2**63:
                    event_ref_by_country[country] = {"kind": "event", "event_id": str(int(event_id)), "run_id": run_id}
            country_issues = observation["issues"][:len(country_rows)]
            for problem in country_issues:
                ref = event_ref_by_country.get(problem["evidence"]["country"])
                if ref:
                    problem["evidence"].update(source="legacy_event", refs=[ref])
                    problem["location"]["evidence_ref"] = ref
                else:
                    problem["evidence"]["source"] = "legacy_code"
            primary = observation.get("primary")
            if primary:
                refs = list(event_ref_by_country.values())
                if refs:
                    has_summary = len(refs) < len(country_issues)
                    # 混合原因至少引用两个不同细因，避免四个同因样本挤掉决定性事件。
                    if primary["reason_code"] == "plan_country_mixed_failures":
                        reasons = {}
                        for problem in country_issues:
                            ref = event_ref_by_country.get(problem["evidence"]["country"])
                            if ref:
                                reasons.setdefault(problem["reason_code"], ref)
                        priority = list(reasons.values())
                        refs = priority + [ref for ref in refs if ref not in priority]
                    selected = refs[:3] + [{"kind": "run_result"}] if has_summary else refs[:4]
                    primary["evidence"].update(source="legacy_event", refs=selected)
                    primary["location"]["evidence_ref"] = refs[0] if len(country_issues) == 1 else None
                else:
                    primary["evidence"]["source"] = "legacy_code"
            observation.pop("last_observed_stage", None)
            if summary.get("ok") is not True:
                observation.pop("last_success", None)
            return observation
    if task_type in {"account_inspection", "account_inspection_item"} and status == "success":
        if summary.get("live_ok") is True and summary.get("plan_ok") is False:
            error = summary.get("plan_error")
            if error == "当前登录驱动未提供可复用的协议会话":
                problem = issue("inspection_no_reusable_session", stage="plan_check",
                                operation="plan_check", component="openai", source="legacy_code")
            elif isinstance(error, str) and (error == "账号套餐结果未能保存" or error.startswith("套餐结果保存失败：")):
                problem = issue("plan_local_commit_failed", stage="plan_check",
                                operation="plan_writeback", component="postgres", source="legacy_code")
            else:
                problem = plan_issue({"error": error, "http_status": summary.get("plan_http_status")})
                problem["evidence"]["source"] = "legacy_text"
            return {"issues": [problem]}
    return None
