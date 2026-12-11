"""将本次 OAuth 驱动的操作、失败与回执投影为独立诊断。"""
from contextvars import ContextVar

from ..catalog import REASONS, REASON_ALIASES, get_reason
from ..legacy import identifier, mapping
from .codex_facts import action, issue, local_action, observation, readback_action, sub2api_facts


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


def _oauth_code(value, *, saved=False):
    """新驱动只接受目录原因；历史结果可沿用已保存的结构化未知码。"""
    code = identifier(value)
    if code and (saved or code in REASONS or code in REASON_ALIASES):
        return get_reason(code).reason_code
    if not saved and isinstance(value, str) and value:
        return "task_failure_diagnostics_missing"
    return None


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
            code for key in ("diagnostic_code", "code", "error_code")
            if (code := _oauth_code(getattr(error, key, None)))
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
               auth_identity=None, sync_identity=None, from_saved_summary=False):
        summary = mapping(summary)
        result = mapping(result)
        codes = tuple(dict.fromkeys(
            code for field in ("cause_code", "error_code", "account_unusable_error_code")
            if (code := _oauth_code(result.get(field), saved=from_saved_summary))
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
