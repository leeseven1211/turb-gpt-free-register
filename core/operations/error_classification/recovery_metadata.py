"""稳定错误码对应的重跑约束、远端影响和后续操作。"""
from __future__ import annotations

# These values are intentionally strings rather than booleans.  A retry can be
# technically possible while still being unsafe after an irreversible remote
# request, so consumers need the distinction for recovery UX.
_ERROR_METADATA: dict[str, dict[str, str]] = {
    "account.deactivated": {
        "retryability": "not_retryable",
        "remote_state_impact": "remote_confirmed",
        "next_action": "none",
    },
    "account.email_already_used": {
        "retryability": "retryable",
        "remote_state_impact": "not_started",
        "next_action": "retry_email_prepare",
    },
    "account.email_matches_current": {
        "retryability": "retryable",
        "remote_state_impact": "not_started",
        "next_action": "retry_email_prepare",
    },
    "task.pending": {
        "retryability": "conditional",
        "remote_state_impact": "unknown",
        "next_action": "wait_for_task",
    },
    "service.interrupted": {
        "retryability": "retryable",
        "remote_state_impact": "unknown",
        "next_action": "resume_or_reconcile",
    },
    "configuration.missing": {
        "retryability": "not_retryable",
        "remote_state_impact": "not_started",
        "next_action": "fix_configuration",
    },
    "browser_unavailable_on_deployment": {
        "retryability": "manual_only",
        "remote_state_impact": "not_started",
        "next_action": "fix_configuration",
    },
    "user.interrupted": {
        "retryability": "manual_only",
        "remote_state_impact": "unknown",
        "next_action": "resume_or_reconcile",
    },
    "external.proxy": {
        "retryability": "retryable",
        "remote_state_impact": "not_started_or_unknown",
        "next_action": "retry_with_new_proxy",
    },
    "external.roxy_capacity": {
        "retryability": "retryable",
        "remote_state_impact": "not_started",
        "next_action": "retry_when_capacity_available",
    },
    "external.roxy": {
        "retryability": "conditional",
        "remote_state_impact": "not_started_or_unknown",
        "next_action": "reconcile_roxy_profile",
    },
    "external.email": {
        "retryability": "retryable",
        "remote_state_impact": "unchanged_or_unknown",
        "next_action": "retry_email_wait",
    },
    "external.email.email_butler_prepare": {
        "retryability": "retryable",
        "remote_state_impact": "not_started",
        "next_action": "retry_email_prepare",
    },
    "external.email.service_unavailable": {
        "retryability": "retryable",
        "remote_state_impact": "unknown",
        "next_action": "retry_email_service",
    },
    "external.email.account_missing": {
        "retryability": "conditional",
        "remote_state_impact": "unknown",
        "next_action": "check_email_service",
    },
    "external.openai": {
        "retryability": "conditional",
        "remote_state_impact": "unknown",
        "next_action": "reconcile_session",
    },
    "external.openai.registration_rejected": {
        "retryability": "conditional",
        "remote_state_impact": "remote_rejected",
        "next_action": "inspect_remote_rejection",
    },
    "external.openai.credential_expired": {
        "retryability": "conditional",
        "remote_state_impact": "unknown",
        "next_action": "refresh_credential",
    },
    "external.openai.auth_reauth_required": {
        "retryability": "manual_only",
        "remote_state_impact": "unknown",
        "next_action": "reauthenticate_before_retry",
    },
    "external.openai.auth_route_rejected": {
        "retryability": "conditional",
        "remote_state_impact": "remote_rejected",
        "next_action": "inspect_remote_rejection",
    },
    "external.openai.plan_forbidden": {
        "retryability": "conditional",
        "remote_state_impact": "remote_unchanged",
        "next_action": "inspect_plan_auth_route",
    },
    "external.openai.email_domain_rejected": {
        "retryability": "not_retryable",
        "remote_state_impact": "remote_rejected",
        "next_action": "change_email_domain",
    },
    "external.openai.email_change_account_too_new": {
        "retryability": "conditional",
        "remote_state_impact": "remote_rejected",
        "next_action": "wait_for_account_age",
    },
    "external.openai.email_change_forbidden": {
        "retryability": "conditional",
        "remote_state_impact": "remote_rejected",
        "next_action": "reauthenticate_before_retry",
    },
    "external.openai.email_change_recent_login": {
        "retryability": "retryable",
        "remote_state_impact": "not_started",
        "next_action": "reauthenticate_before_retry",
    },
    "external.openai.email_change_rejected": {
        "retryability": "manual_only",
        "remote_state_impact": "remote_rejected",
        "next_action": "inspect_remote_rejection",
    },
    "external.openai.email_change_incomplete": {
        "retryability": "manual_only",
        "remote_state_impact": "unknown",
        "next_action": "inspect_remote_state",
    },
    "external.openai.email_change_failed": {
        "retryability": "manual_only",
        "remote_state_impact": "unknown",
        "next_action": "inspect_remote_state",
    },
    "external.openai.account_creation_rejected": {
        "retryability": "retryable",
        "remote_state_impact": "remote_rejected_or_pending",
        "next_action": "registration_resume",
    },
    "external.network.mfa_transport": {
        "retryability": "retryable",
        "remote_state_impact": "account_core_confirmed",
        "next_action": "retry_twofa_with_fresh_transport",
    },
    "external.network.registration_timeout": {
        "retryability": "retryable",
        "remote_state_impact": "not_started_or_unknown",
        "next_action": "retry_with_new_proxy",
    },
    "internal.storage": {
        "retryability": "retryable",
        "remote_state_impact": "remote_unchanged",
        "next_action": "retry_persistence",
    },
    "internal.code": {
        "retryability": "not_retryable",
        "remote_state_impact": "unknown",
        "next_action": "fix_local_code",
    },
    "internal.browser": {
        "retryability": "retryable",
        "remote_state_impact": "unknown",
        "next_action": "resume_or_reconcile",
    },
    "workflow.verification": {
        "retryability": "conditional",
        "remote_state_impact": "remote_may_be_confirmed",
        "next_action": "resume_email_verification",
    },
    "workflow.page_state": {
        "retryability": "conditional",
        "remote_state_impact": "unknown",
        "next_action": "reconcile_session",
    },
    "workflow.password_entry_not_hydrated": {
        "retryability": "retryable",
        "remote_state_impact": "remote_may_be_pending",
        "next_action": "retry_registration",
    },
    "workflow.password_entry_not_offered": {
        "retryability": "conditional",
        "remote_state_impact": "remote_may_be_pending",
        "next_action": "retry_registration",
    },
    "workflow.password_entry_recovery_exhausted": {
        "retryability": "retryable",
        "remote_state_impact": "remote_may_be_pending",
        "next_action": "retry_registration",
    },
    "workflow.password_settings_entry_unavailable": {
        "retryability": "conditional",
        "remote_state_impact": "remote_unchanged",
        "next_action": "inspect_account_settings",
    },
    "workflow.retry_blocked": {
        "retryability": "not_retryable",
        "remote_state_impact": "unknown",
        "next_action": "restore_email_lease",
    },
    "workflow.unsupported": {
        "retryability": "not_retryable",
        "remote_state_impact": "remote_rejected",
        "next_action": "none",
    },
    "external.network": {
        "retryability": "retryable",
        "remote_state_impact": "unknown",
        "next_action": "retry_request_or_reconcile",
    },
    "sensitive_action_cooldown": {
        "retryability": "retryable",
        "remote_state_impact": "unknown",
        "next_action": "retry_after_cooldown",
    },
    "unknown.unclassified": {
        "retryability": "manual_only",
        "remote_state_impact": "unknown",
        "next_action": "manual_reconcile",
    },
}
