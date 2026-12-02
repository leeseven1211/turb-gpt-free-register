"""将 Codex 与同步入口的既有事实映射为独立观察。"""

from collections import Counter
from contextvars import ContextVar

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


_OAUTH_LOCATIONS = {
    "codex_consent_unverifiable": ("consent", "codex_consent"),
    "codex_phone_verification_disabled": ("phone_check", "phone_verification"),
    "codex_workspace_missing": ("workspace", "workspace_select"),
    "codex_workspace_ambiguous": ("workspace", "workspace_select"),
    "codex_workspace_mismatch": ("workspace", "workspace_select"),
    "codex_workspace_unconfirmed": ("workspace", "workspace_select"),
    "password_entry_navigation_failed": ("login_password", None),
    "profile_completion_required": ("login_password", None),
}
_OAUTH_PHASES = {
    "codex_callback": ("callback", "codex_callback_failed"),
    "codex_token_exchange": ("token_exchange", "codex_token_exchange_failed"),
    "codex_credential_save": ("credential_persist", "codex_credential_save_failed"),
    "codex_callback_receipt_save": ("credential_persist", "codex_callback_receipt_write_failed"),
    "codex_account_writeback": ("credential_persist", "codex_account_writeback_failed"),
    "codex_account_readback": ("credential_confirm", "codex_account_readback_unconfirmed"),
}
_OAUTH_LOCAL_ACTIONS = {"codex_account_writeback", "codex_account_readback",
                        "codex_credential_save", "codex_callback_receipt_save"}
_PHONE_ACTIONS = {"phone_send", "phone_validate", "phone_wait", "phone_provider"}
current_oauth = ContextVar("codex_oauth_diagnostic", default=None)


def _known_oauth_code(value):
    code = identifier(value)
    return code if code and get_reason(code).specificity != "missing" else None


def observe_oauth(observer, authorize, *args, **kwargs):
    marker = current_oauth.set(observer)
    try:
        return authorize(*args, **kwargs)
    finally:
        current_oauth.reset(marker)


def oauth_attempt():
    if (observer := current_oauth.get()) is not None:
        observer.phase = None
        observer.actions.clear()
        observer.problem = None
        observer.unmapped.clear()


def oauth_phase(operation):
    if (observer := current_oauth.get()) is not None:
        observer.phase = operation


def oauth_fact(operation):
    if (observer := current_oauth.get()) is not None:
        fact = (local_action(operation, True) if operation in _OAUTH_LOCAL_ACTIONS
                else action(operation, submission="submitted", response="received", business="confirmed_success"))
        observer.actions[operation] = fact
        observer.phase = None


def oauth_failure(error):
    if (observer := current_oauth.get()) is not None:
        observer.failure(error)


class OAuthObservation:
    """一个任务内只保留当前驱动轮次的具体操作。"""

    def __init__(self):
        self.phase = None
        self.actions = {}
        self.problem = None
        self.unmapped = {}
        self.sync_details = {}

    def failure(self, error, *, stage=None):
        operation = self.phase
        known_stage, fallback = _OAUTH_PHASES.get(operation, (None, "codex_oauth_execution_failed"))
        codes = tuple(dict.fromkeys(
            code for key in ("diagnostic_code", "code", "error_code") if (code := identifier(getattr(error, key, None)))
        ))
        code = next((value for value in codes if _known_oauth_code(value)), fallback)
        if code in _OAUTH_LOCATIONS:
            known_stage, operation = _OAUTH_LOCATIONS[code]
        self.problem = issue(
            code, known_stage or identifier(stage) or "oauth", operation or "codex_oauth",
            getattr(error, "diagnostic_component", None) or "oauth",
            exception=error, upstream_code=getattr(error, "diagnostic_upstream_code", None),
        )
        for raw in codes:
            if _known_oauth_code(raw) is None:
                self.unmapped[raw] = issue(
                    raw, known_stage or identifier(stage) or "oauth", operation or "codex_oauth", "oauth",
                    exception=error,
                )
        if operation in _OAUTH_LOCAL_ACTIONS:
            fact = readback_action if operation == "codex_account_readback" else local_action
            self.actions[operation] = fact(operation, False)
        elif operation in {"codex_callback", "codex_token_exchange"}:
            received = type(getattr(error, "diagnostic_http_status", None)) is int
            self.actions[operation] = action(
                operation, response="received" if received else "unobserved",
                submission="submitted" if received else "unobserved",
            )

    def finish(self, result, *, status, summary=None, writeback=None, readback=None, control=None,
               auth_identity=None, sync_identity=None):
        summary = mapping(summary)
        result = mapping(result)
        codes = tuple(dict.fromkeys(
            code for field in ("cause_code", "error_code", "account_unusable_error_code")
            if (code := identifier(result.get(field)))
        ))
        actions = dict(self.actions)
        confirmed = result.get("credential_confirmed") is True
        if result.get("callback_submitted") is True:
            actions.setdefault("codex_callback", action(
                "codex_callback", submission="submitted", response="received", business="confirmed_success",
            ))
        if confirmed or result.get("callback_submitted") is True:
            actions["codex_credential_confirm"] = action(
                "codex_credential_confirm", business="confirmed_success" if confirmed else "unconfirmed",
            )
        if (confirmed or result.get("ok") is True) and result.get("file_path"):
            actions.setdefault("codex_credential_save", local_action("codex_credential_save", True))
        if type(writeback) is bool:
            actions["codex_account_writeback"] = local_action("codex_account_writeback", writeback)
        if type(readback) is bool:
            actions["codex_account_readback"] = readback_action("codex_account_readback", readback)
        if actions or result.get("ok") is True:
            actions["codex_oauth"] = action(
                "codex_oauth", response="received" if confirmed or result.get("callback_submitted") is True
                else "unobserved", business="confirmed_success" if confirmed else "unconfirmed",
            )
        problem = None
        if status != "success":
            problem = self.problem
            code = next((value for value in codes if _known_oauth_code(value)), None)
            if code:
                stage, operation = _OAUTH_LOCATIONS.get(code, ("oauth", "codex_oauth"))
                auth = mapping(result.get("auth_diagnostics"))
                if code == "codex_phone_verification_failed" and identifier(auth.get("operation")) in _PHONE_ACTIONS:
                    from core.codex.phone_errors import safe_phone_diagnostics

                    safe = safe_phone_diagnostics(auth)
                    if safe:
                        operation = safe["operation"]
                        code = f"codex_phone_{safe['failure_kind']}"
                        request_id = (auth_identity or {}).get("request_id")
                        actions[operation] = action(
                            operation, response="received" if safe.get("response_received") is True else "unobserved",
                            business="confirmed_failure" if result.get("remote_write_rejected") is True
                            else "unconfirmed",
                            request_id=request_id, identity=auth_identity,
                        )
                        problem = issue(code, "phone_verify", operation, "oauth",
                                        http_status=safe.get("http_status"), upstream_code=safe.get("server_code"),
                                        request_id=request_id, identity=auth_identity)
                if problem is None or problem["reason_code"] != code:
                    problem = issue(code, stage, operation, "oauth", http_status=result.get("http_status"))
            elif status == "deactivated":
                problem = issue("account_deactivated", "oauth", "codex_oauth", "oauth")
            elif confirmed and writeback is False:
                problem = issue("codex_account_writeback_failed", "credential_persist", "codex_account_writeback", "codex")
            elif confirmed and readback is False:
                problem = issue("codex_account_readback_unconfirmed", "credential_confirm", "codex_account_readback", "codex")
            elif problem is None and result.get("callback_submitted") is True and not confirmed:
                problem = issue("codex_callback_credential_pending", "credential_confirm", "codex_credential_confirm", "codex")
            elif problem is None:
                if result.get("diagnostic_complete") is True:
                    problem = issue("codex_session_diagnostic_complete", "login_mfa", "codex_session_diagnostic", "oauth")
                else:
                    fallback = (control or _known_oauth_code(result.get("outcome"))
                                or _known_oauth_code(summary.get("outcome")) or "codex_oauth_execution_failed")
                    problem = issue(fallback, "oauth", "codex_oauth", "oauth")
        sync_actions, issues = sub2api_facts(
            summary.get("sub2api_sync"), exception=self.sync_details.get("exception"), identity=sync_identity,
        )
        unmapped = dict(self.unmapped)
        for raw in codes:
            if _known_oauth_code(raw) is None and raw not in unmapped:
                unmapped[raw] = issue(raw, "oauth", "codex_oauth", "oauth", http_status=result.get("http_status"))
        return observation(primary=problem, actions=[*actions.values(), *sync_actions],
                           issues=[*issues, *unmapped.values()],
                           stage=problem["location"]["stage"] if problem else None)


def _public_id(value):
    if type(value) is int:
        return str(value) if 0 < value <= 2**63 - 1 else None
    if type(value) is str and 0 < len(value) <= 19 and value.isascii() and value.isdigit() and not value.startswith("0"):
        return value if int(value) <= 2**63 - 1 else None
    return None


def child_cause(code, *, run_id, task_id=None, execution_id=None, revision=None):
    run_id = _public_id(run_id)
    if run_id is None:
        return None
    reason = get_reason(identifier(code) or "task_failure_diagnostics_missing")
    task_id, execution_id = _public_id(task_id), identifier(execution_id)
    return {"relation": "child", "task_id": task_id, "run_id": run_id, "execution_id": execution_id,
            **({"diagnostic_revision": revision} if type(revision) is int and revision > 0 else {}),
            "reason_code": reason.reason_code, "resolution": reason.specificity,
            "evidence_ref": {"kind": "run_result", "task_id": task_id, "run_id": run_id,
                             "execution_id": execution_id}}


class ScanObservation:
    """只在真实扫描 Run 上收集有界样本，原统计由巡检入口维护。"""

    def __init__(self, provider):
        self.provider = provider
        self.related = {}
        self.problems = {}
        self.scan_action = None
        self.in_repair = False

    def scan_response(self, *, confirmed, exception=None):
        http_status = getattr(exception, "diagnostic_http_status", None)
        received = confirmed is True or type(http_status) is int
        self.scan_action = action(
            f"{self.provider}_scan", submission="submitted" if received else "unobserved",
            response="received" if received else "unobserved",
            business="confirmed_success" if confirmed else "unconfirmed",
            local="not_applicable",
        )

    def child(self, code, *, run_id, task_id=None, execution_id=None, revision=None):
        if len(self.related) >= 20:
            return
        if relation := child_cause(code, run_id=run_id, task_id=task_id, execution_id=execution_id, revision=revision):
            self.related[(relation["run_id"], relation["reason_code"])] = relation

    def record(self, code, *, stage=None, exception=None):
        normalized = identifier(code) or "task_failure_diagnostics_missing"
        if len(self.problems) < 20:
            self.problems.setdefault(normalized, self.problem(normalized, stage=stage, exception=exception))

    def alias_problem(self, aggregate_code, code, *, stage=None, exception=None):
        self.problems[aggregate_code] = self.problem(code, stage=stage, exception=exception)

    def child_run(self, run, fallback, *, run_id, task_id=None, account_id=None):
        actual_run = _public_id(run.get("id"))
        actual_task = _public_id(run.get("task_id"))
        actual_account = _public_id(run.get("account_id"))
        if actual_run is None or actual_run != _public_id(run_id):
            return
        if actual_task and _public_id(task_id) not in (None, actual_task):
            return
        if actual_account and _public_id(account_id) not in (None, actual_account):
            return
        summary = mapping(run.get("result_summary"))
        diagnostic = mapping(run.get("diagnostic"))
        scope = mapping(diagnostic.get("scope"))
        basis = mapping(diagnostic.get("basis"))
        code, revision = None, None
        if (
            run.get("diagnostic_state") == "ready" and _public_id(scope.get("run_id")) == actual_run
            and _public_id(scope.get("task_id")) == actual_task
            and scope.get("execution_id") == run.get("execution_id")
            and basis.get("terminal_status") == run.get("status")
        ):
            code = identifier(mapping(diagnostic.get("primary")).get("reason_code"))
            if code:
                revision = run.get("diagnostic_revision")
        code = code or next((value for item in (summary.get("cause_code"), summary.get("error_code"), run.get("error_code"))
                             if (value := identifier(item))), fallback)
        self.child(code, run_id=actual_run, task_id=actual_task or task_id, execution_id=run.get("execution_id"),
                   revision=revision)

    def problem(self, code, *, stage=None, exception=None):
        step = f"{self.provider}_scan"
        stage = identifier(stage) or step
        operation = f"{self.provider}_repair_submit" if stage in {
            "refresh_selection", "refresh_batch", "sync_submit", "reauth_submit", "sub2api_repair", "c2a_repair",
        } else step
        return issue(code, stage, operation, self.provider, exception=exception, step=step)

    def finish(self, result, *, failed=False, failure_code=None, stage=None):
        reasons = result.get("reasons") or {}
        if not isinstance(reasons, dict):
            reasons = {reason["code"]: reason["count"] for reason in reasons}
        counts = Counter()
        for code, count in reasons.items():
            if type(count) is int and count > 0:
                distinct = mapping(self.problems.get(code)).get("reason_code") or code
                counts[get_reason(identifier(distinct) or "task_failure_diagnostics_missing").reason_code] += count
        groups = []
        for code, count in counts.most_common(20):
            samples = [ref["evidence_ref"] for ref in self.related.values() if ref["reason_code"] == code][:5]
            groups.append({"reason_code": code, "count": count, "samples": samples})
        primary = None
        if failed:
            primary = self.problems.get(failure_code) or self.problem(failure_code, stage=stage)
        problems = [problem for problem in self.problems.values() if problem != primary]
        actions = [self.scan_action] if self.scan_action else []
        repair_submissions = sum(value for name in ("refresh_queued", "reauth_queued", "sync_queued")
                                 if type(value := result.get(name)) is int and value > 0)
        if repair_submissions:
            actions.append(action(f"{self.provider}_repair_submit", response="not_applicable",
                                  business="confirmed_success", local="saved"))
        return observation(primary=primary, issues=problems, actions=actions, related=self.related.values(), stage=stage,
                           aggregate={"reason_groups": groups})


current_scan = ContextVar("codex_sync_diagnostic_scan", default=None)


_HISTORICAL_CHILD_FAILURES = {"failed", "attention_required", "request_unknown", "deactivated",
                              "interrupted", "cancelled", "canceled", "stopped", "terminated"}


def _historical_identity(record, run):
    return all(
        record.get(field) is None or str(record[field]) == str(run.get(field))
        for field in ("task_id", "run_id", "run_uuid", "execution_id", "attempt_id")
    )


def _historical_request(run, summary, key):
    from ..normalize import _merge_identity

    request = mapping(summary.get(key))
    if not request:
        return None, None
    request_scope = mapping(request.get("scope"))
    summary_scope = mapping(summary.get("scope"))
    if any(record.get("relation") not in (None, "current")
           for record in (summary, summary_scope, request, request_scope)):
        return None, None
    request_identity = _merge_identity(request, request_scope)
    if request_identity is None or not _historical_identity(request_identity, run):
        return None, None
    if _merge_identity(run, mapping(run.get("scope")), summary, summary_scope, request_identity) is None:
        return None, None
    return request, request_identity


def _historical_scan(run, summary, evidence):
    from ..normalize import _event_state

    observer = ScanObservation(run["task_type"].removesuffix("_scan"))
    child_tasks = summary.get("child_tasks")
    for item in child_tasks if isinstance(child_tasks, list) else ():
        child = mapping(item)
        if (identifier(child.get("status")) in _HISTORICAL_CHILD_FAILURES
                and _public_id(child.get("run_id")) != _public_id(run.get("run_id"))):
            code = identifier(child.get("reason_code") or child.get("error_code"))
            if code:
                observer.child(code, run_id=child.get("run_id"), task_id=child.get("task_id"),
                               execution_id=child.get("execution_id"))
    for event in evidence:
        detail = mapping(event.get("detail"))
        if (
            str(event.get("run_id") or "") != str(run.get("run_id") or "")
            or not _historical_identity(event, run) or not _historical_identity(detail, run)
            or not _historical_identity(mapping(detail.get("scope")), run)
            or detail.get("relation") != "child"
            or _event_state(identifier(event.get("event_type")) or "", detail) == "failed"
        ):
            continue
        code = identifier(detail.get("reason_code") or detail.get("cause_code") or detail.get("error_code"))
        if code and _public_id(detail.get("child_run_id")) != _public_id(run.get("run_id")):
            observer.child(code, task_id=detail.get("child_task_id"), run_id=detail.get("child_run_id"),
                           execution_id=detail.get("child_execution_id"))
    raw_counts = summary.get("reasons")
    if isinstance(raw_counts, list):
        raw_counts = {code: item.get("count") for item in map(mapping, raw_counts)
                      if (code := identifier(item.get("code")))}
    elif not isinstance(raw_counts, dict):
        raw_counts = {}
    result = observer.finish({**summary, "reasons": raw_counts})
    return result if result["related_causes"] or result["aggregate"]["reason_groups"] else None


def historical_observation(run, evidence):
    """补充旧 Run 独立动作和已关联的修复结果，通用原因由原规范化处理。"""
    run = {**run, "run_id": run.get("run_id") or run.get("id")}
    summary = mapping(run.get("result_summary"))
    if not _historical_identity(summary, run) or not _historical_identity(mapping(summary.get("scope")), run):
        return None
    task_type, status = run.get("task_type"), run.get("status")
    if task_type in {"c2a_scan", "sub2api_scan"}:
        return _historical_scan(run, summary, evidence)
    if task_type == "codex_retry":
        # 旧凭证名可能包含账号身份，只采用明确保存标记。
        oauth = {key: summary[key] for key in (
            "ok", "credential_confirmed", "callback_submitted", "cause_code", "error_code",
            "account_unusable_error_code", "remote_write_rejected",
        ) if key in summary}
        oauth["auth_diagnostics"], auth_identity = _historical_request(run, summary, "auth_diagnostics")
        sync, sync_identity = _historical_request(run, summary, "sub2api_sync")
        result = OAuthObservation().finish(oauth, status=status, summary={"sub2api_sync": sync},
                                           auth_identity=auth_identity, sync_identity=sync_identity)
        if summary.get("credential_saved") is True and not any(
            item["operation"] == "codex_credential_save" for item in result["actions"]
        ):
            result["actions"].append(local_action("codex_credential_save", True))
        reason = mapping(result["primary"]).get("reason_code", "")
        if not (reason.startswith("codex_phone_") and summary.get("cause_code") == "codex_phone_verification_failed"):
            result["primary"] = None
    elif task_type == "codex_token_refresh":
        if not any(key in summary for key in (
            "action_dispatched", "remote_request_started", "remote_response_received", "credential_persisted", "sub2_sync",
        )):
            return None
        sync = {"status": summary.get("sub2_sync"), "reason_code": summary.get("sub2_sync_reason_code")}
        result = refresh_observation({**summary, "status": status}, sync=sync)
        result["primary"] = None
        if summary.get("credential_persisted") is True:
            request_id = identifier(summary.get("remote_request_id"))
            result["actions"].append(local_action("codex_credential_save", True, request_id=request_id))
            if status == "success" and summary.get("checkpoint") == "credential_persisted":
                result["actions"].append(readback_action("codex_credential_readback", True, request_id=request_id))
    elif task_type == "c2a_session_reimport":
        existing = identifier(summary.get("action")) in {"already_synced", "remote_at_newer"}
        created = summary.get("created") is True or summary.get("remote_import_confirmed") is True
        updated = summary.get("updated") is True or (
            summary.get("remote_update_confirmed") is True and summary.get("action") == "update"
        )
        facts = []
        for confirmed, operation in ((created, "c2a_create_account"), (updated, "c2a_update_access_token"),
                                     (existing, "c2a_resolve")):
            if confirmed:
                facts.append(action(operation, submission="submitted", response="received",
                                    business="confirmed_success"))
        if existing:
            facts.append(action("c2a_update_access_token", submission="not_submitted",
                                response="not_applicable", business="not_applicable", local="not_attempted"))
        if (created or updated) and summary.get("error_code") == "c2a_local_receipt_writeback_failed":
            facts.append(local_action("c2a_receipt_writeback", False))
        result = observation(actions=facts)
    elif task_type == "sub2api_manual_upload" and summary.get("uploaded") is True:
        # 旧 local_writeback 同时覆盖业务保存、读回与终态回执，无法判定哪个动作失败。
        local = True if status == "success" else None
        result = sub2api_result({"uploaded": True, "local_confirmation": local}, upload_operation=task_type)
    elif task_type == "sub2api_sync" and status == "success" and type(summary.get("synced")) is bool:
        result = sub2api_result({
            "uploaded": True, "enabled": True, "local_confirmation": summary["synced"],
            **({"stage": "persist_metadata", "error_code": "sub2api_local_confirmation_conflict"}
               if not summary["synced"] else {}),
        })
    else:
        return None
    result.pop("last_observed_stage", None)
    for problem in (result["primary"], *result["issues"]):
        if problem:
            problem["evidence"]["source"] = "legacy_code"
    return result if result["primary"] or result["issues"] or result["actions"] else None
