import { at as e } from "./_plugin-vue_export-helper-BjR0h-zT.js";
var t = {
	lookupFields: [
		"cause_display_code",
		"cause_code",
		"code",
		"error_code",
		"display_code"
	],
	codeOverrides: {
		account_create_registration_disallowed: "注册被上游禁止",
		c2a_repair_cooldown: "等待修复冷却",
		c2a_scan_cycle_limit: "本轮调度已达上限",
		c2a_sync_complete: "远端同步已完成",
		c2a_remote_at_newer: "远端凭据已更新",
		cf_proxy_new_ip_unverified: "新出口地址未确认",
		codex_credential_confirmation_missing: "授权凭据确认缺失",
		completion_confirmation_missing: "账号补全结果缺失",
		concurrency_policy_invalid: "并发策略无效",
		concurrency_policy_migration_required: "并发策略待迁移",
		concurrency_policy_missing: "并发策略缺失",
		config_revision_changed: "配置版本已变化",
		diagnostic_cause_unresolved: "失败原因未记录",
		email_cutover_route_changed: "收件路由已变化",
		email_cutover_target_invalid: "邮箱迁移目标无效",
		email_derivation_address_collision: "子地址重复",
		email_derivation_address_invalid: "母邮箱地址无效",
		email_derivation_capacity_exhausted: "子地址额度不足",
		email_derivation_identity_conflict: "子地址身份不符",
		email_derivation_inventory_empty: "子地址库存不足",
		email_derivation_parent_unavailable: "母邮箱不可用",
		email_derivation_profile_unavailable: "子地址收件配置无效",
		email_derivation_request_conflict: "子地址请求冲突",
		email_derivation_source_disabled: "子地址来源未启用",
		email_derivation_source_unsupported: "子地址来源不支持",
		email_entry_not_ready: "邮箱入口未就绪",
		email_otp_invalid: "邮箱验证码无效",
		email_transition_timeout: "邮箱认证跳转超时",
		execution_active: "等待上次执行退出",
		executor_capacity: "等待执行空位",
		executor_submit_failed: "执行器未接收任务",
		fairness_turn: "等待调度轮转",
		global_capacity: "等待全局空位",
		icloud_identity_not_found: "原邮箱身份不存在",
		icloud_result_conflict: "邮箱上报结果冲突",
		inbound_request_failed: "入站取码请求失败",
		inbound_storage_error: "入站邮件存储异常",
		invalid_key: "邮箱密钥校验失败",
		local_browser_submission_conflict: "浏览器提交上下文冲突",
		local_config_schema_mismatch: "配置结构不匹配",
		mfa_activation_unconfirmed: "双重验证激活未确认",
		mfa_otp_provider_not_cooperative: "验证码适配器不支持",
		password_change_session_required: "需先刷新登录态",
		password_reset_send_otp_failed: "重置发码失败",
		password_reset_otp_rejected: "重置验证码被拒",
		password_reset_otp_timeout: "重置验证码超时",
		password_reset_rejected: "重置请求被拒",
		password_reset_cooldown: "重置冷却",
		sensitive_action_cooldown: "重置冷却",
		password_reset_failed: "改密执行失败",
		password_reset_request_failed: "重置发码请求未完成",
		password_recovery_account_deactivated: "本地账号已停用",
		password_recovery_account_identity_mismatch: "账号邮箱身份不符",
		password_recovery_attempt_password_conflict: "原注册密码冲突",
		password_recovery_candidate_generation_failed: "候选密码生成失败",
		password_recovery_candidate_invalid: "候选密码无效",
		password_recovery_candidate_login_context_invalid: "候选认证上下文不符",
		password_recovery_candidate_login_fact_invalid: "候选认证事实不符",
		password_recovery_candidate_login_receipt_invalid: "候选认证回执不足",
		password_recovery_candidate_login_unconfirmed: "候选认证未确认",
		password_recovery_checkpoint_missing: "恢复检查点缺失",
		password_recovery_confirmation_invalid: "恢复确认缺失",
		password_recovery_credential_context_invalid: "恢复凭据无效",
		password_recovery_credential_decryption_failed: "恢复凭据解密失败",
		password_recovery_encryption_key_invalid: "恢复密钥无效",
		password_recovery_encryption_key_missing: "恢复密钥缺失",
		password_recovery_identity_unconfirmed: "原邮箱身份未确认",
		password_recovery_manual_operation_mismatch: "手动操作归属不符",
		password_recovery_operation_execution_mismatch: "恢复执行身份不符",
		password_recovery_operation_identity_mismatch: "恢复操作身份不符",
		password_recovery_operation_inactive: "恢复操作未执行",
		password_recovery_operation_lease_invalid: "恢复租约无效",
		password_recovery_owner_active: "恢复检查点被占用",
		password_recovery_owner_invalid: "恢复归属无效",
		password_recovery_owner_missing: "恢复执行归属缺失",
		password_recovery_password_add_context_invalid: "添加密码回执不符",
		password_recovery_password_conflict: "密码版本冲突",
		password_recovery_password_login_confirmation_mismatch: "原密码版本不符",
		password_recovery_password_login_confirmation_not_prepared: "候选密码待确认",
		password_recovery_password_login_confirmation_unverified: "密码验证证据不足",
		password_recovery_recovery_intent_conflict: "密码恢复操作冲突",
		password_recovery_recovery_intent_invalid: "恢复操作类型无效",
		password_recovery_recovery_not_found: "恢复检查点不存在",
		password_recovery_recovery_owner_mismatch: "检查点执行归属不符",
		password_recovery_registration_attempt_conflict: "注册检查点冲突",
		password_recovery_registration_execution_mismatch: "注册执行身份不符",
		password_recovery_registration_identity_mismatch: "原注册身份不符",
		password_recovery_registration_operation_mapping_mismatch: "注册任务映射不符",
		password_recovery_reset_result_unknown: "密码重置结果未确认",
		password_recovery_session_context_invalid: "恢复会话身份不符",
		password_recovery_state_invalid: "恢复目标状态无效",
		password_recovery_state_transition_invalid: "恢复状态不可推进",
		password_recovery_unconfirmed: "候选密码未确认",
		password_recovery_version_conflict: "恢复检查点版本冲突",
		profile_auth_error: "资料认证页面错误",
		profile_session_read_failed: "资料后会话读取失败",
		profile_session_unconfirmed: "资料后会话未确认",
		service_not_authorized: "邮箱服务未授权",
		auth_page_response_headers_invalid: "认证响应头异常",
		probe_not_ready: "等待探测完成",
		probe_expired: "探测已过期",
		probe_revision_conflict: "探测版本变化",
		probe_identity_mismatch: "探测身份不符",
		manager_permission_unconfirmed: "管理权限待核验",
		already_in_another_team: "已属其他Team",
		already_member: "已是成员",
		missing_auth_materials: "缺认证材料",
		selection_team_mismatch: "名单团队不符",
		no_eligible_targets: "无可处理目标",
		waiting_account: "等待账号空闲",
		waiting_sync: "等待同步",
		waiting_capacity: "等待名额",
		team_join_endpoint_required: "请从团队加入",
		selection_transaction_required: "名单事务缺失",
		workspace_paid_seat_capacity_exhausted: "工作区席位不足",
		workspace_join_request_pending: "加入待审批",
		workspace_invite_seat_type_mismatch: "邀请席位不符",
		autojoin_retry_pending: "等待加入重试",
		registration_snapshot_missing: "注册设备快照缺失",
		registration_snapshot_read_failed: "注册设备快照读取失败",
		registration_snapshot_binding_mismatch: "注册设备绑定不符",
		registration_snapshot_source_mismatch: "注册设备来源不符",
		registration_snapshot_incomplete: "注册设备快照不完整",
		registration_snapshot_invalid: "注册设备快照无效",
		registration_snapshot_provenance_missing: "设备快照来源标记缺失",
		registration_vm_observation_unavailable: "注册设备观察不可用",
		registration_vm_source_scope_unavailable: "注册设备观察范围缺失",
		registration_vm_fields_unavailable: "注册设备字段缺失",
		registration_vm_source_driver_unsupported: "注册驱动不支持观察",
		device_replay_snapshot_ineligible: "设备快照不支持重放",
		recovery_source_binding_missing: "恢复设备来源缺失",
		recovery_source_binding_conflict: "恢复设备来源冲突",
		recovery_source_binding_invalid: "恢复设备来源无效",
		device_replay_mode_invalid: "设备重放模式无效",
		device_replay_transport_unavailable: "设备重放传输不可用",
		device_replay_transport_version_unsupported: "重放传输版本不支持",
		device_replay_emulation_unsupported: "重放模拟配置不支持",
		device_replay_transport_reset_requires_reopen: "重放会话需要重建",
		device_replay_timezone_unsupported: "重放时区不支持",
		device_replay_account_binding_mismatch: "重放账号绑定不符",
		device_replay_device_id_mismatch: "重放设备标识不符",
		device_replay_device_cookie_unobserved: "设备Cookie未见",
		device_replay_device_cookie_mismatch: "设备Cookie不符",
		device_replay_device_cookie_missing: "设备Cookie缺失",
		device_replay_sentinel_failed: "重放设备校验失败",
		device_replay_vm_probe_unavailable: "重放设备探针不可用",
		device_replay_vm_probe_failed: "重放设备探针失败",
		device_replay_vm_probe_invalid_response: "重放设备探针响应无效",
		device_replay_probe_session_mismatch: "重放探针会话不符",
		device_replay_probe_transport_mismatch: "重放探针传输不符",
		device_replay_probe_emulation_mismatch: "重放探针模拟不符",
		device_replay_password_missing: "设备重放密码缺失",
		device_replay_password_not_submitted: "重放密码验证未提交",
		device_replay_authenticated_session_missing: "重放认证会话缺失",
		registration_driver_missing: "注册来源驱动缺失",
		registration_driver_not_supported: "注册驱动不支持重放"
	},
	displayOverrides: {
		"AUTH-MFA-CONFIRM": "双重验证激活未确认",
		"AUTH-PWD-REC-001": "候选密码未确认",
		"AUTH-PWD-REC-002": "候选认证未确认",
		"AUTH-PWD-REC-003": "密码重置结果未确认",
		"AUTH-PWD-RESET-001": "需先刷新登录态",
		"AUTH-PWD-RESET-002": "重置发码失败",
		"AUTH-PWD-RESET-003": "重置验证码被拒",
		"AUTH-PWD-RESET-004": "重置验证码超时",
		"AUTH-PWD-RESET-005": "重置请求被拒",
		"AUTH-PWD-RESET-013": "重置冷却",
		"AUTH-PWD-RESET-011": "改密执行失败",
		"AUTH-PWD-RESET-012": "重置发码请求未完成",
		"CFG-CONC-001": "并发策略无效",
		"CFG-CONC-002": "并发策略缺失",
		"CFG-PWD-REC-001": "恢复密钥缺失",
		"CFG-PWD-REC-002": "恢复密钥无效",
		"FLOW-EMAIL-002": "邮箱认证跳转超时",
		"FLOW-EMAIL-003": "邮箱入口未就绪",
		"FLOW-PROFILE-001": "资料后会话读取失败",
		"FLOW-PROFILE-002": "资料后会话未确认",
		"FLOW-PROFILE-003": "资料认证页面错误",
		"FLOW-PWD-REC-001": "恢复归属无效",
		"FLOW-PWD-REC-002": "恢复操作未执行",
		"FLOW-PWD-REC-003": "恢复执行身份不符",
		"FLOW-PWD-REC-004": "恢复操作身份不符",
		"FLOW-PWD-REC-005": "原注册身份不符",
		"FLOW-PWD-REC-006": "注册执行身份不符",
		"FLOW-PWD-REC-007": "注册任务映射不符",
		"FLOW-PWD-REC-008": "手动操作归属不符",
		"FLOW-PWD-REC-009": "账号邮箱身份不符",
		"FLOW-PWD-REC-010": "本地账号已停用",
		"FLOW-PWD-REC-011": "恢复租约无效",
		"FLOW-PWD-REC-012": "恢复检查点被占用",
		"FLOW-PWD-REC-013": "注册检查点冲突",
		"FLOW-PWD-REC-014": "密码版本冲突",
		"FLOW-PWD-REC-015": "恢复检查点不存在",
		"FLOW-PWD-REC-016": "检查点执行归属不符",
		"FLOW-PWD-REC-017": "原注册密码冲突",
		"FLOW-PWD-REC-018": "恢复目标状态无效",
		"FLOW-PWD-REC-019": "恢复确认缺失",
		"FLOW-PWD-REC-020": "恢复检查点版本冲突",
		"FLOW-PWD-REC-021": "恢复状态不可推进",
		"FLOW-PWD-REC-022": "恢复检查点缺失",
		"FLOW-PWD-REC-023": "恢复执行归属缺失",
		"FLOW-PWD-REC-024": "原邮箱身份未确认",
		"FLOW-PWD-REC-025": "候选认证上下文不符",
		"FLOW-PWD-REC-026": "候选认证回执不足",
		"FLOW-PWD-REC-027": "候选认证事实不符",
		"FLOW-PWD-REC-028": "密码恢复操作冲突",
		"FLOW-PWD-REC-029": "添加密码回执不符",
		"FLOW-PWD-REC-030": "候选密码待确认",
		"FLOW-PWD-REC-031": "原密码版本不符",
		"FLOW-PWD-REC-032": "密码验证证据不足",
		"FLOW-PWD-REC-033": "恢复会话身份不符",
		"MAIL-BUTLER-AUTH-001": "邮箱密钥校验失败",
		"MAIL-BUTLER-AUTH-002": "邮箱服务未授权",
		"MAIL-BUTLER-REQUEST-001": "入站取码请求失败",
		"MAIL-BUTLER-STORAGE-001": "入站邮件存储异常",
		"MAIL-OTP-004": "邮箱验证码无效",
		"MAIL-REPORT-001": "邮箱上报结果冲突",
		"MAIL-REPORT-002": "原邮箱身份不存在",
		"MAIL-ROUTE-001": "邮箱迁移目标无效",
		"MAIL-ROUTE-002": "收件路由已变化",
		"MAIL-STOCK-001": "子地址库存不足",
		"MAIL-STOCK-002": "子地址身份不符",
		"MAIL-STOCK-003": "子地址来源不支持",
		"MAIL-STOCK-004": "子地址收件配置无效",
		"MAIL-STOCK-005": "子地址额度不足",
		"MAIL-STOCK-006": "子地址请求冲突",
		"MAIL-STOCK-007": "子地址来源未启用",
		"MAIL-STOCK-008": "母邮箱不可用",
		"MAIL-STOCK-009": "母邮箱地址无效",
		"MAIL-STOCK-010": "子地址重复",
		"NET-ROXY-CF-001": "新出口地址未确认",
		"OA-REG-DISALLOWED-001": "注册被上游禁止",
		"SYS-BULK-CODEX-CREDENTIAL": "授权凭据确认缺失",
		"SYS-BULK-COMPLETION-RESULT": "账号补全结果缺失",
		"SYS-BULK-DIAGNOSTICS": "失败原因未记录",
		"SYS-CONC-002": "执行器未接收任务",
		"SYS-CONFIG-SCHEMA": "配置结构不匹配",
		"SYS-MFA-OTP": "验证码适配器不支持",
		"SYS-PWD-REC-001": "恢复凭据无效",
		"SYS-PWD-REC-002": "恢复凭据解密失败",
		"SYS-PWD-REC-003": "候选密码生成失败",
		"SYS-PWD-REC-004": "候选密码无效",
		"SYS-PWD-REC-006": "恢复操作类型无效",
		"SYS-SUBMISSION-001": "浏览器提交上下文冲突",
		"TEAM-PROBE-NOT-READY": "等待探测完成",
		"TEAM-PROBE-EXPIRED": "探测已过期",
		"TEAM-PROBE-REVISION": "探测版本变化",
		"TEAM-PROBE-IDENTITY": "探测身份不符",
		"TEAM-MANAGER-UNCONFIRMED": "管理权限待核验",
		"TEAM-OTHER-OWNERSHIP": "已属其他Team",
		"TEAM-ALREADY-MEMBER": "已是成员",
		"TEAM-AUTH-MISSING": "缺认证材料",
		"TEAM-SELECTION-MISMATCH": "名单团队不符",
		"TEAM-NO-TARGETS": "无可处理目标",
		"TEAM-WAIT-ACCOUNT": "等待账号空闲",
		"TEAM-WAIT-SYNC": "等待同步",
		"TEAM-WAIT-CAPACITY": "等待名额",
		"TEAM-JOIN-ENDPOINT": "请从团队加入",
		"TEAM-SELECTION-TRANSACTION": "名单事务缺失",
		"TEAM-WORKSPACE-CAPACITY": "工作区席位不足",
		"TEAM-JOIN-APPROVAL": "加入待审批",
		"TEAM-INVITE-SEAT-TYPE": "邀请席位不符",
		"TEAM-AUTOJOIN-PENDING": "等待加入重试",
		"SYS-DEVICE-001": "注册设备快照缺失",
		"SYS-DEVICE-002": "注册设备快照读取失败",
		"SYS-DEVICE-003": "注册设备绑定不符",
		"SYS-DEVICE-004": "注册设备来源不符",
		"SYS-DEVICE-005": "注册设备快照不完整",
		"SYS-DEVICE-006": "注册设备快照无效",
		"SYS-DEVICE-007": "设备快照来源标记缺失",
		"SYS-DEVICE-008": "注册设备观察不可用",
		"SYS-DEVICE-009": "注册设备观察范围缺失",
		"SYS-DEVICE-010": "注册设备字段缺失",
		"SYS-DEVICE-011": "注册驱动不支持观察",
		"SYS-DEVICE-012": "设备快照不支持重放",
		"SYS-DEVICE-013": "恢复设备来源缺失",
		"SYS-DEVICE-014": "恢复设备来源冲突",
		"SYS-DEVICE-015": "恢复设备来源无效",
		"SYS-DEVICE-016": "设备重放模式无效",
		"SYS-DEVICE-017": "设备重放传输不可用",
		"SYS-DEVICE-018": "重放传输版本不支持",
		"SYS-DEVICE-019": "重放模拟配置不支持",
		"SYS-DEVICE-020": "重放会话需要重建",
		"SYS-DEVICE-021": "重放时区不支持",
		"SYS-DEVICE-022": "重放账号绑定不符",
		"SYS-DEVICE-023": "重放设备标识不符",
		"SYS-DEVICE-024": "设备Cookie未见",
		"SYS-DEVICE-025": "设备Cookie不符",
		"SYS-DEVICE-026": "设备Cookie缺失",
		"SYS-DEVICE-027": "重放设备校验失败",
		"SYS-DEVICE-028": "重放设备探针不可用",
		"SYS-DEVICE-029": "重放设备探针失败",
		"SYS-DEVICE-030": "重放设备探针响应无效",
		"SYS-DEVICE-031": "重放探针会话不符",
		"SYS-DEVICE-032": "重放探针传输不符",
		"SYS-DEVICE-033": "重放探针模拟不符",
		"SYS-DEVICE-034": "设备重放密码缺失",
		"SYS-DEVICE-035": "重放密码验证未提交",
		"SYS-DEVICE-036": "重放认证会话缺失",
		"SYS-DEVICE-037": "注册来源驱动缺失",
		"SYS-DEVICE-038": "注册驱动不支持重放",
		"SALES-FIELD-001": "销售字段无效",
		"SALES-ITEM-404": "销售条目不存在"
	},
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
		sub2api: "凭据同步异常",
		system: "任务协调异常",
		unknown: "原因未分类",
		user: "用户已停止",
		workflow: "流程未完成"
	},
	rules: [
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
}, n = e(null), r = null;
function i() {
	return n.value;
}
function a() {
	return n.value ? Promise.resolve(n.value) : (r ||= import("./task-diagnostic-labels-CFd_wEYZ.js").then((e) => {
		let t = e.default ?? e;
		return n.value = t, t;
	}).catch((e) => {
		throw r = null, e;
	}), r);
}
// src/shared/errorLabels.ts
var o = t.codeOverrides, s = t.displayOverrides, c = t.categoryLabels, l = t.rules.map((e) => ({
	...e,
	match: new RegExp(e.pattern)
})), u = (e, t) => e && Object.hasOwn(e, t) ? e[t] : void 0;
function d(e) {
	if (!e) return t.fallback;
	let n = i();
	n || a().catch(() => {});
	let r = n?.reasonLabels, d = n?.aliases;
	for (let n of t.lookupFields) {
		let t = String(e[n] ?? "").trim();
		if (!t) continue;
		let i = u(n.includes("display") ? s : o, t);
		if (i) return i;
		let a = u(r, u(d, t) || t);
		if (a) return a;
		let c = l.find((e) => e.fields.includes(n) && e.match.test(t));
		if (c) return c.label;
	}
	return u(c, String(e.category ?? "")) || u(c, String(e.source ?? "")) || t.fallback;
}
export { a as n, i as r, d as t };
