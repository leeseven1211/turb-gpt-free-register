"""提链、支付和销售的静态诊断目录。"""

# 按旧细因的实际含义登记，沿用旧短语和展示编号。
LEGACY_GROUPS = (
    ("configuration", "identified", """
        sales_browser_unsupported sales_executor_disabled sales_invalid_base_url sales_invalid_env_reference sales_invalid_sync_interval
        sales_platform_unsupported shop_auth_missing shop_url_invalid source_auth_missing source_kind_invalid
        source_local_identity_invalid source_url_invalid
    """),
    ("authentication", "identified", """
        extract_checkout_token_revoked extract_token_revoked shop_auth_invalid source_auth_invalid
        shop_executor_mismatch shop_identity_mismatch sales_browser_permission_denied
        sales_browser_token_missing sales_browser_multiple_accounts
    """),
    ("resource", "identified", """
        product_not_found sales_product_not_found sales_product_unavailable sales_shop_not_found
        sales_source_disabled sales_source_not_found shop_not_found source_account_not_found source_not_found
    """),
    ("transport", "identified", """
        extract_certificate_error extract_connection_failed extract_provider_connection_error
        extract_provider_dns_error extract_request_timeout extract_tls_error shop_timeout source_timeout
    """),
    ("transport", "coarse", """
        extract_create_transport_error extract_provider_request_error shop_network_error source_network_error
    """),
    ("account_state", "identified", """
        extract_country_mismatch extract_nonzero_amount extract_promotion_not_applied
        historical_listing_invalid_status sales_shop_archived sold_listing_immutable sold_status_immutable
        sales_item_released sales_release_sold sales_readd_requires_reconciliation
    """),
    ("remote_service", "identified", """
        extract_cdk_invalid extract_checkout_risk_blocked extract_checkout_unusual_activity
        extract_create_invalid_json extract_order_not_found extract_payment_approval_blocked
        extract_payment_method_failed extract_upi_rejected shop_import_rejected shop_protocol_error
        shop_response_incomplete shop_response_invalid source_protocol_error source_response_incomplete
        source_response_invalid
    """),
    ("remote_service", "coarse", """
        extract_approval_query_failed extract_checkout_blocked extract_payment_blocked extract_payment_submit_failed
        extract_provider_failed extract_provider_response_error extract_provider_task_failed extract_sentinel_failed
        shop_http_error source_http_error
    """),
    ("diagnostics", "coarse", """
        extract_create_http_unknown extract_create_missing_job_id extract_provider_response_missing
        payment_provider_response_missing
    """),
    ("workflow", "identified", """
        external_inventory_conflict external_inventory_immutable historical_listing_already_bound
        invalid_listing_binding invalid_source_id invalid_status listing_binding_immutable
        listing_fingerprint_conflict listing_intent_active listing_intent_changed listing_intent_missing
        listing_inventory_conflict listing_inventory_unconfirmed listing_material_changed
        listing_material_email_mismatch listing_material_immutable listing_material_incomplete
        listing_material_unavailable listing_order_conflict listing_state_conflict listing_target_changed
        listing_target_immutable listing_target_unbound order_ref_conflict product_shop_mismatch
        sales_invalid_body sales_invalid_field sales_invalid_ids sales_invalid_price sales_invalid_query
        sales_invalid_request_key sales_invalid_sold_at sales_invalid_source_id sales_invalid_status
        sales_request_conflict sales_task_action_invalid shop_config_busy shop_configuration_changed
        sales_release_busy sales_release_inventory_present
        shop_delete_busy source_archive_unconfirmed source_configuration_changed source_identity_immutable
        source_match_ambiguous source_match_not_found source_match_unavailable extract_order_no_progress
        extract_order_polling_timeout extract_order_query_failures sales_browser_tab_missing
    """),
    ("workflow", "coarse", "source_archive_failed sales_task_retry_failed"),
    ("local_runtime", "identified", """
        listing_decryption_failed listing_encryption_unavailable sales_scheduler_storage_failed sales_task_submission_failed
        sales_browser_unavailable sales_browser_timeout sales_browser_response_invalid
    """),
)

COMPONENTS = ("extract_link", "legacy", "lumen_flow", "huanguang", "anguang", "sales_shop", "sales_source")
OPERATIONS = (
    "extract_link_create", "extract_job_create", "extract_link_query", "extract_link_preflight", "extract_link_writeback",
    "extract_payment_submit", "extract_payment_query", "payment_material_select", "independent_payment_submit",
    "independent_payment_query", "independent_payment_order", "independent_payment_writeback", "payment_plus_verify", "payment_aftercare",
    "sales_preflight", "sales_shop_verify", "sales_product_query", "sales_orders_query", "sales_inventory_import",
    "sales_inventory_readback", "sales_history_read", "sales_history_save", "sales_listing_save", "sales_source_read",
    "sales_source_archive",
)

_XXSYUN_OPERATIONS = ("payment", "payment_material_select", "independent_payment_submit", "independent_payment_query", "independent_payment_order",
                       "independent_payment_writeback", "extract_payment_query", "extract_payment_submit")
_XXSYUN_REASONS = (
    ("MATERIAL_UNSUPPORTED", "workflow", "支付材料不受支持", "identified"),
    ("MATERIAL_MISSING", "workflow", "缺少支付材料", "identified"),
    ("INVALID_AT", "authentication", "支付账号令牌无效", "identified"),
    ("LINK_EXPIRED", "account_state", "支付链接已过期", "identified"),
    ("LINK_INVALID", "account_state", "支付链接无效", "identified"),
    ("RATE_LIMITED", "remote_service", "支付请求受限流", "identified"),
    ("REQUEST_TIMEOUT", "transport", "支付请求超时", "identified"),
    ("TRANSPORT_ERROR", "transport", "支付网络失败", "coarse"),
    ("UNAUTHENTICATED", "authentication", "支付服务未授权", "identified"),
    ("CONFIG_INVALID", "configuration", "支付配置无效", "identified"),
    ("API_KEY_MISSING", "configuration", "缺少支付密钥", "identified"),
    ("REQUEST_INVALID", "workflow", "支付参数无效", "identified"),
    ("INVALID_RESPONSE", "remote_service", "支付响应无效", "identified"),
    ("INCOMPLETE_RECEIPT", "diagnostics", "支付回执不完整", "identified"),
    ("UPSTREAM_HTTP_ERROR", "remote_service", "支付接口异常", "coarse"),
    ("UPSTREAM_BUSINESS_ERROR", "remote_service", "平台拒绝支付", "coarse"),
    ("EMPLOYER_PENDING", "account_state", "平台账号未就绪", "identified"),
    ("PASSWORD_CHANGE_REQUIRED", "account_state", "支付要求先改密", "identified"),
    ("INSUFFICIENT_QUOTA", "resource", "支付额度不足", "identified"),
    ("EMPLOYER_SUBMISSION_COOLDOWN", "control", "平台提交冷却中", "identified"),
    ("ACCOUNT_MISMATCH", "account_state", "链接与账号不符", "identified"),
    ("ACCOUNT_MATCH_UNVERIFIED", "diagnostics", "链接账号待核实", "identified"),
    ("ICLOUD_EMAIL_BLOCKED", "remote_service", "支付平台限制邮箱", "identified"),
    ("NON_ZERO_TRIAL", "account_state", "试用金额不为零", "identified"),
    ("BLOCKED_EXTERNAL", "remote_service", "付款校验受阻", "coarse"),
    ("IDEMPOTENCY_CONFLICT", "workflow", "支付幂等键冲突", "identified"),
    ("ORDER_CANCEL_RESTRICTED", "control", "订单无法取消", "identified"),
    ("LOCAL_PAYMENT_IDENTITY_CONFLICT", "local_runtime", "本地支付身份冲突", "identified"),
    ("LOCAL_CANCELLED_BEFORE_SUBMIT", "control", "支付提交前已取消", "identified"),
    ("SUBMISSION_UNKNOWN", "diagnostics", "支付提交待确认", "coarse"),
    ("order_failed", "remote_service", "支付订单失败", "coarse"),
    ("order_expired", "account_state", "支付订单已超时", "identified"),
    ("order_cancelled", "control", "支付订单已取消", "identified"),
    ("order_rejected", "remote_service", "支付订单被拒", "coarse"),
)
_PROVIDER_OPERATIONS = ("extract_link", "extract_link_create", "extract_job_create", "extract_link_query",
                        "extract_payment_submit", "extract_payment_query")
_ANGUANG_REASONS = (
    ("invalid_token", "authentication", "提链令牌无效", "identified"),
    ("expired_token", "authentication", "提链令牌已过期", "identified"),
    ("failure_cooldown", "control", "账号处于失败冷却", "identified"),
    ("account_daily_limit", "control", "提链次数已达上限", "identified"),
    ("token_has_active_task", "account_state", "账号已有提链任务", "identified"),
    ("duplicate_task", "workflow", "平台跳过重复任务", "identified"),
    ("insufficient_balance", "resource", "平台可用积分不足", "identified"),
    ("service_unavailable", "remote_service", "提链平台不可用", "identified"),
    ("service_maintenance", "remote_service", "提链平台维护中", "identified"),
    ("plan_unavailable", "remote_service", "平台未提供套餐", "identified"),
    ("invalid_options", "workflow", "提链参数无效", "identified"),
    ("failed", "remote_service", "暗光付款失败", "coarse"),
    ("expired", "account_state", "暗光支付已超时", "identified"),
    ("cancelled", "control", "暗光支付已取消", "identified"),
    ("rejected", "remote_service", "暗光支付被拒", "coarse"),
)
_LUMEN_REASONS = (
    ("INVALID_SESSION", "authentication", "结账会话无效", "identified"),
    ("UNSUPPORTED_CHECKOUT", "workflow", "结账流程不受支持", "identified"),
    ("PROXY_REQUIRED", "resource", "结账需要代理出口", "identified"),
    ("PROXY_EGRESS_UNAVAILABLE", "resource", "结账代理不可用", "identified"),
    ("PROXY_EGRESS_CHANGED", "transport", "结账代理出口改变", "identified"),
    ("PAYMENT_METHOD_UNAVAILABLE", "remote_service", "支付方式不可用", "identified"),
    ("PROMOTION_NOT_ELIGIBLE", "account_state", "账号不符合优惠", "identified"),
    ("PROMOTION_NOT_APPLIED", "account_state", "结账优惠未应用", "identified"),
    ("AMOUNT_POLICY_REJECTED", "workflow", "超出结账金额限制", "identified"),
    ("PAYMENT_METHOD_CREATION_FAILED", "remote_service", "支付方式创建失败", "identified"),
    ("SETUP_INTENT_FAILED", "remote_service", "支付方式设置失败", "identified"),
    ("CONFIRM_FAILED", "remote_service", "支付确认失败", "identified"),
    ("APPROVAL_BLOCKED", "remote_service", "支付审批受阻", "identified"),
    ("PAYMENT_ARTIFACT_MISSING", "workflow", "缺少可用支付材料", "identified"),
    ("PROVIDER_REJECTED", "remote_service", "上游拒绝操作", "coarse"),
    ("CHECKOUT_RISK_BLOCKED", "remote_service", "结账被风控拦截", "identified"),
    ("REQUEST_REJECTED", "remote_service", "上游拒绝结账请求", "coarse"),
    ("RATE_LIMITED", "remote_service", "结账请求受限流", "identified"),
    ("TRANSPORT_FAILURE", "transport", "上游请求传输失败", "coarse"),
    ("RETRY_EXHAUSTED", "workflow", "结账执行预算耗尽", "identified"),
    ("PROVIDER_ERROR", "remote_service", "结账平台异常", "coarse"),
    ("CANCELED", "control", "平台任务已取消", "identified"),
    ("TIMEOUT", "transport", "提链或结账超时", "coarse"),
    ("UNEXPECTED", "diagnostics", "平台未给出细因", "missing"),
    ("PAYMENT_FAILED", "remote_service", "结账付款失败", "coarse"),
    ("PAYMENT_UNCERTAIN", "diagnostics", "结账付款待确认", "coarse"),
    ("SUBMISSION_UNKNOWN", "diagnostics", "付款提交待确认", "coarse"),
    ("CHECKOUT_FAILED", "remote_service", "平台结账失败", "coarse"),
)
_HUANGUANG_REASONS = (
    ("FAILED_REFUNDED", "account_state", "扫码失败已退次", "identified"),
    ("REFUNDED", "account_state", "平台扫码已退款", "identified"),
    ("REJECTED", "remote_service", "幻光请求被拒", "coarse"),
    ("invalid_child_id", "workflow", "续单任务标识无效", "identified"),
    ("invalid_chain", "workflow", "原单续接链无效", "identified"),
    ("cycle", "workflow", "原单续接链循环", "identified"),
    ("chain_limit", "workflow", "原单续接链达上限", "identified"),
)
_LEGACY_PAYMENT_REASONS = (
    ("FAILED", "remote_service", "平台付款订单失败", "coarse"),
    ("FAILED_REFUNDED", "account_state", "付款失败已退次", "identified"),
    ("CANCELLED", "control", "付款订单已取消", "identified"),
    ("EXPIRED", "account_state", "付款订单已超时", "identified"),
    ("NEED_REUPLOAD", "workflow", "付款需重交材料", "identified"),
)

_PROVIDER_TABLES = (
    ("xxsyun", "xxsyun_payment", _XXSYUN_REASONS, _XXSYUN_OPERATIONS),
    ("anguang", "anguang_extract", _ANGUANG_REASONS, _PROVIDER_OPERATIONS),
    ("lumen_flow", "lumen_flow_extract", _LUMEN_REASONS, _PROVIDER_OPERATIONS),
    ("huanguang", "huanguang_extract", _HUANGUANG_REASONS, _PROVIDER_OPERATIONS),
    ("legacy", "legacy_extract_payment", _LEGACY_PAYMENT_REASONS, ("extract_payment_query",)),
)
REASON_DEFINITIONS = (
    ("extract_status_query_rejected", "remote_service", "提链状态查询被拒", "coarse", None, ("extract_link_query",)),
    ("extract_provider_http_error", "remote_service", "提链接口异常", "coarse", None, _PROVIDER_OPERATIONS),
    ("extract_provider_disabled", "configuration", "提链平台未启用", "identified", None, ("extract_link_preflight",)),
    ("extract_preflight_failed", "workflow", "提链预检未完成", "coarse", None, ("extract_link_preflight",)),
    ("quota_unavailable", "resource", "平台额度查询不可用", "coarse", None, ("extract_link_preflight",)),
    ("quota_extraction_disabled", "configuration", "提链额度不可用", "identified", None, ("extract_link_preflight",)),
    ("quota_payment_disabled", "configuration", "支付额度不可用", "identified", None, ("extract_link_preflight",)),
    ("quota_extraction_exhausted", "resource", "提链额度已用完", "identified", None, ("extract_link_preflight",)),
    ("quota_payment_exhausted", "resource", "支付额度已用完", "identified", None, ("extract_link_preflight",)),
    ("quota_local_reserved", "resource", "额度已由本机任务预留", "identified", None, ("extract_link_preflight",)),
    ("extract_create_rejected", "remote_service", "提链创建请求被拒", "coarse", None, _PROVIDER_OPERATIONS),
    ("extract_create_response_unknown", "diagnostics", "提链创建回执待核验", "coarse", None, _PROVIDER_OPERATIONS),
    ("extract_account_missing", "account_state", "提链账号不存在", "identified", None, ("extract_link_preflight",)),
    ("extract_promotion_ineligible", "account_state", "账号不符合提链资格", "identified", None, ("extract_link_preflight",)),
    ("extract_order_reference_missing", "workflow", "没有可同步的原单", "identified", None, ("extract_link_query",)),
    ("extract_plus_check_failed", "workflow", "套餐核验未完成", "coarse", None, ("payment_plus_verify",)),
    ("extract_aftercare_failed", "workflow", "支付后查活未完成", "coarse", None, ("payment_aftercare",)),
    ("extract_plus_unconfirmed", "diagnostics", "套餐到账待确认", "coarse", None, ("payment_plus_verify",)),
    ("step_resource_release_unconfirmed", "diagnostics", "步骤资源释放待确认", "coarse", None, ()),
    ("extract_legacy_quota_exhausted", "resource", "提链平台额度不足", "coarse", None, _PROVIDER_OPERATIONS),
    ("extract_legacy_task_in_progress", "account_state", "平台已有活跃任务", "coarse", None, _PROVIDER_OPERATIONS),
    ("extract_legacy_material_missing", "workflow", "缺少平台支付材料", "identified", None, _PROVIDER_OPERATIONS),
    ("extract_legacy_promotion_unavailable", "account_state", "提链优惠不可用", "coarse", None, _PROVIDER_OPERATIONS),
) + tuple(
    (f"{prefix}_{code.lower()}", category, label, specificity, None, operations)
    for _, prefix, entries, operations in _PROVIDER_TABLES
    for code, category, label, specificity in entries
)
REASON_ALIASES = {}
PROVIDER_ALIASES = {
    (provider, code): f"{prefix}_{code.lower()}"
    for provider, prefix, entries, _ in _PROVIDER_TABLES
    for code, *_ in entries
}
PROVIDER_ALIASES.update({
    ("anguang", "account_failure_cooldown"): "anguang_extract_failure_cooldown",
    ("legacy", "checkout_activity_blocked"): "extract_checkout_unusual_activity",
    ("legacy", "payment_confirmation_blocked"): "extract_payment_blocked",
    ("legacy", "payment_submission_failed"): "extract_payment_submit_failed",
    ("legacy", "task_in_progress"): "extract_legacy_task_in_progress",
    ("legacy", "quota_exhausted"): "extract_legacy_quota_exhausted",
    ("legacy", "token_invalid"): "token_expired_or_rejected",
    ("legacy", "promotion_unavailable"): "extract_legacy_promotion_unavailable",
    ("legacy", "unsupported"): "workflow.unsupported",
    ("legacy", "upstream_timeout"): "extract_request_timeout",
    ("legacy", "upstream_network"): "extract_provider_request_error",
    ("legacy", "remote_task_failed"): "extract_provider_task_failed",
    ("legacy", "missing_payment_material"): "extract_legacy_material_missing",
    ("xxsyun", "failed"): "xxsyun_payment_order_failed",
    ("xxsyun", "expired"): "xxsyun_payment_order_expired",
    ("xxsyun", "cancelled"): "xxsyun_payment_order_cancelled",
    ("xxsyun", "rejected"): "xxsyun_payment_order_rejected",
})
