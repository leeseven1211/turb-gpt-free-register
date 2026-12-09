"""查活、刷新、套餐、巡检及停用邮件的静态诊断目录。"""

LEGACY_GROUPS = (
    ("control", "identified", "country_attempts_exhausted country_deadline_exhausted"),
    ("resource", "identified", "proxy_country_mismatch"),
    ("authentication", "identified", """
        account_reference_mismatch email_verification_required identity_mismatch identity_unconfirmed mfa_code_missing
        mfa_factor_missing untrusted_auth_url workspace_ambiguous workspace_missing
    """),
    ("workflow", "identified", """
        auth_challenge_loop password_entry_navigation_failed password_login_unavailable password_page_error
        passwordless_fallback_unavailable roxy_login_page_not_ready
    """),
    ("workflow", "coarse", """
        oauth_callback_failed password_rejected_email_fallback_failed password_sentinel_failed roxy_login_failed
        roxy_navigation_failed roxy_session_fetch_failed session_fetch_failed workspace_select_failed
    """),
    ("transport", "identified", """
        roxy_login_page_timeout roxy_login_preflight_timeout roxy_password_prepare_timeout
    """),
    ("transport", "coarse", "cached_session_network_failed network_preflight_failed"),
    ("remote_service", "identified", """
        cached_session_invalid_response email_otp_validate_invalid_response password_verify_invalid_response
        refresh_result_invalid response_invalid session_invalid_response workspace_select_invalid_response
    """),
    ("remote_service", "coarse", """
        cached_session_http_failed email_otp_send_failed email_otp_validate_failed oauth_callback_rejected
        password_verify_failed roxy_login_preflight_failed
    """),
    ("local_runtime", "identified", "roxy_driver_attach_failed roxy_profile_open_failed"),
    ("local_runtime", "coarse", "roxy_authenticated_callback_failed"),
    ("diagnostics", "coarse", "email_submit_unconfirmed remote_response_missing response_missing"),
    ("diagnostics", "missing", "detail_incomplete"),
    ("resource", "identified", "email_otp_no_mail email_otp_timeout"),
    ("workflow", "identified", "signal_scan_unsupported"),
)

COMPONENTS = ("icloud_hide", "cloudflare", "generic_api")
OPERATIONS = (
    "live_check", "token_refresh", "live_check_preflight", "plan_writeback", "mailbox_scan",
    "password_email_fallback", "password_login", "protocol_v2_auth", "protocol_v3_auth",
    "session_reuse", "roxy_callback", "roxy_driver", "roxy_email_otp", "roxy_login",
    "roxy_navigation", "roxy_open", "roxy_session",
)
REASON_DEFINITIONS = (
    ("maintenance_account_missing", "account_state", "维护任务缺少账号", "identified", None, ()),
    ("imported_account_missing_access_token", "authentication", "导入账号缺少 AT", "identified", None, ()),
    ("inspection_no_reusable_session", "workflow", "巡检无可复用登录会话", "identified", None, ("plan_check",)),
    ("plan_partial_failures", "workflow", "套餐部分查询失败", "coarse", None, ("plan_check",)),
    ("plan_checkout_failed", "workflow", "套餐结账验证失败", "coarse", None, ("plan_check",)),
    ("plan_local_commit_failed", "local_runtime", "套餐结果写入失败", "identified", None, ("plan_writeback",)),
    ("mailbox_scan_unsupported", "workflow", "邮箱不支持停用扫描", "identified", None, ("mailbox_scan",)),
    ("mailbox_scan_target_invalid", "configuration", "扫描目标邮箱无效", "identified", None, ("mailbox_scan",)),
    ("mailbox_scan_response_missing", "diagnostics", "邮箱扫描响应缺失", "coarse", None, ("mailbox_scan",)),
    ("mailbox_scan_response_invalid", "remote_service", "邮箱扫描响应无效", "identified", None, ("mailbox_scan",)),
    ("mailbox_scan_failed", "remote_service", "邮箱扫描未完成", "coarse", None, ("mailbox_scan",)),
    ("mailbox_scan_partial_failure", "workflow", "部分邮箱扫描失败", "coarse", None, ("mailbox_scan",)),
    ("mailbox_scan_local_commit_failed", "local_runtime", "邮箱扫描结果写入失败", "identified", None, ("mailbox_scan",)),
)
REASON_ALIASES = {
    "account_deactivated": "account.deactivated",
    "signal_receipt_invalid": "mailbox_scan_response_invalid",
    "signal_scan_failed": "mailbox_scan_failed",
}
PROVIDER_ALIASES = {}
