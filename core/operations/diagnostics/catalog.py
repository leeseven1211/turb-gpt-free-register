"""规范诊断原因、兼容别名和诊断适配登记。"""

from __future__ import annotations

from dataclasses import dataclass, replace
from types import MappingProxyType

from core.operations.error_labels import (
    CAUSE_CODE_LABELS,
    CODE_LABELS,
    DISPLAY_CODE_ALIASES,
    MAX_LABEL_LENGTH,
    _REQUEST_LABELS,
    _TRANSPORT_LABELS,
)

from . import catalog_account_setup, catalog_accounts_health, catalog_codex, catalog_commerce
from .contracts import CATALOG_VERSION, Category, Resolution
from .adapters.registry import DIAGNOSTIC_ADAPTERS

from . import catalog_registration, catalog_teams

_DOMAIN_CATALOGS = (catalog_account_setup, catalog_accounts_health, catalog_codex, catalog_commerce,
                    catalog_teams, catalog_registration)

CATEGORY_LABELS = MappingProxyType({
    "configuration": "配置与依赖",
    "resource": "资源获取",
    "transport": "网络传输",
    "authentication": "身份与权限",
    "account_state": "账号业务状态",
    "remote_service": "远端服务",
    "workflow": "流程与页面",
    "local_runtime": "本地程序与存储",
    "diagnostics": "诊断记录缺失",
    "control": "控制原因",
})


@dataclass(frozen=True)
class ReasonDefinition:
    reason_code: str
    category: Category
    short_label: str
    summary_template: str
    specificity: Resolution
    allowed_operations: tuple[str, ...] = ()


# 迁移组逐一确认既有码含义。旧目录只提供已登记代码的中文短语和展示别名。
_LEGACY_GROUPS: tuple[tuple[Category, Resolution, str], ...] = (
    ("configuration", "identified", """
        browser_unavailable_on_deployment configuration.invalid configuration.missing
        plan_config_invalid roxy_not_configured sentinel_rs_binary_unavailable
        butler_configuration_invalid butler_credentials_missing
    """),
    ("configuration", "coarse", """
        external.c2a.configuration external.sub2api.configuration
    """),
    ("resource", "identified", """
        external.roxy_capacity account_busy active_lease_limit allocation_busy
        inventory_exhausted local_email_inventory_empty proxy_supply_exhausted
        provider_unavailable account_action_route_unavailable
    """),
    ("resource", "coarse", """
        external.proxy external.email.email_butler_prepare account_action_route_exhausted
    """),
    ("transport", "identified", """
        external.network.registration_timeout browser_http2_ping_failed
        butler_transport_connection butler_transport_timeout
        network_connection_failed network_dns_failed network_tls_failed timeout
        proxy_connect_failed proxy_tunnel_failed roxy_proxy_tunnel_failed
        protocol_auth_transport_failed protocol_post_otp_transport_failed
        protocol_preauth_transport_failed protocol_unmapped_request_transport_failed
        at_refresh_network_budget_exhausted password_setup_protocol_network_error
    """),
    ("transport", "coarse", """
        external.network external.network.mfa_transport external.c2a.transport external.sub2api.transport
        butler_transport_failed mfa_network_error password_setup_network_failed protocol_network_error
    """),
    ("authentication", "identified", """
        external.openai.auth_reauth_required external.openai.credential_expired external.openai.email_change_recent_login
        access_token_expired access_token_missing auth_cloudflare_challenge auth_context_ambiguous auth_context_missing
        invalid_api_key permission_denied password_rejected mfa_rejected totp_rejected
        mfa_secret_missing mfa_secret_invalid password_missing session_identity_mismatch
        token_http_401 token_local_expired token_missing
    """),
    ("authentication", "coarse", """
        external.c2a.auth external.c2a.credential external.c2a.identity
        external.sub2api.auth external.sub2api.credential external.sub2api.identity
        external.openai.auth_route_rejected auth_route_rejected password_setup_auth_failed
        protocol_session_incomplete token_expired_or_rejected
    """),
    ("account_state", "identified", """
        account.deactivated account.email_already_used account.email_matches_current
        external.email.account_missing external.openai.email_change_account_too_new
        account_create_user_already_exists account_profile_required profile_completion_required
        password_setup_already_set password_change_required
    """),
    ("account_state", "coarse", """
        account.target_unavailable
    """),
    ("remote_service", "identified", """
        external.email.service_unavailable external.openai.email_domain_rejected
        plan_http_rate_limited plan_http_server_error account_action_rate_limited
        password_reset_rate_limited password_setup_rate_limited c2a_rate_limited c2a_remote_rate_limited
        rate_limited team_invite_rate_limited team_role_change_rate_limited team_member_leave_rate_limited
        butler_response_not_json butler_response_invalid
    """),
    ("remote_service", "coarse", """
        external.email external.openai external.roxy external.extract_link.rejected
        external.openai.account_creation_rejected external.openai.registration_rejected
        external.openai.email_change_rejected external.openai.email_change_forbidden external.openai.plan_forbidden
        external.c2a.contract external.c2a.http external.c2a.remote_rejected external.c2a.safety
        external.sub2api.contract external.sub2api.http external.sub2api.remote_rejected external.sub2api.safety
        account_action_http_rejected plan_http_error plan_http_forbidden protocol_auth_http_failed
        mfa_issue_challenge_invalid_response mfa_verify_invalid_response
    """),
    ("workflow", "identified", """
        workflow.password_entry_not_hydrated workflow.password_entry_not_offered
        workflow.password_entry_recovery_exhausted workflow.password_settings_entry_unavailable
        workflow.unsupported auth_page_unknown auth_redirect_invalid auth_redirect_limit
        mfa_enrollment_page_error mfa_enrollment_step_changed mfa_enrollment_unsupported
        password_setup_page_not_ready password_setup_page_unexpected
    """),
    ("workflow", "coarse", """
        workflow.page_state workflow.verification external.openai.email_change_failed
        external.openai.email_change_incomplete account_setup_step_not_completed account_setup_step_not_executed
        at_refresh_failed auth_navigation_failed auth_operation_timeout browser_auth_navigation_failed browser_stage_timeout
        email_otp_failed mfa_issue_challenge_failed mfa_verify_failed password_setup_email_otp_failed
        twofa_setup_failed
    """),
    ("local_runtime", "identified", """
        internal.storage internal.code internal.browser internal.request_prepare
        account_setup_local_commit_failed c2a_scan_storage_unavailable
        password_reset_checkpoint_failed password_recovery_database_error refresh_local_commit_failed
        registration_checkpoint_failed scheduler_store_unavailable
    """),
    ("local_runtime", "coarse", """
        external.c2a.local_execution external.c2a.local_writeback
        external.sub2api.local_execution external.sub2api.local_writeback
        password_setup_runtime_failed refresh_driver_exception
    """),
    ("diagnostics", "coarse", """
        request_unknown account_action_request_unknown external.c2a.confirmation external.sub2api.confirmation
        password_reset_request_unknown password_reset_unconfirmed password_result_unknown
        password_setup_previous_result_unknown password_setup_request_unknown password_setup_result_unconfirmed
        plan_country_mixed_failures registration_profile_submission_unresolved user_register_result_unknown
    """),
    ("diagnostics", "missing", """
        unknown.unclassified adapter_operation_unmapped adapter_status_unmapped
        c2a_remote_diagnostic_missing email_otp_evidence_missing password_recovery_cause_unregistered
        plan_country_queries_failed plan_result_confirmation_missing protocol_failure_evidence_missing
        protocol_v2_unknown_error protocol_v3_unknown_error protocol_rust_unknown_error
        refresh_confirmation_missing setup_confirmation_missing
    """),
    ("control", "identified", """
        service.interrupted user.interrupted task.pending worker_interrupted refresh_cancelled
        external.c2a.local_policy external.sub2api.local_policy workflow.retry_blocked
        batch_capacity batch_paused not_due permit_owner_lost provider_capacity remote_order_capacity
        resource_capacity type_capacity selection_expired
    """),
)

# 旧展示还有四个不对应单一请求动作的 HTTP 码族。
_LEGACY_HTTP_DISPLAY_PREFIXES = frozenset(
    {http_prefix for _, _, http_prefix in _REQUEST_LABELS.values()}
    | {"OA-REG", "OA-AUTH", "OA-EXTRACT", "LINK-HTTP"}
)

DIAGNOSTIC_COMPONENTS = frozenset({
    "diagnostics", "openai_auth", "openai", "proxy_pool", "email_butler", "postgres", "runtime",
    "browser", "roxy", "oauth", "codex", "c2a", "sub2api", "payment", "xxsyun", "sales", "scheduler",
    "registration", "account_setup", "account", "team", "operator", "unknown",
}).union(component for domain in _DOMAIN_CATALOGS for component in domain.COMPONENTS)


def _build_catalog() -> tuple[dict[str, ReasonDefinition], dict[str, str], dict[tuple[str, str], str]]:
    reasons: dict[str, ReasonDefinition] = {}
    aliases: dict[str, str] = {}
    provider_aliases: dict[tuple[str, str], str] = {}

    def register(code: str, category: Category, label: str, specificity: Resolution = "identified", *,
                 summary: str | None = None, operations: tuple[str, ...] = ()) -> None:
        if code in reasons or code in aliases:
            raise ValueError(f"诊断原因重复登记：{code}")
        if not 0 < len(label) <= MAX_LABEL_LENGTH:
            raise ValueError(f"诊断原因短语长度无效：{code}")
        reasons[code] = ReasonDefinition(code, category, label, summary or label, specificity, operations)

    def alias(display: str, code: str) -> None:
        if display in reasons or display in aliases or code not in reasons:
            raise ValueError(f"诊断原因别名登记无效：{display}")
        aliases[display] = code

    legacy_labels = {**CODE_LABELS, **CAUSE_CODE_LABELS}
    legacy_groups = (*_LEGACY_GROUPS, *(group for domain in _DOMAIN_CATALOGS for group in domain.LEGACY_GROUPS))
    for category, specificity, codes in legacy_groups:
        for code in codes.split():
            register(code, category, legacy_labels[code], specificity)

    register("twofa_prior_activation_unconfirmed", "account_state", "历史激活未确认",
             summary="此前的双重验证激活状态仍未确认",
             operations=("twofa_candidate_check",))
    register("task_failure_diagnostics_missing", "diagnostics", "失败诊断缺失", "missing",
             summary="任务未保留足够的诊断证据")
    register("diagnostic_evidence_conflict", "diagnostics", "诊断证据冲突", "conflict",
             summary="同一次执行的证据存在冲突，具体原因待确认")
    register("http_rate_limited", "remote_service", "请求受限流", summary="请求收到 HTTP 429 限流回执")
    register("registration_failed", "workflow", "注册未完成", "coarse")
    alias("SYS-DIAG-001", "task_failure_diagnostics_missing")
    alias("OA-PLAN-429", "plan_http_rate_limited")

    # 旧展示目录只提供迁移用的已知操作、短语和编号。
    for operation, (label, network_prefix, http_prefix) in _REQUEST_LABELS.items():
        for suffix, (display_suffix, transport_label) in _TRANSPORT_LABELS.items():
            code = f"{operation}_transport_{suffix}"
            specificity = "coarse" if suffix == "error" else "identified"
            register(code, "transport", label + transport_label, specificity, operations=(operation,))
            alias(f"{network_prefix}-{display_suffix}", code)
        for suffix, http_label in (("rejected", "请求被拒"), ("error", "接口异常")):
            register(f"{operation}_http_{suffix}", "remote_service", label + http_label, "coarse",
                     operations=(operation,))
        code = f"{operation}_http_rate_limited"
        register(code, "remote_service", label + "请求受限流", operations=(operation,))
        alias(f"{http_prefix}-429", code)

    for domain in _DOMAIN_CATALOGS:
        for code, category, label, specificity, summary, operations in domain.REASON_DEFINITIONS:
            register(code, category, label, specificity, summary=summary, operations=operations)

    for display, code in DISPLAY_CODE_ALIASES.items():
        if code in reasons:
            alias(display, code)
    for domain in _DOMAIN_CATALOGS:
        for display, code in domain.REASON_ALIASES.items():
            alias(display, code)
        for provider_key, code in domain.PROVIDER_ALIASES.items():
            if provider_key in provider_aliases or code not in reasons:
                raise ValueError(f"平台诊断原因别名登记无效：{provider_key}")
            provider_aliases[provider_key] = code
    return reasons, aliases, provider_aliases


_reasons, _aliases, _provider_aliases = _build_catalog()
REASONS = MappingProxyType(_reasons)
REASON_ALIASES = MappingProxyType(_aliases)
_PROVIDER_ALIASES = MappingProxyType(_provider_aliases)
UNMAPPED_LEGACY_REASON_CODES = frozenset((CODE_LABELS.keys() | CAUSE_CODE_LABELS.keys()) - REASONS.keys())
# 旧动态展示覆盖 4xx 和 5xx。清单仅用于迁移盘点，不参与原因查找。
UNMAPPED_LEGACY_HTTP_DISPLAY_CODES = frozenset(
    f"{prefix}-{status}" for prefix in _LEGACY_HTTP_DISPLAY_PREFIXES for status in range(400, 600)
).difference(REASONS, REASON_ALIASES)
DIAGNOSTIC_OPERATIONS = frozenset({
    "mfa_issue_challenge", "mfa_enroll", "mfa_activate", "register", "profile_submit", "workspace_select",
    "password_setup", "password_change", "password_reset", "email_change", "account_setup", "browser_navigation",
    "database_write", "extract_link", "plan_check", "local_commit", "local_writeback",
}).union(
    (operation for reason in REASONS.values() for operation in reason.allowed_operations),
    (operation for domain in _DOMAIN_CATALOGS for operation in domain.OPERATIONS),
)


def get_reason(reason_code: str, *, provider: str | None = None) -> ReasonDefinition:
    """按登记的原因或别名查找。未知码沿用诊断缺口定义并保留原码。"""
    canonical = _PROVIDER_ALIASES.get((provider, reason_code)) or REASON_ALIASES.get(reason_code, reason_code)
    reason = REASONS.get(canonical)
    if reason is not None:
        return reason
    return replace(REASONS["task_failure_diagnostics_missing"], reason_code=reason_code,
                   summary_template="原因代码尚未登记，具体原因待确认")


def label_catalog() -> dict:
    """由规范目录生成前端短语及别名映射。"""
    return {
        "version": CATALOG_VERSION,
        "maxLength": MAX_LABEL_LENGTH,
        "reasonLabels": {code: reason.short_label for code, reason in REASONS.items()},
        "categoryLabels": dict(CATEGORY_LABELS),
        "aliases": dict(REASON_ALIASES),
        "fallback": REASONS["task_failure_diagnostics_missing"].short_label,
    }
