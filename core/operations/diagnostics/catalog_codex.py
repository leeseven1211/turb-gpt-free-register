"""Codex、C2A 与 Sub2API 的静态诊断登记。"""

LEGACY_GROUPS = (
    ("account_state", "identified", """
        c2a_account_deactivated c2a_remote_account_deactivated sub2api_account_deactivated
    """),
    ("authentication", "identified", """
        c2a_auth_rejected c2a_local_access_token_missing c2a_local_account_ambiguous c2a_local_at_expired
        c2a_local_at_identity_mismatch c2a_local_at_missing c2a_local_at_unverified c2a_local_identity_changed
        c2a_refresh_token_unchanged c2a_remote_access_token_missing c2a_remote_account_identity_changed
        c2a_remote_at_invalid c2a_remote_token_conflict codex_workspace_ambiguous codex_workspace_mismatch
        codex_workspace_missing codex_workspace_unconfirmed sub2api_account_ambiguous
        sub2api_account_identity_mismatch sub2api_auth_rejected sub2api_credential_identity_mismatch
        sub2api_credential_identity_missing sub2api_credential_invalid sub2api_credential_missing
        sub2api_credential_reauthorization_required sub2api_oauth_incomplete
    """),
    ("configuration", "identified", """
        c2a_backend_changed c2a_config_invalid codex_phone_verification_disabled sub2api_backend_changed
        sub2api_config_invalid
    """),
    ("control", "identified", """
        c2a_account_identity_invalid c2a_local_account_archived c2a_local_account_id_invalid
        c2a_local_account_identity_invalid c2a_local_account_missing c2a_manual_queue_busy
        c2a_refresh_attempts_exhausted c2a_remote_account_disabled c2a_remote_verification_pending
        c2a_repair_cancelled c2a_repair_request_invalid c2a_scan_in_progress sub2api_credential_generation_changed
        sub2api_target_archived
    """),
    ("diagnostics", "coarse", """
        sub2api_sync_failed
    """),
    ("diagnostics", "identified", """
        c2a_create_unconfirmed c2a_update_unconfirmed c2a_upload_request_unknown sub2api_sync_unconfirmed
    """),
    ("local_runtime", "coarse", """
        c2a_client_error c2a_manual_execution_failed sub2api_client_error sub2api_manual_execution_failed
        sub2api_sync_execution_error
    """),
    ("local_runtime", "identified", """
        c2a_local_receipt_writeback_failed c2a_manual_queue_deferred c2a_manual_queue_failed
        c2a_refresh_batch_failed c2a_refresh_selection_failed c2a_scan_queue_failed c2a_status_unavailable
        c2a_upload_queue_failed sub2api_association_read_failed sub2api_local_confirmation_conflict
        sub2api_manual_local_writeback_failed
    """),
    ("remote_service", "coarse", """
        c2a_http_error sub2api_http_error
    """),
    ("remote_service", "identified", """
        c2a_account_ambiguous c2a_account_missing c2a_create_rejected c2a_pagination_limit c2a_server_error
        c2a_refresh_result_missing c2a_remote_account_id_invalid c2a_remote_account_missing
        c2a_remote_quota_exhausted c2a_response_invalid c2a_scan_response_invalid c2a_update_rejected
        c2a_upload_result_missing sub2api_account_id_invalid sub2api_account_missing sub2api_import_result_invalid
        sub2api_operation_rejected sub2api_pagination_limit sub2api_remote_deleted sub2api_response_invalid
        sub2api_upload_rejected
    """),
    ("transport", "coarse", """
        c2a_request_failed sub2api_request_failed
    """),
    ("transport", "identified", """
        c2a_connection_failed c2a_timeout
        sub2api_connection_failed sub2api_timeout
    """),
    ("remote_service", "coarse", """
        c2a_remote_temporarily_unavailable
    """),
    ("workflow", "identified", """
        c2a_remote_auto_removal_enabled c2a_remote_policy_unverified codex_consent_unverifiable
    """),
)

COMPONENTS = ("cpa",)

OPERATIONS = (
    "codex_oauth", "codex_callback", "codex_token_exchange", "codex_token_refresh", "codex_credential_confirm",
    "codex_callback_receipt_save",
    "codex_credential_save", "codex_credential_readback", "codex_account_writeback", "codex_account_readback",
    "codex_refresh_marker", "codex_refresh_receipt", "codex_consent", "phone_send", "phone_validate",
    "phone_wait", "phone_provider", "phone_verification", "codex_session_diagnostic",
    "c2a_scan", "c2a_repair_submit", "c2a_resolve", "c2a_safety", "c2a_create_account",
    "c2a_authenticate", "c2a_platform_oauth", "c2a_credentials_readback",
    "c2a_update_access_token", "c2a_receipt_writeback", "sub2api_scan", "sub2api_repair_submit",
    "sub2api_upload", "sub2api_enable", "sub2api_metadata_writeback", "sub2api_manual_upload",
    "sub2api_metadata_readback", "sub2api_response_receipt", "sub2api_confirmation_receipt",
    "sub2api_sync_queue", "sub2api_sync", "sub2api_credential_read", "sub2api_resolve", "sub2api_configuration",
)

REASON_DEFINITIONS = (
    ("external.c2a.workflow", "workflow", "平台授权需要交互", "coarse", None, ()),
    ("c2a_authenticate_failed", "authentication", "登录会话复用失败", "coarse", None, ("c2a_authenticate",)),
    ("c2a_platform_session_unavailable", "authentication", "平台授权会话不可用", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_credentials_unconfirmed", "diagnostics", "凭据读回未确认", "identified", None, ("c2a_credentials_readback",)),
    ("c2a_platform_identity_invalid", "authentication", "授权目标邮箱无效", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_session_invalid", "authentication", "授权会话设备缺失", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_timeout", "transport", "平台授权请求超时", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_connection_failed", "transport", "平台授权连接失败", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_request_failed", "transport", "平台授权请求失败", "coarse", None, ("c2a_platform_oauth",)),
    ("c2a_platform_response_invalid", "remote_service", "平台授权响应无效", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_unauthorized", "authentication", "平台授权认证失效", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_cloudflare_challenge", "remote_service", "平台授权遇到挑战", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_forbidden", "remote_service", "平台授权请求被禁止", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_rate_limited", "remote_service", "平台授权受限流", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_service_unavailable", "remote_service", "平台授权服务不可用", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_http_rejected", "remote_service", "平台授权请求被拒", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_redirect_rejected", "authentication", "平台授权跳转被拒", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_state_mismatch", "authentication", "平台授权状态不符", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_callback_invalid", "remote_service", "平台授权回调无效", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_login_required", "authentication", "平台授权需要登录", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_consent_required", "workflow", "平台授权需要同意", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_account_selection_required", "workflow", "平台授权需要选账号", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_interaction_required", "workflow", "平台授权需要交互", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_authorization_rejected", "authentication", "平台授权被明确拒绝", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_credentials_invalid", "authentication", "平台授权凭据无效", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_credentials_expired", "authentication", "平台授权凭据已过期", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_access_token_missing", "authentication", "平台授权缺少AT", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_refresh_token_missing", "authentication", "平台授权缺少RT", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_client_mismatch", "authentication", "平台授权客户端不符", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_identity_mismatch", "authentication", "平台授权身份不符", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_nonce_mismatch", "authentication", "平台授权随机值不符", "identified", None, ("c2a_platform_oauth",)),
    ("c2a_platform_redirect_limit", "workflow", "平台授权跳转超限", "identified", None, ("c2a_platform_oauth",)),
    ("codex_phone_verification_failed", "workflow", "手机验证失败", "coarse", None, ()),
    ("codex_phone_invalid_phone", "authentication", "手机号码无效", "identified", None, ()),
    ("codex_phone_phone_number_used", "account_state", "手机号码已占用", "identified", None, ()),
    ("codex_phone_number_risk", "remote_service", "手机号码受风控", "identified", None, ()),
    ("codex_phone_session_conflict", "authentication", "手机验证会话冲突", "identified", None, ()),
    ("codex_phone_send_limited", "remote_service", "手机发送受限流", "identified", None, ()),
    ("codex_phone_delivery_refused", "remote_service", "短信发送被拒", "identified", None, ()),
    ("codex_phone_whatsapp_channel", "workflow", "短信通道不匹配", "identified", None, ()),
    ("codex_phone_server_error", "remote_service", "手机验证服务异常", "coarse", None, ()),
    ("codex_phone_send_rejected", "remote_service", "手机验证请求被拒", "coarse", None, ()),
    ("codex_phone_code_rejected", "authentication", "手机验证码被拒", "identified", None, ()),
    ("codex_phone_sms_timeout", "transport", "等待手机短信超时", "identified", None, ()),
    ("codex_phone_provider_error", "remote_service", "接码平台请求失败", "coarse", None, ()),
    ("codex_phone_provider_no_balance", "resource", "接码平台余额不足", "identified", None, ()),
    ("codex_phone_provider_price_limit", "resource", "号码价格超过限制", "identified", None, ()),
    ("codex_phone_provider_no_numbers", "resource", "接码平台暂无号码", "identified", None, ()),
    ("codex_phone_transport_error", "transport", "手机验证网络异常", "coarse", None, ()),
    ("codex_phone_retry_exhausted", "workflow", "手机验证尝试耗尽", "identified", None, ()),
    ("codex_phone_budget_exhausted", "workflow", "手机验证时间耗尽", "identified", None, ()),
    ("codex_phone_unexpected_response", "diagnostics", "手机验证结果待确认", "coarse", None, ()),
    ("codex_callback_credential_pending", "diagnostics", "授权凭证仍待确认", "identified", None, ()),
    ("codex_callback_failed", "remote_service", "授权回调未完成", "coarse", None, ()),
    ("codex_callback_receipt_write_failed", "local_runtime", "授权回执保存失败", "identified", None, ()),
    ("codex_callback_http_error", "remote_service", "授权回调服务异常", "coarse", None, ()),
    ("codex_callback_timeout", "remote_service", "远端等待回调超时", "identified", None, ()),
    ("codex_callback_invalid_state", "authentication", "授权回调状态无效", "identified", None, ()),
    ("codex_token_exchange_failed", "remote_service", "授权码兑换失败", "coarse", None, ()),
    ("codex_credential_save_failed", "local_runtime", "授权凭证保存失败", "identified", None, ()),
    ("codex_account_writeback_failed", "local_runtime", "账号授权写回失败", "identified", None, ()),
    ("codex_account_readback_unconfirmed", "local_runtime", "账号授权读回未确认", "identified", None, ()),
    ("codex_session_diagnostic_complete", "control", "登录会话诊断完成", "identified", None, ()),
    ("codex_oauth_execution_failed", "local_runtime", "授权执行未完成", "coarse", None, ()),
    ("codex_oauth_unavailable", "configuration", "授权功能不可用", "identified", None, ()),
    ("codex_oauth_diagnostic_driver_invalid", "configuration", "会话诊断驱动不符", "identified", None, ()),
    ("codex_oauth_lease_lost", "control", "授权租约已丢失", "identified", None, ()),
    ("token_refresh_failed", "workflow", "凭证刷新未完成", "coarse", None, ()),
    ("reauth_required", "authentication", "凭证需重新授权", "identified", None, ()),
    ("refresh_rejected", "remote_service", "远端拒绝凭证刷新", "identified", None, ()),
    ("needs_reconciliation", "diagnostics", "凭证刷新需要核验", "coarse", None, ()),
    ("request_pending", "diagnostics", "刷新请求仍待确认", "coarse", None, ()),
    ("codex_refresh_transport_error", "transport", "刷新网络结果未知", "coarse", None, ()),
    ("codex_refresh_response_invalid", "remote_service", "刷新响应格式无效", "identified", None, ()),
    ("codex_refresh_http_unconfirmed", "diagnostics", "刷新响应结果未知", "coarse", None, ()),
    ("codex_refresh_http_rate_limited", "remote_service", "凭证刷新受限流", "identified", None, ()),
    ("codex_refresh_http_conflict", "remote_service", "凭证刷新发生冲突", "identified", None, ()),
    ("codex_refresh_http_server_error", "remote_service", "远端刷新服务异常", "identified", None, ()),
    ("codex_refresh_credential_read_failed", "local_runtime", "刷新凭证读取失败", "identified", None, ()),
    ("codex_refresh_credential_invalid", "authentication", "刷新凭证格式无效", "identified", None, ()),
    ("codex_refresh_credential_write_failed", "local_runtime", "刷新凭证写入失败", "identified", None, ()),
    ("codex_refresh_credential_readback_failed", "local_runtime", "刷新凭证读回失败", "identified", None, ()),
    ("codex_refresh_marker_write_failed", "local_runtime", "刷新标记写回失败", "identified", None, ()),
    ("codex_refresh_receipt_write_failed", "local_runtime", "刷新回执写回失败", "identified", None, ()),
    ("codex_refresh_credential_missing", "authentication", "刷新凭证缺失", "identified", None, ()),
    ("account_deactivated_before_execution", "account_state", "账号执行前已停用", "identified", None, ()),
    ("account_deleted", "account_state", "远端账号已删除", "identified", None, ()),
    ("account_banned", "account_state", "远端账号已封禁", "identified", None, ()),
    ("account_reference_missing", "resource", "关联账号缺失", "identified", None, ()),
    ("account_missing", "resource", "关联账号不存在", "identified", None, ()),
    ("durable_submit_failed", "local_runtime", "任务入队失败", "coarse", None, ()),
    ("cancelled", "control", "任务已取消", "identified", None, ()),
    ("c2a_remote_at_newer", "control", "远端凭据更新", "identified", None, ()),
    ("c2a_repair_cooldown", "control", "修复仍在冷却", "identified", None, ()),
    ("c2a_scan_cycle_limit", "control", "达到本轮巡检上限", "identified", None, ()),
    ("sub2api_target_missing", "resource", "远端同步目标缺失", "identified", None, ()),
    ("sub2api_credential_read_failed", "local_runtime", "同步凭证读取失败", "identified", None, ()),
    ("sub2api_sync_metadata_write_failed", "local_runtime", "同步元数据写回失败", "identified", None, ()),
    ("sub2api_manual_receipt_writeback_failed", "local_runtime", "手动上传回执失败", "identified", None, ()),
    ("sub2api_retry_persist_failed", "local_runtime", "同步重试记录失败", "identified", None, ()),
    ("sub2api_sync_enqueue_failed", "local_runtime", "凭证补传入队失败", "identified", None, ()),
    ("sub2api_sync_cancelled", "control", "凭证同步已取消", "identified", None, ()),
    ("sub2api_sync_lease_lost", "control", "凭证同步租约丢失", "identified", None, ()),
    ("sub2api_sync_disabled", "control", "自动同步已关闭", "identified", None, ()),
    ("sub2api_sync_no_prior_upload", "control", "凭证尚未上传过", "identified", None, ()),
    ("sub2api_sync_deferred", "control", "补传由原目标接续", "identified", None, ()),
    ("sub2api_target_replaced", "control", "远端目标已替代", "identified", None, ()),
    ("backend_not_configured", "configuration", "巡检后端未配置", "identified", None, ()),
    ("local_state_unavailable", "local_runtime", "巡检本地状态不可用", "identified", None, ()),
    ("local_association_state_unavailable", "local_runtime", "远端关联状态不可用", "identified", None, ()),
    ("local_association_update_failed", "local_runtime", "远端关联更新失败", "identified", None, ()),
    ("remote_account_inventory_failed", "remote_service", "远端账号清单读取失败", "coarse", None, ()),
    ("remote_scan_failed", "remote_service", "远端账号扫描失败", "coarse", None, ()),
    ("sync_retry_scan_failed", "local_runtime", "补传重试扫描失败", "identified", None, ()),
    ("repair_processing_failed", "local_runtime", "巡检修复处理失败", "coarse", None, ()),
    ("repair_submission_unconfirmed", "diagnostics", "修复受理未确认", "identified", None, ()),
    ("repair_failed", "workflow", "巡检子修复失败", "coarse", None, ()),
    ("repair_cancelled", "control", "巡检修复已取消", "identified", None, ()),
    ("repair_in_progress", "control", "巡检修复进行中", "identified", None, ()),
    ("automatic_login_material_missing", "authentication", "自动登录资料缺失", "identified", None, ()),
    ("reauth_queue_failed", "local_runtime", "重授权入队失败", "identified", None, ()),
    ("sync_queue_failed", "local_runtime", "远端同步入队失败", "identified", None, ()),
    ("sync_requires_manual_review", "control", "凭证同步待人工核验", "identified", None, ()),
    ("remote_email_missing", "remote_service", "远端账号邮箱缺失", "identified", None, ()),
    ("remote_account_id_missing", "remote_service", "远端账号编号缺失", "identified", None, ()),
    ("remote_account_deactivated", "account_state", "远端账号已停用", "identified", None, ()),
    ("local_account_missing", "resource", "关联本地账号缺失", "identified", None, ()),
    ("local_credential_missing", "authentication", "本地同步凭据缺失", "identified", None, ()),
    ("local_credential_unreadable", "local_runtime", "本地同步凭据不可读", "identified", None, ()),
    ("codex_credential_archived", "control", "授权凭证已归档", "identified", None, ()),
    ("cooldown", "control", "巡检仍在冷却", "identified", None, ()),
    ("cycle_limit", "control", "达到本轮巡检上限", "identified", None, ()),
)

REASON_ALIASES = {
}
PROVIDER_ALIASES = {}
