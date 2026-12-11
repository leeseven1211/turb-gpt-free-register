"""Sub2API 与 C2A 的错误投影。"""
from __future__ import annotations

from .projection import _error_projection

_SUB2API_ERROR_DETAILS = {
    "sub2api_timeout": ("transport", "SUB2-NET-001", "Sub2API 请求超时"),
    "sub2api_connection_failed": ("transport", "SUB2-NET-002", "Sub2API 连接失败"),
    "sub2api_request_failed": ("transport", "SUB2-NET-003", "Sub2API 网络请求失败"),
    "sub2api_auth_rejected": ("auth", "SUB2-AUTH-001", "Sub2API 管理接口鉴权失败或权限不足"),
    "sub2api_http_error": ("http", "SUB2-HTTP-001", "Sub2API 管理接口返回 HTTP 错误"),
    "sub2api_upload_rejected": ("remote_rejected", "SUB2-REMOTE-001", "Sub2API 拒绝导入凭证"),
    "sub2api_operation_rejected": ("remote_rejected", "SUB2-REMOTE-002", "Sub2API 拒绝执行操作"),
    "sub2api_config_invalid": ("configuration", "SUB2-CONFIG-001", "Sub2API 目标或上传配置无效"),
    "sub2api_backend_changed": ("configuration", "SUB2-CONFIG-002", "Sub2API 后端已变化，原目标保留"),
    "sub2api_credential_invalid": ("credential", "SUB2-CRED-001", "本地 Codex 凭证缺失或格式无效"),
    "sub2api_credential_missing": ("credential", "SUB2-CRED-002", "本地 Codex 凭证已不存在"),
    "sub2api_credential_identity_missing": ("identity", "SUB2-ID-001", "Codex 凭证缺少有效身份"),
    "sub2api_credential_identity_mismatch": ("identity", "SUB2-ID-002", "本地 Codex 凭证身份不匹配"),
    "sub2api_account_identity_mismatch": ("identity", "SUB2-ID-003", "Sub2API 远端账号身份不匹配"),
    "sub2api_account_ambiguous": ("identity", "SUB2-ID-004", "Sub2API 同一邮箱存在多个远端账号"),
    "sub2api_account_missing": ("contract", "SUB2-CONTRACT-001", "Sub2API 目标账号未找到"),
    "sub2api_account_id_invalid": ("contract", "SUB2-CONTRACT-002", "Sub2API 返回账号 ID 无效"),
    "sub2api_import_result_invalid": ("contract", "SUB2-CONTRACT-003", "Sub2API 导入回执无法唯一确认成功账号"),
    "sub2api_response_invalid": ("contract", "SUB2-CONTRACT-004", "Sub2API 响应格式无效"),
    "sub2api_pagination_limit": ("contract", "SUB2-CONTRACT-005", "Sub2API 分页读取达到保护上限"),
    "sub2api_remote_deleted": ("contract", "SUB2-CONTRACT-006", "Sub2API 远端账号已删除，已解除关联"),
    "sub2api_sync_unconfirmed": ("confirmation", "SUB2-CONFIRM-001", "Sub2API 凭证更新或调度启用缺少有效回执"),
    "sub2api_account_deactivated": ("local_policy", "SUB2-POLICY-001", "关联账号已确认停用，手动上传未执行"),
    "sub2api_target_archived": ("local_policy", "SUB2-POLICY-002", "关联账号或凭证已归档"),
    "sub2api_oauth_incomplete": ("credential", "SUB2-CRED-003", "账号尚未完成 Codex OAuth"),
    "sub2api_credential_reauthorization_required": ("credential", "SUB2-CRED-004", "当前 Codex 凭证需要重新授权"),
    "sub2api_credential_generation_changed": ("local_policy", "SUB2-POLICY-003", "本地凭证代际已更新，原上传回执保留"),
    "sub2api_manual_local_writeback_failed": ("local_writeback", "SUB2-LOCAL-001", "手动上传后的本地写回未完成"),
    "sub2api_manual_execution_failed": ("local_execution", "SUB2-LOCAL-002", "手动上传本地执行异常，具体阶段已保留"),
    "sub2api_client_error": ("local_execution", "SUB2-LOCAL-003", "Sub2API 客户端处理异常，尚无远端根因证据"),
    "sub2api_sync_execution_error": ("local_execution", "SUB2-LOCAL-004", "Sub2API 补传执行异常，具体阶段已保留"),
    "sub2api_local_confirmation_conflict": ("local_writeback", "SUB2-LOCAL-005", "远端同步已完成，本地凭据或任务状态已变化，回执尚未写回"),
    "sub2api_association_read_failed": ("local_execution", "SUB2-LOCAL-006", "本地 Sub2API 关联状态读取失败"),
    "sub2api_sync_failed": ("confirmation", "SUB2-CONFIRM-002", "Sub2API 同步未完成，原失败阶段保留"),
}


def _sub2api_error_projection(raw: str, *, error_code: str, stage: str, summary: dict) -> dict | None:
    code = str(summary.get("error_code") or error_code or "")
    detail = _SUB2API_ERROR_DETAILS.get(code)
    if detail is None:
        return None
    category, display, message = detail
    projection = _error_projection(
        f"external.sub2api.{category}", "sub2api", "Sub2API", message,
        stage=str(summary.get("stage") or stage or "upload"), error_code=code,
        raw=raw, summary=message, display_code=display,
    )
    projection.update(cause_code=code, cause_display_code=display, cause_summary=message)
    return projection


_C2A_ERROR_DETAILS = {
    "c2a_timeout": ("transport", "C2A-NET-001", "C2A 请求超时"),
    "c2a_connection_failed": ("transport", "C2A-NET-002", "无法连接 C2A 管理接口"),
    "c2a_request_failed": ("transport", "C2A-NET-003", "C2A 管理接口网络请求失败"),
    "c2a_rate_limited": ("transport", "C2A-NET-004", "C2A 管理接口请求过于频繁"),
    "c2a_server_error": ("transport", "C2A-NET-005", "C2A 管理接口暂时不可用"),
    "c2a_http_error": ("http", "C2A-HTTP-001", "C2A 管理接口返回 HTTP 错误"),
    "c2a_auth_rejected": ("auth", "C2A-AUTH-001", "C2A 管理接口鉴权失败或权限不足"),
    "c2a_authenticate_failed": ("auth", "C2A-AUTH-002", "C2A 上传前未能复用登录会话，未更新远端账号"),
    "c2a_platform_session_unavailable": ("credential", "C2A-AUTH-003", "C2A 上传前缺少可用于 Platform 授权的登录会话"),
    "c2a_credentials_unconfirmed": ("confirmation", "C2A-CONFIRM-004", "C2A 写入后未能读回确认同一组 AT 与 RT"),
    "c2a_platform_identity_invalid": ("identity", "C2A-PLATFORM-ID-001", "Platform 授权目标邮箱无效"),
    "c2a_platform_session_invalid": ("credential", "C2A-PLATFORM-CRED-001", "Platform 授权登录会话缺少设备标识"),
    "c2a_platform_timeout": ("transport", "C2A-PLATFORM-NET-001", "Platform 授权请求超时，未更新 C2A"),
    "c2a_platform_connection_failed": ("transport", "C2A-PLATFORM-NET-002", "Platform 授权连接失败，未更新 C2A"),
    "c2a_platform_request_failed": ("transport", "C2A-PLATFORM-NET-003", "Platform 授权请求执行失败，未更新 C2A"),
    "c2a_platform_response_invalid": ("contract", "C2A-PLATFORM-CONTRACT-001", "Platform 授权响应格式无效"),
    "c2a_platform_unauthorized": ("auth", "C2A-PLATFORM-AUTH-001", "Platform 授权返回 401，当前认证未被接受"),
    "c2a_platform_cloudflare_challenge": ("http", "C2A-PLATFORM-HTTP-001", "Platform 授权遇到明确的 Cloudflare 挑战"),
    "c2a_platform_forbidden": ("http", "C2A-PLATFORM-HTTP-002", "Platform 授权返回 403，当前请求被禁止"),
    "c2a_platform_rate_limited": ("http", "C2A-PLATFORM-HTTP-003", "Platform 授权请求受到限流"),
    "c2a_platform_service_unavailable": ("http", "C2A-PLATFORM-HTTP-004", "Platform 授权服务暂时不可用"),
    "c2a_platform_http_rejected": ("http", "C2A-PLATFORM-HTTP-005", "Platform 授权请求返回非成功 HTTP 响应"),
    "c2a_platform_redirect_rejected": ("auth", "C2A-PLATFORM-AUTH-002", "Platform 授权跳转地址不满足允许的来源与回调约定"),
    "c2a_platform_state_mismatch": ("auth", "C2A-PLATFORM-AUTH-003", "Platform 授权回调 state 缺失、重复或不匹配"),
    "c2a_platform_callback_invalid": ("contract", "C2A-PLATFORM-CONTRACT-002", "Platform 授权回调缺少唯一有效的授权码"),
    "c2a_platform_login_required": ("auth", "C2A-PLATFORM-AUTH-004", "Platform 授权要求重新登录"),
    "c2a_platform_consent_required": ("workflow", "C2A-PLATFORM-FLOW-001", "Platform 授权要求用户确认同意"),
    "c2a_platform_account_selection_required": ("workflow", "C2A-PLATFORM-FLOW-002", "Platform 授权要求选择账号或工作空间"),
    "c2a_platform_interaction_required": ("workflow", "C2A-PLATFORM-FLOW-003", "Platform 授权要求进一步用户交互"),
    "c2a_platform_authorization_rejected": ("remote_rejected", "C2A-PLATFORM-REMOTE-001", "Platform 明确拒绝本次 OAuth 授权"),
    "c2a_platform_credentials_invalid": ("credential", "C2A-PLATFORM-CRED-002", "Platform 返回的凭据或 JWT 声明格式无效"),
    "c2a_platform_credentials_expired": ("credential", "C2A-PLATFORM-CRED-003", "Platform 返回的授权凭据已过期"),
    "c2a_platform_access_token_missing": ("credential", "C2A-PLATFORM-CRED-004", "Platform 换票响应缺少有效的 Access Token"),
    "c2a_platform_refresh_token_missing": ("credential", "C2A-PLATFORM-CRED-005", "Platform 换票响应缺少有效的 Refresh Token"),
    "c2a_platform_client_mismatch": ("identity", "C2A-PLATFORM-ID-002", "Platform 凭据的客户端或受众与本次授权不一致"),
    "c2a_platform_identity_mismatch": ("identity", "C2A-PLATFORM-ID-003", "Platform 凭据的邮箱、用户或工作空间与目标不一致"),
    "c2a_platform_nonce_mismatch": ("identity", "C2A-PLATFORM-ID-004", "Platform ID Token 的 nonce 与本次授权不一致"),
    "c2a_platform_redirect_limit": ("contract", "C2A-PLATFORM-CONTRACT-003", "Platform 授权跳转次数超过上限"),
    "c2a_update_rejected": ("remote_rejected", "C2A-REMOTE-001", "C2A 拒绝更新 Access Token"),
    "c2a_remote_account_missing": ("remote_rejected", "C2A-REMOTE-002", "C2A 目标账号已不存在"),
    "c2a_create_rejected": ("remote_rejected", "C2A-REMOTE-003", "C2A 拒绝新建账号"),
    "c2a_update_unconfirmed": ("confirmation", "C2A-CONFIRM-001", "C2A 未返回可确认的 Access Token 更新回执"),
    "c2a_create_unconfirmed": ("confirmation", "C2A-CONFIRM-002", "C2A 未返回可确认的账号创建回执"),
    "c2a_remote_policy_unverified": ("safety", "C2A-SAFE-001", "未能确认 C2A 已关闭自动清理策略，未更新远端账号"),
    "c2a_remote_auto_removal_enabled": ("safety", "C2A-SAFE-002", "C2A 自动移除异常或限流账号已开启，未更新远端账号"),
    "c2a_config_invalid": ("configuration", "C2A-CONFIG-001", "C2A API 地址、管理员 Key 或超时配置无效"),
    "c2a_backend_changed": ("configuration", "C2A-CONFIG-002", "C2A 目标已变化，当前请求未写入远端"),
    "c2a_response_invalid": ("contract", "C2A-CONTRACT-001", "C2A 响应格式无效"),
    "c2a_pagination_limit": ("contract", "C2A-CONTRACT-002", "C2A 账号查询超过分页保护上限"),
    "c2a_account_identity_invalid": ("local_policy", "C2A-LOCAL-001", "账号邮箱身份无效，未查询 C2A"),
    "c2a_account_missing": ("contract", "C2A-CONTRACT-003", "C2A 中未找到同邮箱账号，未创建新账号"),
    "c2a_account_ambiguous": ("contract", "C2A-CONTRACT-004", "C2A 中同一邮箱存在多条账号，未覆盖任何账号"),
    "c2a_remote_account_id_invalid": ("contract", "C2A-CONTRACT-005", "C2A 目标账号管理 ID 无效"),
    "c2a_local_access_token_missing": ("credential", "C2A-CRED-001", "本地账号缺少可同步的 Access Token"),
    "c2a_local_account_missing": ("local_policy", "C2A-LOCAL-002", "本地账号已不存在，未更新 C2A"),
    "c2a_local_account_identity_invalid": ("local_policy", "C2A-LOCAL-003", "本地账号缺少有效邮箱，未更新 C2A"),
    "c2a_local_at_missing": ("credential", "C2A-CRED-002", "本地账号没有可重新导入的 AT"),
    "c2a_local_at_expired": ("credential", "C2A-CRED-003", "本地 AT 已过期，未覆盖 C2A 旧 AT"),
    "c2a_local_at_unverified": ("credential", "C2A-CRED-004", "本地 AT 的有效期或身份无法解析，请先刷新 AT"),
    "c2a_local_at_identity_mismatch": ("identity", "C2A-ID-001", "本地 AT 身份与账号邮箱不一致"),
    "c2a_local_identity_changed": ("identity", "C2A-ID-002", "本地账号邮箱已变化，未覆盖原 C2A 目标"),
    "c2a_account_deactivated": ("local_policy", "C2A-POLICY-001", "关联账号已确认停用，未更新 C2A"),
    "c2a_local_receipt_writeback_failed": ("local_writeback", "C2A-LOCAL-004", "C2A 导入已确认，但本地回执写回失败"),
    "c2a_manual_execution_failed": ("local_execution", "C2A-LOCAL-005", "C2A 重新导入本地执行异常，具体阶段已保留"),
    "c2a_client_error": ("local_execution", "C2A-LOCAL-006", "C2A 客户端处理异常，尚无更多远端证据"),
    "c2a_manual_queue_failed": ("local_execution", "C2A-LOCAL-007", "C2A 重新导入任务入队失败"),
    "c2a_local_account_id_invalid": ("local_policy", "C2A-LOCAL-008", "账号 ID 必须是正整数，未创建同步任务"),
    "c2a_manual_queue_busy": ("local_policy", "C2A-LOCAL-009", "该账号已有 C2A 重新导入任务，未重复入队"),
    "c2a_manual_queue_deferred": ("local_execution", "C2A-LOCAL-010", "C2A 重新导入任务暂未入队"),
    "c2a_remote_account_disabled": ("local_policy", "C2A-POLICY-002", "原 C2A 账号已被禁用，未自动恢复调度"),
    "c2a_remote_account_identity_changed": ("identity", "C2A-ID-003", "原 C2A 管理 ID 的邮箱已变化，未覆盖其他账号"),
    "c2a_remote_at_invalid": ("credential", "C2A-CRED-005", "C2A 中的同一 AT 仍被标记失效，需要重新刷新 AT"),
    "c2a_repair_request_invalid": ("local_policy", "C2A-LOCAL-011", "C2A 修复缺少稳定请求标识，未创建无法恢复的任务"),
    "c2a_remote_token_conflict": ("identity", "C2A-ID-004", "新 AT 已属于另一个 C2A 管理 ID，原目标未被覆盖"),
    "c2a_scan_queue_failed": ("local_execution", "C2A-LOCAL-012", "C2A 巡检任务未能持久入队"),
    "c2a_scan_storage_unavailable": ("local_execution", "C2A-LOCAL-013", "C2A 巡检存储暂不可用，原修复进度保留"),
    "c2a_status_unavailable": ("local_execution", "C2A-LOCAL-014", "C2A 巡检状态读取未完成"),
    "c2a_scan_response_invalid": ("contract", "C2A-CONTRACT-006", "C2A 巡检账号列表的结构或状态字段无效"),
    "c2a_remote_diagnostic_missing": ("contract", "C2A-CONTRACT-007", "C2A 异常记录缺少可确认的错误细项"),
    "c2a_local_account_ambiguous": ("identity", "C2A-ID-005", "同一 C2A 邮箱匹配多个本地账号，未选择刷新目标"),
    "c2a_local_account_archived": ("local_policy", "C2A-POLICY-003", "本地账号已归档，本次自动修复跳过"),
    "c2a_remote_account_deactivated": ("local_policy", "C2A-POLICY-004", "C2A 明确报告账号停用，未自动重新登录"),
    "c2a_remote_rate_limited": ("remote_rejected", "C2A-REMOTE-004", "C2A 账号正在限流，本次未通过重新登录处理"),
    "c2a_remote_quota_exhausted": ("remote_rejected", "C2A-REMOTE-005", "C2A 账号额度不足，刷新 AT 无法恢复额度"),
    "c2a_remote_temporarily_unavailable": ("transport", "C2A-NET-006", "C2A 账号报告临时网络或服务错误"),
    "c2a_refresh_selection_failed": ("local_execution", "C2A-LOCAL-015", "C2A 批量刷新名单未能准备完成"),
    "c2a_refresh_batch_failed": ("local_execution", "C2A-LOCAL-016", "C2A 批量刷新任务未能受理"),
    "c2a_refresh_result_missing": ("contract", "C2A-CONTRACT-008", "C2A 修复所引用的刷新任务结果缺失"),
    "c2a_refresh_token_unchanged": ("credential", "C2A-CRED-006", "AT 刷新任务完成后未确认新 AT 保存成功"),
    "c2a_upload_queue_failed": ("local_execution", "C2A-LOCAL-017", "C2A 定向回传任务未能受理"),
    "c2a_upload_result_missing": ("contract", "C2A-CONTRACT-009", "C2A 定向回传任务的结果或归属缺失"),
    "c2a_upload_request_unknown": ("confirmation", "C2A-CONFIRM-003", "C2A 回传未取得确认回执，下轮读取原目标核验"),
    "c2a_repair_cancelled": ("local_policy", "C2A-POLICY-005", "C2A 修复已被用户取消，可通过立即巡检再次发起"),
    "c2a_remote_access_token_missing": ("credential", "C2A-CRED-007", "原 C2A 账号仍存在，但其 AT 读取结果缺失"),
    "c2a_scan_in_progress": ("local_policy", "C2A-POLICY-006", "同一目标已有 C2A 巡检进行中，本轮尚未执行"),
    "c2a_remote_verification_pending": ("local_policy", "C2A-POLICY-007", "C2A 正在核验原账号，本轮等待远端核验结束"),
    "c2a_refresh_attempts_exhausted": ("local_policy", "C2A-POLICY-008", "同一账号 AT 刷新已连续失败两次，后续巡检跳过自动刷新；可人工重试账号"),
}


def _c2a_error_projection(raw: str, *, error_code: str, stage: str, summary: dict) -> dict | None:
    code = str(summary.get("error_code") or error_code or "")
    detail = _C2A_ERROR_DETAILS.get(code)
    if detail is None:
        return None
    category, display, message = detail
    c2a_stage = str(summary.get("stage") or stage or "c2a_update")
    if code == "c2a_timeout":
        write_may_have_started = bool(summary.get("remote_update_started")) and c2a_stage in {
            "c2a_update", "update_account", "create_account",
        }
        if write_may_have_started:
            is_create = summary.get("action") == "create" or c2a_stage == "create_account"
            message = "C2A 新建请求超时，未收到导入回执" if is_create else "C2A 更新请求超时，未收到更新回执"
        else:
            message = "C2A 请求超时，未更新远端账号"
    projection = _error_projection(
        f"external.c2a.{category}", "c2a", "C2A", message,
        stage=c2a_stage, error_code=code,
        raw=raw, summary=message, display_code=display,
    )
    projection.update(cause_code=code, cause_display_code=display, cause_summary=message)
    return projection
