"""统一任务阶段词条、运行事件字段和等待原因。"""
from __future__ import annotations


FLOW_VERSION = 2

# 注册页面、邮箱、凭证准备、密码和验证码是同一认证主步骤中的独立阶段。
REGISTRATION_AUTH_STAGES = (
    "page", "submit_email", "auth_redirect", "login", "credential_prepare", "password", "login_password", "email_otp",
)

# 改密流程的认证准备、重置子阶段与改密后凭据核验收尾阶段。
PASSWORD_RESET_AUTH_STAGES = ("device_replay", "refresh_at", "pre_login")
PASSWORD_RESET_SUB_STAGES = ("send_otp", "wait_otp", "validate_otp", "reset")
PASSWORD_COMPLETION_STAGES = (
    "password_authentication",
    "credential_writeback",
    "credential_readback",
    "private_session_readback",
    "business_verification",
    "credential_completion",
)


STEP_STATES = frozenset({"pending", "running", "success", "skipped", "failed"})

# 等待原因使用有限枚举，便于聚合时长而无需解析驱动日志文本。
# ``unknown`` 表示明确未知，区别于缺失原因和已测量的非等待阶段。
WAIT_REASONS = frozenset({
    "resource_wait", "driver_command", "page_transition", "email_wait",
    "human_delay", "db_write", "projection", "cleanup", "unknown",
})

# 任务中心投影消费的公开事件契约（窗口 E）。每个诊断事件都带关联字段和
# ``event_type``；阶段转移还带 state_before/state_after 与时间信息。
EVENT_TYPES = frozenset({
    "diagnostic",
    "capture_started", "capture_finished", "stage", "stage_timing",
    "network_request", "email_evidence", "failure_diagnostics",
    "page_snapshot", "page_error", "console", "websocket_open",
    "websocket_frame", "websocket_close", "capture_warning",
    "capture_degraded", "snapshot_error", "collector_started", "debug_paused",
    "debug_released", "debug_hold_skipped",
})
DIAGNOSTIC_TRIGGER_STATUSES = frozenset({"failed", "partial_success", "unknown"})
DIAGNOSTIC_CONTEXT_FIELDS = frozenset({
    "job_id", "attempt_id", "run_id", "execution_id", "trigger_stage", "last_confirmed_state",
    "failure_stage", "email_evidence",
})
ERROR_FIELDS = frozenset({
    "error_code", "source", "stage", "retryability", "remote_state_impact", "next_action",
})
EVENT_BASE_FIELDS = frozenset({
    "event_type", "kind", "captured_at", "job_id", "attempt_id", "run_id", "execution_id",
    "trigger_stage", "last_confirmed_state", "failure_stage", "stage", "error",
})
STAGE_EVENT_FIELDS = frozenset({
    "state_before", "state_after", "duration_ms", "wait_reason",
})


def build_stages() -> dict[str, dict[str, str]]:
    return {
        "authenticate": {"label": "登录与身份验证", "group": "identity"},
        "set_password": {"label": "设置账号密码", "group": "security"},
        "device_replay": {"label": "设备证据重放", "group": "security"},
        "set_twofa": {"label": "配置 Authenticator 2FA", "group": "security"},
        "phone_verify": {"label": "手机验证", "group": "identity"},
        "credential": {"label": "保存与确认凭证", "group": "codex"},
        "refresh_dispatch": {"label": "提交 Token 刷新任务", "group": "account"},
        "codex_dispatch": {"label": "提交 Codex 授权任务", "group": "codex"},
        "result": {"label": "结果", "group": "system"},
        "queued": {"label": "进入队列", "group": "system"},
        "preflight": {"label": "配置预检", "group": "system"},
        "email": {"label": "准备邮箱", "group": "resource"},
        "network": {"label": "分配网络", "group": "resource"},
        "browser": {"label": "启动浏览器", "group": "browser"},
        "page": {"label": "打开页面", "group": "browser"},
        "submit_email": {"label": "提交邮箱", "group": "identity"},
        "auth_redirect": {"label": "进入认证", "group": "identity"},
        "credential_prepare": {"label": "准备注册凭证", "group": "identity"},
        "password": {"label": "提交注册密码", "group": "identity"},
        "login_password": {"label": "账号密码", "group": "identity"},
        "mfa_challenge": {"label": "TOTP MFA", "group": "identity"},
        "email_otp": {"label": "邮箱验证", "group": "identity"},
        "profile": {"label": "账号资料", "group": "identity"},
        "token": {"label": "获取 Token", "group": "account"},
        "oauth": {"label": "Codex 授权", "group": "codex"},
        "auth_url": {"label": "获取授权地址", "group": "codex"},
        "workspace": {"label": "工作区", "group": "codex"},
        "login": {"label": "登录 OpenAI", "group": "identity"},
        "login_mfa": {"label": "登录 MFA", "group": "identity"},
        "phone_check": {"label": "检查手机验证", "group": "codex"},
        "phone_acquire": {"label": "申请接码号码", "group": "resource"},
        "phone_otp": {"label": "短信验证", "group": "identity"},
        "consent": {"label": "确认授权", "group": "codex"},
        "callback": {"label": "接收 OAuth 回调", "group": "codex"},
        "credential_confirm": {"label": "确认远端凭证", "group": "codex"},
        "credential_persist": {"label": "保存凭证", "group": "codex"},
        "sub2api_sync": {"label": "上传并启用 Sub2API", "group": "codex"},
        "sub2api_scan": {"label": "扫描 Sub2API 异常账号", "group": "codex"},
        "sub2api_repair": {"label": "调度 Sub2API 修复", "group": "codex"},
        "c2a_scan": {"label": "读取 C2A 异常账号", "group": "account"},
        "c2a_repair": {"label": "调度 C2A 修复", "group": "account"},
        "c2a_safety": {"label": "确认 C2A 安全策略", "group": "codex"},
        "c2a_resolve": {"label": "定位 C2A 账号", "group": "codex"},
        "c2a_authenticate": {"label": "复用登录会话", "group": "identity"},
        "c2a_platform_oauth": {"label": "获取 Platform 凭据", "group": "codex"},
        "c2a_update": {"label": "更新 C2A 凭据", "group": "codex"},
        "cancelling": {"label": "正在停止", "group": "system"},
        "codex": {"label": "Codex 授权", "group": "codex"},
        "plan": {"label": "生成补全计划", "group": "account"},
        "twofa": {"label": "Authenticator 2FA", "group": "security"},
        "plan_check": {"label": "查询套餐", "group": "account"},
        "access_token": {"label": "校验 Token", "group": "account"},
        "refresh_token": {"label": "刷新 Token", "group": "account"},
        "account_setup_dispatch": {"label": "提交账号配置任务", "group": "account"},
        "account_setup": {"label": "执行账号配置", "group": "account"},
        "account_status": {"label": "确认账号状态", "group": "account"},
        "dispatch": {"label": "提交独立子任务", "group": "system"},
        "role_change": {"label": "调整成员角色", "group": "team"},
        "member_leave": {"label": "退出工作区", "group": "team"},
        "member_remove": {"label": "移出成员", "group": "team"},
        "password_checkpoint": {"label": "保存密码检查点", "group": "security"},
        "password_reset": {"label": "重置账号密码", "group": "security"},
        "password_reset_otp": {"label": "验证密码重置邮件", "group": "identity"},
        "refresh_at": {"label": "改密前刷新会话", "group": "identity"},
        "pre_login": {"label": "改密前登录准备", "group": "identity"},
        "send_otp": {"label": "发送重置验证码", "group": "identity"},
        "wait_otp": {"label": "等待重置验证码", "group": "identity"},
        "validate_otp": {"label": "校验重置验证码", "group": "identity"},
        "reset": {"label": "提交新密码", "group": "security"},
        "password_completion": {"label": "保存与核验凭据", "group": "security"},
        "password_authentication": {"label": "验证新密码会话", "group": "security"},
        "credential_writeback": {"label": "保存新会话凭据", "group": "security"},
        "credential_readback": {"label": "读回账号凭据", "group": "security"},
        "private_session_readback": {"label": "读回私有协议会话", "group": "security"},
        "business_verification": {"label": "核验新 AT 业务身份", "group": "security"},
        "credential_completion": {"label": "完成改密收尾", "group": "security"},
        "change_email": {"label": "换绑邮箱", "group": "identity"},
        "change_email_begin": {"label": "发起邮箱换绑", "group": "identity"},
        "change_email_verify": {"label": "确认新邮箱", "group": "identity"},
        "new_email_otp": {"label": "验证新邮箱验证码", "group": "identity"},
        "recent_login": {"label": "登录重认证", "group": "identity"},
        "writeback": {"label": "保存换绑结果", "group": "account"},
        "bulk_mutation": {"label": "执行批量变更", "group": "system"},
        "bulk_terminate": {"label": "执行批量终止", "group": "system"},
        "sentinel_check": {"label": "检查 Sentinel 资源", "group": "system"},
        "nested_live_check": {"label": "内联查活与刷新", "group": "account"},
        "remote_request": {"label": "远端请求", "group": "system"},
        "reconcile": {"label": "结果核验", "group": "system"},
        "manager_auth": {"label": "认证管理账号", "group": "team"},
        "workspace_discovery": {"label": "识别 Team 工作区", "group": "team"},
        "permission_check": {"label": "探测管理权限", "group": "team"},
        "manager_verify": {"label": "核对管理身份", "group": "team"},
        "state_check": {"label": "核对成员与邀请", "group": "team"},
        "invite": {"label": "发送成员邀请", "group": "team"},
        "member_auth": {"label": "认证目标成员", "group": "team"},
        "cookie_session": {"label": "恢复登录会话", "group": "team"},
        "token_probe": {"label": "核验凭据工作区权限", "group": "team"},
        "cookie_token_probe": {"label": "核验会话工作区权限", "group": "team"},
        "login_token_probe": {"label": "核验登录工作区权限", "group": "team"},
        "accept": {"label": "接受 Team 邀请", "group": "team"},
        "member_verify": {"label": "核验成员关系", "group": "team"},
        "persist": {"label": "保存 Team 成果", "group": "team"},
        "sales_sync": {"label": "同步店铺库存与订单", "group": "sales"},
        "sales_listing": {"label": "核对与上架账号", "group": "sales"},
        "sales_archive": {"label": "归档来源账号", "group": "sales"},
        "complete": {"label": "完成", "group": "system"},
        "interrupted": {"label": "执行中断", "group": "system"},
    }
