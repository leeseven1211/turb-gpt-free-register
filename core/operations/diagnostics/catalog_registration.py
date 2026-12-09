"""注册终态和 Sentinel 维护使用的原因目录。"""


LEGACY_GROUPS = (
    ("configuration", "identified", """
        api_version_retired email_scan_connector_unsupported provider_not_supported
        recipient_contract_unsupported sentinel_rs_email_source_unsupported service_not_found
    """),
    ("resource", "identified", """
        email_resource_expired email_resource_invalid inbound_code_timeout lease_expired lease_not_found lease_released
        lease_restore_required lease_revoked sentinel_rs_otp_timeout
    """),
    ("authentication", "identified", """
        account_create_invalid_state butler_lease_identity_mismatch lease_client_mismatch
        lease_identity_mismatch mailbox_mismatch protocol_auth_rejected_before_password recipient_mismatch
        email_otp_code_rejected registration_identity_verification_required registration_password_create_rejected
        sentinel_rs_twofa_failed service_not_allowed source_authentication_failed source_untrusted
    """),
    ("transport", "identified", """
        email_otp_send_no_response otp_network_connection_closed otp_network_connection_reset
        otp_network_http2_ping_failed otp_network_name_not_resolved otp_network_proxy_connection_failed
        otp_network_tunnel_connection_failed password_entry_navigation_timeout
    """),
    ("transport", "coarse", """
        otp_network_failed_to_fetch
    """),
    ("workflow", "identified", """
        butler_lease_id_invalid butler_request_invalid butler_since_invalid butler_wait_invalid
        idempotency_key_invalid idempotency_key_required invalid_code_cursor invalid_since
        otp_before_challenge otp_format_invalid password_entry_not_offered
        registration_auth_state_unrecognized registration_password_entry_unavailable
        registration_route_close_failed ttl_out_of_range
    """),
    ("workflow", "coarse", """
        post_register_failure
    """),
    ("remote_service", "identified", """
        butler_availability_response_invalid butler_client_response_invalid butler_code_response_invalid
        butler_endpoint_redirect butler_lease_response_invalid butler_pagination_invalid
        butler_release_response_invalid email_otp_send_rejected registration_session_invalid_response
        service_unavailable user_register_continue_url_missing
    """),
    ("remote_service", "coarse", """
        email_otp_mailbox_failed
    """),
    ("account_state", "identified", """
        sentinel_rs_remote_account_exists
    """),
    ("local_runtime", "identified", """
        email_resource_expiry_invalid email_resource_read_failed registration_completion_dispatch_failed
        sentinel_rs_result_invalid
    """),
    ("local_runtime", "coarse", """
        sentinel_rs_registration_failed
    """),
    ("diagnostics", "coarse", """
        email_otp_send_unconfirmed email_otp_send_unknown idempotency_conflict idempotency_result_expired
        inbound_code_ambiguous lease_expiry_invalid lease_mapping_ambiguous lease_original_mapping_required
        recipient_ambiguous recipient_evidence_missing registration_password_unconfirmed
    """),
)

COMPONENTS = ("sentinel_rs", "sentinel_assets", "sentinel_cache", "remail")

OPERATIONS = (
    "preauth", "email_submit", "password_create", "password_verify", "password_submit", "otp_send",
    "otp_validate", "profile_submit", "callback", "session", "auth_session", "mailbox_wait",
    "twofa_enroll", "twofa_activate", "registration_completion_dispatch", "registration_core_save",
    "registration_email_acquire", "registration_route_close", "sentinel_maintenance_preflight",
    "registration_resume_dispatch",
    "sentinel_resource_download", "sentinel_resource_validate", "sentinel_cache_read",
    "sentinel_cache_write", "sentinel_resource_check",
)

REASON_DEFINITIONS = (
    ("cf_proxy_new_ip_unverified", "transport", "换线出口未核验", "identified", "CF 换线未获得可核验的新出口 IP", ()),
    ("registration_resume_source_missing", "configuration", "续跑来源缺失", "identified", "缺少可继续的原注册任务", ()),
    ("registration_resume_dispatch_failed", "local_runtime", "续跑入队异常", "identified", "继续注册任务入队时发生本地异常", ()),
    ("registration_resume_dispatch_rejected", "workflow", "续跑入队被拒", "coarse", "继续注册任务未被接受入队", ()),
    ("registration_resume_handoff_pending", "workflow", "已转交注册续跑", "identified", "已转交真实注册任务，结果以子任务为准", ()),
    ("python_module_missing", "configuration", "缺少运行依赖", "identified", "缺少 Python 依赖", ()),
    ("password_reset_required", "authentication", "远端要求重置密码", "identified", None, ()),
    ("otp_page_network_error", "transport", "验证码页面传输失败", "coarse", None, ()),
    ("account_create_rejected", "remote_service", "账号创建请求被拒", "identified", None, ()),
    ("remote_identity_existing", "account_state", "远端身份已存在", "identified", None, ()),
    ("registration_completion_incomplete", "workflow", "自动补密码未完成", "identified", None, ()),
    ("email_butler_claim_unconfirmed", "diagnostics", "邮箱领取待核验", "coarse", "Butler 邮箱领取结果待核验", ()),
    ("remail_get_timeout", "transport", "订单读取超时", "identified", "Remail 订单读取超时", ()),
    ("remail_post_timeout", "transport", "下单请求超时", "identified", "Remail 下单请求超时", ()),
    ("remail_get_network_error", "transport", "订单读取中断", "coarse", "Remail 订单读取传输失败", ()),
    ("remail_post_network_error", "transport", "下单传输失败", "coarse", "Remail 下单传输失败", ()),
    ("remail_order_read_blocked", "authentication", "订单读取被拒", "identified", "Remail 不允许读取原订单", ()),
    ("remail_order_rejected", "remote_service", "邮箱下单被拒", "identified", "Remail 下单请求被拒", ()),
    ("remail_post_invalid_json", "remote_service", "下单响应无效", "identified", "Remail 下单响应无效", ()),
    ("remail_post_rejected", "remote_service", "订单请求被拒", "identified", "Remail 拒绝下单", ()),
    ("remail_order_persist_conflict", "local_runtime", "订单保存冲突", "identified", "Remail 订单本地保存冲突", ()),
    ("remail_delivery_persist_conflict", "local_runtime", "取件回执冲突", "identified", "Remail 取件回执本地保存冲突", ()),
    ("remail_order_request_unknown", "diagnostics", "订单结果待核验", "coarse", "Remail 订单结果待核验", ()),
    ("remail_order_credentials_pending", "diagnostics", "订单取件待确认", "coarse", "Remail 订单取件回执未齐", ()),
    ("remail_post_http_unknown", "diagnostics", "下单响应待核验", "coarse", "Remail 下单响应未确认订单结果", ()),
    ("maintenance_cache_changed", "configuration", "维护缓存配置已变化", "identified", None, ()),
    ("cache_lock_unsupported", "configuration", "缓存锁不可用", "identified", "Sentinel 缓存锁依赖不可用", ()),
    ("cache_lock_timeout", "resource", "缓存锁等待超时", "identified", "等待 Sentinel 缓存锁超时", ()),
    ("maintenance_cache_busy", "resource", "维护缓存占用", "identified", "Sentinel 维护缓存正在使用", ()),
    ("runtime_execution_paused", "control", "运行执行已暂停", "identified", None, ()),
    ("invalid_resource_url", "configuration", "资源地址无效", "identified", "Sentinel 资源地址无效", ()),
    ("download_timeout", "transport", "资源下载超时", "identified", "Sentinel 资源下载超时", ()),
    ("unexpected_transport_redirect", "remote_service", "资源跳转异常", "identified", "Sentinel 返回未预期的传输跳转", ()),
    ("too_many_redirects", "remote_service", "资源跳转过多", "identified", "Sentinel 跳转次数超限", ()),
    ("invalid_redirect", "remote_service", "跳转目标无效", "identified", "Sentinel 跳转目标无效", ()),
    ("unexpected_http_status", "remote_service", "资源HTTP异常", "identified", "Sentinel 返回未预期的 HTTP 状态", ()),
    ("invalid_content_type", "remote_service", "资源类型无效", "identified", "Sentinel 资源内容类型无效", ()),
    ("unsupported_content_encoding", "remote_service", "资源编码不支持", "identified", "Sentinel 资源压缩编码不受支持", ()),
    ("invalid_content_length", "remote_service", "资源长度头无效", "identified", "Sentinel 资源长度头无效", ()),
    ("response_too_large", "remote_service", "资源超过限制", "identified", "Sentinel 资源超过大小限制", ()),
    ("content_length_mismatch", "remote_service", "资源长度不符", "identified", "Sentinel 资源长度不匹配", ()),
    ("empty_script", "remote_service", "脚本内容为空", "identified", "Sentinel 脚本内容为空", ()),
    ("invalid_script_encoding", "remote_service", "脚本编码无效", "identified", "Sentinel 脚本字符编码无效", ()),
    ("invalid_script_content", "remote_service", "脚本内容无效", "identified", "Sentinel 脚本内容无效", ()),
    ("ambiguous_loader", "remote_service", "加载器资源歧义", "identified", "Sentinel 加载器有多个资源候选", ()),
    ("sdk_url_not_found", "remote_service", "SDK地址缺失", "identified", "Sentinel 加载器未提供 SDK 地址", ()),
    ("sdk_marker_missing", "remote_service", "SDK标记缺失", "identified", "Sentinel 脚本缺少 SDK 标记", ()),
    ("corrupt_cache", "local_runtime", "缓存校验失败", "identified", "Sentinel 缓存完整性校验失败", ()),
    ("cache_io_failed", "local_runtime", "缓存读写失败", "identified", "Sentinel 缓存读写失败", ()),
    ("worker_start_failed", "local_runtime", "维护执行未启动", "identified", "Sentinel 维护执行未启动", ()),
    ("fetch_or_cache_failed", "diagnostics", "下载或缓存失败", "coarse", "Sentinel 下载或缓存失败，细因待确认", ()),
    ("check_failed", "diagnostics", "检查细因缺失", "missing", "Sentinel 检查失败，细因未记录", ()),
    ("maintenance_cancelled", "control", "维护已取消", "identified", "Sentinel 维护已取消", ()),
)

REASON_ALIASES = {"remote_existing": "remote_identity_existing"}
PROVIDER_ALIASES = {}
