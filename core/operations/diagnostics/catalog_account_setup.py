"""账号安全设置及换绑所用的诊断动作与细因。"""

LEGACY_GROUPS = (
    ("workflow", "identified", "password_setup_unsupported"),
    ("local_runtime", "identified", "email_change_verify_prepare_failed"),
    ("authentication", "identified", """
        password_setup_access_token_missing password_setup_mfa_factor_missing password_setup_mfa_rejected
        password_setup_mfa_secret_invalid password_setup_mfa_secret_missing password_setup_password_rejected
        password_setup_session_expired password_setup_session_missing
    """),
    ("configuration", "identified", """
        password_setup_execution_fence_missing password_setup_input_invalid
        password_reset_execution_fence_missing
    """),
    ("transport", "coarse", "password_setup_sentinel_failed"),
    ("remote_service", "coarse", "password_setup_http_rejected password_setup_security_check"),
    ("workflow", "identified", """
        password_setup_csrf_missing password_setup_redirect_invalid password_setup_redirect_limit
        password_setup_untrusted_redirect password_setup_otp_context_changed password_setup_otp_context_invalid
        password_setup_otp_invalid password_setup_otp_rejected password_setup_otp_unavailable
        password_setup_password_reset_required
    """),
    ("workflow", "coarse", "password_setup_oauth_callback_failed"),
    ("account_state", "identified", "password_setup_session_cooling_down"),
    ("diagnostics", "coarse", "password_setup_unconfirmed password_setup_otp_send_unconfirmed password_setup_response_invalid"),
)

_VERIFY = ("change_email.verify",)
_BEGIN = ("change_email.begin",)
_COMPLETION = ("local_writeback", "password_change", "password_reset")

REASON_DEFINITIONS = (
    ("email_otp_rejected", "remote_service", "新邮箱验证码验证被拒", "identified", None, _VERIFY),
    ("email_change_otp_timeout", "transport", "等待新邮箱验证码超时", "identified", None, ("email_otp",)),
    ("email_change_verify_transport_timeout", "transport", "新邮箱验证请求超时", "identified", None, _VERIFY),
    ("email_change_verify_transport_connection", "transport", "新邮箱验证连接中断", "identified", None, _VERIFY),
    ("email_change_verify_result_unconfirmed", "diagnostics", "新邮箱验证回执待核验", "coarse", None, _VERIFY),
    ("email_change_begin_result_unconfirmed", "diagnostics", "验证码发送待核验", "coarse", None, _BEGIN),
    ("email_change_local_writeback_unconfirmed", "local_runtime", "新邮箱未确认写回账号", "identified", None,
     ("local_writeback",)),
    ("email_change_local_readback_unconfirmed", "local_runtime", "换绑账号读回待核验", "identified", None,
     ("local_readback",)),
    ("email_change_material_prepare_failed", "local_runtime", "换绑邮箱材料准备失败", "identified", None,
     ("email_change",)),
    ("email_change_writeback_prepare_failed", "local_runtime", "换绑写回准备失败", "identified", None,
     ("email_change",)),
    ("email_change_closeout_failed", "local_runtime", "换绑邮箱服务收口失败", "coarse", None,
     ("email_change",)),
    ("account_setup_browser_fallback_failed", "workflow", "浏览器兜底失败", "coarse", None,
     ("browser_navigation",)),
    ("account_setup_network_prepare_failed", "local_runtime", "账号配置线路准备失败", "coarse", None, ()),
    ("account_setup_execution_failed", "local_runtime", "账号配置执行失败", "coarse", None, ()),
    ("twofa_protocol_transport_failed", "transport", "协议双重验证断线", "coarse", None, ()),
    ("mfa_enroll_transport_timeout", "transport", "双重验证注册超时", "identified", None, ("mfa_enroll",)),
    ("mfa_activate_transport_timeout", "transport", "双重验证激活超时", "identified", None, ("mfa_activate",)),
    ("mfa_enroll_http_error", "remote_service", "双重验证注册异常", "coarse", None, ("mfa_enroll",)),
    ("mfa_activate_http_error", "remote_service", "双重验证激活异常", "coarse", None, ("mfa_activate",)),
    ("mfa_enroll_http_rate_limited", "remote_service", "双重验证注册限流", "identified", None, ("mfa_enroll",)),
    ("mfa_activate_http_rate_limited", "remote_service", "双重验证激活限流", "identified", None, ("mfa_activate",)),
    ("twofa_local_writeback_failed", "local_runtime", "双重验证结果写回失败", "identified", None,
     ("local_writeback",)),
    ("password_reset_completion_failed", "local_runtime", "改密已确认待收尾", "coarse", None, _COMPLETION),
    ("password_reset_stage_failed", "workflow", "密码重置阶段失败", "coarse", None, ("password_reset",)),
    ("password_reset_login_page_unconfirmed", "workflow", "登录密码页未确认", "coarse", None,
     ("browser_navigation",)),
    ("password_reset_login_sentinel_failed", "workflow", "登录校验凭据获取失败", "coarse", None,
     ("password_sentinel",)),
    ("password_reset_login_request_unknown", "diagnostics", "登录密码校验结果未知", "coarse", None,
     ("password_verify",)),
    ("password_reset_not_required", "workflow", "当前无需登录后重置", "identified", None,
     ("password_verify",)),
    ("password_reset_login_rejected", "authentication", "登录密码校验被拒", "coarse", None,
     ("password_verify",)),
    ("credential_writeback_failed", "local_runtime", "新会话凭据保存失败", "identified", None, _COMPLETION),
    ("credential_readback_failed", "local_runtime", "账号凭据读回失败", "identified", None, _COMPLETION),
    ("credential_readback_mismatch", "local_runtime", "账号凭据读回不一致", "identified", None, _COMPLETION),
    ("private_session_readback_failed", "local_runtime", "私有协议会话读回失败", "identified", None, _COMPLETION),
    ("private_session_missing_or_mismatched", "local_runtime", "私有会话缺失或不符", "identified", None,
     _COMPLETION),
    ("credential_completion_failed", "local_runtime", "改密收尾状态提交失败", "identified", None, _COMPLETION),
    ("business_identity_missing", "account_state", "新会话业务身份缺失", "identified", None, _COMPLETION),
    ("business_identity_mismatch", "account_state", "新会话业务身份不匹配", "identified", None, _COMPLETION),
    ("business_check_failed", "workflow", "新会话业务核验失败", "coarse", None, _COMPLETION),
    ("password_recovery_unconfirmed", "diagnostics", "密码恢复候选待确认", "coarse", None, ()),
)

REASON_ALIASES = {"password_settings_entry_unavailable": "workflow.password_settings_entry_unavailable"}
PROVIDER_ALIASES = {}
COMPONENTS = ()
OPERATIONS = (*_BEGIN, *_VERIFY)
