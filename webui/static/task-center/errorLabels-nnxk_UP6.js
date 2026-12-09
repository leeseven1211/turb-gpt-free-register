var e = {
	version: 1,
	maxLength: 10,
	lookupFields: [
		"cause_display_code",
		"cause_code",
		"code",
		"error_code",
		"display_code"
	],
	codeLabels: {
		"account.deactivated": "账号已停用",
		"account.email_already_used": "邮箱已被使用",
		"account.email_matches_current": "邮箱未变化",
		"account.target_unavailable": "目标不可用",
		browser_unavailable_on_deployment: "浏览器未配置",
		"configuration.invalid": "配置无效",
		"configuration.missing": "配置缺失",
		"external.c2a.auth": "集成鉴权失败",
		"external.c2a.configuration": "集成配置无效",
		"external.c2a.confirmation": "集成回执未确认",
		"external.c2a.contract": "集成回执异常",
		"external.c2a.credential": "集成凭据异常",
		"external.c2a.http": "集成接口异常",
		"external.c2a.identity": "集成身份不符",
		"external.c2a.local_execution": "本地执行异常",
		"external.c2a.local_policy": "本地策略限制",
		"external.c2a.local_writeback": "本地写回未完成",
		"external.c2a.remote_rejected": "集成请求被拒",
		"external.c2a.safety": "远端策略待核验",
		"external.c2a.transport": "集成网络异常",
		"external.c2a.workflow": "平台授权需要交互",
		"external.email": "邮箱服务异常",
		"external.email.account_missing": "邮箱账号不存在",
		"external.email.email_butler_prepare": "邮箱准备失败",
		"external.email.service_unavailable": "邮箱服务不可用",
		"external.extract_link.rejected": "提链请求被拒",
		"external.network": "网络服务异常",
		"external.network.mfa_transport": "双重验证网络异常",
		"external.network.registration_timeout": "注册认证超时",
		"external.openai": "上游服务异常",
		"external.openai.account_creation_rejected": "账号创建被拒",
		"external.openai.auth_reauth_required": "需要重新登录",
		"external.openai.auth_route_rejected": "授权路由被拒",
		"external.openai.credential_expired": "授权已失效",
		"external.openai.email_change_account_too_new": "账号注册时间不足",
		"external.openai.email_change_failed": "邮箱换绑失败",
		"external.openai.email_change_forbidden": "当前会话禁止换绑",
		"external.openai.email_change_incomplete": "邮箱换绑未完成",
		"external.openai.email_change_recent_login": "换绑认证失败",
		"external.openai.email_change_rejected": "邮箱换绑被拒",
		"external.openai.email_domain_rejected": "邮箱域名被拒",
		"external.openai.plan_forbidden": "套餐请求被拒",
		"external.openai.registration_rejected": "注册请求被拒",
		"external.proxy": "代理获取失败",
		"external.roxy": "浏览器服务异常",
		"external.roxy_capacity": "浏览器额度不足",
		"external.sub2api.auth": "集成鉴权失败",
		"external.sub2api.configuration": "集成配置无效",
		"external.sub2api.confirmation": "集成回执未确认",
		"external.sub2api.contract": "集成回执异常",
		"external.sub2api.credential": "集成凭据异常",
		"external.sub2api.http": "集成接口异常",
		"external.sub2api.identity": "集成身份不符",
		"external.sub2api.local_execution": "本地执行异常",
		"external.sub2api.local_policy": "本地策略限制",
		"external.sub2api.local_writeback": "本地写回未完成",
		"external.sub2api.remote_rejected": "集成请求被拒",
		"external.sub2api.safety": "远端策略待核验",
		"external.sub2api.transport": "集成网络异常",
		"internal.browser": "浏览器自动化异常",
		"internal.code": "本地代码错误",
		"internal.request_prepare": "请求准备失败",
		"internal.storage": "数据存储异常",
		"service.interrupted": "服务重启中断",
		"task.pending": "等待执行",
		"unknown.unclassified": "诊断证据不足",
		"user.interrupted": "任务已取消",
		"workflow.page_state": "页面未推进",
		"workflow.password_entry_not_hydrated": "密码页未加载",
		"workflow.password_entry_not_offered": "密码入口缺失",
		"workflow.password_entry_recovery_exhausted": "密码页恢复失败",
		"workflow.password_settings_entry_unavailable": "密码设置入口缺失",
		"workflow.retry_blocked": "原邮箱无法重试",
		"workflow.unsupported": "功能不支持",
		"workflow.verification": "验证流程失败"
	},
	causeCodeLabels: /* @__PURE__ */ JSON.parse("{\"access_token_expired\":\"返回凭据已过期\",\"access_token_missing\":\"账号凭据缺失\",\"account_action_http_rejected\":\"账号请求被拒\",\"account_action_rate_limited\":\"账号请求受限流\",\"account_action_request_unknown\":\"账号请求待确认\",\"account_action_route_exhausted\":\"账号换线次数耗尽\",\"account_action_route_unavailable\":\"账号线路不可用\",\"account_busy\":\"账号正被占用\",\"account_create_invalid_state\":\"账号创建会话失效\",\"account_create_registration_disallowed\":\"注册被上游禁止\",\"account_create_user_already_exists\":\"账号已存在会话未完成\",\"account_profile_required\":\"账号资料待补全\",\"account_reference_mismatch\":\"本地账号邮箱不符\",\"account_setup_local_commit_failed\":\"账号配置写回未完成\",\"account_setup_step_not_completed\":\"账号配置尚未完成\",\"account_setup_step_not_executed\":\"账号配置尚未执行\",\"active_lease_limit\":\"邮箱租约已达上限\",\"adapter_operation_unmapped\":\"任务操作未登记\",\"adapter_status_unmapped\":\"任务状态未登记\",\"allocation_busy\":\"邮箱分配繁忙\",\"api_version_retired\":\"邮箱接口已退役\",\"at_refresh_failed\":\"自动刷新凭据失败\",\"at_refresh_network_budget_exhausted\":\"刷新网络恢复超时\",\"auth_challenge_loop\":\"认证挑战重复\",\"auth_cloudflare_challenge\":\"认证挑战受阻\",\"auth_context_ambiguous\":\"认证上下文冲突\",\"auth_context_missing\":\"登录上下文缺失\",\"auth_navigation_failed\":\"认证页面请求未完成\",\"auth_operation_timeout\":\"认证页面操作超时\",\"auth_page_unknown\":\"认证页面未识别\",\"auth_redirect_invalid\":\"认证跳转目标无效\",\"auth_redirect_limit\":\"认证跳转超限\",\"auth_route_rejected\":\"授权路由被拒\",\"batch_capacity\":\"等待批次空位\",\"batch_paused\":\"批次已暂停\",\"browser_auth_navigation_failed\":\"认证页面导航失败\",\"browser_http2_ping_failed\":\"浏览器连接保活失败\",\"browser_stage_timeout\":\"浏览器阶段超时\",\"butler_availability_response_invalid\":\"库存回执无效\",\"butler_client_response_invalid\":\"邮箱客户端回执无效\",\"butler_code_response_invalid\":\"验证码回执无效\",\"butler_configuration_invalid\":\"邮箱连接配置无效\",\"butler_credentials_missing\":\"邮箱连接凭据缺失\",\"butler_endpoint_redirect\":\"邮箱接口发生跳转\",\"butler_lease_id_invalid\":\"邮箱租约编号无效\",\"butler_lease_identity_mismatch\":\"返回租约身份不符\",\"butler_lease_response_invalid\":\"邮箱租约回执无效\",\"butler_pagination_invalid\":\"邮箱分页回执无效\",\"butler_release_response_invalid\":\"退租回执无效\",\"butler_request_invalid\":\"邮箱请求参数无效\",\"butler_response_invalid\":\"邮箱响应格式无效\",\"butler_response_not_json\":\"邮箱响应解析失败\",\"butler_since_invalid\":\"验证码时间边界无效\",\"butler_transport_connection\":\"邮箱服务连接失败\",\"butler_transport_failed\":\"邮箱网络传输失败\",\"butler_transport_timeout\":\"邮箱服务请求超时\",\"butler_wait_invalid\":\"取码等待参数无效\",\"c2a_account_ambiguous\":\"远端同邮箱账号不唯一\",\"c2a_account_deactivated\":\"关联账号已停用\",\"c2a_account_identity_invalid\":\"账号邮箱身份无效\",\"c2a_account_missing\":\"远端同邮箱账号缺失\",\"c2a_auth_rejected\":\"凭据导入鉴权失败\",\"c2a_authenticate_failed\":\"登录会话复用失败\",\"c2a_platform_session_unavailable\":\"平台授权会话不可用\",\"c2a_credentials_unconfirmed\":\"凭据读回未确认\",\"c2a_platform_identity_invalid\":\"授权目标邮箱无效\",\"c2a_platform_session_invalid\":\"授权会话设备缺失\",\"c2a_platform_timeout\":\"平台授权请求超时\",\"c2a_platform_connection_failed\":\"平台授权连接失败\",\"c2a_platform_request_failed\":\"平台授权请求失败\",\"c2a_platform_response_invalid\":\"平台授权响应无效\",\"c2a_platform_unauthorized\":\"平台授权认证失效\",\"c2a_platform_cloudflare_challenge\":\"平台授权遇到挑战\",\"c2a_platform_forbidden\":\"平台授权请求被禁止\",\"c2a_platform_rate_limited\":\"平台授权受限流\",\"c2a_platform_service_unavailable\":\"平台授权服务不可用\",\"c2a_platform_http_rejected\":\"平台授权请求被拒\",\"c2a_platform_redirect_rejected\":\"平台授权跳转被拒\",\"c2a_platform_state_mismatch\":\"平台授权状态不符\",\"c2a_platform_callback_invalid\":\"平台授权回调无效\",\"c2a_platform_login_required\":\"平台授权需要登录\",\"c2a_platform_consent_required\":\"平台授权需要同意\",\"c2a_platform_account_selection_required\":\"平台授权需要选账号\",\"c2a_platform_interaction_required\":\"平台授权需要交互\",\"c2a_platform_authorization_rejected\":\"平台授权被明确拒绝\",\"c2a_platform_credentials_invalid\":\"平台授权凭据无效\",\"c2a_platform_credentials_expired\":\"平台授权凭据已过期\",\"c2a_platform_access_token_missing\":\"平台授权缺少AT\",\"c2a_platform_refresh_token_missing\":\"平台授权缺少RT\",\"c2a_platform_client_mismatch\":\"平台授权客户端不符\",\"c2a_platform_identity_mismatch\":\"平台授权身份不符\",\"c2a_platform_nonce_mismatch\":\"平台授权随机值不符\",\"c2a_platform_redirect_limit\":\"平台授权跳转超限\",\"c2a_backend_changed\":\"凭据导入目标已变化\",\"c2a_client_error\":\"凭据导入客户端异常\",\"c2a_config_invalid\":\"凭据导入配置无效\",\"c2a_connection_failed\":\"凭据导入连接失败\",\"c2a_create_rejected\":\"远端账号新建被拒\",\"c2a_create_unconfirmed\":\"账号新建待确认\",\"c2a_http_error\":\"凭据导入接口异常\",\"c2a_local_access_token_missing\":\"本地同步凭据缺失\",\"c2a_local_account_id_invalid\":\"本地账号编号无效\",\"c2a_local_account_identity_invalid\":\"本地邮箱身份无效\",\"c2a_local_account_missing\":\"本地账号不存在\",\"c2a_local_at_expired\":\"本地凭据已过期\",\"c2a_local_at_identity_mismatch\":\"本地凭据身份不符\",\"c2a_local_at_missing\":\"本地导入凭据缺失\",\"c2a_local_at_unverified\":\"本地凭据未核验\",\"c2a_local_identity_changed\":\"本地账号邮箱已变化\",\"c2a_local_receipt_writeback_failed\":\"远端已更新写回失败\",\"c2a_manual_execution_failed\":\"凭据导入执行异常\",\"c2a_manual_queue_busy\":\"凭据导入任务已存在\",\"c2a_manual_queue_deferred\":\"凭据导入尚未入队\",\"c2a_manual_queue_failed\":\"凭据导入入队失败\",\"c2a_pagination_limit\":\"凭据导入分页超限\",\"c2a_rate_limited\":\"凭据导入请求受限流\",\"c2a_remote_account_id_invalid\":\"远端账号编号无效\",\"c2a_remote_account_disabled\":\"远端账号已禁用\",\"c2a_remote_account_identity_changed\":\"远端邮箱已变化\",\"c2a_remote_account_missing\":\"远端账号不存在\",\"c2a_remote_at_invalid\":\"远端凭据仍失效\",\"c2a_remote_auto_removal_enabled\":\"远端自动清理已开启\",\"c2a_remote_policy_unverified\":\"远端清理策略未确认\",\"c2a_repair_request_invalid\":\"修复请求标识缺失\",\"c2a_remote_token_conflict\":\"远端凭据归属冲突\",\"c2a_scan_queue_failed\":\"巡检任务入队失败\",\"c2a_scan_storage_unavailable\":\"巡检存储不可用\",\"c2a_status_unavailable\":\"巡检状态读取失败\",\"c2a_scan_response_invalid\":\"巡检响应无效\",\"c2a_remote_diagnostic_missing\":\"远端诊断缺失\",\"c2a_local_account_ambiguous\":\"本地账号匹配不唯一\",\"c2a_local_account_archived\":\"本地账号已归档\",\"c2a_remote_account_deactivated\":\"远端账号已停用\",\"c2a_remote_rate_limited\":\"远端账号限流中\",\"c2a_remote_quota_exhausted\":\"远端账号额度不足\",\"c2a_remote_temporarily_unavailable\":\"远端账号暂不可用\",\"c2a_refresh_selection_failed\":\"刷新名单准备失败\",\"c2a_refresh_batch_failed\":\"批量刷新受理失败\",\"c2a_refresh_result_missing\":\"刷新结果缺失\",\"c2a_refresh_token_unchanged\":\"新凭据未确认保存\",\"c2a_refresh_attempts_exhausted\":\"刷新失败已达上限\",\"c2a_upload_queue_failed\":\"回传任务入队失败\",\"c2a_upload_result_missing\":\"回传结果缺失\",\"c2a_upload_request_unknown\":\"上传回执未确认\",\"c2a_repair_cancelled\":\"修复已取消\",\"c2a_scan_in_progress\":\"巡检进行中\",\"c2a_repair_cooldown\":\"等待修复冷却\",\"c2a_scan_cycle_limit\":\"本轮调度已达上限\",\"c2a_sync_complete\":\"远端同步已完成\",\"c2a_remote_at_newer\":\"远端凭据已更新\",\"c2a_remote_access_token_missing\":\"远端凭据读取缺失\",\"c2a_remote_verification_pending\":\"远端核验进行中\",\"c2a_request_failed\":\"凭据导入网络失败\",\"c2a_response_invalid\":\"凭据导入响应无效\",\"c2a_server_error\":\"凭据导入服务不可用\",\"c2a_timeout\":\"凭据导入请求超时\",\"c2a_update_rejected\":\"凭据更新被拒\",\"c2a_update_unconfirmed\":\"凭据更新回执缺失\",\"cached_session_http_failed\":\"会话复用请求异常\",\"cached_session_invalid_response\":\"会话复用响应无效\",\"cached_session_network_failed\":\"会话复用网络失败\",\"cf_proxy_new_ip_unverified\":\"新出口地址未确认\",\"codex_consent_unverifiable\":\"授权确认页受阻\",\"codex_credential_confirmation_missing\":\"授权凭据确认缺失\",\"codex_phone_verification_disabled\":\"手机接码已关闭\",\"codex_workspace_missing\":\"授权工作区缺失\",\"codex_workspace_ambiguous\":\"授权工作区冲突\",\"codex_workspace_mismatch\":\"授权工作区不符\",\"codex_workspace_unconfirmed\":\"授权工作区待确认\",\"completion_confirmation_missing\":\"账号补全结果缺失\",\"concurrency_policy_invalid\":\"并发策略无效\",\"concurrency_policy_migration_required\":\"并发策略待迁移\",\"concurrency_policy_missing\":\"并发策略缺失\",\"config_revision_changed\":\"配置版本已变化\",\"country_attempts_exhausted\":\"国家查询次数耗尽\",\"country_deadline_exhausted\":\"国家查询期限已到\",\"detail_incomplete\":\"套餐诊断证据不足\",\"diagnostic_cause_unresolved\":\"失败原因未记录\",\"email_change_verify_prepare_failed\":\"新邮箱验证准备失败\",\"email_cutover_route_changed\":\"收件路由已变化\",\"email_cutover_target_invalid\":\"邮箱迁移目标无效\",\"email_derivation_address_collision\":\"子地址重复\",\"email_derivation_address_invalid\":\"母邮箱地址无效\",\"email_derivation_capacity_exhausted\":\"子地址额度不足\",\"email_derivation_identity_conflict\":\"子地址身份不符\",\"email_derivation_inventory_empty\":\"子地址库存不足\",\"email_derivation_parent_unavailable\":\"母邮箱不可用\",\"email_derivation_profile_unavailable\":\"子地址收件配置无效\",\"email_derivation_request_conflict\":\"子地址请求冲突\",\"email_derivation_source_disabled\":\"子地址来源未启用\",\"email_derivation_source_unsupported\":\"子地址来源不支持\",\"email_entry_not_ready\":\"邮箱入口未就绪\",\"email_otp_code_rejected\":\"邮箱验证码被拒\",\"email_otp_evidence_missing\":\"邮箱验证证据不足\",\"email_otp_failed\":\"邮箱验证未完成\",\"email_otp_invalid\":\"邮箱验证码无效\",\"email_otp_mailbox_failed\":\"验证码邮箱读取失败\",\"email_otp_no_mail\":\"验证码等待超时\",\"email_otp_send_failed\":\"验证码发送失败\",\"email_otp_send_no_response\":\"发码请求无响应\",\"email_otp_send_rejected\":\"验证码发送被拒\",\"email_otp_send_unconfirmed\":\"发码回执缺失\",\"email_otp_send_unknown\":\"发码响应记录缺失\",\"email_otp_timeout\":\"验证码等待超时\",\"email_otp_validate_failed\":\"邮箱验证码提交未完成\",\"email_otp_validate_invalid_response\":\"邮箱验证码响应无效\",\"email_resource_expired\":\"邮箱资源已过期\",\"email_resource_expiry_invalid\":\"邮箱有效期无效\",\"email_resource_read_failed\":\"邮箱取码不可用\",\"email_resource_invalid\":\"邮箱失效\",\"email_scan_connector_unsupported\":\"收件连接器不支持\",\"email_submit_unconfirmed\":\"邮箱提交未确认\",\"email_transition_timeout\":\"邮箱认证跳转超时\",\"email_verification_required\":\"仍需邮箱验证\",\"execution_active\":\"等待上次执行退出\",\"executor_capacity\":\"等待执行空位\",\"executor_submit_failed\":\"执行器未接收任务\",\"extract_approval_query_failed\":\"支付结果查询失败\",\"extract_cdk_invalid\":\"提链兑换码无效\",\"extract_certificate_error\":\"提链证书校验失败\",\"extract_checkout_blocked\":\"结账审批受阻\",\"extract_checkout_risk_blocked\":\"结账被风控拦截\",\"extract_checkout_token_revoked\":\"结账凭据已撤销\",\"extract_checkout_unusual_activity\":\"结账异常活动\",\"extract_connection_failed\":\"提链连接失败\",\"extract_country_mismatch\":\"账单国家不符\",\"extract_create_http_unknown\":\"提链接口异常\",\"extract_create_invalid_json\":\"提链响应解析失败\",\"extract_create_missing_job_id\":\"提链任务编号缺失\",\"extract_create_transport_error\":\"提链网络中断\",\"extract_nonzero_amount\":\"应付金额非零\",\"extract_order_no_progress\":\"提链原单无进展\",\"extract_order_not_found\":\"提链原单未找到\",\"extract_order_polling_timeout\":\"提链续查超时\",\"extract_order_query_failures\":\"提链原单查询失败\",\"extract_payment_approval_blocked\":\"支付审批受阻\",\"extract_payment_blocked\":\"支付确认受阻\",\"extract_payment_method_failed\":\"支付方式设置失败\",\"extract_payment_submit_failed\":\"支付提交失败\",\"extract_promotion_not_applied\":\"优惠未生效\",\"extract_provider_connection_error\":\"提链平台连接失败\",\"extract_provider_dns_error\":\"提链域名解析失败\",\"extract_provider_failed\":\"平台提链失败\",\"extract_provider_request_error\":\"提链请求异常\",\"extract_provider_response_error\":\"提链响应无效\",\"extract_provider_response_missing\":\"提链请求无响应\",\"extract_provider_task_failed\":\"平台任务失败\",\"extract_request_timeout\":\"提链请求超时\",\"extract_sentinel_failed\":\"安全校验异常\",\"extract_tls_error\":\"提链加密连接失败\",\"extract_token_revoked\":\"提链凭据已失效\",\"extract_upi_rejected\":\"支付确认被拒\",\"fairness_turn\":\"等待调度轮转\",\"global_capacity\":\"等待全局空位\",\"icloud_identity_not_found\":\"原邮箱身份不存在\",\"icloud_result_conflict\":\"邮箱上报结果冲突\",\"idempotency_conflict\":\"幂等请求冲突\",\"idempotency_key_invalid\":\"幂等键无效\",\"idempotency_key_required\":\"幂等键缺失\",\"idempotency_result_expired\":\"原幂等结果已过期\",\"identity_mismatch\":\"认证账号身份不符\",\"identity_unconfirmed\":\"认证账号身份未确认\",\"inbound_code_ambiguous\":\"验证码投递存在歧义\",\"inbound_code_timeout\":\"验证码等待超时\",\"inbound_request_failed\":\"入站取码请求失败\",\"inbound_storage_error\":\"入站邮件存储异常\",\"invalid_api_key\":\"邮箱密钥无效\",\"invalid_code_cursor\":\"验证码游标无效\",\"invalid_key\":\"邮箱密钥校验失败\",\"invalid_since\":\"验证码时间边界被拒\",\"inventory_exhausted\":\"邮箱库存不足\",\"lease_client_mismatch\":\"租约客户端不符\",\"lease_expired\":\"邮箱租约已到期\",\"lease_expiry_invalid\":\"租约到期时间无效\",\"lease_identity_mismatch\":\"邮箱租约身份不符\",\"lease_mapping_ambiguous\":\"邮箱租约归属不明\",\"lease_not_found\":\"原租约无法读取\",\"lease_original_mapping_required\":\"原租约映射缺失\",\"lease_released\":\"邮箱租约已退租\",\"lease_restore_required\":\"原邮箱租约待恢复\",\"lease_revoked\":\"邮箱租约已回收\",\"local_browser_submission_conflict\":\"浏览器提交上下文冲突\",\"local_config_schema_mismatch\":\"配置结构不匹配\",\"local_email_inventory_empty\":\"本地邮箱库存为空\",\"mailbox_mismatch\":\"验证码收件箱不符\",\"mfa_activation_unconfirmed\":\"双重验证激活未确认\",\"mfa_code_missing\":\"双重验证码缺失\",\"mfa_enrollment_page_error\":\"双重验证页面错误\",\"mfa_enrollment_step_changed\":\"双重验证步骤已变化\",\"mfa_enrollment_unsupported\":\"双重验证步骤不支持\",\"mfa_factor_missing\":\"双重验证方式缺失\",\"mfa_issue_challenge_failed\":\"双重验证发起失败\",\"mfa_issue_challenge_invalid_response\":\"双重验证挑战无效\",\"mfa_network_error\":\"双重验证网络失败\",\"mfa_otp_provider_not_cooperative\":\"验证码适配器不支持\",\"mfa_rejected\":\"双重验证被拒\",\"mfa_secret_invalid\":\"双重验证密钥无效\",\"mfa_secret_missing\":\"双重验证密钥缺失\",\"mfa_verify_failed\":\"双重验证未完成\",\"mfa_verify_invalid_response\":\"双重验证响应无效\",\"network_connection_failed\":\"套餐网络连接失败\",\"network_dns_failed\":\"套餐域名解析失败\",\"network_preflight_failed\":\"认证线路预检失败\",\"network_tls_failed\":\"套餐加密连接失败\",\"not_due\":\"等待计划时间\",\"oauth_callback_failed\":\"授权回调未完成\",\"oauth_callback_rejected\":\"授权回调被拒\",\"otp_before_challenge\":\"验证码早于挑战\",\"otp_format_invalid\":\"验证码格式无效\",\"otp_network_connection_closed\":\"验证码连接被关闭\",\"otp_network_connection_reset\":\"验证码连接被重置\",\"otp_network_failed_to_fetch\":\"验证码页面读取失败\",\"otp_network_http2_ping_failed\":\"验证码连接保活失败\",\"otp_network_name_not_resolved\":\"验证码域名解析失败\",\"otp_network_proxy_connection_failed\":\"验证码代理连接失败\",\"otp_network_tunnel_connection_failed\":\"验证码代理隧道失败\",\"password_change_required\":\"需要修改密码\",\"password_change_session_required\":\"需先刷新登录态\",\"password_reset_send_otp_failed\":\"重置发码失败\",\"password_reset_otp_rejected\":\"重置验证码被拒\",\"password_reset_otp_timeout\":\"重置验证码超时\",\"password_reset_rejected\":\"重置请求被拒\",\"password_reset_rate_limited\":\"重置被限流\",\"password_reset_cooldown\":\"重置冷却\",\"sensitive_action_cooldown\":\"重置冷却\",\"password_reset_unconfirmed\":\"重置未确认\",\"password_reset_checkpoint_failed\":\"密码检查点失败\",\"password_reset_request_unknown\":\"重置结果未知\",\"password_reset_execution_fence_missing\":\"改密执行租约缺失\",\"password_reset_failed\":\"改密执行失败\",\"password_reset_request_failed\":\"重置发码请求未完成\",\"password_entry_navigation_failed\":\"密码入口进入失败\",\"password_entry_navigation_timeout\":\"密码入口导航超时\",\"password_entry_not_offered\":\"认证入口缺失\",\"password_login_unavailable\":\"密码登录不可用\",\"password_missing\":\"本地密码缺失\",\"password_page_error\":\"密码登录页错误\",\"password_recovery_account_deactivated\":\"本地账号已停用\",\"password_recovery_account_identity_mismatch\":\"账号邮箱身份不符\",\"password_recovery_attempt_password_conflict\":\"原注册密码冲突\",\"password_recovery_candidate_generation_failed\":\"候选密码生成失败\",\"password_recovery_candidate_invalid\":\"候选密码无效\",\"password_recovery_candidate_login_context_invalid\":\"候选认证上下文不符\",\"password_recovery_candidate_login_fact_invalid\":\"候选认证事实不符\",\"password_recovery_candidate_login_receipt_invalid\":\"候选认证回执不足\",\"password_recovery_candidate_login_unconfirmed\":\"候选认证未确认\",\"password_recovery_cause_unregistered\":\"恢复原因未登记\",\"password_recovery_checkpoint_missing\":\"恢复检查点缺失\",\"password_recovery_confirmation_invalid\":\"恢复确认缺失\",\"password_recovery_credential_context_invalid\":\"恢复凭据无效\",\"password_recovery_credential_decryption_failed\":\"恢复凭据解密失败\",\"password_recovery_database_error\":\"恢复检查点存储失败\",\"password_recovery_encryption_key_invalid\":\"恢复密钥无效\",\"password_recovery_encryption_key_missing\":\"恢复密钥缺失\",\"password_recovery_identity_unconfirmed\":\"原邮箱身份未确认\",\"password_recovery_manual_operation_mismatch\":\"手动操作归属不符\",\"password_recovery_operation_execution_mismatch\":\"恢复执行身份不符\",\"password_recovery_operation_identity_mismatch\":\"恢复操作身份不符\",\"password_recovery_operation_inactive\":\"恢复操作未执行\",\"password_recovery_operation_lease_invalid\":\"恢复租约无效\",\"password_recovery_owner_active\":\"恢复检查点被占用\",\"password_recovery_owner_invalid\":\"恢复归属无效\",\"password_recovery_owner_missing\":\"恢复执行归属缺失\",\"password_recovery_password_add_context_invalid\":\"添加密码回执不符\",\"password_recovery_password_conflict\":\"密码版本冲突\",\"password_recovery_password_login_confirmation_mismatch\":\"原密码版本不符\",\"password_recovery_password_login_confirmation_not_prepared\":\"候选密码待确认\",\"password_recovery_password_login_confirmation_unverified\":\"密码验证证据不足\",\"password_recovery_recovery_intent_conflict\":\"密码恢复操作冲突\",\"password_recovery_recovery_intent_invalid\":\"恢复操作类型无效\",\"password_recovery_recovery_not_found\":\"恢复检查点不存在\",\"password_recovery_recovery_owner_mismatch\":\"检查点执行归属不符\",\"password_recovery_registration_attempt_conflict\":\"注册检查点冲突\",\"password_recovery_registration_execution_mismatch\":\"注册执行身份不符\",\"password_recovery_registration_identity_mismatch\":\"原注册身份不符\",\"password_recovery_registration_operation_mapping_mismatch\":\"注册任务映射不符\",\"password_recovery_reset_result_unknown\":\"密码重置结果未确认\",\"password_recovery_session_context_invalid\":\"恢复会话身份不符\",\"password_recovery_state_invalid\":\"恢复目标状态无效\",\"password_recovery_state_transition_invalid\":\"恢复状态不可推进\",\"password_recovery_unconfirmed\":\"候选密码未确认\",\"password_recovery_version_conflict\":\"恢复检查点版本冲突\",\"password_rejected\":\"账号密码被拒\",\"password_rejected_email_fallback_failed\":\"密码与邮箱登录失败\",\"password_result_unknown\":\"密码提交未确认\",\"password_sentinel_failed\":\"密码认证预检失败\",\"password_setup_access_token_missing\":\"补密码凭据缺失\",\"password_setup_already_set\":\"账号已有密码\",\"password_setup_auth_failed\":\"补密码认证未完成\",\"password_setup_csrf_missing\":\"补密码认证状态缺失\",\"password_setup_email_otp_failed\":\"补密码邮箱验证未完成\",\"password_setup_execution_fence_missing\":\"补密码执行租约缺失\",\"password_setup_http_rejected\":\"补密码请求被拒\",\"password_setup_input_invalid\":\"补密码输入无效\",\"password_setup_mfa_factor_missing\":\"补密码验证挑战缺失\",\"password_setup_mfa_rejected\":\"补密码双重验证被拒\",\"password_setup_mfa_secret_invalid\":\"补密码验证密钥无效\",\"password_setup_mfa_secret_missing\":\"补密码需双重验证\",\"password_setup_network_failed\":\"补密码网络失败\",\"password_setup_oauth_callback_failed\":\"补密码回调未完成\",\"password_setup_otp_context_changed\":\"补密码验证码会话变化\",\"password_setup_otp_context_invalid\":\"补密码验证码会话不符\",\"password_setup_otp_invalid\":\"补密码验证码无效\",\"password_setup_otp_rejected\":\"补密码验证码被拒\",\"password_setup_otp_send_unconfirmed\":\"补密码发码回执缺失\",\"password_setup_otp_unavailable\":\"补密码验证码未取得\",\"password_setup_page_not_ready\":\"密码设置页未就绪\",\"password_setup_page_unexpected\":\"补密码页面不符\",\"password_setup_password_rejected\":\"补密码原密码被拒\",\"password_setup_password_reset_required\":\"需要重置密码\",\"password_setup_previous_result_unknown\":\"上次密码回执缺失\",\"password_setup_protocol_network_error\":\"补密码登录网络失败\",\"password_setup_rate_limited\":\"补密码请求受限流\",\"password_setup_redirect_invalid\":\"补密码跳转无效\",\"password_setup_redirect_limit\":\"补密码跳转超限\",\"password_setup_request_unknown\":\"补密码结果未确认\",\"password_setup_response_invalid\":\"补密码响应无效\",\"password_setup_result_unconfirmed\":\"密码设置未确认\",\"password_setup_runtime_failed\":\"补密码执行异常\",\"password_setup_security_check\":\"补密码安全校验失败\",\"password_setup_sentinel_failed\":\"补密码预检失败\",\"password_setup_session_cooling_down\":\"补密码会话冷却中\",\"password_setup_session_expired\":\"补密码会话已失效\",\"password_setup_session_missing\":\"补密码会话缺失\",\"password_setup_unconfirmed\":\"补密码回执缺失\",\"password_setup_unsupported\":\"添加密码未完成\",\"password_setup_untrusted_redirect\":\"补密码跳转不可信\",\"password_verify_failed\":\"密码验证未完成\",\"password_verify_invalid_response\":\"密码验证响应无效\",\"passwordless_fallback_unavailable\":\"邮箱免密兜底不可用\",\"payment_provider_response_missing\":\"支付请求无响应\",\"permission_denied\":\"邮箱操作权限不足\",\"permit_owner_lost\":\"执行许可归属已变化\",\"plan_config_invalid\":\"套餐查询配置异常\",\"plan_country_mixed_failures\":\"多类套餐查询失败\",\"plan_country_queries_failed\":\"逐国套餐证据不足\",\"plan_http_error\":\"套餐接口异常\",\"plan_http_forbidden\":\"套餐请求被拒\",\"plan_http_rate_limited\":\"套餐请求受限流\",\"plan_http_server_error\":\"套餐服务端异常\",\"plan_result_confirmation_missing\":\"套餐结果确认缺失\",\"post_register_failure\":\"注册后流程失败\",\"profile_auth_error\":\"资料认证页面错误\",\"profile_completion_required\":\"账号资料待补全\",\"profile_session_read_failed\":\"资料后会话读取失败\",\"profile_session_unconfirmed\":\"资料后会话未确认\",\"protocol_auth_http_failed\":\"协议认证接口异常\",\"protocol_auth_rejected_before_password\":\"认证请求被拒\",\"protocol_auth_transport_failed\":\"协议认证传输失败\",\"protocol_failure_evidence_missing\":\"协议失败证据不足\",\"protocol_network_error\":\"协议认证网络失败\",\"protocol_post_otp_transport_failed\":\"验证码后认证网络失败\",\"protocol_preauth_transport_failed\":\"协议前置网络失败\",\"protocol_session_incomplete\":\"注册后登录态未取得\",\"protocol_unmapped_request_transport_failed\":\"未映射请求传输失败\",\"protocol_v2_unknown_error\":\"协议认证证据不足\",\"protocol_v3_unknown_error\":\"协议认证证据不足\",\"protocol_rust_unknown_error\":\"Rust 认证未确认\",\"provider_capacity\":\"等待平台空位\",\"provider_not_supported\":\"邮箱来源不支持\",\"provider_unavailable\":\"邮箱来源不可用\",\"proxy_connect_failed\":\"代理连接失败\",\"proxy_country_mismatch\":\"代理出口国家不符\",\"proxy_supply_exhausted\":\"查询国代理库存不足\",\"proxy_tunnel_failed\":\"代理隧道连接失败\",\"rate_limited\":\"邮箱请求受限流\",\"recipient_ambiguous\":\"验证码收件存在歧义\",\"recipient_contract_unsupported\":\"收件校验不支持\",\"recipient_evidence_missing\":\"验证码收件证据不足\",\"recipient_mismatch\":\"验证码收件地址不符\",\"refresh_cancelled\":\"凭据刷新已取消\",\"refresh_confirmation_missing\":\"凭据刷新确认缺失\",\"refresh_driver_exception\":\"凭据刷新执行异常\",\"refresh_local_commit_failed\":\"凭据刷新写回未完成\",\"refresh_result_invalid\":\"凭据刷新结果无效\",\"registration_auth_state_unrecognized\":\"注册页面未识别\",\"registration_checkpoint_failed\":\"注册检查点写入失败\",\"registration_completion_dispatch_failed\":\"补密码入队失败\",\"registration_completion_incomplete\":\"自动补密码未完成\",\"registration_identity_verification_required\":\"仍需身份验证\",\"registration_password_create_rejected\":\"注册密码创建被拒\",\"registration_password_entry_unavailable\":\"注册密码入口缺失\",\"registration_password_unconfirmed\":\"注册密码回执缺失\",\"registration_profile_submission_unresolved\":\"资料提交待确认\",\"registration_route_close_failed\":\"旧连接关闭失败\",\"registration_session_invalid_response\":\"注册会话无效\",\"remote_order_capacity\":\"等待远端订单名额\",\"remote_response_missing\":\"远端响应缺失\",\"request_unknown\":\"请求结果未确认\",\"resource_capacity\":\"等待资源空位\",\"response_invalid\":\"套餐响应格式无效\",\"response_missing\":\"套餐响应缺失\",\"roxy_authenticated_callback_failed\":\"登录后账号处理失败\",\"roxy_driver_attach_failed\":\"浏览器调试连接失败\",\"roxy_login_failed\":\"浏览器登录未完成\",\"roxy_login_page_not_ready\":\"浏览器登录页未就绪\",\"roxy_login_page_timeout\":\"浏览器登录页超时\",\"roxy_login_preflight_failed\":\"浏览器登录预检失败\",\"roxy_login_preflight_timeout\":\"浏览器登录预检超时\",\"roxy_navigation_failed\":\"浏览器登录页加载失败\",\"roxy_not_configured\":\"浏览器连接配置缺失\",\"roxy_password_prepare_timeout\":\"密码表单准备超时\",\"roxy_profile_open_failed\":\"浏览器环境启动失败\",\"roxy_proxy_tunnel_failed\":\"浏览器代理隧道失败\",\"roxy_session_fetch_failed\":\"浏览器会话读取失败\",\"scheduler_store_unavailable\":\"调度存储不可用\",\"selection_expired\":\"批量名单已过期\",\"service_not_allowed\":\"邮箱服务未授权\",\"service_not_authorized\":\"邮箱服务未授权\",\"service_not_found\":\"目标邮箱服务未配置\",\"service_unavailable\":\"邮箱暂停新租用\",\"sentinel_rs_binary_unavailable\":\"内核不可用\",\"sentinel_rs_email_source_unsupported\":\"邮箱来源不支持\",\"sentinel_rs_otp_timeout\":\"内核验证码超时\",\"sentinel_rs_remote_account_exists\":\"远端已有账号\",\"sentinel_rs_twofa_failed\":\"内核 2FA 失败\",\"sentinel_rs_registration_failed\":\"内核注册失败\",\"sentinel_rs_result_invalid\":\"内核结果无效\",\"auth_page_response_headers_invalid\":\"认证响应头异常\",\"session_fetch_failed\":\"登录会话读取失败\",\"session_identity_mismatch\":\"认证会话身份不符\",\"session_invalid_response\":\"登录会话响应无效\",\"setup_confirmation_missing\":\"账号配置回执缺失\",\"signal_scan_unsupported\":\"封号扫描不支持\",\"source_authentication_failed\":\"验证码来源认证失败\",\"source_untrusted\":\"验证码来源未确认\",\"sub2api_account_ambiguous\":\"远端账号不唯一\",\"sub2api_account_deactivated\":\"关联账号已停用\",\"sub2api_account_id_invalid\":\"远端账号编号无效\",\"sub2api_account_identity_mismatch\":\"远端账号身份不符\",\"sub2api_account_missing\":\"远端账号未找到\",\"sub2api_remote_deleted\":\"远端已删并解除关联\",\"sub2api_association_read_failed\":\"本地关联读取失败\",\"sub2api_auth_rejected\":\"凭据同步鉴权失败\",\"sub2api_backend_changed\":\"凭据同步目标已变化\",\"sub2api_client_error\":\"凭据同步客户端异常\",\"sub2api_config_invalid\":\"凭据同步配置无效\",\"sub2api_connection_failed\":\"凭据同步连接失败\",\"sub2api_credential_generation_changed\":\"本地凭据版本已变化\",\"sub2api_credential_identity_mismatch\":\"本地凭据身份不符\",\"sub2api_credential_identity_missing\":\"凭据身份缺失\",\"sub2api_credential_invalid\":\"本地凭据无效\",\"sub2api_credential_missing\":\"本地凭据不存在\",\"sub2api_credential_reauthorization_required\":\"凭据需重新授权\",\"sub2api_http_error\":\"凭据同步接口异常\",\"sub2api_import_result_invalid\":\"凭据导入回执无效\",\"sub2api_local_confirmation_conflict\":\"同步回执写回冲突\",\"sub2api_manual_execution_failed\":\"凭据上传执行异常\",\"sub2api_manual_local_writeback_failed\":\"上传本地写回未完成\",\"sub2api_oauth_incomplete\":\"账号授权未完成\",\"sub2api_operation_rejected\":\"凭据同步操作被拒\",\"sub2api_pagination_limit\":\"凭据同步分页超限\",\"sub2api_request_failed\":\"凭据同步网络失败\",\"sub2api_response_invalid\":\"凭据同步响应无效\",\"sub2api_sync_execution_error\":\"凭据补传执行异常\",\"sub2api_sync_failed\":\"凭据同步未完成\",\"sub2api_sync_unconfirmed\":\"凭据同步回执缺失\",\"sub2api_target_archived\":\"关联账号已归档\",\"sub2api_timeout\":\"凭据同步请求超时\",\"sub2api_upload_rejected\":\"凭据导入被拒\",\"timeout\":\"套餐查询超时\",\"token_expired_or_rejected\":\"凭据失效原因未确认\",\"token_http_401\":\"套餐凭据未通过验证\",\"token_local_expired\":\"本地凭据已过期\",\"token_missing\":\"套餐凭据缺失\",\"totp_rejected\":\"动态验证码被拒\",\"ttl_out_of_range\":\"邮箱租约时长越界\",\"twofa_setup_failed\":\"双重验证设置未完成\",\"type_capacity\":\"等待本类空位\",\"untrusted_auth_url\":\"认证地址不可信\",\"user_register_continue_url_missing\":\"后续验证地址缺失\",\"user_register_result_unknown\":\"账号创建结果未确认\",\"worker_interrupted\":\"执行进程中断\",\"workspace_ambiguous\":\"目标工作区不明确\",\"workspace_missing\":\"可用工作区缺失\",\"workspace_select_failed\":\"工作区选择未完成\",\"workspace_select_invalid_response\":\"工作区选择响应无效\",\"probe_not_ready\":\"等待探测完成\",\"probe_expired\":\"探测已过期\",\"probe_revision_conflict\":\"探测版本变化\",\"probe_identity_mismatch\":\"探测身份不符\",\"manager_permission_unconfirmed\":\"管理权限待核验\",\"team_already_bound\":\"工作区已绑定\",\"already_in_another_team\":\"已属其他Team\",\"already_member\":\"已是成员\",\"missing_auth_materials\":\"缺认证材料\",\"account_identity_changed\":\"账号身份变化\",\"team_limit_required\":\"缺人数上限\",\"selection_team_mismatch\":\"名单团队不符\",\"no_eligible_targets\":\"无可处理目标\",\"team_workspace_unavailable\":\"工作区不可见\",\"team_workspace_deactivated\":\"工作区已停用\",\"team_workspace_not_visible\":\"工作区未找到\",\"team_workspace_access_unconfirmed\":\"工作区访问待核验\",\"team_workspace_status_unknown\":\"工作区状态未知\",\"team_workspace_status_check_failed\":\"工作区核验异常\",\"team_permission_denied\":\"无管理权限\",\"team_invite_rate_limited\":\"邀请限流\",\"team_invite_rejected\":\"邀请被拒\",\"team_invite_receipt_missing\":\"邀请回执缺失\",\"team_invitation_expired\":\"邀请已过期\",\"team_invitation_revoked\":\"邀请已撤回\",\"team_workspace_mismatch\":\"工作区不符\",\"team_member_unconfirmed\":\"成员待核验\",\"team_save_failed\":\"结果保存失败\",\"team_execution_lost\":\"执行租约失效\",\"waiting_account\":\"等待账号空闲\",\"waiting_sync\":\"等待同步\",\"waiting_capacity\":\"等待名额\",\"team_join_endpoint_required\":\"请从团队加入\",\"selection_transaction_required\":\"名单事务缺失\",\"team_outbox_store_failed\":\"出站入队保存失败\",\"team_child_failed\":\"加入子任务失败\",\"team_execution_failed\":\"阶段程序异常\",\"team_accept_receipt_missing\":\"接受回执缺失\",\"team_account_busy\":\"等待账号空闲\",\"team_store_unavailable\":\"团队存储不可用\",\"team_auth_network_failed\":\"团队认证网络失败\",\"team_auth_required\":\"需要团队认证\",\"team_auth_token_revoked\":\"团队AT已撤销\",\"team_auth_response_invalid\":\"认证响应无效\",\"team_auth_context_invalid\":\"认证上下文无效\",\"team_remote_network_failed\":\"团队请求网络失败\",\"team_remote_http_failed\":\"团队接口异常\",\"team_remote_response_invalid\":\"团队响应无效\",\"team_invite_unsupported\":\"邀请暂不支持\",\"team_accept_unsupported\":\"接受暂不支持\",\"team_role_change_owner_required\":\"需要Owner权限\",\"team_role_change_member_missing\":\"成员已不存在\",\"team_role_change_members_incomplete\":\"成员名单不完整\",\"team_role_change_too_early\":\"角色30天限制\",\"team_role_change_rate_limited\":\"角色调整限流\",\"team_role_change_unconfirmed\":\"目标角色待核验\",\"team_role_change_last_owner\":\"最后一位Owner\",\"team_role_change_manager_demotion\":\"请先更换母号\",\"team_role_change_manager_changed\":\"管理母号已变化\",\"team_role_change_target_changed\":\"目标身份已变化\",\"team_role_change_member_ineligible\":\"成员条件不符\",\"team_role_change_receipt_missing\":\"角色回执缺失\",\"team_member_leave_target_changed\":\"退出目标已变化\",\"team_member_leave_manager\":\"请先更换母号\",\"team_member_leave_invitation_active\":\"未决邀请仍占用\",\"team_member_leave_manager_changed\":\"退出期间母号变化\",\"team_member_leave_newer_evidence\":\"已有更新成员证据\",\"team_member_leave_member_missing\":\"成员记录不存在\",\"team_member_leave_unlinked\":\"成员未关联账号\",\"team_member_leave_ineligible\":\"退出条件不符\",\"team_member_leave_unconfirmed\":\"退出结果待核验\",\"team_member_leave_receipt_missing\":\"退出回执缺失\",\"team_member_leave_last_owner\":\"最后一位Owner\",\"team_member_leave_rate_limited\":\"成员退出限流\",\"team_member_leave_rejected\":\"成员退出被拒\",\"team_member_leave_actor_unavailable\":\"退出账号不可用\",\"team_member_leave_in_progress\":\"成员退出进行中\",\"team_member_leave_join_pending\":\"仍有待处理加入\",\"team_member_leave_deactivated_owner\":\"Owner需恢复\",\"team_member_leave_active_workspace_required\":\"缺可用工作区上下文\",\"workspace_paid_seat_capacity_exhausted\":\"工作区席位不足\",\"workspace_join_request_pending\":\"加入待审批\",\"workspace_invite_seat_type_mismatch\":\"邀请席位不符\",\"autojoin_retry_pending\":\"等待加入重试\",\"external_inventory_conflict\":\"外部库存冲突\",\"external_inventory_immutable\":\"外部库存不可改\",\"historical_listing_invalid_status\":\"历史上架状态无效\",\"historical_listing_already_bound\":\"历史条目已有归属\",\"invalid_listing_binding\":\"上架绑定无效\",\"invalid_source_id\":\"来源编号无效\",\"invalid_status\":\"销售状态无效\",\"listing_decryption_failed\":\"交付材料解密失败\",\"listing_encryption_unavailable\":\"交付材料加密失败\",\"listing_fingerprint_conflict\":\"交付材料冲突\",\"listing_intent_changed\":\"上架意图已变化\",\"listing_intent_active\":\"上架意图待确认\",\"listing_intent_missing\":\"上架意图缺失\",\"listing_inventory_conflict\":\"库存已冲突\",\"listing_inventory_unconfirmed\":\"库存未确认\",\"listing_binding_immutable\":\"商品绑定不可改\",\"listing_material_changed\":\"交付材料已变化\",\"listing_material_email_mismatch\":\"交付邮箱不匹配\",\"listing_material_incomplete\":\"交付资料不完整\",\"listing_material_immutable\":\"交付材料不可改\",\"listing_material_unavailable\":\"交付资料不可用\",\"listing_order_conflict\":\"订单已冲突\",\"listing_state_conflict\":\"上架状态冲突\",\"listing_target_changed\":\"上架目标已变化\",\"listing_target_immutable\":\"上架目标不可改\",\"listing_target_unbound\":\"上架目标未绑定\",\"product_not_found\":\"商品不存在\",\"product_shop_mismatch\":\"商品店铺不匹配\",\"sales_browser_unsupported\":\"部署不支持浏览器读取\",\"sales_browser_unavailable\":\"Chrome不可用\",\"sales_browser_permission_denied\":\"浏览器读取权限不足\",\"sales_browser_timeout\":\"浏览器读取超时\",\"sales_browser_tab_missing\":\"未打开链动页面\",\"sales_browser_token_missing\":\"链动页面未登录\",\"sales_browser_response_invalid\":\"浏览器返回内容无效\",\"sales_browser_multiple_accounts\":\"多个商户登录态需选择\",\"sales_executor_disabled\":\"销售执行端未配置\",\"sales_invalid_base_url\":\"销售地址无效\",\"sales_invalid_body\":\"请求体无效\",\"sales_invalid_env_reference\":\"环境变量无效\",\"sales_invalid_field\":\"销售字段无效\",\"sales_invalid_ids\":\"销售条目编号无效\",\"sales_invalid_price\":\"销售价格无效\",\"sales_invalid_query\":\"查询参数无效\",\"sales_invalid_request_key\":\"销售请求标识无效\",\"sales_invalid_sold_at\":\"售出时间无效\",\"sales_invalid_source_id\":\"来源编号无效\",\"sales_invalid_status\":\"销售状态无效\",\"sales_invalid_sync_interval\":\"同步周期无效\",\"sales_platform_unsupported\":\"销售平台不支持\",\"sales_product_not_found\":\"销售商品不存在\",\"sales_product_unavailable\":\"销售商品不可用\",\"sales_request_conflict\":\"销售请求冲突\",\"sales_shop_not_found\":\"销售店铺不存在\",\"sales_source_disabled\":\"账号来源已停用\",\"sales_source_not_found\":\"账号来源不存在\",\"sales_task_action_invalid\":\"销售任务操作无效\",\"sales_task_retry_failed\":\"销售任务重试失败\",\"sales_task_submission_failed\":\"销售任务入队失败\",\"shop_auth_invalid\":\"店铺鉴权失败\",\"shop_config_busy\":\"店铺配置繁忙\",\"shop_delete_busy\":\"店铺删除繁忙\",\"sales_shop_archived\":\"店铺已归档\",\"sales_item_released\":\"销售条目已释放\",\"sales_readd_requires_reconciliation\":\"重新加入前需核对历史\",\"sales_release_busy\":\"销售释放等待任务结束\",\"sales_release_sold\":\"销售条目已有订单事实\",\"sales_release_inventory_present\":\"平台库存尚未撤回\",\"shop_configuration_changed\":\"店铺配置已变化\",\"shop_executor_mismatch\":\"店铺执行端不匹配\",\"shop_http_error\":\"店铺接口异常\",\"shop_identity_mismatch\":\"店铺身份不匹配\",\"shop_import_rejected\":\"库存导入被拒\",\"shop_network_error\":\"店铺网络异常\",\"shop_protocol_error\":\"店铺协议异常\",\"shop_response_incomplete\":\"店铺响应不完整\",\"shop_response_invalid\":\"店铺响应无效\",\"shop_timeout\":\"店铺请求超时\",\"shop_url_invalid\":\"店铺地址无效\",\"shop_auth_missing\":\"店铺鉴权未配置\",\"shop_not_found\":\"店铺不存在\",\"sold_listing_immutable\":\"已售条目不可改\",\"sold_status_immutable\":\"已售状态不可改\",\"source_account_not_found\":\"来源账号不存在\",\"source_archive_failed\":\"来源账号归档失败\",\"source_archive_unconfirmed\":\"来源归档未确认\",\"source_auth_invalid\":\"来源鉴权失败\",\"source_url_invalid\":\"来源地址无效\",\"source_auth_missing\":\"来源鉴权未配置\",\"source_http_error\":\"来源接口异常\",\"source_kind_invalid\":\"来源类型无效\",\"source_match_ambiguous\":\"来源匹配不唯一\",\"source_match_not_found\":\"来源账号未找到\",\"source_match_unavailable\":\"来源匹配不可用\",\"source_network_error\":\"来源网络异常\",\"source_protocol_error\":\"来源协议异常\",\"source_response_incomplete\":\"来源响应不完整\",\"source_response_invalid\":\"来源响应无效\",\"source_timeout\":\"来源请求超时\",\"source_configuration_changed\":\"来源配置已变\",\"source_identity_immutable\":\"来源身份不可改\",\"source_local_identity_invalid\":\"本地来源无效\",\"source_not_found\":\"来源不存在\",\"order_ref_conflict\":\"订单号冲突\",\"sales_scheduler_storage_failed\":\"调度存储失败\",\"registration_snapshot_missing\":\"注册设备快照缺失\",\"registration_snapshot_read_failed\":\"注册设备快照读取失败\",\"registration_snapshot_binding_mismatch\":\"注册设备绑定不符\",\"registration_snapshot_source_mismatch\":\"注册设备来源不符\",\"registration_snapshot_incomplete\":\"注册设备快照不完整\",\"registration_snapshot_invalid\":\"注册设备快照无效\",\"registration_snapshot_provenance_missing\":\"设备快照来源标记缺失\",\"registration_vm_observation_unavailable\":\"注册设备观察不可用\",\"registration_vm_source_scope_unavailable\":\"注册设备观察范围缺失\",\"registration_vm_fields_unavailable\":\"注册设备字段缺失\",\"registration_vm_source_driver_unsupported\":\"注册驱动不支持观察\",\"device_replay_snapshot_ineligible\":\"设备快照不支持重放\",\"recovery_source_binding_missing\":\"恢复设备来源缺失\",\"recovery_source_binding_conflict\":\"恢复设备来源冲突\",\"recovery_source_binding_invalid\":\"恢复设备来源无效\",\"device_replay_mode_invalid\":\"设备重放模式无效\",\"device_replay_transport_unavailable\":\"设备重放传输不可用\",\"device_replay_transport_version_unsupported\":\"重放传输版本不支持\",\"device_replay_emulation_unsupported\":\"重放模拟配置不支持\",\"device_replay_transport_reset_requires_reopen\":\"重放会话需要重建\",\"device_replay_timezone_unsupported\":\"重放时区不支持\",\"device_replay_account_binding_mismatch\":\"重放账号绑定不符\",\"device_replay_device_id_mismatch\":\"重放设备标识不符\",\"device_replay_device_cookie_unobserved\":\"设备Cookie未见\",\"device_replay_device_cookie_mismatch\":\"设备Cookie不符\",\"device_replay_device_cookie_missing\":\"设备Cookie缺失\",\"device_replay_sentinel_failed\":\"重放设备校验失败\",\"device_replay_vm_probe_unavailable\":\"重放设备探针不可用\",\"device_replay_vm_probe_failed\":\"重放设备探针失败\",\"device_replay_vm_probe_invalid_response\":\"重放设备探针响应无效\",\"device_replay_probe_session_mismatch\":\"重放探针会话不符\",\"device_replay_probe_transport_mismatch\":\"重放探针传输不符\",\"device_replay_probe_emulation_mismatch\":\"重放探针模拟不符\",\"device_replay_password_missing\":\"设备重放密码缺失\",\"device_replay_password_not_submitted\":\"重放密码验证未提交\",\"device_replay_authenticated_session_missing\":\"重放认证会话缺失\",\"registration_driver_missing\":\"注册来源驱动缺失\",\"registration_driver_not_supported\":\"注册驱动不支持重放\"}"),
	displayCodeLabels: /* @__PURE__ */ JSON.parse("{\"ACCT-001\":\"账号已停用\",\"ACCT-002\":\"目标不可用\",\"ACCT-003\":\"邮箱已被使用\",\"ACCT-004\":\"邮箱未变化\",\"AUTH-001\":\"授权已失效\",\"AUTH-002\":\"需要重新登录\",\"AUTH-ACCOUNT-UNKNOWN-001\":\"账号请求待确认\",\"AUTH-AT-001\":\"账号凭据缺失\",\"AUTH-CALLBACK-001\":\"授权回调未完成\",\"AUTH-CALLBACK-002\":\"授权回调被拒\",\"AUTH-CHALLENGE-001\":\"认证挑战重复\",\"AUTH-IDENTITY-001\":\"认证账号身份不符\",\"AUTH-IDENTITY-002\":\"认证账号身份未确认\",\"AUTH-IDENTITY-003\":\"本地账号邮箱不符\",\"AUTH-IDENTITY-004\":\"认证会话身份不符\",\"AUTH-MFA-001\":\"双重验证码缺失\",\"AUTH-MFA-002\":\"双重验证方式缺失\",\"AUTH-MFA-003\":\"双重验证发起失败\",\"AUTH-MFA-004\":\"双重验证挑战无效\",\"AUTH-MFA-005\":\"双重验证被拒\",\"AUTH-MFA-006\":\"双重验证密钥无效\",\"AUTH-MFA-007\":\"双重验证密钥缺失\",\"AUTH-MFA-008\":\"双重验证未完成\",\"AUTH-MFA-009\":\"双重验证响应无效\",\"AUTH-MFA-CONFIRM\":\"双重验证激活未确认\",\"AUTH-MFA-PAGE\":\"双重验证页面错误\",\"AUTH-MFA-SETUP-001\":\"双重验证设置未完成\",\"AUTH-MFA-TOTP-REJECTED\":\"动态验证码被拒\",\"AUTH-OTP-VALIDATE-001\":\"邮箱验证码提交未完成\",\"AUTH-OTP-VALIDATE-002\":\"邮箱验证码响应无效\",\"AUTH-PAGE-001\":\"认证页面未识别\",\"AUTH-PAGE-AMBIGUOUS\":\"认证上下文冲突\",\"AUTH-PAGE-CONTEXT\":\"登录上下文缺失\",\"AUTH-PAGE-TIMEOUT\":\"认证页面操作超时\",\"AUTH-PROFILE-001\":\"账号资料待补全\",\"AUTH-PROTOCOL-001\":\"协议认证证据不足\",\"AUTH-PROTOCOL-003\":\"协议认证证据不足\",\"AUTH-PROTOCOL-004\":\"Rust 认证未确认\",\"AUTH-PWD-001\":\"本地密码缺失\",\"AUTH-PWD-002\":\"账号密码被拒\",\"AUTH-PWD-003\":\"密码与邮箱登录失败\",\"AUTH-PWD-004\":\"密码提交未确认\",\"AUTH-PWD-005\":\"密码认证预检失败\",\"AUTH-PWD-006\":\"密码验证未完成\",\"AUTH-PWD-007\":\"密码验证响应无效\",\"AUTH-PWD-008\":\"邮箱免密兜底不可用\",\"AUTH-PWD-009\":\"密码登录不可用\",\"AUTH-PWD-010\":\"仍需邮箱验证\",\"AUTH-PWD-PAGE\":\"密码登录页错误\",\"AUTH-PWD-PREPARE\":\"密码表单准备超时\",\"AUTH-PWD-REC-001\":\"候选密码未确认\",\"AUTH-PWD-REC-002\":\"候选认证未确认\",\"AUTH-PWD-REC-003\":\"密码重置结果未确认\",\"AUTH-PWD-RESET\":\"需要修改密码\",\"AUTH-PWD-RESET-001\":\"需先刷新登录态\",\"AUTH-PWD-RESET-002\":\"重置发码失败\",\"AUTH-PWD-RESET-003\":\"重置验证码被拒\",\"AUTH-PWD-RESET-004\":\"重置验证码超时\",\"AUTH-PWD-RESET-005\":\"重置请求被拒\",\"AUTH-PWD-RESET-013\":\"重置冷却\",\"AUTH-PWD-RESET-006\":\"重置被限流\",\"AUTH-PWD-RESET-007\":\"重置未确认\",\"AUTH-PWD-RESET-008\":\"密码检查点失败\",\"AUTH-PWD-RESET-009\":\"重置结果未知\",\"AUTH-PWD-RESET-010\":\"改密执行租约缺失\",\"AUTH-PWD-RESET-011\":\"改密执行失败\",\"AUTH-PWD-RESET-012\":\"重置发码请求未完成\",\"AUTH-PWD-SETUP-001\":\"密码设置未确认\",\"AUTH-PWD-SETUP-002\":\"账号已有密码\",\"AUTH-PWD-SETUP-003\":\"补密码回执缺失\",\"AUTH-PWD-SETUP-004\":\"补密码会话缺失\",\"AUTH-PWD-SETUP-005\":\"补密码认证未完成\",\"AUTH-PWD-SETUP-006\":\"补密码会话已失效\",\"AUTH-PWD-SETUP-007\":\"补密码会话冷却中\",\"AUTH-PWD-SETUP-008\":\"补密码需双重验证\",\"AUTH-PWD-SETUP-009\":\"补密码结果未确认\",\"AUTH-PWD-SETUP-010\":\"补密码响应无效\",\"AUTH-PWD-SETUP-011\":\"上次密码回执缺失\",\"AUTH-PWD-SETUP-012\":\"补密码原密码被拒\",\"AUTH-PWD-SETUP-013\":\"补密码凭据缺失\",\"AUTH-PWD-SETUP-014\":\"添加密码未完成\",\"AUTH-PWD-SETUP-CALLBACK\":\"补密码回调未完成\",\"AUTH-PWD-SETUP-MFA-001\":\"补密码双重验证被拒\",\"AUTH-PWD-SETUP-MFA-002\":\"补密码验证挑战缺失\",\"AUTH-PWD-SETUP-OTP-001\":\"补密码验证码会话不符\",\"AUTH-PWD-SETUP-OTP-002\":\"补密码验证码会话变化\",\"AUTH-PWD-SETUP-RESET\":\"需要重置密码\",\"AUTH-REG-IDENTITY-001\":\"仍需身份验证\",\"AUTH-REG-PWD-001\":\"注册密码回执缺失\",\"AUTH-REG-SESSION-001\":\"注册会话无效\",\"AUTH-SESSION-001\":\"会话复用响应无效\",\"AUTH-SESSION-002\":\"登录会话响应无效\",\"AUTH-SESSION-003\":\"返回凭据已过期\",\"AUTH-URL-001\":\"认证地址不可信\",\"AUTH-URL-002\":\"认证跳转目标无效\",\"AUTH-URL-003\":\"认证跳转超限\",\"AUTH-WORKSPACE-001\":\"目标工作区不明确\",\"AUTH-WORKSPACE-002\":\"可用工作区缺失\",\"AUTH-WORKSPACE-003\":\"工作区选择未完成\",\"AUTH-WORKSPACE-004\":\"工作区选择响应无效\",\"C2A-AUTH-001\":\"凭据导入鉴权失败\",\"C2A-AUTH-002\":\"登录会话复用失败\",\"C2A-AUTH-003\":\"平台授权会话不可用\",\"C2A-CONFIRM-004\":\"凭据读回未确认\",\"C2A-PLATFORM-ID-001\":\"授权目标邮箱无效\",\"C2A-PLATFORM-CRED-001\":\"授权会话设备缺失\",\"C2A-PLATFORM-NET-001\":\"平台授权请求超时\",\"C2A-PLATFORM-NET-002\":\"平台授权连接失败\",\"C2A-PLATFORM-NET-003\":\"平台授权请求失败\",\"C2A-PLATFORM-CONTRACT-001\":\"平台授权响应无效\",\"C2A-PLATFORM-AUTH-001\":\"平台授权认证失效\",\"C2A-PLATFORM-HTTP-001\":\"平台授权遇到挑战\",\"C2A-PLATFORM-HTTP-002\":\"平台授权请求被禁止\",\"C2A-PLATFORM-HTTP-003\":\"平台授权受限流\",\"C2A-PLATFORM-HTTP-004\":\"平台授权服务不可用\",\"C2A-PLATFORM-HTTP-005\":\"平台授权请求被拒\",\"C2A-PLATFORM-AUTH-002\":\"平台授权跳转被拒\",\"C2A-PLATFORM-AUTH-003\":\"平台授权状态不符\",\"C2A-PLATFORM-CONTRACT-002\":\"平台授权回调无效\",\"C2A-PLATFORM-AUTH-004\":\"平台授权需要登录\",\"C2A-PLATFORM-FLOW-001\":\"平台授权需要同意\",\"C2A-PLATFORM-FLOW-002\":\"平台授权需要选账号\",\"C2A-PLATFORM-FLOW-003\":\"平台授权需要交互\",\"C2A-PLATFORM-REMOTE-001\":\"平台授权被明确拒绝\",\"C2A-PLATFORM-CRED-002\":\"平台授权凭据无效\",\"C2A-PLATFORM-CRED-003\":\"平台授权凭据已过期\",\"C2A-PLATFORM-CRED-004\":\"平台授权缺少AT\",\"C2A-PLATFORM-CRED-005\":\"平台授权缺少RT\",\"C2A-PLATFORM-ID-002\":\"平台授权客户端不符\",\"C2A-PLATFORM-ID-003\":\"平台授权身份不符\",\"C2A-PLATFORM-ID-004\":\"平台授权随机值不符\",\"C2A-PLATFORM-CONTRACT-003\":\"平台授权跳转超限\",\"C2A-CONFIG-001\":\"凭据导入配置无效\",\"C2A-CONFIG-002\":\"凭据导入目标已变化\",\"C2A-CONFIRM-001\":\"凭据更新回执缺失\",\"C2A-CONFIRM-002\":\"账号新建待确认\",\"C2A-CONFIRM-003\":\"上传回执未确认\",\"C2A-CONTRACT-001\":\"凭据导入响应无效\",\"C2A-CONTRACT-002\":\"凭据导入分页超限\",\"C2A-CONTRACT-003\":\"远端同邮箱账号缺失\",\"C2A-CONTRACT-004\":\"远端同邮箱账号不唯一\",\"C2A-CONTRACT-005\":\"远端账号编号无效\",\"C2A-CONTRACT-006\":\"巡检响应无效\",\"C2A-CONTRACT-007\":\"远端诊断缺失\",\"C2A-CONTRACT-008\":\"刷新结果缺失\",\"C2A-CONTRACT-009\":\"回传结果缺失\",\"C2A-CRED-001\":\"本地同步凭据缺失\",\"C2A-CRED-002\":\"本地导入凭据缺失\",\"C2A-CRED-003\":\"本地凭据已过期\",\"C2A-CRED-004\":\"本地凭据未核验\",\"C2A-CRED-005\":\"远端凭据仍失效\",\"C2A-CRED-006\":\"新凭据未确认保存\",\"C2A-CRED-007\":\"远端凭据读取缺失\",\"C2A-HTTP-001\":\"凭据导入接口异常\",\"C2A-ID-001\":\"本地凭据身份不符\",\"C2A-ID-002\":\"本地账号邮箱已变化\",\"C2A-ID-003\":\"远端邮箱已变化\",\"C2A-ID-004\":\"远端凭据归属冲突\",\"C2A-ID-005\":\"本地账号匹配不唯一\",\"C2A-LOCAL-001\":\"账号邮箱身份无效\",\"C2A-LOCAL-002\":\"本地账号不存在\",\"C2A-LOCAL-003\":\"本地邮箱身份无效\",\"C2A-LOCAL-004\":\"远端已更新写回失败\",\"C2A-LOCAL-005\":\"凭据导入执行异常\",\"C2A-LOCAL-006\":\"凭据导入客户端异常\",\"C2A-LOCAL-007\":\"凭据导入入队失败\",\"C2A-LOCAL-008\":\"本地账号编号无效\",\"C2A-LOCAL-009\":\"凭据导入任务已存在\",\"C2A-LOCAL-010\":\"凭据导入尚未入队\",\"C2A-LOCAL-011\":\"修复请求标识缺失\",\"C2A-LOCAL-012\":\"巡检任务入队失败\",\"C2A-LOCAL-013\":\"巡检存储不可用\",\"C2A-LOCAL-014\":\"巡检状态读取失败\",\"C2A-LOCAL-015\":\"刷新名单准备失败\",\"C2A-LOCAL-016\":\"批量刷新受理失败\",\"C2A-LOCAL-017\":\"回传任务入队失败\",\"C2A-NET-001\":\"凭据导入请求超时\",\"C2A-NET-002\":\"凭据导入连接失败\",\"C2A-NET-003\":\"凭据导入网络失败\",\"C2A-NET-004\":\"凭据导入请求受限流\",\"C2A-NET-005\":\"凭据导入服务不可用\",\"C2A-NET-006\":\"远端账号暂不可用\",\"C2A-POLICY-001\":\"关联账号已停用\",\"C2A-POLICY-002\":\"远端账号已禁用\",\"C2A-POLICY-003\":\"本地账号已归档\",\"C2A-POLICY-004\":\"远端账号已停用\",\"C2A-POLICY-005\":\"修复已取消\",\"C2A-POLICY-008\":\"刷新失败已达上限\",\"C2A-POLICY-006\":\"巡检进行中\",\"C2A-POLICY-007\":\"远端核验进行中\",\"C2A-REMOTE-001\":\"凭据更新被拒\",\"C2A-REMOTE-002\":\"远端账号不存在\",\"C2A-REMOTE-003\":\"远端账号新建被拒\",\"C2A-REMOTE-004\":\"远端账号限流中\",\"C2A-REMOTE-005\":\"远端账号额度不足\",\"C2A-SAFE-001\":\"远端清理策略未确认\",\"C2A-SAFE-002\":\"远端自动清理已开启\",\"CFG-001\":\"配置缺失\",\"CFG-CODEX-PHONE-001\":\"手机接码已关闭\",\"CFG-CONC-001\":\"并发策略无效\",\"CFG-CONC-002\":\"并发策略缺失\",\"CFG-PWD-REC-001\":\"恢复密钥缺失\",\"CFG-PWD-REC-002\":\"恢复密钥无效\",\"CFG-PWD-SETUP-MFA-001\":\"补密码验证密钥无效\",\"DEPLOY-BROWSER-001\":\"浏览器未配置\",\"FLOW-EMAIL-001\":\"邮箱提交未确认\",\"FLOW-EMAIL-002\":\"邮箱认证跳转超时\",\"FLOW-EMAIL-003\":\"邮箱入口未就绪\",\"FLOW-MFA-CHANGED\":\"双重验证步骤已变化\",\"FLOW-MFA-STEP\":\"双重验证步骤不支持\",\"FLOW-PAGE-001\":\"页面未推进\",\"FLOW-PROFILE-001\":\"资料后会话读取失败\",\"FLOW-PROFILE-002\":\"资料后会话未确认\",\"FLOW-PROFILE-003\":\"资料认证页面错误\",\"FLOW-PWD-001\":\"密码页未加载\",\"FLOW-PWD-002\":\"密码入口缺失\",\"FLOW-PWD-003\":\"密码页恢复失败\",\"FLOW-PWD-004\":\"密码设置入口缺失\",\"FLOW-PWD-005\":\"密码入口导航超时\",\"FLOW-PWD-006\":\"密码入口进入失败\",\"FLOW-PWD-007\":\"认证入口缺失\",\"FLOW-PWD-REC-001\":\"恢复归属无效\",\"FLOW-PWD-REC-002\":\"恢复操作未执行\",\"FLOW-PWD-REC-003\":\"恢复执行身份不符\",\"FLOW-PWD-REC-004\":\"恢复操作身份不符\",\"FLOW-PWD-REC-005\":\"原注册身份不符\",\"FLOW-PWD-REC-006\":\"注册执行身份不符\",\"FLOW-PWD-REC-007\":\"注册任务映射不符\",\"FLOW-PWD-REC-008\":\"手动操作归属不符\",\"FLOW-PWD-REC-009\":\"账号邮箱身份不符\",\"FLOW-PWD-REC-010\":\"本地账号已停用\",\"FLOW-PWD-REC-011\":\"恢复租约无效\",\"FLOW-PWD-REC-012\":\"恢复检查点被占用\",\"FLOW-PWD-REC-013\":\"注册检查点冲突\",\"FLOW-PWD-REC-014\":\"密码版本冲突\",\"FLOW-PWD-REC-015\":\"恢复检查点不存在\",\"FLOW-PWD-REC-016\":\"检查点执行归属不符\",\"FLOW-PWD-REC-017\":\"原注册密码冲突\",\"FLOW-PWD-REC-018\":\"恢复目标状态无效\",\"FLOW-PWD-REC-019\":\"恢复确认缺失\",\"FLOW-PWD-REC-020\":\"恢复检查点版本冲突\",\"FLOW-PWD-REC-021\":\"恢复状态不可推进\",\"FLOW-PWD-REC-022\":\"恢复检查点缺失\",\"FLOW-PWD-REC-023\":\"恢复执行归属缺失\",\"FLOW-PWD-REC-024\":\"原邮箱身份未确认\",\"FLOW-PWD-REC-025\":\"候选认证上下文不符\",\"FLOW-PWD-REC-026\":\"候选认证回执不足\",\"FLOW-PWD-REC-027\":\"候选认证事实不符\",\"FLOW-PWD-REC-028\":\"密码恢复操作冲突\",\"FLOW-PWD-REC-029\":\"添加密码回执不符\",\"FLOW-PWD-REC-030\":\"候选密码待确认\",\"FLOW-PWD-REC-031\":\"原密码版本不符\",\"FLOW-PWD-REC-032\":\"密码验证证据不足\",\"FLOW-PWD-REC-033\":\"恢复会话身份不符\",\"FLOW-PWD-SETUP-001\":\"补密码执行租约缺失\",\"FLOW-PWD-SETUP-002\":\"补密码输入无效\",\"FLOW-PWD-SETUP-003\":\"补密码认证状态缺失\",\"FLOW-PWD-SETUP-004\":\"补密码页面不符\",\"FLOW-PWD-SETUP-005\":\"补密码跳转无效\",\"FLOW-PWD-SETUP-006\":\"补密码跳转超限\",\"FLOW-PWD-SETUP-007\":\"补密码跳转不可信\",\"FLOW-PWD-SETUP-008\":\"密码设置页未就绪\",\"FLOW-REG-AUTH-001\":\"注册页面未识别\",\"FLOW-REG-COMPLETE-001\":\"补密码入队失败\",\"FLOW-REG-COMPLETE-002\":\"自动补密码未完成\",\"FLOW-REG-EVIDENCE\":\"协议失败证据不足\",\"FLOW-REG-PROFILE-001\":\"资料提交待确认\",\"FLOW-REG-PWD-001\":\"注册密码入口缺失\",\"FLOW-REG-ROUTE-CLOSE\":\"旧连接关闭失败\",\"FLOW-REG-SESSION\":\"注册后登录态未取得\",\"FLOW-RETRY-001\":\"原邮箱无法重试\",\"FLOW-SETUP-001\":\"账号配置尚未执行\",\"FLOW-SETUP-002\":\"账号配置尚未完成\",\"FLOW-STAGE-001\":\"浏览器阶段超时\",\"FLOW-UNSUPPORTED-001\":\"功能不支持\",\"FLOW-VERIFY-001\":\"验证流程失败\",\"LINK-APPROVAL-QUERY\":\"支付结果查询失败\",\"LINK-CDK-INVALID\":\"提链兑换码无效\",\"LINK-CHECKOUT-ACTIVITY\":\"结账异常活动\",\"LINK-CHECKOUT-BLOCKED\":\"结账审批受阻\",\"LINK-CHECKOUT-RISK\":\"结账被风控拦截\",\"LINK-CHECKOUT-TOKEN\":\"结账凭据已撤销\",\"LINK-COUNTRY-400\":\"账单国家不符\",\"LINK-FAILED\":\"平台提链失败\",\"LINK-HTTP-000\":\"提链请求被拒\",\"LINK-ORDER-404\":\"提链原单未找到\",\"LINK-ORDER-PROGRESS\":\"提链原单无进展\",\"LINK-ORDER-QUERY\":\"提链原单查询失败\",\"LINK-ORDER-TIMEOUT\":\"提链续查超时\",\"LINK-PAYMENT-APPROVAL\":\"支付审批受阻\",\"LINK-PAYMENT-BLOCKED\":\"支付确认受阻\",\"LINK-PAYMENT-METHOD\":\"支付方式设置失败\",\"LINK-PAYMENT-SUBMIT\":\"支付提交失败\",\"LINK-PROMO-AMOUNT\":\"应付金额非零\",\"LINK-PROMO-MISSING\":\"优惠未生效\",\"LINK-REQUEST-ERROR\":\"提链请求异常\",\"LINK-RESPONSE-ERROR\":\"提链响应无效\",\"LINK-RESPONSE-MISSING\":\"提链请求无响应\",\"LINK-SENTINEL\":\"安全校验异常\",\"LINK-TASK-FAILED\":\"平台任务失败\",\"LINK-TOKEN-REVOKED\":\"提链凭据已失效\",\"LINK-UPI-REJECTED\":\"支付确认被拒\",\"MAIL-001\":\"邮箱服务异常\",\"MAIL-002\":\"邮箱服务不可用\",\"MAIL-003\":\"邮箱账号不存在\",\"MAIL-004\":\"邮箱准备失败\",\"MAIL-BUTLER-AUTH-001\":\"邮箱密钥校验失败\",\"MAIL-BUTLER-AUTH-002\":\"邮箱服务未授权\",\"MAIL-BUTLER-REQUEST-001\":\"入站取码请求失败\",\"MAIL-BUTLER-STORAGE-001\":\"入站邮件存储异常\",\"MAIL-BUTLER-V2-001\":\"邮箱客户端回执无效\",\"MAIL-BUTLER-V2-002\":\"邮箱请求参数无效\",\"MAIL-BUTLER-V2-003\":\"邮箱租约编号无效\",\"MAIL-BUTLER-V2-004\":\"取码等待参数无效\",\"MAIL-BUTLER-V2-005\":\"验证码时间边界无效\",\"MAIL-BUTLER-V2-006\":\"退租回执无效\",\"MAIL-BUTLER-V2-007\":\"库存回执无效\",\"MAIL-BUTLER-V2-008\":\"幂等键无效\",\"MAIL-BUTLER-V2-009\":\"幂等键缺失\",\"MAIL-BUTLER-V2-010\":\"邮箱来源不支持\",\"MAIL-BUTLER-V2-011\":\"目标邮箱服务未配置\",\"MAIL-BUTLER-V2-012\":\"邮箱租约时长越界\",\"MAIL-BUTLER-V2-013\":\"邮箱分配繁忙\",\"MAIL-BUTLER-V2-014\":\"验证码游标无效\",\"MAIL-BUTLER-V2-015\":\"验证码时间边界被拒\",\"MAIL-BUTLER-V2-AMBIGUOUS\":\"验证码投递存在歧义\",\"MAIL-BUTLER-V2-API\":\"邮箱接口已退役\",\"MAIL-BUTLER-V2-AUTH\":\"邮箱密钥无效\",\"MAIL-BUTLER-V2-CLIENT\":\"租约客户端不符\",\"MAIL-BUTLER-V2-CODE\":\"验证码回执无效\",\"MAIL-BUTLER-V2-CONFIG\":\"邮箱连接配置无效\",\"MAIL-BUTLER-V2-CONNECT\":\"邮箱服务连接失败\",\"MAIL-BUTLER-V2-EMPTY\":\"邮箱库存不足\",\"MAIL-BUTLER-V2-EXPIRED\":\"邮箱租约已到期\",\"MAIL-BUTLER-V2-EXPIRY\":\"租约到期时间无效\",\"MAIL-BUTLER-V2-FORMAT\":\"验证码格式无效\",\"MAIL-BUTLER-V2-IDENTITY\":\"邮箱租约身份不符\",\"MAIL-BUTLER-V2-INTENT\":\"幂等请求冲突\",\"MAIL-BUTLER-V2-INTENT-EXPIRED\":\"原幂等结果已过期\",\"MAIL-BUTLER-V2-JSON\":\"邮箱响应解析失败\",\"MAIL-BUTLER-V2-KEY\":\"邮箱连接凭据缺失\",\"MAIL-BUTLER-V2-LIMIT\":\"邮箱租约已达上限\",\"MAIL-BUTLER-V2-MAPPING\":\"邮箱租约归属不明\",\"MAIL-BUTLER-V2-NETWORK\":\"邮箱网络传输失败\",\"MAIL-BUTLER-V2-NOTFOUND\":\"原租约无法读取\",\"MAIL-BUTLER-V2-ORIGINAL\":\"原租约映射缺失\",\"MAIL-BUTLER-V2-PAGE\":\"邮箱分页回执无效\",\"MAIL-BUTLER-V2-PERMISSION\":\"邮箱操作权限不足\",\"MAIL-BUTLER-V2-PROVIDER\":\"邮箱来源不可用\",\"MAIL-BUTLER-V2-RATE\":\"邮箱请求受限流\",\"MAIL-BUTLER-V2-RECEIPT\":\"邮箱租约回执无效\",\"MAIL-BUTLER-V2-RECEIPT-ID\":\"返回租约身份不符\",\"MAIL-BUTLER-V2-REDIRECT\":\"邮箱接口发生跳转\",\"MAIL-BUTLER-V2-RELEASED\":\"邮箱租约已退租\",\"MAIL-BUTLER-V2-RESPONSE\":\"邮箱响应格式无效\",\"MAIL-BUTLER-V2-RESTORE\":\"原邮箱租约待恢复\",\"MAIL-BUTLER-V2-REVOKED\":\"邮箱租约已回收\",\"MAIL-BUTLER-V2-SCAN\":\"封号扫描不支持\",\"MAIL-BUTLER-V2-SERVICE\":\"邮箱服务未授权\",\"MAIL-BUTLER-V2-TIME\":\"验证码早于挑战\",\"MAIL-BUTLER-V2-TIMEOUT\":\"邮箱服务请求超时\",\"MAIL-BUTLER-V2-UNAVAILABLE\":\"邮箱暂停新租用\",\"MAIL-LOCAL-STOCK-001\":\"本地邮箱库存为空\",\"MAIL-OTP-001\":\"邮箱验证未完成\",\"MAIL-OTP-002\":\"验证码等待超时\",\"MAIL-OTP-004\":\"邮箱验证码无效\",\"MAIL-OTP-005\":\"验证码等待超时\",\"MAIL-OTP-EVIDENCE\":\"邮箱验证证据不足\",\"MAIL-OTP-READ\":\"验证码邮箱读取失败\",\"MAIL-PWD-SETUP-001\":\"补密码验证码无效\",\"MAIL-PWD-SETUP-002\":\"补密码验证码被拒\",\"MAIL-PWD-SETUP-003\":\"补密码验证码未取得\",\"MAIL-PWD-SETUP-004\":\"补密码发码回执缺失\",\"MAIL-PWD-SETUP-005\":\"补密码邮箱验证未完成\",\"MAIL-RECIPIENT-001\":\"收件校验不支持\",\"MAIL-RECIPIENT-002\":\"验证码收件证据不足\",\"MAIL-RECIPIENT-003\":\"验证码收件存在歧义\",\"MAIL-RECIPIENT-004\":\"验证码收件地址不符\",\"MAIL-RECIPIENT-005\":\"验证码收件箱不符\",\"MAIL-RECIPIENT-006\":\"验证码等待超时\",\"MAIL-REPORT-001\":\"邮箱上报结果冲突\",\"MAIL-REPORT-002\":\"原邮箱身份不存在\",\"MAIL-RESOURCE-001\":\"邮箱资源已过期\",\"MAIL-RESOURCE-002\":\"邮箱有效期无效\",\"MAIL-RESOURCE-003\":\"邮箱取码不可用\",\"MAIL-RESOURCE-004\":\"邮箱失效\",\"MAIL-ROUTE-001\":\"邮箱迁移目标无效\",\"MAIL-ROUTE-002\":\"收件路由已变化\",\"MAIL-SCAN-001\":\"收件连接器不支持\",\"MAIL-SEND-001\":\"验证码发送失败\",\"MAIL-SEND-002\":\"验证码发送被拒\",\"MAIL-SEND-003\":\"发码回执缺失\",\"MAIL-SEND-004\":\"发码请求无响应\",\"MAIL-SEND-005\":\"发码响应记录缺失\",\"MAIL-SOURCE-001\":\"验证码来源未确认\",\"MAIL-SOURCE-002\":\"验证码来源认证失败\",\"MAIL-STOCK-001\":\"子地址库存不足\",\"MAIL-STOCK-002\":\"子地址身份不符\",\"MAIL-STOCK-003\":\"子地址来源不支持\",\"MAIL-STOCK-004\":\"子地址收件配置无效\",\"MAIL-STOCK-005\":\"子地址额度不足\",\"MAIL-STOCK-006\":\"子地址请求冲突\",\"MAIL-STOCK-007\":\"子地址来源未启用\",\"MAIL-STOCK-008\":\"母邮箱不可用\",\"MAIL-STOCK-009\":\"母邮箱地址无效\",\"MAIL-STOCK-010\":\"子地址重复\",\"NET-001\":\"网络服务异常\",\"NET-002\":\"双重验证网络异常\",\"NET-003\":\"注册认证超时\",\"NET-ACCOUNT-ROUTE-001\":\"账号换线次数耗尽\",\"NET-ACCOUNT-ROUTE-002\":\"账号线路不可用\",\"NET-AT-BUDGET-001\":\"刷新网络恢复超时\",\"NET-AUTH-001\":\"协议认证网络失败\",\"NET-AUTH-002\":\"认证页面请求未完成\",\"NET-AUTH-NAVIGATION\":\"认证页面导航失败\",\"NET-EXTRACT-001\":\"提链网络中断\",\"NET-HTTP2-001\":\"浏览器连接保活失败\",\"NET-LINK-CERT\":\"提链证书校验失败\",\"NET-LINK-CLIENT-CONNECT\":\"提链平台连接失败\",\"NET-LINK-CONNECT\":\"提链连接失败\",\"NET-LINK-DNS\":\"提链域名解析失败\",\"NET-LINK-TIMEOUT\":\"提链请求超时\",\"NET-LINK-TLS\":\"提链加密连接失败\",\"NET-MFA-PAGE\":\"双重验证网络失败\",\"NET-OTP-CLOSED\":\"验证码连接被关闭\",\"NET-OTP-DNS\":\"验证码域名解析失败\",\"NET-OTP-FETCH\":\"验证码页面读取失败\",\"NET-OTP-HTTP2\":\"验证码连接保活失败\",\"NET-OTP-PROXY\":\"验证码代理连接失败\",\"NET-OTP-RESET\":\"验证码连接被重置\",\"NET-OTP-TUNNEL\":\"验证码代理隧道失败\",\"NET-PWD-SETUP-001\":\"补密码网络失败\",\"NET-PWD-SETUP-002\":\"补密码预检失败\",\"NET-PWD-SETUP-003\":\"补密码登录网络失败\",\"NET-REG-AUTH\":\"协议认证传输失败\",\"NET-REG-OTP\":\"验证码后认证网络失败\",\"NET-REG-PREAUTH\":\"协议前置网络失败\",\"NET-REG-UNMAPPED\":\"未映射请求传输失败\",\"NET-ROUTE-001\":\"认证线路预检失败\",\"NET-ROXY-001\":\"浏览器代理隧道失败\",\"NET-ROXY-CF-001\":\"新出口地址未确认\",\"NET-SESSION-001\":\"会话复用网络失败\",\"NET-SESSION-002\":\"会话复用请求异常\",\"NET-SESSION-003\":\"登录会话读取失败\",\"OA-000\":\"上游服务异常\",\"OA-ACCOUNT-HTTP-001\":\"账号请求被拒\",\"OA-ACCOUNT-RATE-001\":\"账号请求受限流\",\"OA-AUTH-000\":\"授权路由被拒\",\"OA-AUTH-CF-CHALLENGE\":\"认证挑战受阻\",\"OA-CODEX-CONSENT-001\":\"授权确认页受阻\",\"OA-CODEX-WORKSPACE-001\":\"授权工作区缺失\",\"OA-CODEX-WORKSPACE-002\":\"授权工作区冲突\",\"OA-CODEX-WORKSPACE-003\":\"授权工作区不符\",\"OA-CODEX-WORKSPACE-004\":\"授权工作区待确认\",\"OA-EMAIL-000\":\"邮箱换绑失败\",\"OA-EMAIL-001\":\"邮箱换绑未完成\",\"OA-EMAIL-002\":\"账号注册时间不足\",\"OA-EMAIL-003\":\"当前会话禁止换绑\",\"OA-EMAIL-004\":\"换绑认证失败\",\"OA-EMAIL-005\":\"邮箱换绑被拒\",\"OA-EMAIL-006\":\"邮箱域名被拒\",\"OA-EMAIL-VERIFY-001\":\"新邮箱验证准备失败\",\"OA-EXTRACT-001\":\"提链响应解析失败\",\"OA-EXTRACT-002\":\"提链任务编号缺失\",\"OA-EXTRACT-HTTP\":\"提链接口异常\",\"OA-OTP-CODE-001\":\"邮箱验证码被拒\",\"OA-PLAN-403\":\"套餐请求被拒\",\"OA-PLAN-COUNTRIES\":\"逐国套餐证据不足\",\"OA-PWD-SETUP-001\":\"补密码请求被拒\",\"OA-PWD-SETUP-002\":\"补密码安全校验失败\",\"OA-PWD-SETUP-003\":\"补密码请求受限流\",\"OA-REG-000\":\"注册请求被拒\",\"OA-REG-001\":\"账号创建被拒\",\"OA-REG-AUTH-HTTP\":\"协议认证接口异常\",\"OA-REG-AUTH-PWD\":\"认证请求被拒\",\"OA-REG-CHECKPOINT-001\":\"注册检查点写入失败\",\"OA-REG-DISALLOWED-001\":\"注册被上游禁止\",\"OA-REG-EXISTS-001\":\"账号已存在会话未完成\",\"OA-REG-POST-001\":\"注册后流程失败\",\"OA-REG-PWD-001\":\"注册密码创建被拒\",\"OA-REG-REQUEST-001\":\"账号创建结果未确认\",\"OA-REG-RESPONSE-001\":\"后续验证地址缺失\",\"OA-REG-SESSION-001\":\"账号创建会话失效\",\"PAYMENT-RESPONSE-MISSING\":\"支付请求无响应\",\"PROXY-001\":\"代理获取失败\",\"REQ-RESPONSE-001\":\"远端响应缺失\",\"ROXY-001\":\"浏览器服务异常\",\"ROXY-002\":\"浏览器额度不足\",\"ROXY-REFRESH-000\":\"浏览器连接配置缺失\",\"ROXY-REFRESH-001\":\"浏览器环境启动失败\",\"ROXY-REFRESH-002\":\"浏览器调试连接失败\",\"ROXY-REFRESH-003\":\"浏览器登录页加载失败\",\"ROXY-REFRESH-004\":\"浏览器登录未完成\",\"ROXY-REFRESH-005\":\"浏览器会话读取失败\",\"ROXY-REFRESH-006\":\"登录后账号处理失败\",\"ROXY-REFRESH-007\":\"浏览器登录页未就绪\",\"ROXY-REFRESH-008\":\"浏览器登录页超时\",\"ROXY-REFRESH-009\":\"浏览器登录预检超时\",\"ROXY-REFRESH-010\":\"浏览器登录预检失败\",\"ROXY-REFRESH-011\":\"密码入口进入失败\",\"ROXY-REFRESH-012\":\"账号资料待补全\",\"SALES-BROWSER-UNSUPPORTED\":\"部署不支持浏览器读取\",\"SALES-BROWSER-UNAVAILABLE\":\"Chrome不可用\",\"SALES-BROWSER-PERMISSION\":\"浏览器读取权限不足\",\"SALES-BROWSER-TIMEOUT\":\"浏览器读取超时\",\"SALES-BROWSER-TAB\":\"未打开链动页面\",\"SALES-BROWSER-TOKEN\":\"链动页面未登录\",\"SALES-BROWSER-RESPONSE\":\"浏览器返回内容无效\",\"SALES-BROWSER-ACCOUNTS\":\"多个商户登录态需选择\",\"STATE-001\":\"等待执行\",\"SUB2-AUTH-001\":\"凭据同步鉴权失败\",\"SUB2-CONFIG-001\":\"凭据同步配置无效\",\"SUB2-CONFIG-002\":\"凭据同步目标已变化\",\"SUB2-CONFIRM-001\":\"凭据同步回执缺失\",\"SUB2-CONFIRM-002\":\"凭据同步未完成\",\"SUB2-CONTRACT-001\":\"远端账号未找到\",\"SUB2-CONTRACT-006\":\"远端已删并解除关联\",\"SUB2-LOCAL-006\":\"本地关联读取失败\",\"SUB2-CONTRACT-002\":\"远端账号编号无效\",\"SUB2-CONTRACT-003\":\"凭据导入回执无效\",\"SUB2-CONTRACT-004\":\"凭据同步响应无效\",\"SUB2-CONTRACT-005\":\"凭据同步分页超限\",\"SUB2-CRED-001\":\"本地凭据无效\",\"SUB2-CRED-002\":\"本地凭据不存在\",\"SUB2-CRED-003\":\"账号授权未完成\",\"SUB2-CRED-004\":\"凭据需重新授权\",\"SUB2-HTTP-001\":\"凭据同步接口异常\",\"SUB2-ID-001\":\"凭据身份缺失\",\"SUB2-ID-002\":\"本地凭据身份不符\",\"SUB2-ID-003\":\"远端账号身份不符\",\"SUB2-ID-004\":\"远端账号不唯一\",\"SUB2-LOCAL-001\":\"上传本地写回未完成\",\"SUB2-LOCAL-002\":\"凭据上传执行异常\",\"SUB2-LOCAL-003\":\"凭据同步客户端异常\",\"SUB2-LOCAL-004\":\"凭据补传执行异常\",\"SUB2-LOCAL-005\":\"同步回执写回冲突\",\"SUB2-NET-001\":\"凭据同步请求超时\",\"SUB2-NET-002\":\"凭据同步连接失败\",\"SUB2-NET-003\":\"凭据同步网络失败\",\"SUB2-POLICY-001\":\"关联账号已停用\",\"SUB2-POLICY-002\":\"关联账号已归档\",\"SUB2-POLICY-003\":\"本地凭据版本已变化\",\"SUB2-REMOTE-001\":\"凭据导入被拒\",\"SUB2-REMOTE-002\":\"凭据同步操作被拒\",\"SYS-002\":\"服务重启中断\",\"SYS-BROWSER-001\":\"浏览器自动化异常\",\"SYS-BULK-ADAPTER-OPERATION\":\"任务操作未登记\",\"SYS-BULK-ADAPTER-STATUS\":\"任务状态未登记\",\"SYS-BULK-AT-RECEIPT\":\"凭据刷新确认缺失\",\"SYS-BULK-CODEX-CREDENTIAL\":\"授权凭据确认缺失\",\"SYS-BULK-COMPLETION-RESULT\":\"账号补全结果缺失\",\"SYS-BULK-DIAGNOSTICS\":\"失败原因未记录\",\"SYS-BULK-PLAN-RESULT\":\"套餐结果确认缺失\",\"SYS-BULK-SETUP-RECEIPT\":\"账号配置回执缺失\",\"SYS-CODE-001\":\"本地代码错误\",\"SYS-CONC-001\":\"调度存储不可用\",\"SYS-CONC-002\":\"执行器未接收任务\",\"SYS-CONC-003\":\"执行许可归属已变化\",\"SYS-CONFIG-SCHEMA\":\"配置结构不匹配\",\"SYS-DB-001\":\"数据存储异常\",\"SYS-DB-PWD-REC\":\"恢复检查点存储失败\",\"SYS-MFA-OTP\":\"验证码适配器不支持\",\"SYS-KERNEL-001\":\"内核不可用\",\"SYS-KERNEL-002\":\"内核结果无效\",\"SYS-KERNEL-003\":\"内核验证码超时\",\"SYS-KERNEL-004\":\"内核注册失败\",\"SYS-KERNEL-005\":\"远端已有账号\",\"SYS-KERNEL-006\":\"内核 2FA 失败\",\"SYS-PWD-REC-001\":\"恢复凭据无效\",\"SYS-PWD-REC-002\":\"恢复凭据解密失败\",\"SYS-PWD-REC-003\":\"候选密码生成失败\",\"SYS-PWD-REC-004\":\"候选密码无效\",\"SYS-PWD-REC-005\":\"恢复原因未登记\",\"SYS-PWD-REC-006\":\"恢复操作类型无效\",\"SYS-PWD-SETUP-001\":\"补密码执行异常\",\"SYS-REFRESH-001\":\"凭据刷新执行异常\",\"SYS-REFRESH-RESULT\":\"凭据刷新结果无效\",\"SYS-REFRESH-WRITEBACK\":\"凭据刷新写回未完成\",\"SYS-REQ-001\":\"请求准备失败\",\"SYS-SETUP-WRITEBACK\":\"账号配置写回未完成\",\"SYS-SUBMISSION-001\":\"浏览器提交上下文冲突\",\"SYS-WORKER-001\":\"执行进程中断\",\"TASK-CONC-WAIT\":\"等待执行\",\"UNK-000\":\"诊断证据不足\",\"USR-001\":\"任务已取消\",\"USR-REFRESH-001\":\"凭据刷新已取消\",\"TEAM-PROBE-NOT-READY\":\"等待探测完成\",\"TEAM-PROBE-EXPIRED\":\"探测已过期\",\"TEAM-PROBE-REVISION\":\"探测版本变化\",\"TEAM-PROBE-IDENTITY\":\"探测身份不符\",\"TEAM-MANAGER-UNCONFIRMED\":\"管理权限待核验\",\"TEAM-ALREADY-BOUND\":\"工作区已绑定\",\"TEAM-OTHER-OWNERSHIP\":\"已属其他Team\",\"TEAM-ALREADY-MEMBER\":\"已是成员\",\"TEAM-AUTH-MISSING\":\"缺认证材料\",\"TEAM-ACCOUNT-IDENTITY\":\"账号身份变化\",\"TEAM-LIMIT-REQUIRED\":\"缺人数上限\",\"TEAM-SELECTION-MISMATCH\":\"名单团队不符\",\"TEAM-NO-TARGETS\":\"无可处理目标\",\"TEAM-WORKSPACE-UNAVAILABLE\":\"工作区不可见\",\"TEAM-WORKSPACE-DEACTIVATED\":\"工作区已停用\",\"TEAM-WORKSPACE-NOT-VISIBLE\":\"工作区未找到\",\"TEAM-WORKSPACE-ACCESS-UNCONFIRMED\":\"工作区访问待核验\",\"TEAM-WORKSPACE-STATUS-UNKNOWN\":\"工作区状态未知\",\"TEAM-WORKSPACE-STATUS-CHECK-FAILED\":\"工作区核验异常\",\"TEAM-PERMISSION-DENIED\":\"无管理权限\",\"TEAM-INVITE-RATE\":\"邀请限流\",\"TEAM-INVITE-REJECTED\":\"邀请被拒\",\"TEAM-INVITE-RECEIPT\":\"邀请回执缺失\",\"TEAM-INVITATION-EXPIRED\":\"邀请已过期\",\"TEAM-INVITATION-REVOKED\":\"邀请已撤回\",\"TEAM-WORKSPACE-MISMATCH\":\"工作区不符\",\"TEAM-MEMBER-UNCONFIRMED\":\"成员待核验\",\"TEAM-SAVE-FAILED\":\"结果保存失败\",\"TEAM-EXECUTION-LOST\":\"执行租约失效\",\"TEAM-WAIT-ACCOUNT\":\"等待账号空闲\",\"TEAM-WAIT-SYNC\":\"等待同步\",\"TEAM-WAIT-CAPACITY\":\"等待名额\",\"TEAM-JOIN-ENDPOINT\":\"请从团队加入\",\"TEAM-SELECTION-TRANSACTION\":\"名单事务缺失\",\"TEAM-OUTBOX-SAVE\":\"出站入队保存失败\",\"TEAM-CHILD-FAILED\":\"加入子任务失败\",\"TEAM-EXECUTION-FAILED\":\"阶段程序异常\",\"TEAM-ACCEPT-RECEIPT\":\"接受回执缺失\",\"TEAM-ACCOUNT-BUSY\":\"等待账号空闲\",\"TEAM-STORE-UNAVAILABLE\":\"团队存储不可用\",\"TEAM-AUTH-NETWORK\":\"团队认证网络失败\",\"TEAM-AUTH-REQUIRED\":\"需要团队认证\",\"TEAM-AUTH-RESPONSE\":\"认证响应无效\",\"TEAM-AUTH-CONTEXT\":\"认证上下文无效\",\"TEAM-REMOTE-NETWORK\":\"团队请求网络失败\",\"TEAM-REMOTE-HTTP\":\"团队接口异常\",\"TEAM-REMOTE-RESPONSE\":\"团队响应无效\",\"TEAM-INVITE-UNSUPPORTED\":\"邀请暂不支持\",\"TEAM-ACCEPT-UNSUPPORTED\":\"接受暂不支持\",\"TEAM-ROLE-OWNER-REQUIRED\":\"需要Owner权限\",\"TEAM-ROLE-MEMBER-MISSING\":\"成员已不存在\",\"TEAM-ROLE-MEMBERS-INCOMPLETE\":\"成员名单不完整\",\"TEAM-ROLE-TOO-EARLY\":\"角色30天限制\",\"TEAM-ROLE-RATE-LIMITED\":\"角色调整限流\",\"TEAM-ROLE-UNCONFIRMED\":\"目标角色待核验\",\"TEAM-ROLE-LAST-OWNER\":\"最后一位Owner\",\"TEAM-ROLE-MANAGER-DEMOTION\":\"请先更换母号\",\"TEAM-ROLE-MANAGER-CHANGED\":\"管理母号已变化\",\"TEAM-ROLE-TARGET-CHANGED\":\"目标身份已变化\",\"TEAM-ROLE-MEMBER-INELIGIBLE\":\"成员条件不符\",\"TEAM-ROLE-RECEIPT-MISSING\":\"角色回执缺失\",\"TEAM-MEMBER-LEAVE-TARGET-CHANGED\":\"退出目标已变化\",\"TEAM-MEMBER-LEAVE-MANAGER\":\"请先更换母号\",\"TEAM-MEMBER-LEAVE-INVITATION-ACTIVE\":\"未决邀请仍占用\",\"TEAM-MEMBER-LEAVE-MANAGER-CHANGED\":\"退出期间母号变化\",\"TEAM-MEMBER-LEAVE-NEWER-EVIDENCE\":\"已有更新成员证据\",\"TEAM-MEMBER-LEAVE-MEMBER-MISSING\":\"成员记录不存在\",\"TEAM-MEMBER-LEAVE-UNLINKED\":\"成员未关联账号\",\"TEAM-MEMBER-LEAVE-INELIGIBLE\":\"退出条件不符\",\"TEAM-MEMBER-LEAVE-UNCONFIRMED\":\"退出结果待核验\",\"TEAM-MEMBER-LEAVE-RECEIPT-MISSING\":\"退出回执缺失\",\"TEAM-MEMBER-LEAVE-LAST-OWNER\":\"最后一位Owner\",\"TEAM-MEMBER-LEAVE-RATE-LIMITED\":\"成员退出限流\",\"TEAM-MEMBER-LEAVE-REJECTED\":\"成员退出被拒\",\"TEAM-MEMBER-LEAVE-ACTOR-UNAVAILABLE\":\"退出账号不可用\",\"TEAM-MEMBER-LEAVE-IN-PROGRESS\":\"成员退出进行中\",\"TEAM-MEMBER-LEAVE-JOIN-PENDING\":\"仍有待处理加入\",\"TEAM-MEMBER-LEAVE-DEACTIVATED-OWNER\":\"Owner需恢复\",\"TEAM-MEMBER-LEAVE-ACTIVE-WORKSPACE-REQUIRED\":\"缺可用工作区上下文\",\"TEAM-WORKSPACE-CAPACITY\":\"工作区席位不足\",\"TEAM-JOIN-APPROVAL\":\"加入待审批\",\"TEAM-INVITE-SEAT-TYPE\":\"邀请席位不符\",\"TEAM-AUTOJOIN-PENDING\":\"等待加入重试\",\"SYS-DEVICE-001\":\"注册设备快照缺失\",\"SYS-DEVICE-002\":\"注册设备快照读取失败\",\"SYS-DEVICE-003\":\"注册设备绑定不符\",\"SYS-DEVICE-004\":\"注册设备来源不符\",\"SYS-DEVICE-005\":\"注册设备快照不完整\",\"SYS-DEVICE-006\":\"注册设备快照无效\",\"SYS-DEVICE-007\":\"设备快照来源标记缺失\",\"SYS-DEVICE-008\":\"注册设备观察不可用\",\"SYS-DEVICE-009\":\"注册设备观察范围缺失\",\"SYS-DEVICE-010\":\"注册设备字段缺失\",\"SYS-DEVICE-011\":\"注册驱动不支持观察\",\"SYS-DEVICE-012\":\"设备快照不支持重放\",\"SYS-DEVICE-013\":\"恢复设备来源缺失\",\"SYS-DEVICE-014\":\"恢复设备来源冲突\",\"SYS-DEVICE-015\":\"恢复设备来源无效\",\"SYS-DEVICE-016\":\"设备重放模式无效\",\"SYS-DEVICE-017\":\"设备重放传输不可用\",\"SYS-DEVICE-018\":\"重放传输版本不支持\",\"SYS-DEVICE-019\":\"重放模拟配置不支持\",\"SYS-DEVICE-020\":\"重放会话需要重建\",\"SYS-DEVICE-021\":\"重放时区不支持\",\"SYS-DEVICE-022\":\"重放账号绑定不符\",\"SYS-DEVICE-023\":\"重放设备标识不符\",\"SYS-DEVICE-024\":\"设备Cookie未见\",\"SYS-DEVICE-025\":\"设备Cookie不符\",\"SYS-DEVICE-026\":\"设备Cookie缺失\",\"SYS-DEVICE-027\":\"重放设备校验失败\",\"SYS-DEVICE-028\":\"重放设备探针不可用\",\"SYS-DEVICE-029\":\"重放设备探针失败\",\"SYS-DEVICE-030\":\"重放设备探针响应无效\",\"SYS-DEVICE-031\":\"重放探针会话不符\",\"SYS-DEVICE-032\":\"重放探针传输不符\",\"SYS-DEVICE-033\":\"重放探针模拟不符\",\"SYS-DEVICE-034\":\"设备重放密码缺失\",\"SYS-DEVICE-035\":\"重放密码验证未提交\",\"SYS-DEVICE-036\":\"重放认证会话缺失\",\"SYS-DEVICE-037\":\"注册来源驱动缺失\",\"SYS-DEVICE-038\":\"注册驱动不支持重放\",\"SALES-FIELD-001\":\"销售字段无效\",\"SALES-ITEM-404\":\"销售条目不存在\"}"),
	categoryLabels: {
		account: "账号异常",
		auth: "认证异常",
		browser: "浏览器异常",
		c2a: "凭据导入异常",
		configuration: "配置异常",
		email: "邮箱验证异常",
		external: "外部服务异常",
		internal: "本地执行异常",
		network: "网络异常",
		payment: "支付未完成",
		sub2api: "凭据同步异常",
		system: "任务协调异常",
		unknown: "原因未分类",
		user: "用户已停止",
		workflow: "流程未完成"
	},
	rules: [
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_proxy_dns$",
			label: "团队认证代理解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-005$",
			label: "团队认证代理解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_dns$",
			label: "团队认证域名解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-006$",
			label: "团队认证域名解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_connect$",
			label: "团队认证连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-007$",
			label: "团队认证连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_partial_response$",
			label: "团队认证响应不完整"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-018$",
			label: "团队认证响应不完整"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_timeout$",
			label: "团队认证请求超时"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-001$",
			label: "团队认证请求超时"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_tls$",
			label: "团队认证加密连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-002$",
			label: "团队认证加密连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_empty_response$",
			label: "团队认证响应缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-052$",
			label: "团队认证响应缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_send$",
			label: "团队认证发送中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-055$",
			label: "团队认证发送中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_connection$",
			label: "团队认证连接中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-003$",
			label: "团队认证连接中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_certificate$",
			label: "团队认证证书校验失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-004$",
			label: "团队认证证书校验失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_proxy$",
			label: "团队认证代理隧道失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-097$",
			label: "团队认证代理隧道失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_transport_error$",
			label: "团队认证网络请求失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-TEAM-AUTH-000$",
			label: "团队认证网络请求失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_http_rejected$",
			label: "团队认证请求被拒"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^team_auth_http_error$",
			label: "团队认证接口异常"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_proxy_dns$",
			label: "预检代理解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-005$",
			label: "预检代理解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_dns$",
			label: "预检域名解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-006$",
			label: "预检域名解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_connect$",
			label: "预检连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-007$",
			label: "预检连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_partial_response$",
			label: "预检响应不完整"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-018$",
			label: "预检响应不完整"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_timeout$",
			label: "预检请求超时"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-001$",
			label: "预检请求超时"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_tls$",
			label: "预检加密连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-002$",
			label: "预检加密连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_empty_response$",
			label: "预检响应缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-052$",
			label: "预检响应缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_send$",
			label: "预检发送中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-055$",
			label: "预检发送中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_connection$",
			label: "预检连接中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-003$",
			label: "预检连接中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_certificate$",
			label: "预检证书校验失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-004$",
			label: "预检证书校验失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_proxy$",
			label: "预检代理隧道失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-097$",
			label: "预检代理隧道失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_transport_error$",
			label: "预检网络请求失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PREFLIGHT-000$",
			label: "预检网络请求失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_http_rejected$",
			label: "预检请求被拒"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^network_preflight_http_error$",
			label: "预检接口异常"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_proxy_dns$",
			label: "密码预检代理解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-005$",
			label: "密码预检代理解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_dns$",
			label: "密码预检域名解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-006$",
			label: "密码预检域名解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_connect$",
			label: "密码预检连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-007$",
			label: "密码预检连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_partial_response$",
			label: "密码预检响应不完整"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-018$",
			label: "密码预检响应不完整"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_timeout$",
			label: "密码预检请求超时"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-001$",
			label: "密码预检请求超时"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_tls$",
			label: "密码预检加密连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-002$",
			label: "密码预检加密连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_empty_response$",
			label: "密码预检响应缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-052$",
			label: "密码预检响应缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_send$",
			label: "密码预检发送中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-055$",
			label: "密码预检发送中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_connection$",
			label: "密码预检连接中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-003$",
			label: "密码预检连接中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_certificate$",
			label: "密码预检证书校验失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-004$",
			label: "密码预检证书校验失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_proxy$",
			label: "密码预检代理隧道失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-097$",
			label: "密码预检代理隧道失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_transport_error$",
			label: "密码预检网络请求失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SENTINEL-000$",
			label: "密码预检网络请求失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_http_rejected$",
			label: "密码预检请求被拒"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_sentinel_http_error$",
			label: "密码预检接口异常"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_proxy_dns$",
			label: "密码代理解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-005$",
			label: "密码代理解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_dns$",
			label: "密码域名解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-006$",
			label: "密码域名解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_connect$",
			label: "密码连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-007$",
			label: "密码连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_partial_response$",
			label: "密码响应不完整"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-018$",
			label: "密码响应不完整"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_timeout$",
			label: "密码请求超时"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-001$",
			label: "密码请求超时"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_tls$",
			label: "密码加密连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-002$",
			label: "密码加密连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_empty_response$",
			label: "密码响应缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-052$",
			label: "密码响应缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_send$",
			label: "密码发送中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-055$",
			label: "密码发送中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_connection$",
			label: "密码连接中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-003$",
			label: "密码连接中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_certificate$",
			label: "密码证书校验失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-004$",
			label: "密码证书校验失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_proxy$",
			label: "密码代理隧道失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-097$",
			label: "密码代理隧道失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_transport_error$",
			label: "密码网络请求失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-PWD-000$",
			label: "密码网络请求失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_http_rejected$",
			label: "密码请求被拒"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_verify_http_error$",
			label: "密码接口异常"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_proxy_dns$",
			label: "双重验证代理解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-005$",
			label: "双重验证代理解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_dns$",
			label: "双重验证域名解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-006$",
			label: "双重验证域名解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_connect$",
			label: "双重验证连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-007$",
			label: "双重验证连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_partial_response$",
			label: "双重验证响应不完整"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-018$",
			label: "双重验证响应不完整"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_timeout$",
			label: "双重验证请求超时"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-001$",
			label: "双重验证请求超时"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_tls$",
			label: "双重验证加密连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-002$",
			label: "双重验证加密连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_empty_response$",
			label: "双重验证响应缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-052$",
			label: "双重验证响应缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_send$",
			label: "双重验证发送中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-055$",
			label: "双重验证发送中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_connection$",
			label: "双重验证连接中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-003$",
			label: "双重验证连接中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_certificate$",
			label: "双重验证证书校验失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-004$",
			label: "双重验证证书校验失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_proxy$",
			label: "双重验证代理隧道失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-097$",
			label: "双重验证代理隧道失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_transport_error$",
			label: "双重验证网络请求失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MFA-000$",
			label: "双重验证网络请求失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_http_rejected$",
			label: "双重验证请求被拒"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^mfa_verify_http_error$",
			label: "双重验证接口异常"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_proxy_dns$",
			label: "回调代理解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-005$",
			label: "回调代理解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_dns$",
			label: "回调域名解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-006$",
			label: "回调域名解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_connect$",
			label: "回调连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-007$",
			label: "回调连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_partial_response$",
			label: "回调响应不完整"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-018$",
			label: "回调响应不完整"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_timeout$",
			label: "回调请求超时"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-001$",
			label: "回调请求超时"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_tls$",
			label: "回调加密连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-002$",
			label: "回调加密连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_empty_response$",
			label: "回调响应缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-052$",
			label: "回调响应缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_send$",
			label: "回调发送中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-055$",
			label: "回调发送中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_connection$",
			label: "回调连接中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-003$",
			label: "回调连接中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_certificate$",
			label: "回调证书校验失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-004$",
			label: "回调证书校验失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_proxy$",
			label: "回调代理隧道失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-097$",
			label: "回调代理隧道失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_transport_error$",
			label: "回调网络请求失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-CALLBACK-000$",
			label: "回调网络请求失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_http_rejected$",
			label: "回调请求被拒"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^oauth_callback_http_error$",
			label: "回调接口异常"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_proxy_dns$",
			label: "会话代理解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-005$",
			label: "会话代理解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_dns$",
			label: "会话域名解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-006$",
			label: "会话域名解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_connect$",
			label: "会话连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-007$",
			label: "会话连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_partial_response$",
			label: "会话响应不完整"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-018$",
			label: "会话响应不完整"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_timeout$",
			label: "会话请求超时"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-001$",
			label: "会话请求超时"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_tls$",
			label: "会话加密连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-002$",
			label: "会话加密连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_empty_response$",
			label: "会话响应缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-052$",
			label: "会话响应缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_send$",
			label: "会话发送中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-055$",
			label: "会话发送中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_connection$",
			label: "会话连接中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-003$",
			label: "会话连接中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_certificate$",
			label: "会话证书校验失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-004$",
			label: "会话证书校验失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_proxy$",
			label: "会话代理隧道失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-097$",
			label: "会话代理隧道失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_transport_error$",
			label: "会话网络请求失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-SESSION-READ-000$",
			label: "会话网络请求失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_http_rejected$",
			label: "会话请求被拒"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^session_fetch_http_error$",
			label: "会话接口异常"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_proxy_dns$",
			label: "收件代理解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-005$",
			label: "收件代理解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_dns$",
			label: "收件域名解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-006$",
			label: "收件域名解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_connect$",
			label: "收件连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-007$",
			label: "收件连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_partial_response$",
			label: "收件响应不完整"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-018$",
			label: "收件响应不完整"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_timeout$",
			label: "收件请求超时"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-001$",
			label: "收件请求超时"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_tls$",
			label: "收件加密连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-002$",
			label: "收件加密连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_empty_response$",
			label: "收件响应缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-052$",
			label: "收件响应缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_send$",
			label: "收件发送中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-055$",
			label: "收件发送中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_connection$",
			label: "收件连接中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-003$",
			label: "收件连接中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_certificate$",
			label: "收件证书校验失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-004$",
			label: "收件证书校验失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_proxy$",
			label: "收件代理隧道失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-097$",
			label: "收件代理隧道失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_transport_error$",
			label: "收件网络请求失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-MAILBOX-000$",
			label: "收件网络请求失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_http_rejected$",
			label: "收件请求被拒"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_http_error$",
			label: "收件接口异常"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_proxy_dns$",
			label: "发码代理解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-005$",
			label: "发码代理解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_dns$",
			label: "发码域名解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-006$",
			label: "发码域名解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_connect$",
			label: "发码连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-007$",
			label: "发码连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_partial_response$",
			label: "发码响应不完整"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-018$",
			label: "发码响应不完整"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_timeout$",
			label: "发码请求超时"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-001$",
			label: "发码请求超时"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_tls$",
			label: "发码加密连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-002$",
			label: "发码加密连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_empty_response$",
			label: "发码响应缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-052$",
			label: "发码响应缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_send$",
			label: "发码发送中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-055$",
			label: "发码发送中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_connection$",
			label: "发码连接中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-003$",
			label: "发码连接中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_certificate$",
			label: "发码证书校验失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-004$",
			label: "发码证书校验失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_proxy$",
			label: "发码代理隧道失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-097$",
			label: "发码代理隧道失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_transport_error$",
			label: "发码网络请求失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-SEND-000$",
			label: "发码网络请求失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_http_rejected$",
			label: "发码请求被拒"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_send_http_error$",
			label: "发码接口异常"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_proxy_dns$",
			label: "验码代理解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-005$",
			label: "验码代理解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_dns$",
			label: "验码域名解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-006$",
			label: "验码域名解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_connect$",
			label: "验码连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-007$",
			label: "验码连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_partial_response$",
			label: "验码响应不完整"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-018$",
			label: "验码响应不完整"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_timeout$",
			label: "验码请求超时"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-001$",
			label: "验码请求超时"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_tls$",
			label: "验码加密连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-002$",
			label: "验码加密连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_empty_response$",
			label: "验码响应缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-052$",
			label: "验码响应缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_send$",
			label: "验码发送中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-055$",
			label: "验码发送中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_connection$",
			label: "验码连接中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-003$",
			label: "验码连接中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_certificate$",
			label: "验码证书校验失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-004$",
			label: "验码证书校验失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_proxy$",
			label: "验码代理隧道失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-097$",
			label: "验码代理隧道失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_transport_error$",
			label: "验码网络请求失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-OTP-VALIDATE-000$",
			label: "验码网络请求失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_http_rejected$",
			label: "验码请求被拒"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^email_otp_validate_http_error$",
			label: "验码接口异常"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_proxy_dns$",
			label: "浏览器代理解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-005$",
			label: "浏览器代理解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_dns$",
			label: "浏览器域名解析失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-006$",
			label: "浏览器域名解析失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_connect$",
			label: "浏览器连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-007$",
			label: "浏览器连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_partial_response$",
			label: "浏览器响应不完整"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-018$",
			label: "浏览器响应不完整"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_timeout$",
			label: "浏览器请求超时"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-001$",
			label: "浏览器请求超时"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_tls$",
			label: "浏览器加密连接失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-002$",
			label: "浏览器加密连接失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_empty_response$",
			label: "浏览器响应缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-052$",
			label: "浏览器响应缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_send$",
			label: "浏览器发送中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-055$",
			label: "浏览器发送中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_connection$",
			label: "浏览器连接中断"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-003$",
			label: "浏览器连接中断"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_certificate$",
			label: "浏览器证书校验失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-004$",
			label: "浏览器证书校验失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_proxy$",
			label: "浏览器代理隧道失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-097$",
			label: "浏览器代理隧道失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_transport_error$",
			label: "浏览器网络请求失败"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^NET-ROXY-AT-000$",
			label: "浏览器网络请求失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_http_rejected$",
			label: "浏览器请求被拒"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^roxy_at_http_error$",
			label: "浏览器接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-TEAM-AUTH-401$",
			label: "团队认证请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-TEAM-AUTH-403$",
			label: "团队认证请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-TEAM-AUTH-429$",
			label: "团队认证请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-TEAM-AUTH-5[0-9]{2}$",
			label: "团队认证服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-TEAM-AUTH-4[0-9]{2}$",
			label: "团队认证接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-PREFLIGHT-401$",
			label: "预检请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-PREFLIGHT-403$",
			label: "预检请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-PREFLIGHT-429$",
			label: "预检请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-PREFLIGHT-5[0-9]{2}$",
			label: "预检服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-PREFLIGHT-4[0-9]{2}$",
			label: "预检接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-SENTINEL-401$",
			label: "密码预检请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-SENTINEL-403$",
			label: "密码预检请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-SENTINEL-429$",
			label: "密码预检请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-SENTINEL-5[0-9]{2}$",
			label: "密码预检服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-SENTINEL-4[0-9]{2}$",
			label: "密码预检接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-PWD-401$",
			label: "密码请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-PWD-403$",
			label: "密码请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-PWD-429$",
			label: "密码请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-PWD-5[0-9]{2}$",
			label: "密码服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-PWD-4[0-9]{2}$",
			label: "密码接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-MFA-401$",
			label: "双重验证请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-MFA-403$",
			label: "双重验证请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-MFA-429$",
			label: "双重验证请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-MFA-5[0-9]{2}$",
			label: "双重验证服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-MFA-4[0-9]{2}$",
			label: "双重验证接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-CALLBACK-401$",
			label: "回调请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-CALLBACK-403$",
			label: "回调请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-CALLBACK-429$",
			label: "回调请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-CALLBACK-5[0-9]{2}$",
			label: "回调服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-CALLBACK-4[0-9]{2}$",
			label: "回调接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-SESSION-401$",
			label: "会话请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-SESSION-403$",
			label: "会话请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-SESSION-429$",
			label: "会话请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-SESSION-5[0-9]{2}$",
			label: "会话服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-SESSION-4[0-9]{2}$",
			label: "会话接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^MAIL-OTP-HTTP-401$",
			label: "收件请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^MAIL-OTP-HTTP-403$",
			label: "收件请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^MAIL-OTP-HTTP-429$",
			label: "收件请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^MAIL-OTP-HTTP-5[0-9]{2}$",
			label: "收件服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^MAIL-OTP-HTTP-4[0-9]{2}$",
			label: "收件接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-OTP-SEND-401$",
			label: "发码请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-OTP-SEND-403$",
			label: "发码请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-OTP-SEND-429$",
			label: "发码请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-OTP-SEND-5[0-9]{2}$",
			label: "发码服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-OTP-SEND-4[0-9]{2}$",
			label: "发码接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-OTP-VALIDATE-401$",
			label: "验码请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-OTP-VALIDATE-403$",
			label: "验码请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-OTP-VALIDATE-429$",
			label: "验码请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-OTP-VALIDATE-5[0-9]{2}$",
			label: "验码服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-OTP-VALIDATE-4[0-9]{2}$",
			label: "验码接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-ROXY-AT-401$",
			label: "浏览器请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-ROXY-AT-403$",
			label: "浏览器请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-ROXY-AT-429$",
			label: "浏览器请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-ROXY-AT-5[0-9]{2}$",
			label: "浏览器服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-ROXY-AT-4[0-9]{2}$",
			label: "浏览器接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-REG-401$",
			label: "注册请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-REG-403$",
			label: "注册请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-REG-429$",
			label: "注册请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-REG-5[0-9]{2}$",
			label: "注册服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-REG-4[0-9]{2}$",
			label: "注册接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-AUTH-401$",
			label: "授权请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-AUTH-403$",
			label: "授权请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-AUTH-429$",
			label: "授权请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-AUTH-5[0-9]{2}$",
			label: "授权服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-AUTH-4[0-9]{2}$",
			label: "授权接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-EXTRACT-401$",
			label: "提链请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-EXTRACT-403$",
			label: "提链请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-EXTRACT-429$",
			label: "提链请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-EXTRACT-5[0-9]{2}$",
			label: "提链服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^OA-EXTRACT-4[0-9]{2}$",
			label: "提链接口异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^LINK-HTTP-401$",
			label: "提链请求未授权"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^LINK-HTTP-403$",
			label: "提链请求被禁止"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^LINK-HTTP-429$",
			label: "提链请求受限流"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^LINK-HTTP-5[0-9]{2}$",
			label: "提链服务端异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^LINK-HTTP-4[0-9]{2}$",
			label: "提链接口异常"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^[a-z][a-z0-9_]*_failure_diagnostics_missing$",
			label: "失败诊断缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^[a-z][a-z0-9_]*_receipt_missing$",
			label: "执行回执缺失"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^password_recovery_database_[a-z0-9_]+$",
			label: "恢复检查点存储失败"
		},
		{
			fields: [
				"cause_code",
				"code",
				"error_code"
			],
			pattern: "^workflow\\.password_recovery\\.[a-z0-9_]+$",
			label: "密码恢复流程异常"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^SYS-DIAG-[A-Z0-9-]+$",
			label: "失败诊断缺失"
		},
		{
			fields: ["cause_display_code", "display_code"],
			pattern: "^[A-Z][A-Z0-9-]*-RECEIPT(?:-[0-9]+)?$",
			label: "执行回执缺失"
		}
	],
	fallback: "原因未分类"
}, t = {
	version: 1,
	maxLength: 10,
	reasonLabels: /* @__PURE__ */ JSON.parse("{\"browser_unavailable_on_deployment\":\"浏览器未配置\",\"configuration.invalid\":\"配置无效\",\"configuration.missing\":\"配置缺失\",\"plan_config_invalid\":\"套餐查询配置异常\",\"roxy_not_configured\":\"浏览器连接配置缺失\",\"sentinel_rs_binary_unavailable\":\"内核不可用\",\"butler_configuration_invalid\":\"邮箱连接配置无效\",\"butler_credentials_missing\":\"邮箱连接凭据缺失\",\"external.c2a.configuration\":\"集成配置无效\",\"external.sub2api.configuration\":\"集成配置无效\",\"external.roxy_capacity\":\"浏览器额度不足\",\"account_busy\":\"账号正被占用\",\"active_lease_limit\":\"邮箱租约已达上限\",\"allocation_busy\":\"邮箱分配繁忙\",\"inventory_exhausted\":\"邮箱库存不足\",\"local_email_inventory_empty\":\"本地邮箱库存为空\",\"proxy_supply_exhausted\":\"查询国代理库存不足\",\"provider_unavailable\":\"邮箱来源不可用\",\"account_action_route_unavailable\":\"账号线路不可用\",\"external.proxy\":\"代理获取失败\",\"external.email.email_butler_prepare\":\"邮箱准备失败\",\"account_action_route_exhausted\":\"账号换线次数耗尽\",\"external.network.registration_timeout\":\"注册认证超时\",\"browser_http2_ping_failed\":\"浏览器连接保活失败\",\"butler_transport_connection\":\"邮箱服务连接失败\",\"butler_transport_timeout\":\"邮箱服务请求超时\",\"network_connection_failed\":\"套餐网络连接失败\",\"network_dns_failed\":\"套餐域名解析失败\",\"network_tls_failed\":\"套餐加密连接失败\",\"timeout\":\"套餐查询超时\",\"proxy_connect_failed\":\"代理连接失败\",\"proxy_tunnel_failed\":\"代理隧道连接失败\",\"roxy_proxy_tunnel_failed\":\"浏览器代理隧道失败\",\"protocol_auth_transport_failed\":\"协议认证传输失败\",\"protocol_post_otp_transport_failed\":\"验证码后认证网络失败\",\"protocol_preauth_transport_failed\":\"协议前置网络失败\",\"protocol_unmapped_request_transport_failed\":\"未映射请求传输失败\",\"at_refresh_network_budget_exhausted\":\"刷新网络恢复超时\",\"password_setup_protocol_network_error\":\"补密码登录网络失败\",\"external.network\":\"网络服务异常\",\"external.network.mfa_transport\":\"双重验证网络异常\",\"external.c2a.transport\":\"集成网络异常\",\"external.sub2api.transport\":\"集成网络异常\",\"butler_transport_failed\":\"邮箱网络传输失败\",\"mfa_network_error\":\"双重验证网络失败\",\"password_setup_network_failed\":\"补密码网络失败\",\"protocol_network_error\":\"协议认证网络失败\",\"external.openai.auth_reauth_required\":\"需要重新登录\",\"external.openai.credential_expired\":\"授权已失效\",\"external.openai.email_change_recent_login\":\"换绑认证失败\",\"access_token_expired\":\"返回凭据已过期\",\"access_token_missing\":\"账号凭据缺失\",\"auth_cloudflare_challenge\":\"认证挑战受阻\",\"auth_context_ambiguous\":\"认证上下文冲突\",\"auth_context_missing\":\"登录上下文缺失\",\"invalid_api_key\":\"邮箱密钥无效\",\"permission_denied\":\"邮箱操作权限不足\",\"password_rejected\":\"账号密码被拒\",\"mfa_rejected\":\"双重验证被拒\",\"totp_rejected\":\"动态验证码被拒\",\"mfa_secret_missing\":\"双重验证密钥缺失\",\"mfa_secret_invalid\":\"双重验证密钥无效\",\"password_missing\":\"本地密码缺失\",\"session_identity_mismatch\":\"认证会话身份不符\",\"token_http_401\":\"套餐凭据未通过验证\",\"token_local_expired\":\"本地凭据已过期\",\"token_missing\":\"套餐凭据缺失\",\"external.c2a.auth\":\"集成鉴权失败\",\"external.c2a.credential\":\"集成凭据异常\",\"external.c2a.identity\":\"集成身份不符\",\"external.sub2api.auth\":\"集成鉴权失败\",\"external.sub2api.credential\":\"集成凭据异常\",\"external.sub2api.identity\":\"集成身份不符\",\"external.openai.auth_route_rejected\":\"授权路由被拒\",\"auth_route_rejected\":\"授权路由被拒\",\"password_setup_auth_failed\":\"补密码认证未完成\",\"protocol_session_incomplete\":\"注册后登录态未取得\",\"token_expired_or_rejected\":\"凭据失效原因未确认\",\"account.deactivated\":\"账号已停用\",\"account.email_already_used\":\"邮箱已被使用\",\"account.email_matches_current\":\"邮箱未变化\",\"external.email.account_missing\":\"邮箱账号不存在\",\"external.openai.email_change_account_too_new\":\"账号注册时间不足\",\"account_create_user_already_exists\":\"账号已存在会话未完成\",\"account_profile_required\":\"账号资料待补全\",\"profile_completion_required\":\"账号资料待补全\",\"password_setup_already_set\":\"账号已有密码\",\"password_change_required\":\"需要修改密码\",\"account.target_unavailable\":\"目标不可用\",\"external.email.service_unavailable\":\"邮箱服务不可用\",\"external.openai.email_domain_rejected\":\"邮箱域名被拒\",\"plan_http_rate_limited\":\"套餐请求受限流\",\"plan_http_server_error\":\"套餐服务端异常\",\"account_action_rate_limited\":\"账号请求受限流\",\"password_reset_rate_limited\":\"重置被限流\",\"password_setup_rate_limited\":\"补密码请求受限流\",\"c2a_rate_limited\":\"凭据导入请求受限流\",\"c2a_remote_rate_limited\":\"远端账号限流中\",\"rate_limited\":\"邮箱请求受限流\",\"team_invite_rate_limited\":\"邀请限流\",\"team_role_change_rate_limited\":\"角色调整限流\",\"team_member_leave_rate_limited\":\"成员退出限流\",\"butler_response_not_json\":\"邮箱响应解析失败\",\"butler_response_invalid\":\"邮箱响应格式无效\",\"external.email\":\"邮箱服务异常\",\"external.openai\":\"上游服务异常\",\"external.roxy\":\"浏览器服务异常\",\"external.extract_link.rejected\":\"提链请求被拒\",\"external.openai.account_creation_rejected\":\"账号创建被拒\",\"external.openai.registration_rejected\":\"注册请求被拒\",\"external.openai.email_change_rejected\":\"邮箱换绑被拒\",\"external.openai.email_change_forbidden\":\"当前会话禁止换绑\",\"external.openai.plan_forbidden\":\"套餐请求被拒\",\"external.c2a.contract\":\"集成回执异常\",\"external.c2a.http\":\"集成接口异常\",\"external.c2a.remote_rejected\":\"集成请求被拒\",\"external.c2a.safety\":\"远端策略待核验\",\"external.sub2api.contract\":\"集成回执异常\",\"external.sub2api.http\":\"集成接口异常\",\"external.sub2api.remote_rejected\":\"集成请求被拒\",\"external.sub2api.safety\":\"远端策略待核验\",\"account_action_http_rejected\":\"账号请求被拒\",\"plan_http_error\":\"套餐接口异常\",\"plan_http_forbidden\":\"套餐请求被拒\",\"protocol_auth_http_failed\":\"协议认证接口异常\",\"mfa_issue_challenge_invalid_response\":\"双重验证挑战无效\",\"mfa_verify_invalid_response\":\"双重验证响应无效\",\"workflow.password_entry_not_hydrated\":\"密码页未加载\",\"workflow.password_entry_not_offered\":\"密码入口缺失\",\"workflow.password_entry_recovery_exhausted\":\"密码页恢复失败\",\"workflow.password_settings_entry_unavailable\":\"密码设置入口缺失\",\"workflow.unsupported\":\"功能不支持\",\"auth_page_unknown\":\"认证页面未识别\",\"auth_redirect_invalid\":\"认证跳转目标无效\",\"auth_redirect_limit\":\"认证跳转超限\",\"mfa_enrollment_page_error\":\"双重验证页面错误\",\"mfa_enrollment_step_changed\":\"双重验证步骤已变化\",\"mfa_enrollment_unsupported\":\"双重验证步骤不支持\",\"password_setup_page_not_ready\":\"密码设置页未就绪\",\"password_setup_page_unexpected\":\"补密码页面不符\",\"workflow.page_state\":\"页面未推进\",\"workflow.verification\":\"验证流程失败\",\"external.openai.email_change_failed\":\"邮箱换绑失败\",\"external.openai.email_change_incomplete\":\"邮箱换绑未完成\",\"account_setup_step_not_completed\":\"账号配置尚未完成\",\"account_setup_step_not_executed\":\"账号配置尚未执行\",\"at_refresh_failed\":\"自动刷新凭据失败\",\"auth_navigation_failed\":\"认证页面请求未完成\",\"auth_operation_timeout\":\"认证页面操作超时\",\"browser_auth_navigation_failed\":\"认证页面导航失败\",\"browser_stage_timeout\":\"浏览器阶段超时\",\"email_otp_failed\":\"邮箱验证未完成\",\"mfa_issue_challenge_failed\":\"双重验证发起失败\",\"mfa_verify_failed\":\"双重验证未完成\",\"password_setup_email_otp_failed\":\"补密码邮箱验证未完成\",\"twofa_setup_failed\":\"双重验证设置未完成\",\"internal.storage\":\"数据存储异常\",\"internal.code\":\"本地代码错误\",\"internal.browser\":\"浏览器自动化异常\",\"internal.request_prepare\":\"请求准备失败\",\"account_setup_local_commit_failed\":\"账号配置写回未完成\",\"c2a_scan_storage_unavailable\":\"巡检存储不可用\",\"password_reset_checkpoint_failed\":\"密码检查点失败\",\"password_recovery_database_error\":\"恢复检查点存储失败\",\"refresh_local_commit_failed\":\"凭据刷新写回未完成\",\"registration_checkpoint_failed\":\"注册检查点写入失败\",\"scheduler_store_unavailable\":\"调度存储不可用\",\"external.c2a.local_execution\":\"本地执行异常\",\"external.c2a.local_writeback\":\"本地写回未完成\",\"external.sub2api.local_execution\":\"本地执行异常\",\"external.sub2api.local_writeback\":\"本地写回未完成\",\"password_setup_runtime_failed\":\"补密码执行异常\",\"refresh_driver_exception\":\"凭据刷新执行异常\",\"request_unknown\":\"请求结果未确认\",\"account_action_request_unknown\":\"账号请求待确认\",\"external.c2a.confirmation\":\"集成回执未确认\",\"external.sub2api.confirmation\":\"集成回执未确认\",\"password_reset_request_unknown\":\"重置结果未知\",\"password_reset_unconfirmed\":\"重置未确认\",\"password_result_unknown\":\"密码提交未确认\",\"password_setup_previous_result_unknown\":\"上次密码回执缺失\",\"password_setup_request_unknown\":\"补密码结果未确认\",\"password_setup_result_unconfirmed\":\"密码设置未确认\",\"plan_country_mixed_failures\":\"多类套餐查询失败\",\"registration_profile_submission_unresolved\":\"资料提交待确认\",\"user_register_result_unknown\":\"账号创建结果未确认\",\"unknown.unclassified\":\"诊断证据不足\",\"adapter_operation_unmapped\":\"任务操作未登记\",\"adapter_status_unmapped\":\"任务状态未登记\",\"c2a_remote_diagnostic_missing\":\"远端诊断缺失\",\"email_otp_evidence_missing\":\"邮箱验证证据不足\",\"password_recovery_cause_unregistered\":\"恢复原因未登记\",\"plan_country_queries_failed\":\"逐国套餐证据不足\",\"plan_result_confirmation_missing\":\"套餐结果确认缺失\",\"protocol_failure_evidence_missing\":\"协议失败证据不足\",\"protocol_v2_unknown_error\":\"协议认证证据不足\",\"protocol_v3_unknown_error\":\"协议认证证据不足\",\"protocol_rust_unknown_error\":\"Rust 认证未确认\",\"refresh_confirmation_missing\":\"凭据刷新确认缺失\",\"setup_confirmation_missing\":\"账号配置回执缺失\",\"service.interrupted\":\"服务重启中断\",\"user.interrupted\":\"任务已取消\",\"task.pending\":\"等待执行\",\"worker_interrupted\":\"执行进程中断\",\"refresh_cancelled\":\"凭据刷新已取消\",\"external.c2a.local_policy\":\"本地策略限制\",\"external.sub2api.local_policy\":\"本地策略限制\",\"workflow.retry_blocked\":\"原邮箱无法重试\",\"batch_capacity\":\"等待批次空位\",\"batch_paused\":\"批次已暂停\",\"not_due\":\"等待计划时间\",\"permit_owner_lost\":\"执行许可归属已变化\",\"provider_capacity\":\"等待平台空位\",\"remote_order_capacity\":\"等待远端订单名额\",\"resource_capacity\":\"等待资源空位\",\"type_capacity\":\"等待本类空位\",\"selection_expired\":\"批量名单已过期\",\"password_setup_unsupported\":\"添加密码未完成\",\"email_change_verify_prepare_failed\":\"新邮箱验证准备失败\",\"password_setup_access_token_missing\":\"补密码凭据缺失\",\"password_setup_mfa_factor_missing\":\"补密码验证挑战缺失\",\"password_setup_mfa_rejected\":\"补密码双重验证被拒\",\"password_setup_mfa_secret_invalid\":\"补密码验证密钥无效\",\"password_setup_mfa_secret_missing\":\"补密码需双重验证\",\"password_setup_password_rejected\":\"补密码原密码被拒\",\"password_setup_session_expired\":\"补密码会话已失效\",\"password_setup_session_missing\":\"补密码会话缺失\",\"password_setup_execution_fence_missing\":\"补密码执行租约缺失\",\"password_setup_input_invalid\":\"补密码输入无效\",\"password_reset_execution_fence_missing\":\"改密执行租约缺失\",\"password_setup_sentinel_failed\":\"补密码预检失败\",\"password_setup_http_rejected\":\"补密码请求被拒\",\"password_setup_security_check\":\"补密码安全校验失败\",\"password_setup_csrf_missing\":\"补密码认证状态缺失\",\"password_setup_redirect_invalid\":\"补密码跳转无效\",\"password_setup_redirect_limit\":\"补密码跳转超限\",\"password_setup_untrusted_redirect\":\"补密码跳转不可信\",\"password_setup_otp_context_changed\":\"补密码验证码会话变化\",\"password_setup_otp_context_invalid\":\"补密码验证码会话不符\",\"password_setup_otp_invalid\":\"补密码验证码无效\",\"password_setup_otp_rejected\":\"补密码验证码被拒\",\"password_setup_otp_unavailable\":\"补密码验证码未取得\",\"password_setup_password_reset_required\":\"需要重置密码\",\"password_setup_oauth_callback_failed\":\"补密码回调未完成\",\"password_setup_session_cooling_down\":\"补密码会话冷却中\",\"password_setup_unconfirmed\":\"补密码回执缺失\",\"password_setup_otp_send_unconfirmed\":\"补密码发码回执缺失\",\"password_setup_response_invalid\":\"补密码响应无效\",\"country_attempts_exhausted\":\"国家查询次数耗尽\",\"country_deadline_exhausted\":\"国家查询期限已到\",\"proxy_country_mismatch\":\"代理出口国家不符\",\"account_reference_mismatch\":\"本地账号邮箱不符\",\"email_verification_required\":\"仍需邮箱验证\",\"identity_mismatch\":\"认证账号身份不符\",\"identity_unconfirmed\":\"认证账号身份未确认\",\"mfa_code_missing\":\"双重验证码缺失\",\"mfa_factor_missing\":\"双重验证方式缺失\",\"untrusted_auth_url\":\"认证地址不可信\",\"workspace_ambiguous\":\"目标工作区不明确\",\"workspace_missing\":\"可用工作区缺失\",\"auth_challenge_loop\":\"认证挑战重复\",\"password_entry_navigation_failed\":\"密码入口进入失败\",\"password_login_unavailable\":\"密码登录不可用\",\"password_page_error\":\"密码登录页错误\",\"passwordless_fallback_unavailable\":\"邮箱免密兜底不可用\",\"roxy_login_page_not_ready\":\"浏览器登录页未就绪\",\"oauth_callback_failed\":\"授权回调未完成\",\"password_rejected_email_fallback_failed\":\"密码与邮箱登录失败\",\"password_sentinel_failed\":\"密码认证预检失败\",\"roxy_login_failed\":\"浏览器登录未完成\",\"roxy_navigation_failed\":\"浏览器登录页加载失败\",\"roxy_session_fetch_failed\":\"浏览器会话读取失败\",\"session_fetch_failed\":\"登录会话读取失败\",\"workspace_select_failed\":\"工作区选择未完成\",\"roxy_login_page_timeout\":\"浏览器登录页超时\",\"roxy_login_preflight_timeout\":\"浏览器登录预检超时\",\"roxy_password_prepare_timeout\":\"密码表单准备超时\",\"cached_session_network_failed\":\"会话复用网络失败\",\"network_preflight_failed\":\"认证线路预检失败\",\"cached_session_invalid_response\":\"会话复用响应无效\",\"email_otp_validate_invalid_response\":\"邮箱验证码响应无效\",\"password_verify_invalid_response\":\"密码验证响应无效\",\"refresh_result_invalid\":\"凭据刷新结果无效\",\"response_invalid\":\"套餐响应格式无效\",\"session_invalid_response\":\"登录会话响应无效\",\"workspace_select_invalid_response\":\"工作区选择响应无效\",\"cached_session_http_failed\":\"会话复用请求异常\",\"email_otp_send_failed\":\"验证码发送失败\",\"email_otp_validate_failed\":\"邮箱验证码提交未完成\",\"oauth_callback_rejected\":\"授权回调被拒\",\"password_verify_failed\":\"密码验证未完成\",\"roxy_login_preflight_failed\":\"浏览器登录预检失败\",\"roxy_driver_attach_failed\":\"浏览器调试连接失败\",\"roxy_profile_open_failed\":\"浏览器环境启动失败\",\"roxy_authenticated_callback_failed\":\"登录后账号处理失败\",\"email_submit_unconfirmed\":\"邮箱提交未确认\",\"remote_response_missing\":\"远端响应缺失\",\"response_missing\":\"套餐响应缺失\",\"detail_incomplete\":\"套餐诊断证据不足\",\"email_otp_no_mail\":\"验证码等待超时\",\"email_otp_timeout\":\"验证码等待超时\",\"signal_scan_unsupported\":\"封号扫描不支持\",\"c2a_account_deactivated\":\"关联账号已停用\",\"c2a_remote_account_deactivated\":\"远端账号已停用\",\"sub2api_account_deactivated\":\"关联账号已停用\",\"c2a_auth_rejected\":\"凭据导入鉴权失败\",\"c2a_local_access_token_missing\":\"本地同步凭据缺失\",\"c2a_local_account_ambiguous\":\"本地账号匹配不唯一\",\"c2a_local_at_expired\":\"本地凭据已过期\",\"c2a_local_at_identity_mismatch\":\"本地凭据身份不符\",\"c2a_local_at_missing\":\"本地导入凭据缺失\",\"c2a_local_at_unverified\":\"本地凭据未核验\",\"c2a_local_identity_changed\":\"本地账号邮箱已变化\",\"c2a_refresh_token_unchanged\":\"新凭据未确认保存\",\"c2a_remote_access_token_missing\":\"远端凭据读取缺失\",\"c2a_remote_account_identity_changed\":\"远端邮箱已变化\",\"c2a_remote_at_invalid\":\"远端凭据仍失效\",\"c2a_remote_token_conflict\":\"远端凭据归属冲突\",\"codex_workspace_ambiguous\":\"授权工作区冲突\",\"codex_workspace_mismatch\":\"授权工作区不符\",\"codex_workspace_missing\":\"授权工作区缺失\",\"codex_workspace_unconfirmed\":\"授权工作区待确认\",\"sub2api_account_ambiguous\":\"远端账号不唯一\",\"sub2api_account_identity_mismatch\":\"远端账号身份不符\",\"sub2api_auth_rejected\":\"凭据同步鉴权失败\",\"sub2api_credential_identity_mismatch\":\"本地凭据身份不符\",\"sub2api_credential_identity_missing\":\"凭据身份缺失\",\"sub2api_credential_invalid\":\"本地凭据无效\",\"sub2api_credential_missing\":\"本地凭据不存在\",\"sub2api_credential_reauthorization_required\":\"凭据需重新授权\",\"sub2api_oauth_incomplete\":\"账号授权未完成\",\"c2a_backend_changed\":\"凭据导入目标已变化\",\"c2a_config_invalid\":\"凭据导入配置无效\",\"codex_phone_verification_disabled\":\"手机接码已关闭\",\"sub2api_backend_changed\":\"凭据同步目标已变化\",\"sub2api_config_invalid\":\"凭据同步配置无效\",\"c2a_account_identity_invalid\":\"账号邮箱身份无效\",\"c2a_local_account_archived\":\"本地账号已归档\",\"c2a_local_account_id_invalid\":\"本地账号编号无效\",\"c2a_local_account_identity_invalid\":\"本地邮箱身份无效\",\"c2a_local_account_missing\":\"本地账号不存在\",\"c2a_manual_queue_busy\":\"凭据导入任务已存在\",\"c2a_refresh_attempts_exhausted\":\"刷新失败已达上限\",\"c2a_remote_account_disabled\":\"远端账号已禁用\",\"c2a_remote_verification_pending\":\"远端核验进行中\",\"c2a_repair_cancelled\":\"修复已取消\",\"c2a_repair_request_invalid\":\"修复请求标识缺失\",\"c2a_scan_in_progress\":\"巡检进行中\",\"sub2api_credential_generation_changed\":\"本地凭据版本已变化\",\"sub2api_target_archived\":\"关联账号已归档\",\"sub2api_sync_failed\":\"凭据同步未完成\",\"c2a_create_unconfirmed\":\"账号新建待确认\",\"c2a_update_unconfirmed\":\"凭据更新回执缺失\",\"c2a_upload_request_unknown\":\"上传回执未确认\",\"sub2api_sync_unconfirmed\":\"凭据同步回执缺失\",\"c2a_client_error\":\"凭据导入客户端异常\",\"c2a_manual_execution_failed\":\"凭据导入执行异常\",\"sub2api_client_error\":\"凭据同步客户端异常\",\"sub2api_manual_execution_failed\":\"凭据上传执行异常\",\"sub2api_sync_execution_error\":\"凭据补传执行异常\",\"c2a_local_receipt_writeback_failed\":\"远端已更新写回失败\",\"c2a_manual_queue_deferred\":\"凭据导入尚未入队\",\"c2a_manual_queue_failed\":\"凭据导入入队失败\",\"c2a_refresh_batch_failed\":\"批量刷新受理失败\",\"c2a_refresh_selection_failed\":\"刷新名单准备失败\",\"c2a_scan_queue_failed\":\"巡检任务入队失败\",\"c2a_status_unavailable\":\"巡检状态读取失败\",\"c2a_upload_queue_failed\":\"回传任务入队失败\",\"sub2api_association_read_failed\":\"本地关联读取失败\",\"sub2api_local_confirmation_conflict\":\"同步回执写回冲突\",\"sub2api_manual_local_writeback_failed\":\"上传本地写回未完成\",\"c2a_http_error\":\"凭据导入接口异常\",\"sub2api_http_error\":\"凭据同步接口异常\",\"c2a_account_ambiguous\":\"远端同邮箱账号不唯一\",\"c2a_account_missing\":\"远端同邮箱账号缺失\",\"c2a_create_rejected\":\"远端账号新建被拒\",\"c2a_pagination_limit\":\"凭据导入分页超限\",\"c2a_server_error\":\"凭据导入服务不可用\",\"c2a_refresh_result_missing\":\"刷新结果缺失\",\"c2a_remote_account_id_invalid\":\"远端账号编号无效\",\"c2a_remote_account_missing\":\"远端账号不存在\",\"c2a_remote_quota_exhausted\":\"远端账号额度不足\",\"c2a_response_invalid\":\"凭据导入响应无效\",\"c2a_scan_response_invalid\":\"巡检响应无效\",\"c2a_update_rejected\":\"凭据更新被拒\",\"c2a_upload_result_missing\":\"回传结果缺失\",\"sub2api_account_id_invalid\":\"远端账号编号无效\",\"sub2api_account_missing\":\"远端账号未找到\",\"sub2api_import_result_invalid\":\"凭据导入回执无效\",\"sub2api_operation_rejected\":\"凭据同步操作被拒\",\"sub2api_pagination_limit\":\"凭据同步分页超限\",\"sub2api_remote_deleted\":\"远端已删并解除关联\",\"sub2api_response_invalid\":\"凭据同步响应无效\",\"sub2api_upload_rejected\":\"凭据导入被拒\",\"c2a_request_failed\":\"凭据导入网络失败\",\"sub2api_request_failed\":\"凭据同步网络失败\",\"c2a_connection_failed\":\"凭据导入连接失败\",\"c2a_timeout\":\"凭据导入请求超时\",\"sub2api_connection_failed\":\"凭据同步连接失败\",\"sub2api_timeout\":\"凭据同步请求超时\",\"c2a_remote_temporarily_unavailable\":\"远端账号暂不可用\",\"c2a_remote_auto_removal_enabled\":\"远端自动清理已开启\",\"c2a_remote_policy_unverified\":\"远端清理策略未确认\",\"codex_consent_unverifiable\":\"授权确认页受阻\",\"sales_browser_unsupported\":\"部署不支持浏览器读取\",\"sales_executor_disabled\":\"销售执行端未配置\",\"sales_invalid_base_url\":\"销售地址无效\",\"sales_invalid_env_reference\":\"环境变量无效\",\"sales_invalid_sync_interval\":\"同步周期无效\",\"sales_platform_unsupported\":\"销售平台不支持\",\"shop_auth_missing\":\"店铺鉴权未配置\",\"shop_url_invalid\":\"店铺地址无效\",\"source_auth_missing\":\"来源鉴权未配置\",\"source_kind_invalid\":\"来源类型无效\",\"source_local_identity_invalid\":\"本地来源无效\",\"source_url_invalid\":\"来源地址无效\",\"extract_checkout_token_revoked\":\"结账凭据已撤销\",\"extract_token_revoked\":\"提链凭据已失效\",\"shop_auth_invalid\":\"店铺鉴权失败\",\"source_auth_invalid\":\"来源鉴权失败\",\"shop_executor_mismatch\":\"店铺执行端不匹配\",\"shop_identity_mismatch\":\"店铺身份不匹配\",\"sales_browser_permission_denied\":\"浏览器读取权限不足\",\"sales_browser_token_missing\":\"链动页面未登录\",\"sales_browser_multiple_accounts\":\"多个商户登录态需选择\",\"product_not_found\":\"商品不存在\",\"sales_product_not_found\":\"销售商品不存在\",\"sales_product_unavailable\":\"销售商品不可用\",\"sales_shop_not_found\":\"销售店铺不存在\",\"sales_source_disabled\":\"账号来源已停用\",\"sales_source_not_found\":\"账号来源不存在\",\"shop_not_found\":\"店铺不存在\",\"source_account_not_found\":\"来源账号不存在\",\"source_not_found\":\"来源不存在\",\"extract_certificate_error\":\"提链证书校验失败\",\"extract_connection_failed\":\"提链连接失败\",\"extract_provider_connection_error\":\"提链平台连接失败\",\"extract_provider_dns_error\":\"提链域名解析失败\",\"extract_request_timeout\":\"提链请求超时\",\"extract_tls_error\":\"提链加密连接失败\",\"shop_timeout\":\"店铺请求超时\",\"source_timeout\":\"来源请求超时\",\"extract_create_transport_error\":\"提链网络中断\",\"extract_provider_request_error\":\"提链请求异常\",\"shop_network_error\":\"店铺网络异常\",\"source_network_error\":\"来源网络异常\",\"extract_country_mismatch\":\"账单国家不符\",\"extract_nonzero_amount\":\"应付金额非零\",\"extract_promotion_not_applied\":\"优惠未生效\",\"historical_listing_invalid_status\":\"历史上架状态无效\",\"sales_shop_archived\":\"店铺已归档\",\"sold_listing_immutable\":\"已售条目不可改\",\"sold_status_immutable\":\"已售状态不可改\",\"sales_item_released\":\"销售条目已释放\",\"sales_release_sold\":\"销售条目已有订单事实\",\"sales_readd_requires_reconciliation\":\"重新加入前需核对历史\",\"extract_cdk_invalid\":\"提链兑换码无效\",\"extract_checkout_risk_blocked\":\"结账被风控拦截\",\"extract_checkout_unusual_activity\":\"结账异常活动\",\"extract_create_invalid_json\":\"提链响应解析失败\",\"extract_order_not_found\":\"提链原单未找到\",\"extract_payment_approval_blocked\":\"支付审批受阻\",\"extract_payment_method_failed\":\"支付方式设置失败\",\"extract_upi_rejected\":\"支付确认被拒\",\"shop_import_rejected\":\"库存导入被拒\",\"shop_protocol_error\":\"店铺协议异常\",\"shop_response_incomplete\":\"店铺响应不完整\",\"shop_response_invalid\":\"店铺响应无效\",\"source_protocol_error\":\"来源协议异常\",\"source_response_incomplete\":\"来源响应不完整\",\"source_response_invalid\":\"来源响应无效\",\"extract_approval_query_failed\":\"支付结果查询失败\",\"extract_checkout_blocked\":\"结账审批受阻\",\"extract_payment_blocked\":\"支付确认受阻\",\"extract_payment_submit_failed\":\"支付提交失败\",\"extract_provider_failed\":\"平台提链失败\",\"extract_provider_response_error\":\"提链响应无效\",\"extract_provider_task_failed\":\"平台任务失败\",\"extract_sentinel_failed\":\"安全校验异常\",\"shop_http_error\":\"店铺接口异常\",\"source_http_error\":\"来源接口异常\",\"extract_create_http_unknown\":\"提链接口异常\",\"extract_create_missing_job_id\":\"提链任务编号缺失\",\"extract_provider_response_missing\":\"提链请求无响应\",\"payment_provider_response_missing\":\"支付请求无响应\",\"external_inventory_conflict\":\"外部库存冲突\",\"external_inventory_immutable\":\"外部库存不可改\",\"historical_listing_already_bound\":\"历史条目已有归属\",\"invalid_listing_binding\":\"上架绑定无效\",\"invalid_source_id\":\"来源编号无效\",\"invalid_status\":\"销售状态无效\",\"listing_binding_immutable\":\"商品绑定不可改\",\"listing_fingerprint_conflict\":\"交付材料冲突\",\"listing_intent_active\":\"上架意图待确认\",\"listing_intent_changed\":\"上架意图已变化\",\"listing_intent_missing\":\"上架意图缺失\",\"listing_inventory_conflict\":\"库存已冲突\",\"listing_inventory_unconfirmed\":\"库存未确认\",\"listing_material_changed\":\"交付材料已变化\",\"listing_material_email_mismatch\":\"交付邮箱不匹配\",\"listing_material_immutable\":\"交付材料不可改\",\"listing_material_incomplete\":\"交付资料不完整\",\"listing_material_unavailable\":\"交付资料不可用\",\"listing_order_conflict\":\"订单已冲突\",\"listing_state_conflict\":\"上架状态冲突\",\"listing_target_changed\":\"上架目标已变化\",\"listing_target_immutable\":\"上架目标不可改\",\"listing_target_unbound\":\"上架目标未绑定\",\"order_ref_conflict\":\"订单号冲突\",\"product_shop_mismatch\":\"商品店铺不匹配\",\"sales_invalid_body\":\"请求体无效\",\"sales_invalid_field\":\"销售字段无效\",\"sales_invalid_ids\":\"销售条目编号无效\",\"sales_invalid_price\":\"销售价格无效\",\"sales_invalid_query\":\"查询参数无效\",\"sales_invalid_request_key\":\"销售请求标识无效\",\"sales_invalid_sold_at\":\"售出时间无效\",\"sales_invalid_source_id\":\"来源编号无效\",\"sales_invalid_status\":\"销售状态无效\",\"sales_request_conflict\":\"销售请求冲突\",\"sales_task_action_invalid\":\"销售任务操作无效\",\"shop_config_busy\":\"店铺配置繁忙\",\"shop_configuration_changed\":\"店铺配置已变化\",\"sales_release_busy\":\"销售释放等待任务结束\",\"sales_release_inventory_present\":\"平台库存尚未撤回\",\"shop_delete_busy\":\"店铺删除繁忙\",\"source_archive_unconfirmed\":\"来源归档未确认\",\"source_configuration_changed\":\"来源配置已变\",\"source_identity_immutable\":\"来源身份不可改\",\"source_match_ambiguous\":\"来源匹配不唯一\",\"source_match_not_found\":\"来源账号未找到\",\"source_match_unavailable\":\"来源匹配不可用\",\"extract_order_no_progress\":\"提链原单无进展\",\"extract_order_polling_timeout\":\"提链续查超时\",\"extract_order_query_failures\":\"提链原单查询失败\",\"sales_browser_tab_missing\":\"未打开链动页面\",\"source_archive_failed\":\"来源账号归档失败\",\"sales_task_retry_failed\":\"销售任务重试失败\",\"listing_decryption_failed\":\"交付材料解密失败\",\"listing_encryption_unavailable\":\"交付材料加密失败\",\"sales_scheduler_storage_failed\":\"调度存储失败\",\"sales_task_submission_failed\":\"销售任务入队失败\",\"sales_browser_unavailable\":\"Chrome不可用\",\"sales_browser_timeout\":\"浏览器读取超时\",\"sales_browser_response_invalid\":\"浏览器返回内容无效\",\"team_auth_token_revoked\":\"团队AT已撤销\",\"team_auth_context_invalid\":\"认证上下文无效\",\"team_permission_denied\":\"无管理权限\",\"team_auth_required\":\"需要团队认证\",\"team_auth_network_failed\":\"团队认证网络失败\",\"team_remote_network_failed\":\"团队请求网络失败\",\"team_auth_response_invalid\":\"认证响应无效\",\"team_remote_response_invalid\":\"团队响应无效\",\"team_invite_rejected\":\"邀请被拒\",\"team_member_leave_rejected\":\"成员退出被拒\",\"team_invitation_expired\":\"邀请已过期\",\"team_invitation_revoked\":\"邀请已撤回\",\"team_remote_http_failed\":\"团队接口异常\",\"team_account_busy\":\"等待账号空闲\",\"team_member_leave_actor_unavailable\":\"退出账号不可用\",\"team_workspace_not_visible\":\"工作区未找到\",\"team_workspace_unavailable\":\"工作区不可见\",\"team_already_bound\":\"工作区已绑定\",\"team_member_leave_manager\":\"请先更换母号\",\"team_member_leave_last_owner\":\"最后一位Owner\",\"team_member_leave_deactivated_owner\":\"Owner需恢复\",\"team_member_leave_member_missing\":\"成员记录不存在\",\"team_member_leave_unlinked\":\"成员未关联账号\",\"team_role_change_last_owner\":\"最后一位Owner\",\"team_role_change_manager_demotion\":\"请先更换母号\",\"team_role_change_member_missing\":\"成员已不存在\",\"team_role_change_owner_required\":\"需要Owner权限\",\"team_workspace_deactivated\":\"工作区已停用\",\"account_identity_changed\":\"账号身份变化\",\"team_workspace_mismatch\":\"工作区不符\",\"team_accept_unsupported\":\"接受暂不支持\",\"team_invite_unsupported\":\"邀请暂不支持\",\"team_limit_required\":\"缺人数上限\",\"team_member_leave_active_workspace_required\":\"缺可用工作区上下文\",\"team_member_leave_ineligible\":\"退出条件不符\",\"team_member_leave_in_progress\":\"成员退出进行中\",\"team_member_leave_invitation_active\":\"未决邀请仍占用\",\"team_member_leave_join_pending\":\"仍有待处理加入\",\"team_member_leave_manager_changed\":\"退出期间母号变化\",\"team_member_leave_newer_evidence\":\"已有更新成员证据\",\"team_member_leave_target_changed\":\"退出目标已变化\",\"team_role_change_manager_changed\":\"管理母号已变化\",\"team_role_change_member_ineligible\":\"成员条件不符\",\"team_role_change_members_incomplete\":\"成员名单不完整\",\"team_role_change_target_changed\":\"目标身份已变化\",\"team_role_change_too_early\":\"角色30天限制\",\"team_child_failed\":\"加入子任务失败\",\"team_execution_failed\":\"阶段程序异常\",\"team_member_unconfirmed\":\"成员待核验\",\"team_member_leave_unconfirmed\":\"退出结果待核验\",\"team_role_change_unconfirmed\":\"目标角色待核验\",\"team_workspace_access_unconfirmed\":\"工作区访问待核验\",\"team_workspace_status_check_failed\":\"工作区核验异常\",\"team_workspace_status_unknown\":\"工作区状态未知\",\"team_accept_receipt_missing\":\"接受回执缺失\",\"team_invite_receipt_missing\":\"邀请回执缺失\",\"team_member_leave_receipt_missing\":\"退出回执缺失\",\"team_role_change_receipt_missing\":\"角色回执缺失\",\"team_execution_lost\":\"执行租约失效\",\"team_save_failed\":\"结果保存失败\",\"team_outbox_store_failed\":\"出站入队保存失败\",\"team_store_unavailable\":\"团队存储不可用\",\"api_version_retired\":\"邮箱接口已退役\",\"email_scan_connector_unsupported\":\"收件连接器不支持\",\"provider_not_supported\":\"邮箱来源不支持\",\"recipient_contract_unsupported\":\"收件校验不支持\",\"sentinel_rs_email_source_unsupported\":\"邮箱来源不支持\",\"service_not_found\":\"目标邮箱服务未配置\",\"email_resource_expired\":\"邮箱资源已过期\",\"email_resource_invalid\":\"邮箱失效\",\"inbound_code_timeout\":\"验证码等待超时\",\"lease_expired\":\"邮箱租约已到期\",\"lease_not_found\":\"原租约无法读取\",\"lease_released\":\"邮箱租约已退租\",\"lease_restore_required\":\"原邮箱租约待恢复\",\"lease_revoked\":\"邮箱租约已回收\",\"sentinel_rs_otp_timeout\":\"内核验证码超时\",\"account_create_invalid_state\":\"账号创建会话失效\",\"butler_lease_identity_mismatch\":\"返回租约身份不符\",\"lease_client_mismatch\":\"租约客户端不符\",\"lease_identity_mismatch\":\"邮箱租约身份不符\",\"mailbox_mismatch\":\"验证码收件箱不符\",\"protocol_auth_rejected_before_password\":\"认证请求被拒\",\"recipient_mismatch\":\"验证码收件地址不符\",\"email_otp_code_rejected\":\"邮箱验证码被拒\",\"registration_identity_verification_required\":\"仍需身份验证\",\"registration_password_create_rejected\":\"注册密码创建被拒\",\"sentinel_rs_twofa_failed\":\"内核 2FA 失败\",\"service_not_allowed\":\"邮箱服务未授权\",\"source_authentication_failed\":\"验证码来源认证失败\",\"source_untrusted\":\"验证码来源未确认\",\"email_otp_send_no_response\":\"发码请求无响应\",\"otp_network_connection_closed\":\"验证码连接被关闭\",\"otp_network_connection_reset\":\"验证码连接被重置\",\"otp_network_http2_ping_failed\":\"验证码连接保活失败\",\"otp_network_name_not_resolved\":\"验证码域名解析失败\",\"otp_network_proxy_connection_failed\":\"验证码代理连接失败\",\"otp_network_tunnel_connection_failed\":\"验证码代理隧道失败\",\"password_entry_navigation_timeout\":\"密码入口导航超时\",\"otp_network_failed_to_fetch\":\"验证码页面读取失败\",\"butler_lease_id_invalid\":\"邮箱租约编号无效\",\"butler_request_invalid\":\"邮箱请求参数无效\",\"butler_since_invalid\":\"验证码时间边界无效\",\"butler_wait_invalid\":\"取码等待参数无效\",\"idempotency_key_invalid\":\"幂等键无效\",\"idempotency_key_required\":\"幂等键缺失\",\"invalid_code_cursor\":\"验证码游标无效\",\"invalid_since\":\"验证码时间边界被拒\",\"otp_before_challenge\":\"验证码早于挑战\",\"otp_format_invalid\":\"验证码格式无效\",\"password_entry_not_offered\":\"认证入口缺失\",\"registration_auth_state_unrecognized\":\"注册页面未识别\",\"registration_password_entry_unavailable\":\"注册密码入口缺失\",\"registration_route_close_failed\":\"旧连接关闭失败\",\"ttl_out_of_range\":\"邮箱租约时长越界\",\"post_register_failure\":\"注册后流程失败\",\"butler_availability_response_invalid\":\"库存回执无效\",\"butler_client_response_invalid\":\"邮箱客户端回执无效\",\"butler_code_response_invalid\":\"验证码回执无效\",\"butler_endpoint_redirect\":\"邮箱接口发生跳转\",\"butler_lease_response_invalid\":\"邮箱租约回执无效\",\"butler_pagination_invalid\":\"邮箱分页回执无效\",\"butler_release_response_invalid\":\"退租回执无效\",\"email_otp_send_rejected\":\"验证码发送被拒\",\"registration_session_invalid_response\":\"注册会话无效\",\"service_unavailable\":\"邮箱暂停新租用\",\"user_register_continue_url_missing\":\"后续验证地址缺失\",\"email_otp_mailbox_failed\":\"验证码邮箱读取失败\",\"sentinel_rs_remote_account_exists\":\"远端已有账号\",\"email_resource_expiry_invalid\":\"邮箱有效期无效\",\"email_resource_read_failed\":\"邮箱取码不可用\",\"registration_completion_dispatch_failed\":\"补密码入队失败\",\"sentinel_rs_result_invalid\":\"内核结果无效\",\"sentinel_rs_registration_failed\":\"内核注册失败\",\"email_otp_send_unconfirmed\":\"发码回执缺失\",\"email_otp_send_unknown\":\"发码响应记录缺失\",\"idempotency_conflict\":\"幂等请求冲突\",\"idempotency_result_expired\":\"原幂等结果已过期\",\"inbound_code_ambiguous\":\"验证码投递存在歧义\",\"lease_expiry_invalid\":\"租约到期时间无效\",\"lease_mapping_ambiguous\":\"邮箱租约归属不明\",\"lease_original_mapping_required\":\"原租约映射缺失\",\"recipient_ambiguous\":\"验证码收件存在歧义\",\"recipient_evidence_missing\":\"验证码收件证据不足\",\"registration_password_unconfirmed\":\"注册密码回执缺失\",\"twofa_prior_activation_unconfirmed\":\"历史激活未确认\",\"task_failure_diagnostics_missing\":\"失败诊断缺失\",\"diagnostic_evidence_conflict\":\"诊断证据冲突\",\"http_rate_limited\":\"请求受限流\",\"registration_failed\":\"注册未完成\",\"team_auth_transport_proxy_dns\":\"团队认证代理解析失败\",\"team_auth_transport_dns\":\"团队认证域名解析失败\",\"team_auth_transport_connect\":\"团队认证连接失败\",\"team_auth_transport_partial_response\":\"团队认证响应不完整\",\"team_auth_transport_timeout\":\"团队认证请求超时\",\"team_auth_transport_tls\":\"团队认证加密连接失败\",\"team_auth_transport_empty_response\":\"团队认证响应缺失\",\"team_auth_transport_send\":\"团队认证发送中断\",\"team_auth_transport_connection\":\"团队认证连接中断\",\"team_auth_transport_certificate\":\"团队认证证书校验失败\",\"team_auth_transport_proxy\":\"团队认证代理隧道失败\",\"team_auth_transport_error\":\"团队认证网络请求失败\",\"team_auth_http_rejected\":\"团队认证请求被拒\",\"team_auth_http_error\":\"团队认证接口异常\",\"team_auth_http_rate_limited\":\"团队认证请求受限流\",\"network_preflight_transport_proxy_dns\":\"预检代理解析失败\",\"network_preflight_transport_dns\":\"预检域名解析失败\",\"network_preflight_transport_connect\":\"预检连接失败\",\"network_preflight_transport_partial_response\":\"预检响应不完整\",\"network_preflight_transport_timeout\":\"预检请求超时\",\"network_preflight_transport_tls\":\"预检加密连接失败\",\"network_preflight_transport_empty_response\":\"预检响应缺失\",\"network_preflight_transport_send\":\"预检发送中断\",\"network_preflight_transport_connection\":\"预检连接中断\",\"network_preflight_transport_certificate\":\"预检证书校验失败\",\"network_preflight_transport_proxy\":\"预检代理隧道失败\",\"network_preflight_transport_error\":\"预检网络请求失败\",\"network_preflight_http_rejected\":\"预检请求被拒\",\"network_preflight_http_error\":\"预检接口异常\",\"network_preflight_http_rate_limited\":\"预检请求受限流\",\"password_sentinel_transport_proxy_dns\":\"密码预检代理解析失败\",\"password_sentinel_transport_dns\":\"密码预检域名解析失败\",\"password_sentinel_transport_connect\":\"密码预检连接失败\",\"password_sentinel_transport_partial_response\":\"密码预检响应不完整\",\"password_sentinel_transport_timeout\":\"密码预检请求超时\",\"password_sentinel_transport_tls\":\"密码预检加密连接失败\",\"password_sentinel_transport_empty_response\":\"密码预检响应缺失\",\"password_sentinel_transport_send\":\"密码预检发送中断\",\"password_sentinel_transport_connection\":\"密码预检连接中断\",\"password_sentinel_transport_certificate\":\"密码预检证书校验失败\",\"password_sentinel_transport_proxy\":\"密码预检代理隧道失败\",\"password_sentinel_transport_error\":\"密码预检网络请求失败\",\"password_sentinel_http_rejected\":\"密码预检请求被拒\",\"password_sentinel_http_error\":\"密码预检接口异常\",\"password_sentinel_http_rate_limited\":\"密码预检请求受限流\",\"password_verify_transport_proxy_dns\":\"密码代理解析失败\",\"password_verify_transport_dns\":\"密码域名解析失败\",\"password_verify_transport_connect\":\"密码连接失败\",\"password_verify_transport_partial_response\":\"密码响应不完整\",\"password_verify_transport_timeout\":\"密码请求超时\",\"password_verify_transport_tls\":\"密码加密连接失败\",\"password_verify_transport_empty_response\":\"密码响应缺失\",\"password_verify_transport_send\":\"密码发送中断\",\"password_verify_transport_connection\":\"密码连接中断\",\"password_verify_transport_certificate\":\"密码证书校验失败\",\"password_verify_transport_proxy\":\"密码代理隧道失败\",\"password_verify_transport_error\":\"密码网络请求失败\",\"password_verify_http_rejected\":\"密码请求被拒\",\"password_verify_http_error\":\"密码接口异常\",\"password_verify_http_rate_limited\":\"密码请求受限流\",\"mfa_verify_transport_proxy_dns\":\"双重验证代理解析失败\",\"mfa_verify_transport_dns\":\"双重验证域名解析失败\",\"mfa_verify_transport_connect\":\"双重验证连接失败\",\"mfa_verify_transport_partial_response\":\"双重验证响应不完整\",\"mfa_verify_transport_timeout\":\"双重验证请求超时\",\"mfa_verify_transport_tls\":\"双重验证加密连接失败\",\"mfa_verify_transport_empty_response\":\"双重验证响应缺失\",\"mfa_verify_transport_send\":\"双重验证发送中断\",\"mfa_verify_transport_connection\":\"双重验证连接中断\",\"mfa_verify_transport_certificate\":\"双重验证证书校验失败\",\"mfa_verify_transport_proxy\":\"双重验证代理隧道失败\",\"mfa_verify_transport_error\":\"双重验证网络请求失败\",\"mfa_verify_http_rejected\":\"双重验证请求被拒\",\"mfa_verify_http_error\":\"双重验证接口异常\",\"mfa_verify_http_rate_limited\":\"双重验证请求受限流\",\"oauth_callback_transport_proxy_dns\":\"回调代理解析失败\",\"oauth_callback_transport_dns\":\"回调域名解析失败\",\"oauth_callback_transport_connect\":\"回调连接失败\",\"oauth_callback_transport_partial_response\":\"回调响应不完整\",\"oauth_callback_transport_timeout\":\"回调请求超时\",\"oauth_callback_transport_tls\":\"回调加密连接失败\",\"oauth_callback_transport_empty_response\":\"回调响应缺失\",\"oauth_callback_transport_send\":\"回调发送中断\",\"oauth_callback_transport_connection\":\"回调连接中断\",\"oauth_callback_transport_certificate\":\"回调证书校验失败\",\"oauth_callback_transport_proxy\":\"回调代理隧道失败\",\"oauth_callback_transport_error\":\"回调网络请求失败\",\"oauth_callback_http_rejected\":\"回调请求被拒\",\"oauth_callback_http_error\":\"回调接口异常\",\"oauth_callback_http_rate_limited\":\"回调请求受限流\",\"session_fetch_transport_proxy_dns\":\"会话代理解析失败\",\"session_fetch_transport_dns\":\"会话域名解析失败\",\"session_fetch_transport_connect\":\"会话连接失败\",\"session_fetch_transport_partial_response\":\"会话响应不完整\",\"session_fetch_transport_timeout\":\"会话请求超时\",\"session_fetch_transport_tls\":\"会话加密连接失败\",\"session_fetch_transport_empty_response\":\"会话响应缺失\",\"session_fetch_transport_send\":\"会话发送中断\",\"session_fetch_transport_connection\":\"会话连接中断\",\"session_fetch_transport_certificate\":\"会话证书校验失败\",\"session_fetch_transport_proxy\":\"会话代理隧道失败\",\"session_fetch_transport_error\":\"会话网络请求失败\",\"session_fetch_http_rejected\":\"会话请求被拒\",\"session_fetch_http_error\":\"会话接口异常\",\"session_fetch_http_rate_limited\":\"会话请求受限流\",\"email_otp_transport_proxy_dns\":\"收件代理解析失败\",\"email_otp_transport_dns\":\"收件域名解析失败\",\"email_otp_transport_connect\":\"收件连接失败\",\"email_otp_transport_partial_response\":\"收件响应不完整\",\"email_otp_transport_timeout\":\"收件请求超时\",\"email_otp_transport_tls\":\"收件加密连接失败\",\"email_otp_transport_empty_response\":\"收件响应缺失\",\"email_otp_transport_send\":\"收件发送中断\",\"email_otp_transport_connection\":\"收件连接中断\",\"email_otp_transport_certificate\":\"收件证书校验失败\",\"email_otp_transport_proxy\":\"收件代理隧道失败\",\"email_otp_transport_error\":\"收件网络请求失败\",\"email_otp_http_rejected\":\"收件请求被拒\",\"email_otp_http_error\":\"收件接口异常\",\"email_otp_http_rate_limited\":\"收件请求受限流\",\"email_otp_send_transport_proxy_dns\":\"发码代理解析失败\",\"email_otp_send_transport_dns\":\"发码域名解析失败\",\"email_otp_send_transport_connect\":\"发码连接失败\",\"email_otp_send_transport_partial_response\":\"发码响应不完整\",\"email_otp_send_transport_timeout\":\"发码请求超时\",\"email_otp_send_transport_tls\":\"发码加密连接失败\",\"email_otp_send_transport_empty_response\":\"发码响应缺失\",\"email_otp_send_transport_send\":\"发码发送中断\",\"email_otp_send_transport_connection\":\"发码连接中断\",\"email_otp_send_transport_certificate\":\"发码证书校验失败\",\"email_otp_send_transport_proxy\":\"发码代理隧道失败\",\"email_otp_send_transport_error\":\"发码网络请求失败\",\"email_otp_send_http_rejected\":\"发码请求被拒\",\"email_otp_send_http_error\":\"发码接口异常\",\"email_otp_send_http_rate_limited\":\"发码请求受限流\",\"email_otp_validate_transport_proxy_dns\":\"验码代理解析失败\",\"email_otp_validate_transport_dns\":\"验码域名解析失败\",\"email_otp_validate_transport_connect\":\"验码连接失败\",\"email_otp_validate_transport_partial_response\":\"验码响应不完整\",\"email_otp_validate_transport_timeout\":\"验码请求超时\",\"email_otp_validate_transport_tls\":\"验码加密连接失败\",\"email_otp_validate_transport_empty_response\":\"验码响应缺失\",\"email_otp_validate_transport_send\":\"验码发送中断\",\"email_otp_validate_transport_connection\":\"验码连接中断\",\"email_otp_validate_transport_certificate\":\"验码证书校验失败\",\"email_otp_validate_transport_proxy\":\"验码代理隧道失败\",\"email_otp_validate_transport_error\":\"验码网络请求失败\",\"email_otp_validate_http_rejected\":\"验码请求被拒\",\"email_otp_validate_http_error\":\"验码接口异常\",\"email_otp_validate_http_rate_limited\":\"验码请求受限流\",\"roxy_at_transport_proxy_dns\":\"浏览器代理解析失败\",\"roxy_at_transport_dns\":\"浏览器域名解析失败\",\"roxy_at_transport_connect\":\"浏览器连接失败\",\"roxy_at_transport_partial_response\":\"浏览器响应不完整\",\"roxy_at_transport_timeout\":\"浏览器请求超时\",\"roxy_at_transport_tls\":\"浏览器加密连接失败\",\"roxy_at_transport_empty_response\":\"浏览器响应缺失\",\"roxy_at_transport_send\":\"浏览器发送中断\",\"roxy_at_transport_connection\":\"浏览器连接中断\",\"roxy_at_transport_certificate\":\"浏览器证书校验失败\",\"roxy_at_transport_proxy\":\"浏览器代理隧道失败\",\"roxy_at_transport_error\":\"浏览器网络请求失败\",\"roxy_at_http_rejected\":\"浏览器请求被拒\",\"roxy_at_http_error\":\"浏览器接口异常\",\"roxy_at_http_rate_limited\":\"浏览器请求受限流\",\"email_otp_rejected\":\"新邮箱验证码验证被拒\",\"email_change_otp_timeout\":\"等待新邮箱验证码超时\",\"email_change_verify_transport_timeout\":\"新邮箱验证请求超时\",\"email_change_verify_transport_connection\":\"新邮箱验证连接中断\",\"email_change_verify_result_unconfirmed\":\"新邮箱验证回执待核验\",\"email_change_begin_result_unconfirmed\":\"验证码发送待核验\",\"email_change_local_writeback_unconfirmed\":\"新邮箱未确认写回账号\",\"email_change_local_readback_unconfirmed\":\"换绑账号读回待核验\",\"email_change_material_prepare_failed\":\"换绑邮箱材料准备失败\",\"email_change_writeback_prepare_failed\":\"换绑写回准备失败\",\"email_change_closeout_failed\":\"换绑邮箱服务收口失败\",\"account_setup_browser_fallback_failed\":\"浏览器兜底失败\",\"account_setup_network_prepare_failed\":\"账号配置线路准备失败\",\"account_setup_execution_failed\":\"账号配置执行失败\",\"twofa_protocol_transport_failed\":\"协议双重验证断线\",\"mfa_enroll_transport_timeout\":\"双重验证注册超时\",\"mfa_activate_transport_timeout\":\"双重验证激活超时\",\"mfa_enroll_http_error\":\"双重验证注册异常\",\"mfa_activate_http_error\":\"双重验证激活异常\",\"mfa_enroll_http_rate_limited\":\"双重验证注册限流\",\"mfa_activate_http_rate_limited\":\"双重验证激活限流\",\"twofa_local_writeback_failed\":\"双重验证结果写回失败\",\"password_reset_completion_failed\":\"改密已确认待收尾\",\"password_reset_stage_failed\":\"密码重置阶段失败\",\"password_reset_login_page_unconfirmed\":\"登录密码页未确认\",\"password_reset_login_sentinel_failed\":\"登录校验凭据获取失败\",\"password_reset_login_request_unknown\":\"登录密码校验结果未知\",\"password_reset_not_required\":\"当前无需登录后重置\",\"password_reset_login_rejected\":\"登录密码校验被拒\",\"credential_writeback_failed\":\"新会话凭据保存失败\",\"credential_readback_failed\":\"账号凭据读回失败\",\"credential_readback_mismatch\":\"账号凭据读回不一致\",\"private_session_readback_failed\":\"私有协议会话读回失败\",\"private_session_missing_or_mismatched\":\"私有会话缺失或不符\",\"credential_completion_failed\":\"改密收尾状态提交失败\",\"business_identity_missing\":\"新会话业务身份缺失\",\"business_identity_mismatch\":\"新会话业务身份不匹配\",\"business_check_failed\":\"新会话业务核验失败\",\"password_recovery_unconfirmed\":\"密码恢复候选待确认\",\"maintenance_account_missing\":\"维护任务缺少账号\",\"imported_account_missing_access_token\":\"导入账号缺少 AT\",\"inspection_no_reusable_session\":\"巡检无可复用登录会话\",\"plan_partial_failures\":\"套餐部分查询失败\",\"plan_checkout_failed\":\"套餐结账验证失败\",\"plan_local_commit_failed\":\"套餐结果写入失败\",\"mailbox_scan_unsupported\":\"邮箱不支持停用扫描\",\"mailbox_scan_target_invalid\":\"扫描目标邮箱无效\",\"mailbox_scan_response_missing\":\"邮箱扫描响应缺失\",\"mailbox_scan_response_invalid\":\"邮箱扫描响应无效\",\"mailbox_scan_failed\":\"邮箱扫描未完成\",\"mailbox_scan_partial_failure\":\"部分邮箱扫描失败\",\"mailbox_scan_local_commit_failed\":\"邮箱扫描结果写入失败\",\"external.c2a.workflow\":\"平台授权需要交互\",\"c2a_authenticate_failed\":\"登录会话复用失败\",\"c2a_platform_session_unavailable\":\"平台授权会话不可用\",\"c2a_credentials_unconfirmed\":\"凭据读回未确认\",\"c2a_platform_identity_invalid\":\"授权目标邮箱无效\",\"c2a_platform_session_invalid\":\"授权会话设备缺失\",\"c2a_platform_timeout\":\"平台授权请求超时\",\"c2a_platform_connection_failed\":\"平台授权连接失败\",\"c2a_platform_request_failed\":\"平台授权请求失败\",\"c2a_platform_response_invalid\":\"平台授权响应无效\",\"c2a_platform_unauthorized\":\"平台授权认证失效\",\"c2a_platform_cloudflare_challenge\":\"平台授权遇到挑战\",\"c2a_platform_forbidden\":\"平台授权请求被禁止\",\"c2a_platform_rate_limited\":\"平台授权受限流\",\"c2a_platform_service_unavailable\":\"平台授权服务不可用\",\"c2a_platform_http_rejected\":\"平台授权请求被拒\",\"c2a_platform_redirect_rejected\":\"平台授权跳转被拒\",\"c2a_platform_state_mismatch\":\"平台授权状态不符\",\"c2a_platform_callback_invalid\":\"平台授权回调无效\",\"c2a_platform_login_required\":\"平台授权需要登录\",\"c2a_platform_consent_required\":\"平台授权需要同意\",\"c2a_platform_account_selection_required\":\"平台授权需要选账号\",\"c2a_platform_interaction_required\":\"平台授权需要交互\",\"c2a_platform_authorization_rejected\":\"平台授权被明确拒绝\",\"c2a_platform_credentials_invalid\":\"平台授权凭据无效\",\"c2a_platform_credentials_expired\":\"平台授权凭据已过期\",\"c2a_platform_access_token_missing\":\"平台授权缺少AT\",\"c2a_platform_refresh_token_missing\":\"平台授权缺少RT\",\"c2a_platform_client_mismatch\":\"平台授权客户端不符\",\"c2a_platform_identity_mismatch\":\"平台授权身份不符\",\"c2a_platform_nonce_mismatch\":\"平台授权随机值不符\",\"c2a_platform_redirect_limit\":\"平台授权跳转超限\",\"codex_phone_verification_failed\":\"手机验证失败\",\"codex_phone_invalid_phone\":\"手机号码无效\",\"codex_phone_phone_number_used\":\"手机号码已占用\",\"codex_phone_number_risk\":\"手机号码受风控\",\"codex_phone_session_conflict\":\"手机验证会话冲突\",\"codex_phone_send_limited\":\"手机发送受限流\",\"codex_phone_delivery_refused\":\"短信发送被拒\",\"codex_phone_whatsapp_channel\":\"短信通道不匹配\",\"codex_phone_server_error\":\"手机验证服务异常\",\"codex_phone_send_rejected\":\"手机验证请求被拒\",\"codex_phone_code_rejected\":\"手机验证码被拒\",\"codex_phone_sms_timeout\":\"等待手机短信超时\",\"codex_phone_provider_error\":\"接码平台请求失败\",\"codex_phone_provider_no_balance\":\"接码平台余额不足\",\"codex_phone_provider_price_limit\":\"号码价格超过限制\",\"codex_phone_provider_no_numbers\":\"接码平台暂无号码\",\"codex_phone_transport_error\":\"手机验证网络异常\",\"codex_phone_retry_exhausted\":\"手机验证尝试耗尽\",\"codex_phone_budget_exhausted\":\"手机验证时间耗尽\",\"codex_phone_unexpected_response\":\"手机验证结果待确认\",\"codex_callback_credential_pending\":\"授权凭证仍待确认\",\"codex_callback_failed\":\"授权回调未完成\",\"codex_callback_receipt_write_failed\":\"授权回执保存失败\",\"codex_callback_http_error\":\"授权回调服务异常\",\"codex_callback_timeout\":\"远端等待回调超时\",\"codex_callback_invalid_state\":\"授权回调状态无效\",\"codex_token_exchange_failed\":\"授权码兑换失败\",\"codex_credential_save_failed\":\"授权凭证保存失败\",\"codex_account_writeback_failed\":\"账号授权写回失败\",\"codex_account_readback_unconfirmed\":\"账号授权读回未确认\",\"codex_session_diagnostic_complete\":\"登录会话诊断完成\",\"codex_oauth_execution_failed\":\"授权执行未完成\",\"codex_oauth_unavailable\":\"授权功能不可用\",\"codex_oauth_diagnostic_driver_invalid\":\"会话诊断驱动不符\",\"codex_oauth_lease_lost\":\"授权租约已丢失\",\"token_refresh_failed\":\"凭证刷新未完成\",\"reauth_required\":\"凭证需重新授权\",\"refresh_rejected\":\"远端拒绝凭证刷新\",\"needs_reconciliation\":\"凭证刷新需要核验\",\"request_pending\":\"刷新请求仍待确认\",\"codex_refresh_transport_error\":\"刷新网络结果未知\",\"codex_refresh_response_invalid\":\"刷新响应格式无效\",\"codex_refresh_http_unconfirmed\":\"刷新响应结果未知\",\"codex_refresh_http_rate_limited\":\"凭证刷新受限流\",\"codex_refresh_http_conflict\":\"凭证刷新发生冲突\",\"codex_refresh_http_server_error\":\"远端刷新服务异常\",\"codex_refresh_credential_read_failed\":\"刷新凭证读取失败\",\"codex_refresh_credential_invalid\":\"刷新凭证格式无效\",\"codex_refresh_credential_write_failed\":\"刷新凭证写入失败\",\"codex_refresh_credential_readback_failed\":\"刷新凭证读回失败\",\"codex_refresh_marker_write_failed\":\"刷新标记写回失败\",\"codex_refresh_receipt_write_failed\":\"刷新回执写回失败\",\"codex_refresh_credential_missing\":\"刷新凭证缺失\",\"account_deactivated_before_execution\":\"账号执行前已停用\",\"account_deleted\":\"远端账号已删除\",\"account_banned\":\"远端账号已封禁\",\"account_reference_missing\":\"关联账号缺失\",\"account_missing\":\"关联账号不存在\",\"durable_submit_failed\":\"任务入队失败\",\"cancelled\":\"任务已取消\",\"c2a_remote_at_newer\":\"远端凭据更新\",\"c2a_repair_cooldown\":\"修复仍在冷却\",\"c2a_scan_cycle_limit\":\"达到本轮巡检上限\",\"sub2api_target_missing\":\"远端同步目标缺失\",\"sub2api_credential_read_failed\":\"同步凭证读取失败\",\"sub2api_sync_metadata_write_failed\":\"同步元数据写回失败\",\"sub2api_manual_receipt_writeback_failed\":\"手动上传回执失败\",\"sub2api_retry_persist_failed\":\"同步重试记录失败\",\"sub2api_sync_enqueue_failed\":\"凭证补传入队失败\",\"sub2api_sync_cancelled\":\"凭证同步已取消\",\"sub2api_sync_lease_lost\":\"凭证同步租约丢失\",\"sub2api_sync_disabled\":\"自动同步已关闭\",\"sub2api_sync_no_prior_upload\":\"凭证尚未上传过\",\"sub2api_sync_deferred\":\"补传由原目标接续\",\"sub2api_target_replaced\":\"远端目标已替代\",\"backend_not_configured\":\"巡检后端未配置\",\"local_state_unavailable\":\"巡检本地状态不可用\",\"local_association_state_unavailable\":\"远端关联状态不可用\",\"local_association_update_failed\":\"远端关联更新失败\",\"remote_account_inventory_failed\":\"远端账号清单读取失败\",\"remote_scan_failed\":\"远端账号扫描失败\",\"sync_retry_scan_failed\":\"补传重试扫描失败\",\"repair_processing_failed\":\"巡检修复处理失败\",\"repair_submission_unconfirmed\":\"修复受理未确认\",\"repair_failed\":\"巡检子修复失败\",\"repair_cancelled\":\"巡检修复已取消\",\"repair_in_progress\":\"巡检修复进行中\",\"automatic_login_material_missing\":\"自动登录资料缺失\",\"reauth_queue_failed\":\"重授权入队失败\",\"sync_queue_failed\":\"远端同步入队失败\",\"sync_requires_manual_review\":\"凭证同步待人工核验\",\"remote_email_missing\":\"远端账号邮箱缺失\",\"remote_account_id_missing\":\"远端账号编号缺失\",\"remote_account_deactivated\":\"远端账号已停用\",\"local_account_missing\":\"关联本地账号缺失\",\"local_credential_missing\":\"本地同步凭据缺失\",\"local_credential_unreadable\":\"本地同步凭据不可读\",\"codex_credential_archived\":\"授权凭证已归档\",\"cooldown\":\"巡检仍在冷却\",\"cycle_limit\":\"达到本轮巡检上限\",\"extract_status_query_rejected\":\"提链状态查询被拒\",\"extract_provider_http_error\":\"提链接口异常\",\"extract_provider_disabled\":\"提链平台未启用\",\"extract_preflight_failed\":\"提链预检未完成\",\"quota_unavailable\":\"平台额度查询不可用\",\"quota_extraction_disabled\":\"提链额度不可用\",\"quota_payment_disabled\":\"支付额度不可用\",\"quota_extraction_exhausted\":\"提链额度已用完\",\"quota_payment_exhausted\":\"支付额度已用完\",\"quota_local_reserved\":\"额度已由本机任务预留\",\"extract_create_rejected\":\"提链创建请求被拒\",\"extract_create_response_unknown\":\"提链创建回执待核验\",\"extract_account_missing\":\"提链账号不存在\",\"extract_promotion_ineligible\":\"账号不符合提链资格\",\"extract_order_reference_missing\":\"没有可同步的原单\",\"extract_plus_check_failed\":\"套餐核验未完成\",\"extract_aftercare_failed\":\"支付后查活未完成\",\"extract_plus_unconfirmed\":\"套餐到账待确认\",\"step_resource_release_unconfirmed\":\"步骤资源释放待确认\",\"extract_legacy_quota_exhausted\":\"提链平台额度不足\",\"extract_legacy_task_in_progress\":\"平台已有活跃任务\",\"extract_legacy_material_missing\":\"缺少平台支付材料\",\"extract_legacy_promotion_unavailable\":\"提链优惠不可用\",\"xxsyun_payment_material_unsupported\":\"支付材料不受支持\",\"xxsyun_payment_material_missing\":\"缺少支付材料\",\"xxsyun_payment_invalid_at\":\"支付账号令牌无效\",\"xxsyun_payment_link_expired\":\"支付链接已过期\",\"xxsyun_payment_link_invalid\":\"支付链接无效\",\"xxsyun_payment_rate_limited\":\"支付请求受限流\",\"xxsyun_payment_request_timeout\":\"支付请求超时\",\"xxsyun_payment_transport_error\":\"支付网络失败\",\"xxsyun_payment_unauthenticated\":\"支付服务未授权\",\"xxsyun_payment_config_invalid\":\"支付配置无效\",\"xxsyun_payment_api_key_missing\":\"缺少支付密钥\",\"xxsyun_payment_request_invalid\":\"支付参数无效\",\"xxsyun_payment_invalid_response\":\"支付响应无效\",\"xxsyun_payment_incomplete_receipt\":\"支付回执不完整\",\"xxsyun_payment_upstream_http_error\":\"支付接口异常\",\"xxsyun_payment_upstream_business_error\":\"平台拒绝支付\",\"xxsyun_payment_employer_pending\":\"平台账号未就绪\",\"xxsyun_payment_password_change_required\":\"支付要求先改密\",\"xxsyun_payment_insufficient_quota\":\"支付额度不足\",\"xxsyun_payment_employer_submission_cooldown\":\"平台提交冷却中\",\"xxsyun_payment_account_mismatch\":\"链接与账号不符\",\"xxsyun_payment_account_match_unverified\":\"链接账号待核实\",\"xxsyun_payment_icloud_email_blocked\":\"支付平台限制邮箱\",\"xxsyun_payment_non_zero_trial\":\"试用金额不为零\",\"xxsyun_payment_blocked_external\":\"付款校验受阻\",\"xxsyun_payment_idempotency_conflict\":\"支付幂等键冲突\",\"xxsyun_payment_order_cancel_restricted\":\"订单无法取消\",\"xxsyun_payment_local_payment_identity_conflict\":\"本地支付身份冲突\",\"xxsyun_payment_local_cancelled_before_submit\":\"支付提交前已取消\",\"xxsyun_payment_submission_unknown\":\"支付提交待确认\",\"xxsyun_payment_order_failed\":\"支付订单失败\",\"xxsyun_payment_order_expired\":\"支付订单已超时\",\"xxsyun_payment_order_cancelled\":\"支付订单已取消\",\"xxsyun_payment_order_rejected\":\"支付订单被拒\",\"anguang_extract_invalid_token\":\"提链令牌无效\",\"anguang_extract_expired_token\":\"提链令牌已过期\",\"anguang_extract_failure_cooldown\":\"账号处于失败冷却\",\"anguang_extract_account_daily_limit\":\"提链次数已达上限\",\"anguang_extract_token_has_active_task\":\"账号已有提链任务\",\"anguang_extract_duplicate_task\":\"平台跳过重复任务\",\"anguang_extract_insufficient_balance\":\"平台可用积分不足\",\"anguang_extract_service_unavailable\":\"提链平台不可用\",\"anguang_extract_service_maintenance\":\"提链平台维护中\",\"anguang_extract_plan_unavailable\":\"平台未提供套餐\",\"anguang_extract_invalid_options\":\"提链参数无效\",\"anguang_extract_failed\":\"暗光付款失败\",\"anguang_extract_expired\":\"暗光支付已超时\",\"anguang_extract_cancelled\":\"暗光支付已取消\",\"anguang_extract_rejected\":\"暗光支付被拒\",\"lumen_flow_extract_invalid_session\":\"结账会话无效\",\"lumen_flow_extract_unsupported_checkout\":\"结账流程不受支持\",\"lumen_flow_extract_proxy_required\":\"结账需要代理出口\",\"lumen_flow_extract_proxy_egress_unavailable\":\"结账代理不可用\",\"lumen_flow_extract_proxy_egress_changed\":\"结账代理出口改变\",\"lumen_flow_extract_payment_method_unavailable\":\"支付方式不可用\",\"lumen_flow_extract_promotion_not_eligible\":\"账号不符合优惠\",\"lumen_flow_extract_promotion_not_applied\":\"结账优惠未应用\",\"lumen_flow_extract_amount_policy_rejected\":\"超出结账金额限制\",\"lumen_flow_extract_payment_method_creation_failed\":\"支付方式创建失败\",\"lumen_flow_extract_setup_intent_failed\":\"支付方式设置失败\",\"lumen_flow_extract_confirm_failed\":\"支付确认失败\",\"lumen_flow_extract_approval_blocked\":\"支付审批受阻\",\"lumen_flow_extract_payment_artifact_missing\":\"缺少可用支付材料\",\"lumen_flow_extract_provider_rejected\":\"上游拒绝操作\",\"lumen_flow_extract_checkout_risk_blocked\":\"结账被风控拦截\",\"lumen_flow_extract_request_rejected\":\"上游拒绝结账请求\",\"lumen_flow_extract_rate_limited\":\"结账请求受限流\",\"lumen_flow_extract_transport_failure\":\"上游请求传输失败\",\"lumen_flow_extract_retry_exhausted\":\"结账执行预算耗尽\",\"lumen_flow_extract_provider_error\":\"结账平台异常\",\"lumen_flow_extract_canceled\":\"平台任务已取消\",\"lumen_flow_extract_timeout\":\"提链或结账超时\",\"lumen_flow_extract_unexpected\":\"平台未给出细因\",\"lumen_flow_extract_payment_failed\":\"结账付款失败\",\"lumen_flow_extract_payment_uncertain\":\"结账付款待确认\",\"lumen_flow_extract_submission_unknown\":\"付款提交待确认\",\"lumen_flow_extract_checkout_failed\":\"平台结账失败\",\"huanguang_extract_failed_refunded\":\"扫码失败已退次\",\"huanguang_extract_refunded\":\"平台扫码已退款\",\"huanguang_extract_rejected\":\"幻光请求被拒\",\"huanguang_extract_invalid_child_id\":\"续单任务标识无效\",\"huanguang_extract_invalid_chain\":\"原单续接链无效\",\"huanguang_extract_cycle\":\"原单续接链循环\",\"huanguang_extract_chain_limit\":\"原单续接链达上限\",\"legacy_extract_payment_failed\":\"平台付款订单失败\",\"legacy_extract_payment_failed_refunded\":\"付款失败已退次\",\"legacy_extract_payment_cancelled\":\"付款订单已取消\",\"legacy_extract_payment_expired\":\"付款订单已超时\",\"legacy_extract_payment_need_reupload\":\"付款需重交材料\",\"team_snapshot_incomplete\":\"团队同步快照不完整\",\"aggregate_item_failures\":\"多个子项原因不同\",\"bulk_result_missing\":\"目标回执缺失\",\"bulk_handler_not_registered\":\"批量处理器未注册\",\"bulk_chunk_failed\":\"批量分块执行失败\",\"bulk_handler_error\":\"批量处理器执行异常\",\"termination_rejected\":\"终止请求未受理\",\"termination_failed\":\"终止执行失败\",\"diagnostic_revision_conflict\":\"诊断依据已变化\",\"target_run_changed\":\"目标执行已变化\",\"target_identity_changed\":\"目标身份已变化\",\"completion_child_submission_rejected\":\"补全子任务未受理\",\"target_not_running\":\"目标不在运行中\",\"termination_unavailable\":\"目标不支持终止\",\"task_not_found\":\"任务不存在\",\"team_not_found\":\"团队不存在\",\"account_not_found\":\"账号不存在\",\"invitation_not_found\":\"邀请不存在\",\"join_request_not_found\":\"加入请求不存在\",\"parameter_invalid\":\"任务参数无效\",\"team_external_accept_forbidden\":\"外部邀请需对方接受\",\"invalid_target\":\"批量目标无效\",\"cf_proxy_new_ip_unverified\":\"换线出口未核验\",\"registration_resume_source_missing\":\"续跑来源缺失\",\"registration_resume_dispatch_failed\":\"续跑入队异常\",\"registration_resume_dispatch_rejected\":\"续跑入队被拒\",\"registration_resume_handoff_pending\":\"已转交注册续跑\",\"python_module_missing\":\"缺少运行依赖\",\"password_reset_required\":\"远端要求重置密码\",\"otp_page_network_error\":\"验证码页面传输失败\",\"account_create_rejected\":\"账号创建请求被拒\",\"remote_identity_existing\":\"远端身份已存在\",\"registration_completion_incomplete\":\"自动补密码未完成\",\"email_butler_claim_unconfirmed\":\"邮箱领取待核验\",\"remail_get_timeout\":\"订单读取超时\",\"remail_post_timeout\":\"下单请求超时\",\"remail_get_network_error\":\"订单读取中断\",\"remail_post_network_error\":\"下单传输失败\",\"remail_order_read_blocked\":\"订单读取被拒\",\"remail_order_rejected\":\"邮箱下单被拒\",\"remail_post_invalid_json\":\"下单响应无效\",\"remail_post_rejected\":\"订单请求被拒\",\"remail_order_persist_conflict\":\"订单保存冲突\",\"remail_delivery_persist_conflict\":\"取件回执冲突\",\"remail_order_request_unknown\":\"订单结果待核验\",\"remail_order_credentials_pending\":\"订单取件待确认\",\"remail_post_http_unknown\":\"下单响应待核验\",\"maintenance_cache_changed\":\"维护缓存配置已变化\",\"cache_lock_unsupported\":\"缓存锁不可用\",\"cache_lock_timeout\":\"缓存锁等待超时\",\"maintenance_cache_busy\":\"维护缓存占用\",\"runtime_execution_paused\":\"运行执行已暂停\",\"invalid_resource_url\":\"资源地址无效\",\"download_timeout\":\"资源下载超时\",\"unexpected_transport_redirect\":\"资源跳转异常\",\"too_many_redirects\":\"资源跳转过多\",\"invalid_redirect\":\"跳转目标无效\",\"unexpected_http_status\":\"资源HTTP异常\",\"invalid_content_type\":\"资源类型无效\",\"unsupported_content_encoding\":\"资源编码不支持\",\"invalid_content_length\":\"资源长度头无效\",\"response_too_large\":\"资源超过限制\",\"content_length_mismatch\":\"资源长度不符\",\"empty_script\":\"脚本内容为空\",\"invalid_script_encoding\":\"脚本编码无效\",\"invalid_script_content\":\"脚本内容无效\",\"ambiguous_loader\":\"加载器资源歧义\",\"sdk_url_not_found\":\"SDK地址缺失\",\"sdk_marker_missing\":\"SDK标记缺失\",\"corrupt_cache\":\"缓存校验失败\",\"cache_io_failed\":\"缓存读写失败\",\"worker_start_failed\":\"维护执行未启动\",\"fetch_or_cache_failed\":\"下载或缓存失败\",\"check_failed\":\"检查细因缺失\",\"maintenance_cancelled\":\"维护已取消\"}"),
	categoryLabels: {
		configuration: "配置与依赖",
		resource: "资源获取",
		transport: "网络传输",
		authentication: "身份与权限",
		account_state: "账号业务状态",
		remote_service: "远端服务",
		workflow: "流程与页面",
		local_runtime: "本地程序与存储",
		diagnostics: "诊断记录缺失",
		control: "控制原因"
	},
	aliases: /* @__PURE__ */ JSON.parse("{\"SYS-DIAG-001\":\"task_failure_diagnostics_missing\",\"OA-PLAN-429\":\"plan_http_rate_limited\",\"NET-TEAM-AUTH-005\":\"team_auth_transport_proxy_dns\",\"NET-TEAM-AUTH-006\":\"team_auth_transport_dns\",\"NET-TEAM-AUTH-007\":\"team_auth_transport_connect\",\"NET-TEAM-AUTH-018\":\"team_auth_transport_partial_response\",\"NET-TEAM-AUTH-001\":\"team_auth_transport_timeout\",\"NET-TEAM-AUTH-002\":\"team_auth_transport_tls\",\"NET-TEAM-AUTH-052\":\"team_auth_transport_empty_response\",\"NET-TEAM-AUTH-055\":\"team_auth_transport_send\",\"NET-TEAM-AUTH-003\":\"team_auth_transport_connection\",\"NET-TEAM-AUTH-004\":\"team_auth_transport_certificate\",\"NET-TEAM-AUTH-097\":\"team_auth_transport_proxy\",\"NET-TEAM-AUTH-000\":\"team_auth_transport_error\",\"OA-TEAM-AUTH-429\":\"team_auth_http_rate_limited\",\"NET-PREFLIGHT-005\":\"network_preflight_transport_proxy_dns\",\"NET-PREFLIGHT-006\":\"network_preflight_transport_dns\",\"NET-PREFLIGHT-007\":\"network_preflight_transport_connect\",\"NET-PREFLIGHT-018\":\"network_preflight_transport_partial_response\",\"NET-PREFLIGHT-001\":\"network_preflight_transport_timeout\",\"NET-PREFLIGHT-002\":\"network_preflight_transport_tls\",\"NET-PREFLIGHT-052\":\"network_preflight_transport_empty_response\",\"NET-PREFLIGHT-055\":\"network_preflight_transport_send\",\"NET-PREFLIGHT-003\":\"network_preflight_transport_connection\",\"NET-PREFLIGHT-004\":\"network_preflight_transport_certificate\",\"NET-PREFLIGHT-097\":\"network_preflight_transport_proxy\",\"NET-PREFLIGHT-000\":\"network_preflight_transport_error\",\"OA-PREFLIGHT-429\":\"network_preflight_http_rate_limited\",\"NET-SENTINEL-005\":\"password_sentinel_transport_proxy_dns\",\"NET-SENTINEL-006\":\"password_sentinel_transport_dns\",\"NET-SENTINEL-007\":\"password_sentinel_transport_connect\",\"NET-SENTINEL-018\":\"password_sentinel_transport_partial_response\",\"NET-SENTINEL-001\":\"password_sentinel_transport_timeout\",\"NET-SENTINEL-002\":\"password_sentinel_transport_tls\",\"NET-SENTINEL-052\":\"password_sentinel_transport_empty_response\",\"NET-SENTINEL-055\":\"password_sentinel_transport_send\",\"NET-SENTINEL-003\":\"password_sentinel_transport_connection\",\"NET-SENTINEL-004\":\"password_sentinel_transport_certificate\",\"NET-SENTINEL-097\":\"password_sentinel_transport_proxy\",\"NET-SENTINEL-000\":\"password_sentinel_transport_error\",\"OA-SENTINEL-429\":\"password_sentinel_http_rate_limited\",\"NET-PWD-005\":\"password_verify_transport_proxy_dns\",\"NET-PWD-006\":\"password_verify_transport_dns\",\"NET-PWD-007\":\"password_verify_transport_connect\",\"NET-PWD-018\":\"password_verify_transport_partial_response\",\"NET-PWD-001\":\"password_verify_transport_timeout\",\"NET-PWD-002\":\"password_verify_transport_tls\",\"NET-PWD-052\":\"password_verify_transport_empty_response\",\"NET-PWD-055\":\"password_verify_transport_send\",\"NET-PWD-003\":\"password_verify_transport_connection\",\"NET-PWD-004\":\"password_verify_transport_certificate\",\"NET-PWD-097\":\"password_verify_transport_proxy\",\"NET-PWD-000\":\"password_verify_transport_error\",\"OA-PWD-429\":\"password_verify_http_rate_limited\",\"NET-MFA-005\":\"mfa_verify_transport_proxy_dns\",\"NET-MFA-006\":\"mfa_verify_transport_dns\",\"NET-MFA-007\":\"mfa_verify_transport_connect\",\"NET-MFA-018\":\"mfa_verify_transport_partial_response\",\"NET-MFA-001\":\"mfa_verify_transport_timeout\",\"NET-MFA-002\":\"mfa_verify_transport_tls\",\"NET-MFA-052\":\"mfa_verify_transport_empty_response\",\"NET-MFA-055\":\"mfa_verify_transport_send\",\"NET-MFA-003\":\"mfa_verify_transport_connection\",\"NET-MFA-004\":\"mfa_verify_transport_certificate\",\"NET-MFA-097\":\"mfa_verify_transport_proxy\",\"NET-MFA-000\":\"mfa_verify_transport_error\",\"OA-MFA-429\":\"mfa_verify_http_rate_limited\",\"NET-CALLBACK-005\":\"oauth_callback_transport_proxy_dns\",\"NET-CALLBACK-006\":\"oauth_callback_transport_dns\",\"NET-CALLBACK-007\":\"oauth_callback_transport_connect\",\"NET-CALLBACK-018\":\"oauth_callback_transport_partial_response\",\"NET-CALLBACK-001\":\"oauth_callback_transport_timeout\",\"NET-CALLBACK-002\":\"oauth_callback_transport_tls\",\"NET-CALLBACK-052\":\"oauth_callback_transport_empty_response\",\"NET-CALLBACK-055\":\"oauth_callback_transport_send\",\"NET-CALLBACK-003\":\"oauth_callback_transport_connection\",\"NET-CALLBACK-004\":\"oauth_callback_transport_certificate\",\"NET-CALLBACK-097\":\"oauth_callback_transport_proxy\",\"NET-CALLBACK-000\":\"oauth_callback_transport_error\",\"OA-CALLBACK-429\":\"oauth_callback_http_rate_limited\",\"NET-SESSION-READ-005\":\"session_fetch_transport_proxy_dns\",\"NET-SESSION-READ-006\":\"session_fetch_transport_dns\",\"NET-SESSION-READ-007\":\"session_fetch_transport_connect\",\"NET-SESSION-READ-018\":\"session_fetch_transport_partial_response\",\"NET-SESSION-READ-001\":\"session_fetch_transport_timeout\",\"NET-SESSION-READ-002\":\"session_fetch_transport_tls\",\"NET-SESSION-READ-052\":\"session_fetch_transport_empty_response\",\"NET-SESSION-READ-055\":\"session_fetch_transport_send\",\"NET-SESSION-READ-003\":\"session_fetch_transport_connection\",\"NET-SESSION-READ-004\":\"session_fetch_transport_certificate\",\"NET-SESSION-READ-097\":\"session_fetch_transport_proxy\",\"NET-SESSION-READ-000\":\"session_fetch_transport_error\",\"OA-SESSION-429\":\"session_fetch_http_rate_limited\",\"NET-MAILBOX-005\":\"email_otp_transport_proxy_dns\",\"NET-MAILBOX-006\":\"email_otp_transport_dns\",\"NET-MAILBOX-007\":\"email_otp_transport_connect\",\"NET-MAILBOX-018\":\"email_otp_transport_partial_response\",\"NET-MAILBOX-001\":\"email_otp_transport_timeout\",\"NET-MAILBOX-002\":\"email_otp_transport_tls\",\"NET-MAILBOX-052\":\"email_otp_transport_empty_response\",\"NET-MAILBOX-055\":\"email_otp_transport_send\",\"NET-MAILBOX-003\":\"email_otp_transport_connection\",\"NET-MAILBOX-004\":\"email_otp_transport_certificate\",\"NET-MAILBOX-097\":\"email_otp_transport_proxy\",\"NET-MAILBOX-000\":\"email_otp_transport_error\",\"MAIL-OTP-HTTP-429\":\"email_otp_http_rate_limited\",\"NET-OTP-SEND-005\":\"email_otp_send_transport_proxy_dns\",\"NET-OTP-SEND-006\":\"email_otp_send_transport_dns\",\"NET-OTP-SEND-007\":\"email_otp_send_transport_connect\",\"NET-OTP-SEND-018\":\"email_otp_send_transport_partial_response\",\"NET-OTP-SEND-001\":\"email_otp_send_transport_timeout\",\"NET-OTP-SEND-002\":\"email_otp_send_transport_tls\",\"NET-OTP-SEND-052\":\"email_otp_send_transport_empty_response\",\"NET-OTP-SEND-055\":\"email_otp_send_transport_send\",\"NET-OTP-SEND-003\":\"email_otp_send_transport_connection\",\"NET-OTP-SEND-004\":\"email_otp_send_transport_certificate\",\"NET-OTP-SEND-097\":\"email_otp_send_transport_proxy\",\"NET-OTP-SEND-000\":\"email_otp_send_transport_error\",\"OA-OTP-SEND-429\":\"email_otp_send_http_rate_limited\",\"NET-OTP-VALIDATE-005\":\"email_otp_validate_transport_proxy_dns\",\"NET-OTP-VALIDATE-006\":\"email_otp_validate_transport_dns\",\"NET-OTP-VALIDATE-007\":\"email_otp_validate_transport_connect\",\"NET-OTP-VALIDATE-018\":\"email_otp_validate_transport_partial_response\",\"NET-OTP-VALIDATE-001\":\"email_otp_validate_transport_timeout\",\"NET-OTP-VALIDATE-002\":\"email_otp_validate_transport_tls\",\"NET-OTP-VALIDATE-052\":\"email_otp_validate_transport_empty_response\",\"NET-OTP-VALIDATE-055\":\"email_otp_validate_transport_send\",\"NET-OTP-VALIDATE-003\":\"email_otp_validate_transport_connection\",\"NET-OTP-VALIDATE-004\":\"email_otp_validate_transport_certificate\",\"NET-OTP-VALIDATE-097\":\"email_otp_validate_transport_proxy\",\"NET-OTP-VALIDATE-000\":\"email_otp_validate_transport_error\",\"OA-OTP-VALIDATE-429\":\"email_otp_validate_http_rate_limited\",\"NET-ROXY-AT-005\":\"roxy_at_transport_proxy_dns\",\"NET-ROXY-AT-006\":\"roxy_at_transport_dns\",\"NET-ROXY-AT-007\":\"roxy_at_transport_connect\",\"NET-ROXY-AT-018\":\"roxy_at_transport_partial_response\",\"NET-ROXY-AT-001\":\"roxy_at_transport_timeout\",\"NET-ROXY-AT-002\":\"roxy_at_transport_tls\",\"NET-ROXY-AT-052\":\"roxy_at_transport_empty_response\",\"NET-ROXY-AT-055\":\"roxy_at_transport_send\",\"NET-ROXY-AT-003\":\"roxy_at_transport_connection\",\"NET-ROXY-AT-004\":\"roxy_at_transport_certificate\",\"NET-ROXY-AT-097\":\"roxy_at_transport_proxy\",\"NET-ROXY-AT-000\":\"roxy_at_transport_error\",\"OA-ROXY-AT-429\":\"roxy_at_http_rate_limited\",\"ACCT-001\":\"account.deactivated\",\"ACCT-002\":\"account.target_unavailable\",\"ACCT-003\":\"account.email_already_used\",\"ACCT-004\":\"account.email_matches_current\",\"AUTH-001\":\"external.openai.credential_expired\",\"AUTH-002\":\"external.openai.auth_reauth_required\",\"AUTH-ACCOUNT-UNKNOWN-001\":\"account_action_request_unknown\",\"AUTH-AT-001\":\"access_token_missing\",\"AUTH-CALLBACK-001\":\"oauth_callback_failed\",\"AUTH-CALLBACK-002\":\"oauth_callback_rejected\",\"AUTH-CHALLENGE-001\":\"auth_challenge_loop\",\"AUTH-IDENTITY-001\":\"identity_mismatch\",\"AUTH-IDENTITY-002\":\"identity_unconfirmed\",\"AUTH-IDENTITY-003\":\"account_reference_mismatch\",\"AUTH-IDENTITY-004\":\"session_identity_mismatch\",\"AUTH-MFA-001\":\"mfa_code_missing\",\"AUTH-MFA-002\":\"mfa_factor_missing\",\"AUTH-MFA-003\":\"mfa_issue_challenge_failed\",\"AUTH-MFA-004\":\"mfa_issue_challenge_invalid_response\",\"AUTH-MFA-005\":\"mfa_rejected\",\"AUTH-MFA-006\":\"mfa_secret_invalid\",\"AUTH-MFA-007\":\"mfa_secret_missing\",\"AUTH-MFA-008\":\"mfa_verify_failed\",\"AUTH-MFA-009\":\"mfa_verify_invalid_response\",\"AUTH-MFA-PAGE\":\"mfa_enrollment_page_error\",\"AUTH-MFA-SETUP-001\":\"twofa_setup_failed\",\"AUTH-MFA-TOTP-REJECTED\":\"totp_rejected\",\"AUTH-OTP-VALIDATE-001\":\"email_otp_validate_failed\",\"AUTH-OTP-VALIDATE-002\":\"email_otp_validate_invalid_response\",\"AUTH-PAGE-001\":\"auth_page_unknown\",\"AUTH-PAGE-AMBIGUOUS\":\"auth_context_ambiguous\",\"AUTH-PAGE-CONTEXT\":\"auth_context_missing\",\"AUTH-PAGE-TIMEOUT\":\"auth_operation_timeout\",\"AUTH-PROFILE-001\":\"account_profile_required\",\"AUTH-PROTOCOL-001\":\"protocol_v2_unknown_error\",\"AUTH-PROTOCOL-003\":\"protocol_v3_unknown_error\",\"AUTH-PROTOCOL-004\":\"protocol_rust_unknown_error\",\"AUTH-PWD-001\":\"password_missing\",\"AUTH-PWD-002\":\"password_rejected\",\"AUTH-PWD-003\":\"password_rejected_email_fallback_failed\",\"AUTH-PWD-004\":\"password_result_unknown\",\"AUTH-PWD-005\":\"password_sentinel_failed\",\"AUTH-PWD-006\":\"password_verify_failed\",\"AUTH-PWD-007\":\"password_verify_invalid_response\",\"AUTH-PWD-008\":\"passwordless_fallback_unavailable\",\"AUTH-PWD-009\":\"password_login_unavailable\",\"AUTH-PWD-010\":\"email_verification_required\",\"AUTH-PWD-PAGE\":\"password_page_error\",\"AUTH-PWD-PREPARE\":\"roxy_password_prepare_timeout\",\"AUTH-PWD-REC-001\":\"password_recovery_unconfirmed\",\"AUTH-PWD-RESET\":\"password_change_required\",\"AUTH-PWD-RESET-006\":\"password_reset_rate_limited\",\"AUTH-PWD-RESET-007\":\"password_reset_unconfirmed\",\"AUTH-PWD-RESET-008\":\"password_reset_checkpoint_failed\",\"AUTH-PWD-RESET-009\":\"password_reset_request_unknown\",\"AUTH-PWD-RESET-010\":\"password_reset_execution_fence_missing\",\"AUTH-PWD-SETUP-001\":\"password_setup_result_unconfirmed\",\"AUTH-PWD-SETUP-002\":\"password_setup_already_set\",\"AUTH-PWD-SETUP-003\":\"password_setup_unconfirmed\",\"AUTH-PWD-SETUP-004\":\"password_setup_session_missing\",\"AUTH-PWD-SETUP-005\":\"password_setup_auth_failed\",\"AUTH-PWD-SETUP-006\":\"password_setup_session_expired\",\"AUTH-PWD-SETUP-007\":\"password_setup_session_cooling_down\",\"AUTH-PWD-SETUP-008\":\"password_setup_mfa_secret_missing\",\"AUTH-PWD-SETUP-009\":\"password_setup_request_unknown\",\"AUTH-PWD-SETUP-010\":\"password_setup_response_invalid\",\"AUTH-PWD-SETUP-011\":\"password_setup_previous_result_unknown\",\"AUTH-PWD-SETUP-012\":\"password_setup_password_rejected\",\"AUTH-PWD-SETUP-013\":\"password_setup_access_token_missing\",\"AUTH-PWD-SETUP-014\":\"password_setup_unsupported\",\"AUTH-PWD-SETUP-CALLBACK\":\"password_setup_oauth_callback_failed\",\"AUTH-PWD-SETUP-MFA-001\":\"password_setup_mfa_rejected\",\"AUTH-PWD-SETUP-MFA-002\":\"password_setup_mfa_factor_missing\",\"AUTH-PWD-SETUP-OTP-001\":\"password_setup_otp_context_invalid\",\"AUTH-PWD-SETUP-OTP-002\":\"password_setup_otp_context_changed\",\"AUTH-PWD-SETUP-RESET\":\"password_setup_password_reset_required\",\"AUTH-REG-IDENTITY-001\":\"registration_identity_verification_required\",\"AUTH-REG-PWD-001\":\"registration_password_unconfirmed\",\"AUTH-REG-SESSION-001\":\"registration_session_invalid_response\",\"AUTH-SESSION-001\":\"cached_session_invalid_response\",\"AUTH-SESSION-002\":\"session_invalid_response\",\"AUTH-SESSION-003\":\"access_token_expired\",\"AUTH-URL-001\":\"untrusted_auth_url\",\"AUTH-URL-002\":\"auth_redirect_invalid\",\"AUTH-URL-003\":\"auth_redirect_limit\",\"AUTH-WORKSPACE-001\":\"workspace_ambiguous\",\"AUTH-WORKSPACE-002\":\"workspace_missing\",\"AUTH-WORKSPACE-003\":\"workspace_select_failed\",\"AUTH-WORKSPACE-004\":\"workspace_select_invalid_response\",\"C2A-AUTH-001\":\"c2a_auth_rejected\",\"C2A-AUTH-002\":\"c2a_authenticate_failed\",\"C2A-AUTH-003\":\"c2a_platform_session_unavailable\",\"C2A-CONFIRM-004\":\"c2a_credentials_unconfirmed\",\"C2A-PLATFORM-ID-001\":\"c2a_platform_identity_invalid\",\"C2A-PLATFORM-CRED-001\":\"c2a_platform_session_invalid\",\"C2A-PLATFORM-NET-001\":\"c2a_platform_timeout\",\"C2A-PLATFORM-NET-002\":\"c2a_platform_connection_failed\",\"C2A-PLATFORM-NET-003\":\"c2a_platform_request_failed\",\"C2A-PLATFORM-CONTRACT-001\":\"c2a_platform_response_invalid\",\"C2A-PLATFORM-AUTH-001\":\"c2a_platform_unauthorized\",\"C2A-PLATFORM-HTTP-001\":\"c2a_platform_cloudflare_challenge\",\"C2A-PLATFORM-HTTP-002\":\"c2a_platform_forbidden\",\"C2A-PLATFORM-HTTP-003\":\"c2a_platform_rate_limited\",\"C2A-PLATFORM-HTTP-004\":\"c2a_platform_service_unavailable\",\"C2A-PLATFORM-HTTP-005\":\"c2a_platform_http_rejected\",\"C2A-PLATFORM-AUTH-002\":\"c2a_platform_redirect_rejected\",\"C2A-PLATFORM-AUTH-003\":\"c2a_platform_state_mismatch\",\"C2A-PLATFORM-CONTRACT-002\":\"c2a_platform_callback_invalid\",\"C2A-PLATFORM-AUTH-004\":\"c2a_platform_login_required\",\"C2A-PLATFORM-FLOW-001\":\"c2a_platform_consent_required\",\"C2A-PLATFORM-FLOW-002\":\"c2a_platform_account_selection_required\",\"C2A-PLATFORM-FLOW-003\":\"c2a_platform_interaction_required\",\"C2A-PLATFORM-REMOTE-001\":\"c2a_platform_authorization_rejected\",\"C2A-PLATFORM-CRED-002\":\"c2a_platform_credentials_invalid\",\"C2A-PLATFORM-CRED-003\":\"c2a_platform_credentials_expired\",\"C2A-PLATFORM-CRED-004\":\"c2a_platform_access_token_missing\",\"C2A-PLATFORM-CRED-005\":\"c2a_platform_refresh_token_missing\",\"C2A-PLATFORM-ID-002\":\"c2a_platform_client_mismatch\",\"C2A-PLATFORM-ID-003\":\"c2a_platform_identity_mismatch\",\"C2A-PLATFORM-ID-004\":\"c2a_platform_nonce_mismatch\",\"C2A-PLATFORM-CONTRACT-003\":\"c2a_platform_redirect_limit\",\"C2A-CONFIG-001\":\"c2a_config_invalid\",\"C2A-CONFIG-002\":\"c2a_backend_changed\",\"C2A-CONFIRM-001\":\"c2a_update_unconfirmed\",\"C2A-CONFIRM-002\":\"c2a_create_unconfirmed\",\"C2A-CONFIRM-003\":\"c2a_upload_request_unknown\",\"C2A-CONTRACT-001\":\"c2a_response_invalid\",\"C2A-CONTRACT-002\":\"c2a_pagination_limit\",\"C2A-CONTRACT-003\":\"c2a_account_missing\",\"C2A-CONTRACT-004\":\"c2a_account_ambiguous\",\"C2A-CONTRACT-005\":\"c2a_remote_account_id_invalid\",\"C2A-CONTRACT-006\":\"c2a_scan_response_invalid\",\"C2A-CONTRACT-007\":\"c2a_remote_diagnostic_missing\",\"C2A-CONTRACT-008\":\"c2a_refresh_result_missing\",\"C2A-CONTRACT-009\":\"c2a_upload_result_missing\",\"C2A-CRED-001\":\"c2a_local_access_token_missing\",\"C2A-CRED-002\":\"c2a_local_at_missing\",\"C2A-CRED-003\":\"c2a_local_at_expired\",\"C2A-CRED-004\":\"c2a_local_at_unverified\",\"C2A-CRED-005\":\"c2a_remote_at_invalid\",\"C2A-CRED-006\":\"c2a_refresh_token_unchanged\",\"C2A-CRED-007\":\"c2a_remote_access_token_missing\",\"C2A-HTTP-001\":\"c2a_http_error\",\"C2A-ID-001\":\"c2a_local_at_identity_mismatch\",\"C2A-ID-002\":\"c2a_local_identity_changed\",\"C2A-ID-003\":\"c2a_remote_account_identity_changed\",\"C2A-ID-004\":\"c2a_remote_token_conflict\",\"C2A-ID-005\":\"c2a_local_account_ambiguous\",\"C2A-LOCAL-001\":\"c2a_account_identity_invalid\",\"C2A-LOCAL-002\":\"c2a_local_account_missing\",\"C2A-LOCAL-003\":\"c2a_local_account_identity_invalid\",\"C2A-LOCAL-004\":\"c2a_local_receipt_writeback_failed\",\"C2A-LOCAL-005\":\"c2a_manual_execution_failed\",\"C2A-LOCAL-006\":\"c2a_client_error\",\"C2A-LOCAL-007\":\"c2a_manual_queue_failed\",\"C2A-LOCAL-008\":\"c2a_local_account_id_invalid\",\"C2A-LOCAL-009\":\"c2a_manual_queue_busy\",\"C2A-LOCAL-010\":\"c2a_manual_queue_deferred\",\"C2A-LOCAL-011\":\"c2a_repair_request_invalid\",\"C2A-LOCAL-012\":\"c2a_scan_queue_failed\",\"C2A-LOCAL-013\":\"c2a_scan_storage_unavailable\",\"C2A-LOCAL-014\":\"c2a_status_unavailable\",\"C2A-LOCAL-015\":\"c2a_refresh_selection_failed\",\"C2A-LOCAL-016\":\"c2a_refresh_batch_failed\",\"C2A-LOCAL-017\":\"c2a_upload_queue_failed\",\"C2A-NET-001\":\"c2a_timeout\",\"C2A-NET-002\":\"c2a_connection_failed\",\"C2A-NET-003\":\"c2a_request_failed\",\"C2A-NET-004\":\"c2a_rate_limited\",\"C2A-NET-005\":\"c2a_server_error\",\"C2A-NET-006\":\"c2a_remote_temporarily_unavailable\",\"C2A-POLICY-001\":\"c2a_account_deactivated\",\"C2A-POLICY-002\":\"c2a_remote_account_disabled\",\"C2A-POLICY-003\":\"c2a_local_account_archived\",\"C2A-POLICY-004\":\"c2a_remote_account_deactivated\",\"C2A-POLICY-005\":\"c2a_repair_cancelled\",\"C2A-POLICY-008\":\"c2a_refresh_attempts_exhausted\",\"C2A-POLICY-006\":\"c2a_scan_in_progress\",\"C2A-POLICY-007\":\"c2a_remote_verification_pending\",\"C2A-REMOTE-001\":\"c2a_update_rejected\",\"C2A-REMOTE-002\":\"c2a_remote_account_missing\",\"C2A-REMOTE-003\":\"c2a_create_rejected\",\"C2A-REMOTE-004\":\"c2a_remote_rate_limited\",\"C2A-REMOTE-005\":\"c2a_remote_quota_exhausted\",\"C2A-SAFE-001\":\"c2a_remote_policy_unverified\",\"C2A-SAFE-002\":\"c2a_remote_auto_removal_enabled\",\"CFG-001\":\"configuration.missing\",\"CFG-CODEX-PHONE-001\":\"codex_phone_verification_disabled\",\"CFG-PWD-SETUP-MFA-001\":\"password_setup_mfa_secret_invalid\",\"DEPLOY-BROWSER-001\":\"browser_unavailable_on_deployment\",\"FLOW-EMAIL-001\":\"email_submit_unconfirmed\",\"FLOW-MFA-CHANGED\":\"mfa_enrollment_step_changed\",\"FLOW-MFA-STEP\":\"mfa_enrollment_unsupported\",\"FLOW-PAGE-001\":\"workflow.page_state\",\"FLOW-PWD-001\":\"workflow.password_entry_not_hydrated\",\"FLOW-PWD-002\":\"workflow.password_entry_not_offered\",\"FLOW-PWD-003\":\"workflow.password_entry_recovery_exhausted\",\"FLOW-PWD-004\":\"workflow.password_settings_entry_unavailable\",\"FLOW-PWD-005\":\"password_entry_navigation_timeout\",\"FLOW-PWD-006\":\"password_entry_navigation_failed\",\"FLOW-PWD-007\":\"password_entry_not_offered\",\"FLOW-PWD-SETUP-001\":\"password_setup_execution_fence_missing\",\"FLOW-PWD-SETUP-002\":\"password_setup_input_invalid\",\"FLOW-PWD-SETUP-003\":\"password_setup_csrf_missing\",\"FLOW-PWD-SETUP-004\":\"password_setup_page_unexpected\",\"FLOW-PWD-SETUP-005\":\"password_setup_redirect_invalid\",\"FLOW-PWD-SETUP-006\":\"password_setup_redirect_limit\",\"FLOW-PWD-SETUP-007\":\"password_setup_untrusted_redirect\",\"FLOW-PWD-SETUP-008\":\"password_setup_page_not_ready\",\"FLOW-REG-AUTH-001\":\"registration_auth_state_unrecognized\",\"FLOW-REG-COMPLETE-001\":\"registration_completion_dispatch_failed\",\"FLOW-REG-COMPLETE-002\":\"registration_completion_incomplete\",\"FLOW-REG-EVIDENCE\":\"protocol_failure_evidence_missing\",\"FLOW-REG-PROFILE-001\":\"registration_profile_submission_unresolved\",\"FLOW-REG-PWD-001\":\"registration_password_entry_unavailable\",\"FLOW-REG-ROUTE-CLOSE\":\"registration_route_close_failed\",\"FLOW-REG-SESSION\":\"protocol_session_incomplete\",\"FLOW-RETRY-001\":\"workflow.retry_blocked\",\"FLOW-SETUP-001\":\"account_setup_step_not_executed\",\"FLOW-SETUP-002\":\"account_setup_step_not_completed\",\"FLOW-STAGE-001\":\"browser_stage_timeout\",\"FLOW-UNSUPPORTED-001\":\"workflow.unsupported\",\"FLOW-VERIFY-001\":\"workflow.verification\",\"LINK-APPROVAL-QUERY\":\"extract_approval_query_failed\",\"LINK-CDK-INVALID\":\"extract_cdk_invalid\",\"LINK-CHECKOUT-ACTIVITY\":\"extract_checkout_unusual_activity\",\"LINK-CHECKOUT-BLOCKED\":\"extract_checkout_blocked\",\"LINK-CHECKOUT-RISK\":\"extract_checkout_risk_blocked\",\"LINK-CHECKOUT-TOKEN\":\"extract_checkout_token_revoked\",\"LINK-COUNTRY-400\":\"extract_country_mismatch\",\"LINK-FAILED\":\"extract_provider_failed\",\"LINK-HTTP-000\":\"external.extract_link.rejected\",\"LINK-ORDER-404\":\"extract_order_not_found\",\"LINK-ORDER-PROGRESS\":\"extract_order_no_progress\",\"LINK-ORDER-QUERY\":\"extract_order_query_failures\",\"LINK-ORDER-TIMEOUT\":\"extract_order_polling_timeout\",\"LINK-PAYMENT-APPROVAL\":\"extract_payment_approval_blocked\",\"LINK-PAYMENT-BLOCKED\":\"extract_payment_blocked\",\"LINK-PAYMENT-METHOD\":\"extract_payment_method_failed\",\"LINK-PAYMENT-SUBMIT\":\"extract_payment_submit_failed\",\"LINK-PROMO-AMOUNT\":\"extract_nonzero_amount\",\"LINK-PROMO-MISSING\":\"extract_promotion_not_applied\",\"LINK-REQUEST-ERROR\":\"extract_provider_request_error\",\"LINK-RESPONSE-ERROR\":\"extract_provider_response_error\",\"LINK-RESPONSE-MISSING\":\"extract_provider_response_missing\",\"LINK-SENTINEL\":\"extract_sentinel_failed\",\"LINK-TASK-FAILED\":\"extract_provider_task_failed\",\"LINK-TOKEN-REVOKED\":\"extract_token_revoked\",\"LINK-UPI-REJECTED\":\"extract_upi_rejected\",\"MAIL-001\":\"external.email\",\"MAIL-002\":\"external.email.service_unavailable\",\"MAIL-003\":\"external.email.account_missing\",\"MAIL-004\":\"external.email.email_butler_prepare\",\"MAIL-BUTLER-V2-001\":\"butler_client_response_invalid\",\"MAIL-BUTLER-V2-002\":\"butler_request_invalid\",\"MAIL-BUTLER-V2-003\":\"butler_lease_id_invalid\",\"MAIL-BUTLER-V2-004\":\"butler_wait_invalid\",\"MAIL-BUTLER-V2-005\":\"butler_since_invalid\",\"MAIL-BUTLER-V2-006\":\"butler_release_response_invalid\",\"MAIL-BUTLER-V2-007\":\"butler_availability_response_invalid\",\"MAIL-BUTLER-V2-008\":\"idempotency_key_invalid\",\"MAIL-BUTLER-V2-009\":\"idempotency_key_required\",\"MAIL-BUTLER-V2-010\":\"provider_not_supported\",\"MAIL-BUTLER-V2-011\":\"service_not_found\",\"MAIL-BUTLER-V2-012\":\"ttl_out_of_range\",\"MAIL-BUTLER-V2-013\":\"allocation_busy\",\"MAIL-BUTLER-V2-014\":\"invalid_code_cursor\",\"MAIL-BUTLER-V2-015\":\"invalid_since\",\"MAIL-BUTLER-V2-AMBIGUOUS\":\"inbound_code_ambiguous\",\"MAIL-BUTLER-V2-API\":\"api_version_retired\",\"MAIL-BUTLER-V2-AUTH\":\"invalid_api_key\",\"MAIL-BUTLER-V2-CLIENT\":\"lease_client_mismatch\",\"MAIL-BUTLER-V2-CODE\":\"butler_code_response_invalid\",\"MAIL-BUTLER-V2-CONFIG\":\"butler_configuration_invalid\",\"MAIL-BUTLER-V2-CONNECT\":\"butler_transport_connection\",\"MAIL-BUTLER-V2-EMPTY\":\"inventory_exhausted\",\"MAIL-BUTLER-V2-EXPIRED\":\"lease_expired\",\"MAIL-BUTLER-V2-EXPIRY\":\"lease_expiry_invalid\",\"MAIL-BUTLER-V2-FORMAT\":\"otp_format_invalid\",\"MAIL-BUTLER-V2-IDENTITY\":\"lease_identity_mismatch\",\"MAIL-BUTLER-V2-INTENT\":\"idempotency_conflict\",\"MAIL-BUTLER-V2-INTENT-EXPIRED\":\"idempotency_result_expired\",\"MAIL-BUTLER-V2-JSON\":\"butler_response_not_json\",\"MAIL-BUTLER-V2-KEY\":\"butler_credentials_missing\",\"MAIL-BUTLER-V2-LIMIT\":\"active_lease_limit\",\"MAIL-BUTLER-V2-MAPPING\":\"lease_mapping_ambiguous\",\"MAIL-BUTLER-V2-NETWORK\":\"butler_transport_failed\",\"MAIL-BUTLER-V2-NOTFOUND\":\"lease_not_found\",\"MAIL-BUTLER-V2-ORIGINAL\":\"lease_original_mapping_required\",\"MAIL-BUTLER-V2-PAGE\":\"butler_pagination_invalid\",\"MAIL-BUTLER-V2-PERMISSION\":\"permission_denied\",\"MAIL-BUTLER-V2-PROVIDER\":\"provider_unavailable\",\"MAIL-BUTLER-V2-RATE\":\"rate_limited\",\"MAIL-BUTLER-V2-RECEIPT\":\"butler_lease_response_invalid\",\"MAIL-BUTLER-V2-RECEIPT-ID\":\"butler_lease_identity_mismatch\",\"MAIL-BUTLER-V2-REDIRECT\":\"butler_endpoint_redirect\",\"MAIL-BUTLER-V2-RELEASED\":\"lease_released\",\"MAIL-BUTLER-V2-RESPONSE\":\"butler_response_invalid\",\"MAIL-BUTLER-V2-RESTORE\":\"lease_restore_required\",\"MAIL-BUTLER-V2-REVOKED\":\"lease_revoked\",\"MAIL-BUTLER-V2-SCAN\":\"signal_scan_unsupported\",\"MAIL-BUTLER-V2-SERVICE\":\"service_not_allowed\",\"MAIL-BUTLER-V2-TIME\":\"otp_before_challenge\",\"MAIL-BUTLER-V2-TIMEOUT\":\"butler_transport_timeout\",\"MAIL-BUTLER-V2-UNAVAILABLE\":\"service_unavailable\",\"MAIL-LOCAL-STOCK-001\":\"local_email_inventory_empty\",\"MAIL-OTP-001\":\"email_otp_failed\",\"MAIL-OTP-002\":\"email_otp_no_mail\",\"MAIL-OTP-005\":\"email_otp_no_mail\",\"MAIL-OTP-EVIDENCE\":\"email_otp_evidence_missing\",\"MAIL-OTP-READ\":\"email_otp_mailbox_failed\",\"MAIL-PWD-SETUP-001\":\"password_setup_otp_invalid\",\"MAIL-PWD-SETUP-002\":\"password_setup_otp_rejected\",\"MAIL-PWD-SETUP-003\":\"password_setup_otp_unavailable\",\"MAIL-PWD-SETUP-004\":\"password_setup_otp_send_unconfirmed\",\"MAIL-PWD-SETUP-005\":\"password_setup_email_otp_failed\",\"MAIL-RECIPIENT-001\":\"recipient_contract_unsupported\",\"MAIL-RECIPIENT-002\":\"recipient_evidence_missing\",\"MAIL-RECIPIENT-003\":\"recipient_ambiguous\",\"MAIL-RECIPIENT-004\":\"recipient_mismatch\",\"MAIL-RECIPIENT-005\":\"mailbox_mismatch\",\"MAIL-RECIPIENT-006\":\"inbound_code_timeout\",\"MAIL-RESOURCE-001\":\"email_resource_expired\",\"MAIL-RESOURCE-002\":\"email_resource_expiry_invalid\",\"MAIL-RESOURCE-003\":\"email_resource_read_failed\",\"MAIL-RESOURCE-004\":\"email_resource_invalid\",\"MAIL-SCAN-001\":\"email_scan_connector_unsupported\",\"MAIL-SEND-001\":\"email_otp_send_failed\",\"MAIL-SEND-002\":\"email_otp_send_rejected\",\"MAIL-SEND-003\":\"email_otp_send_unconfirmed\",\"MAIL-SEND-004\":\"email_otp_send_no_response\",\"MAIL-SEND-005\":\"email_otp_send_unknown\",\"MAIL-SOURCE-001\":\"source_untrusted\",\"MAIL-SOURCE-002\":\"source_authentication_failed\",\"NET-001\":\"external.network\",\"NET-002\":\"external.network.mfa_transport\",\"NET-003\":\"external.network.registration_timeout\",\"NET-ACCOUNT-ROUTE-001\":\"account_action_route_exhausted\",\"NET-ACCOUNT-ROUTE-002\":\"account_action_route_unavailable\",\"NET-AT-BUDGET-001\":\"at_refresh_network_budget_exhausted\",\"NET-AUTH-001\":\"protocol_network_error\",\"NET-AUTH-002\":\"auth_navigation_failed\",\"NET-AUTH-NAVIGATION\":\"browser_auth_navigation_failed\",\"NET-EXTRACT-001\":\"extract_create_transport_error\",\"NET-HTTP2-001\":\"browser_http2_ping_failed\",\"NET-LINK-CERT\":\"extract_certificate_error\",\"NET-LINK-CLIENT-CONNECT\":\"extract_provider_connection_error\",\"NET-LINK-CONNECT\":\"extract_connection_failed\",\"NET-LINK-DNS\":\"extract_provider_dns_error\",\"NET-LINK-TIMEOUT\":\"extract_request_timeout\",\"NET-LINK-TLS\":\"extract_tls_error\",\"NET-MFA-PAGE\":\"mfa_network_error\",\"NET-OTP-CLOSED\":\"otp_network_connection_closed\",\"NET-OTP-DNS\":\"otp_network_name_not_resolved\",\"NET-OTP-FETCH\":\"otp_network_failed_to_fetch\",\"NET-OTP-HTTP2\":\"otp_network_http2_ping_failed\",\"NET-OTP-PROXY\":\"otp_network_proxy_connection_failed\",\"NET-OTP-RESET\":\"otp_network_connection_reset\",\"NET-OTP-TUNNEL\":\"otp_network_tunnel_connection_failed\",\"NET-PWD-SETUP-001\":\"password_setup_network_failed\",\"NET-PWD-SETUP-002\":\"password_setup_sentinel_failed\",\"NET-PWD-SETUP-003\":\"password_setup_protocol_network_error\",\"NET-REG-AUTH\":\"protocol_auth_transport_failed\",\"NET-REG-OTP\":\"protocol_post_otp_transport_failed\",\"NET-REG-PREAUTH\":\"protocol_preauth_transport_failed\",\"NET-REG-UNMAPPED\":\"protocol_unmapped_request_transport_failed\",\"NET-ROUTE-001\":\"network_preflight_failed\",\"NET-ROXY-001\":\"roxy_proxy_tunnel_failed\",\"NET-ROXY-CF-001\":\"cf_proxy_new_ip_unverified\",\"NET-SESSION-001\":\"cached_session_network_failed\",\"NET-SESSION-002\":\"cached_session_http_failed\",\"NET-SESSION-003\":\"session_fetch_failed\",\"OA-000\":\"external.openai\",\"OA-ACCOUNT-HTTP-001\":\"account_action_http_rejected\",\"OA-ACCOUNT-RATE-001\":\"account_action_rate_limited\",\"OA-AUTH-000\":\"auth_route_rejected\",\"OA-AUTH-CF-CHALLENGE\":\"auth_cloudflare_challenge\",\"OA-CODEX-CONSENT-001\":\"codex_consent_unverifiable\",\"OA-CODEX-WORKSPACE-001\":\"codex_workspace_missing\",\"OA-CODEX-WORKSPACE-002\":\"codex_workspace_ambiguous\",\"OA-CODEX-WORKSPACE-003\":\"codex_workspace_mismatch\",\"OA-CODEX-WORKSPACE-004\":\"codex_workspace_unconfirmed\",\"OA-EMAIL-000\":\"external.openai.email_change_failed\",\"OA-EMAIL-001\":\"external.openai.email_change_incomplete\",\"OA-EMAIL-002\":\"external.openai.email_change_account_too_new\",\"OA-EMAIL-003\":\"external.openai.email_change_forbidden\",\"OA-EMAIL-004\":\"external.openai.email_change_recent_login\",\"OA-EMAIL-005\":\"external.openai.email_change_rejected\",\"OA-EMAIL-006\":\"external.openai.email_domain_rejected\",\"OA-EMAIL-VERIFY-001\":\"email_change_verify_prepare_failed\",\"OA-EXTRACT-001\":\"extract_create_invalid_json\",\"OA-EXTRACT-002\":\"extract_create_missing_job_id\",\"OA-EXTRACT-HTTP\":\"extract_create_http_unknown\",\"OA-OTP-CODE-001\":\"email_otp_code_rejected\",\"OA-PLAN-403\":\"external.openai.plan_forbidden\",\"OA-PLAN-COUNTRIES\":\"plan_country_queries_failed\",\"OA-PWD-SETUP-001\":\"password_setup_http_rejected\",\"OA-PWD-SETUP-002\":\"password_setup_security_check\",\"OA-PWD-SETUP-003\":\"password_setup_rate_limited\",\"OA-REG-000\":\"external.openai.registration_rejected\",\"OA-REG-001\":\"external.openai.account_creation_rejected\",\"OA-REG-AUTH-HTTP\":\"protocol_auth_http_failed\",\"OA-REG-AUTH-PWD\":\"protocol_auth_rejected_before_password\",\"OA-REG-CHECKPOINT-001\":\"registration_checkpoint_failed\",\"OA-REG-EXISTS-001\":\"account_create_user_already_exists\",\"OA-REG-POST-001\":\"post_register_failure\",\"OA-REG-PWD-001\":\"registration_password_create_rejected\",\"OA-REG-REQUEST-001\":\"user_register_result_unknown\",\"OA-REG-RESPONSE-001\":\"user_register_continue_url_missing\",\"OA-REG-SESSION-001\":\"account_create_invalid_state\",\"PAYMENT-RESPONSE-MISSING\":\"payment_provider_response_missing\",\"PROXY-001\":\"external.proxy\",\"REQ-RESPONSE-001\":\"remote_response_missing\",\"ROXY-001\":\"external.roxy\",\"ROXY-002\":\"external.roxy_capacity\",\"ROXY-REFRESH-000\":\"roxy_not_configured\",\"ROXY-REFRESH-001\":\"roxy_profile_open_failed\",\"ROXY-REFRESH-002\":\"roxy_driver_attach_failed\",\"ROXY-REFRESH-003\":\"roxy_navigation_failed\",\"ROXY-REFRESH-004\":\"roxy_login_failed\",\"ROXY-REFRESH-005\":\"roxy_session_fetch_failed\",\"ROXY-REFRESH-006\":\"roxy_authenticated_callback_failed\",\"ROXY-REFRESH-007\":\"roxy_login_page_not_ready\",\"ROXY-REFRESH-008\":\"roxy_login_page_timeout\",\"ROXY-REFRESH-009\":\"roxy_login_preflight_timeout\",\"ROXY-REFRESH-010\":\"roxy_login_preflight_failed\",\"ROXY-REFRESH-011\":\"password_entry_navigation_failed\",\"ROXY-REFRESH-012\":\"profile_completion_required\",\"SALES-BROWSER-UNSUPPORTED\":\"sales_browser_unsupported\",\"SALES-BROWSER-UNAVAILABLE\":\"sales_browser_unavailable\",\"SALES-BROWSER-PERMISSION\":\"sales_browser_permission_denied\",\"SALES-BROWSER-TIMEOUT\":\"sales_browser_timeout\",\"SALES-BROWSER-TAB\":\"sales_browser_tab_missing\",\"SALES-BROWSER-TOKEN\":\"sales_browser_token_missing\",\"SALES-BROWSER-RESPONSE\":\"sales_browser_response_invalid\",\"SALES-BROWSER-ACCOUNTS\":\"sales_browser_multiple_accounts\",\"STATE-001\":\"task.pending\",\"SUB2-AUTH-001\":\"sub2api_auth_rejected\",\"SUB2-CONFIG-001\":\"sub2api_config_invalid\",\"SUB2-CONFIG-002\":\"sub2api_backend_changed\",\"SUB2-CONFIRM-001\":\"sub2api_sync_unconfirmed\",\"SUB2-CONFIRM-002\":\"sub2api_sync_failed\",\"SUB2-CONTRACT-001\":\"sub2api_account_missing\",\"SUB2-CONTRACT-006\":\"sub2api_remote_deleted\",\"SUB2-LOCAL-006\":\"sub2api_association_read_failed\",\"SUB2-CONTRACT-002\":\"sub2api_account_id_invalid\",\"SUB2-CONTRACT-003\":\"sub2api_import_result_invalid\",\"SUB2-CONTRACT-004\":\"sub2api_response_invalid\",\"SUB2-CONTRACT-005\":\"sub2api_pagination_limit\",\"SUB2-CRED-001\":\"sub2api_credential_invalid\",\"SUB2-CRED-002\":\"sub2api_credential_missing\",\"SUB2-CRED-003\":\"sub2api_oauth_incomplete\",\"SUB2-CRED-004\":\"sub2api_credential_reauthorization_required\",\"SUB2-HTTP-001\":\"sub2api_http_error\",\"SUB2-ID-001\":\"sub2api_credential_identity_missing\",\"SUB2-ID-002\":\"sub2api_credential_identity_mismatch\",\"SUB2-ID-003\":\"sub2api_account_identity_mismatch\",\"SUB2-ID-004\":\"sub2api_account_ambiguous\",\"SUB2-LOCAL-001\":\"sub2api_manual_local_writeback_failed\",\"SUB2-LOCAL-002\":\"sub2api_manual_execution_failed\",\"SUB2-LOCAL-003\":\"sub2api_client_error\",\"SUB2-LOCAL-004\":\"sub2api_sync_execution_error\",\"SUB2-LOCAL-005\":\"sub2api_local_confirmation_conflict\",\"SUB2-NET-001\":\"sub2api_timeout\",\"SUB2-NET-002\":\"sub2api_connection_failed\",\"SUB2-NET-003\":\"sub2api_request_failed\",\"SUB2-POLICY-001\":\"sub2api_account_deactivated\",\"SUB2-POLICY-002\":\"sub2api_target_archived\",\"SUB2-POLICY-003\":\"sub2api_credential_generation_changed\",\"SUB2-REMOTE-001\":\"sub2api_upload_rejected\",\"SUB2-REMOTE-002\":\"sub2api_operation_rejected\",\"SYS-002\":\"service.interrupted\",\"SYS-BROWSER-001\":\"internal.browser\",\"SYS-BULK-ADAPTER-OPERATION\":\"adapter_operation_unmapped\",\"SYS-BULK-ADAPTER-STATUS\":\"adapter_status_unmapped\",\"SYS-BULK-AT-RECEIPT\":\"refresh_confirmation_missing\",\"SYS-BULK-PLAN-RESULT\":\"plan_result_confirmation_missing\",\"SYS-BULK-SETUP-RECEIPT\":\"setup_confirmation_missing\",\"SYS-CODE-001\":\"internal.code\",\"SYS-CONC-001\":\"scheduler_store_unavailable\",\"SYS-CONC-003\":\"permit_owner_lost\",\"SYS-DB-001\":\"internal.storage\",\"SYS-DB-PWD-REC\":\"password_recovery_database_error\",\"SYS-KERNEL-001\":\"sentinel_rs_binary_unavailable\",\"SYS-KERNEL-002\":\"sentinel_rs_result_invalid\",\"SYS-KERNEL-003\":\"sentinel_rs_otp_timeout\",\"SYS-KERNEL-004\":\"sentinel_rs_registration_failed\",\"SYS-KERNEL-005\":\"sentinel_rs_remote_account_exists\",\"SYS-KERNEL-006\":\"sentinel_rs_twofa_failed\",\"SYS-PWD-REC-005\":\"password_recovery_cause_unregistered\",\"SYS-PWD-SETUP-001\":\"password_setup_runtime_failed\",\"SYS-REFRESH-001\":\"refresh_driver_exception\",\"SYS-REFRESH-RESULT\":\"refresh_result_invalid\",\"SYS-REFRESH-WRITEBACK\":\"refresh_local_commit_failed\",\"SYS-REQ-001\":\"internal.request_prepare\",\"SYS-SETUP-WRITEBACK\":\"account_setup_local_commit_failed\",\"SYS-WORKER-001\":\"worker_interrupted\",\"TASK-CONC-WAIT\":\"task.pending\",\"UNK-000\":\"unknown.unclassified\",\"USR-001\":\"user.interrupted\",\"USR-REFRESH-001\":\"refresh_cancelled\",\"TEAM-ALREADY-BOUND\":\"team_already_bound\",\"TEAM-ACCOUNT-IDENTITY\":\"account_identity_changed\",\"TEAM-LIMIT-REQUIRED\":\"team_limit_required\",\"TEAM-WORKSPACE-UNAVAILABLE\":\"team_workspace_unavailable\",\"TEAM-WORKSPACE-DEACTIVATED\":\"team_workspace_deactivated\",\"TEAM-WORKSPACE-NOT-VISIBLE\":\"team_workspace_not_visible\",\"TEAM-WORKSPACE-ACCESS-UNCONFIRMED\":\"team_workspace_access_unconfirmed\",\"TEAM-WORKSPACE-STATUS-UNKNOWN\":\"team_workspace_status_unknown\",\"TEAM-WORKSPACE-STATUS-CHECK-FAILED\":\"team_workspace_status_check_failed\",\"TEAM-PERMISSION-DENIED\":\"team_permission_denied\",\"TEAM-INVITE-RATE\":\"team_invite_rate_limited\",\"TEAM-INVITE-REJECTED\":\"team_invite_rejected\",\"TEAM-INVITE-RECEIPT\":\"team_invite_receipt_missing\",\"TEAM-INVITATION-EXPIRED\":\"team_invitation_expired\",\"TEAM-INVITATION-REVOKED\":\"team_invitation_revoked\",\"TEAM-WORKSPACE-MISMATCH\":\"team_workspace_mismatch\",\"TEAM-MEMBER-UNCONFIRMED\":\"team_member_unconfirmed\",\"TEAM-SAVE-FAILED\":\"team_save_failed\",\"TEAM-EXECUTION-LOST\":\"team_execution_lost\",\"TEAM-OUTBOX-SAVE\":\"team_outbox_store_failed\",\"TEAM-CHILD-FAILED\":\"team_child_failed\",\"TEAM-EXECUTION-FAILED\":\"team_execution_failed\",\"TEAM-ACCEPT-RECEIPT\":\"team_accept_receipt_missing\",\"TEAM-ACCOUNT-BUSY\":\"team_account_busy\",\"TEAM-STORE-UNAVAILABLE\":\"team_store_unavailable\",\"TEAM-AUTH-NETWORK\":\"team_auth_network_failed\",\"TEAM-AUTH-REQUIRED\":\"team_auth_required\",\"TEAM-AUTH-RESPONSE\":\"team_auth_response_invalid\",\"TEAM-AUTH-CONTEXT\":\"team_auth_context_invalid\",\"TEAM-REMOTE-NETWORK\":\"team_remote_network_failed\",\"TEAM-REMOTE-HTTP\":\"team_remote_http_failed\",\"TEAM-REMOTE-RESPONSE\":\"team_remote_response_invalid\",\"TEAM-INVITE-UNSUPPORTED\":\"team_invite_unsupported\",\"TEAM-ACCEPT-UNSUPPORTED\":\"team_accept_unsupported\",\"TEAM-ROLE-OWNER-REQUIRED\":\"team_role_change_owner_required\",\"TEAM-ROLE-MEMBER-MISSING\":\"team_role_change_member_missing\",\"TEAM-ROLE-MEMBERS-INCOMPLETE\":\"team_role_change_members_incomplete\",\"TEAM-ROLE-TOO-EARLY\":\"team_role_change_too_early\",\"TEAM-ROLE-RATE-LIMITED\":\"team_role_change_rate_limited\",\"TEAM-ROLE-UNCONFIRMED\":\"team_role_change_unconfirmed\",\"TEAM-ROLE-LAST-OWNER\":\"team_role_change_last_owner\",\"TEAM-ROLE-MANAGER-DEMOTION\":\"team_role_change_manager_demotion\",\"TEAM-ROLE-MANAGER-CHANGED\":\"team_role_change_manager_changed\",\"TEAM-ROLE-TARGET-CHANGED\":\"team_role_change_target_changed\",\"TEAM-ROLE-MEMBER-INELIGIBLE\":\"team_role_change_member_ineligible\",\"TEAM-ROLE-RECEIPT-MISSING\":\"team_role_change_receipt_missing\",\"TEAM-MEMBER-LEAVE-TARGET-CHANGED\":\"team_member_leave_target_changed\",\"TEAM-MEMBER-LEAVE-MANAGER\":\"team_member_leave_manager\",\"TEAM-MEMBER-LEAVE-INVITATION-ACTIVE\":\"team_member_leave_invitation_active\",\"TEAM-MEMBER-LEAVE-MANAGER-CHANGED\":\"team_member_leave_manager_changed\",\"TEAM-MEMBER-LEAVE-NEWER-EVIDENCE\":\"team_member_leave_newer_evidence\",\"TEAM-MEMBER-LEAVE-MEMBER-MISSING\":\"team_member_leave_member_missing\",\"TEAM-MEMBER-LEAVE-UNLINKED\":\"team_member_leave_unlinked\",\"TEAM-MEMBER-LEAVE-INELIGIBLE\":\"team_member_leave_ineligible\",\"TEAM-MEMBER-LEAVE-UNCONFIRMED\":\"team_member_leave_unconfirmed\",\"TEAM-MEMBER-LEAVE-RECEIPT-MISSING\":\"team_member_leave_receipt_missing\",\"TEAM-MEMBER-LEAVE-LAST-OWNER\":\"team_member_leave_last_owner\",\"TEAM-MEMBER-LEAVE-RATE-LIMITED\":\"team_member_leave_rate_limited\",\"TEAM-MEMBER-LEAVE-REJECTED\":\"team_member_leave_rejected\",\"TEAM-MEMBER-LEAVE-ACTOR-UNAVAILABLE\":\"team_member_leave_actor_unavailable\",\"TEAM-MEMBER-LEAVE-IN-PROGRESS\":\"team_member_leave_in_progress\",\"TEAM-MEMBER-LEAVE-JOIN-PENDING\":\"team_member_leave_join_pending\",\"TEAM-MEMBER-LEAVE-DEACTIVATED-OWNER\":\"team_member_leave_deactivated_owner\",\"TEAM-MEMBER-LEAVE-ACTIVE-WORKSPACE-REQUIRED\":\"team_member_leave_active_workspace_required\",\"password_settings_entry_unavailable\":\"workflow.password_settings_entry_unavailable\",\"account_deactivated\":\"account.deactivated\",\"signal_receipt_invalid\":\"mailbox_scan_response_invalid\",\"signal_scan_failed\":\"mailbox_scan_failed\",\"remote_existing\":\"remote_identity_existing\"}"),
	fallback: "失败诊断缺失",
	operationLabels: {
		account_setup: "配置账号",
		auth_session: "建立认证会话",
		browser_navigation: "浏览器页面导航",
		bulk_mutation: "执行批量变更",
		bulk_terminate: "执行批量终止",
		c2a_create_account: "创建 C2A 账号",
		c2a_receipt_writeback: "保存 C2A 回执",
		c2a_repair_submit: "提交 C2A 修复",
		c2a_resolve: "定位 C2A 账号",
		c2a_safety: "检查 C2A 策略",
		c2a_scan: "扫描 C2A 账号",
		c2a_authenticate: "复用登录会话",
		c2a_platform_oauth: "获取 Platform 凭据",
		c2a_credentials_readback: "读回 C2A 凭据",
		c2a_update_access_token: "更新 C2A 凭据",
		callback: "接收授权回调",
		"change_email.begin": "开始邮箱换绑",
		"change_email.verify": "验证新邮箱",
		codex_account_readback: "读回 Codex 账号",
		codex_account_writeback: "保存 Codex 账号",
		codex_callback: "接收 Codex 回调",
		codex_callback_receipt_save: "保存授权回调回执",
		codex_consent: "确认 Codex 授权",
		codex_credential_confirm: "确认 Codex 凭证",
		codex_credential_readback: "读回 Codex 凭证",
		codex_credential_save: "保存 Codex 凭证",
		codex_oauth: "执行 Codex 授权",
		codex_refresh_marker: "保存 Codex 刷新标记",
		codex_refresh_receipt: "保存 Codex 刷新回执",
		codex_session_diagnostic: "检查 Codex 会话",
		codex_token_exchange: "交换 Codex 令牌",
		codex_token_refresh: "刷新 Codex 令牌",
		database_write: "写入数据库",
		email_change: "提交邮箱换绑",
		email_otp: "验证邮箱验证码",
		email_otp_send: "发送邮箱验证码",
		email_otp_validate: "校验邮箱验证码",
		email_submit: "提交邮箱",
		extract_job_create: "创建提链任务",
		extract_link: "执行提链",
		extract_link_create: "创建提链请求",
		extract_link_preflight: "提链预检",
		extract_link_query: "查询提链结果",
		extract_link_writeback: "保存提链结果",
		extract_payment_query: "查询提链付款",
		extract_payment_submit: "提交提链付款",
		independent_payment_order: "核对独立支付订单",
		independent_payment_query: "查询独立支付结果",
		independent_payment_submit: "提交独立支付",
		independent_payment_writeback: "保存独立支付结果",
		live_check: "检查账号状态",
		live_check_preflight: "查活预检",
		local_commit: "提交本地保存",
		local_readback: "读回本地结果",
		local_writeback: "保存本地结果",
		mailbox_scan: "扫描邮箱",
		mailbox_wait: "等待邮件",
		mfa_activate: "提交 2FA 配置",
		mfa_enroll: "申请 2FA 配置",
		mfa_issue_challenge: "获取验证挑战",
		mfa_verify: "验证 TOTP",
		network_preflight: "检查网络",
		oauth_callback: "接收 OAuth 回调",
		otp_send: "发送验证码",
		otp_validate: "校验验证码",
		password_change: "修改密码",
		password_create: "创建密码",
		password_email_fallback: "密码验证后转邮箱验证",
		password_login: "使用密码登录",
		password_reset: "提交新密码",
		password_sentinel: "检查密码请求凭据",
		password_setup: "补齐密码",
		password_submit: "提交密码",
		password_verify: "验证密码",
		payment: "处理付款",
		payment_aftercare: "付款后收尾",
		payment_material_select: "选择支付材料",
		payment_plus_verify: "核验 Plus 到账",
		phone_provider: "调用接码服务",
		phone_send: "发送手机验证码",
		phone_validate: "校验手机验证码",
		phone_verification: "验证手机",
		phone_wait: "等待短信",
		plan_check: "查询套餐",
		plan_writeback: "保存套餐结果",
		preauth: "认证预检",
		profile_submit: "提交账号资料",
		protocol_v2_auth: "协议 V2 认证",
		protocol_v3_auth: "协议 V3 认证",
		register: "创建账号",
		registration_resume_dispatch: "注册续跑入队",
		registration_completion_dispatch: "派发注册后任务",
		registration_core_save: "保存注册账号",
		registration_email_acquire: "领取注册邮箱",
		registration_route_close: "关闭注册线路",
		roxy_at: "读取浏览器令牌",
		roxy_callback: "接收浏览器回调",
		roxy_driver: "启动浏览器驱动",
		roxy_email_otp: "浏览器邮箱验证",
		roxy_login: "浏览器登录",
		roxy_navigation: "浏览器导航",
		roxy_open: "打开浏览器",
		roxy_session: "读取浏览器会话",
		sales_history_read: "读取销售历史",
		sales_history_save: "保存销售历史",
		sales_inventory_import: "导入店铺库存",
		sales_inventory_readback: "回读店铺库存",
		sales_listing_save: "保存上架结果",
		sales_orders_query: "查询销售订单",
		sales_preflight: "销售预检",
		sales_product_query: "查询店铺商品",
		sales_shop_verify: "核验店铺",
		sales_source_archive: "归档来源账号",
		sales_source_read: "读取来源账号",
		sentinel_cache_read: "读取 Sentinel 缓存",
		sentinel_cache_write: "保存 Sentinel 缓存",
		sentinel_maintenance_preflight: "Sentinel 维护预检",
		sentinel_resource_check: "检查 Sentinel 资源",
		sentinel_resource_download: "下载 Sentinel 资源",
		sentinel_resource_validate: "校验 Sentinel 资源",
		session: "建立会话",
		session_fetch: "获取会话",
		session_reuse: "复用会话",
		sub2api_configuration: "检查 Sub2API 配置",
		sub2api_credential_read: "读取 Sub2API 凭据",
		sub2api_enable: "启用 Sub2API 账号",
		sub2api_manual_upload: "手动上传 Sub2API",
		sub2api_metadata_writeback: "保存 Sub2API 同步记录",
		sub2api_repair_submit: "提交 Sub2API 修复",
		sub2api_resolve: "定位 Sub2API 账号",
		sub2api_scan: "扫描 Sub2API 账号",
		sub2api_sync: "同步 Sub2API",
		sub2api_sync_queue: "排队同步 Sub2API",
		sub2api_upload: "上传 Sub2API 凭据",
		sub2api_confirmation_receipt: "核对 Sub2API 确认回执",
		sub2api_metadata_readback: "回读 Sub2API 同步记录",
		sub2api_response_receipt: "接收 Sub2API 响应回执",
		team_accept: "接受 Team 邀请",
		team_auth: "Team 身份认证",
		team_invite: "发送 Team 邀请",
		team_join: "加入 Team",
		team_join_request: "处理 Team 加入请求",
		team_member_leave: "退出 Team",
		team_member_leave_reconcile: "核验 Team 退出结果",
		team_member_role: "调整 Team 成员角色",
		team_probe: "探测 Team 工作区",
		team_reverify: "复核 Team 管理权限",
		team_sync: "同步 Team",
		token_refresh: "刷新令牌",
		twofa_activate: "激活 2FA",
		twofa_candidate_check: "检查已有激活状态",
		twofa_enroll: "申请 2FA 配置",
		workspace_select: "选择工作区"
	}
}, n = {
	...e.codeLabels,
	...e.causeCodeLabels
}, r = e.displayCodeLabels, i = e.categoryLabels, a = e.rules.map((e) => ({
	...e,
	match: new RegExp(e.pattern)
})), o = t.reasonLabels, s = t.aliases, c = (e, t) => Object.hasOwn(e, t) ? e[t] : void 0;
function l(t) {
	if (!t) return e.fallback;
	for (let i of e.lookupFields) {
		let e = String(t[i] ?? "").trim();
		if (!e) continue;
		let l = c(i.includes("display") ? r : n, e);
		if (l) return l;
		let u = c(o, c(s, e) || e);
		if (u) return u;
		let d = a.find((t) => t.fields.includes(i) && t.match.test(e));
		if (d) return d.label;
	}
	return c(i, String(t.category ?? "")) || c(i, String(t.source ?? "")) || e.fallback;
}
export { t as n, l as t };
