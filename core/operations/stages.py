# -*- coding: utf-8 -*-
"""统一任务阶段定义和 D 窗口诊断事件契约。

任务执行器仍可使用自己的内部函数，但写事件和展示时必须映射到这里的稳定阶段。
这样注册、继续注册、Codex 补跑和账号配置补跑复用同一套术语，前端不再从日志文本猜步骤。
"""
from __future__ import annotations

from typing import Any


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


STAGES: dict[str, dict[str, str]] = {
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
    "extraction": {"label": "平台提链", "group": "account"},
    "remote_sync": {"label": "原单状态查询", "group": "account"},
    "payment": {"label": "支付处理", "group": "account"},
    "plus": {"label": "核验 Plus 到账", "group": "account"},
    "aftercare": {"label": "支付后账号查活", "group": "account"},
    "account_setup_dispatch": {"label": "提交账号配置任务", "group": "account"},
    "account_setup": {"label": "执行账号配置", "group": "account"},
    "account_status": {"label": "确认账号状态", "group": "account"},
    "dispatch": {"label": "提交独立子任务", "group": "system"},
    "role_change": {"label": "调整成员角色", "group": "team"},
    "member_leave": {"label": "退出工作区", "group": "team"},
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
    "extract_link": {"label": "提炼", "group": "account"},
    "mailbox_scan": {"label": "扫描邮件", "group": "account"},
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
    "accept": {"label": "接受 Team 邀请", "group": "team"},
    "member_verify": {"label": "核验成员关系", "group": "team"},
    "persist": {"label": "保存 Team 成果", "group": "team"},
    "sales_sync": {"label": "同步店铺库存与订单", "group": "sales"},
    "sales_listing": {"label": "核对与上架账号", "group": "sales"},
    "sales_archive": {"label": "归档来源账号", "group": "sales"},
    "complete": {"label": "完成", "group": "system"},
    "interrupted": {"label": "执行中断", "group": "system"},
}

ALIASES = {
    "running": "queued",
    "network_route": "network",
    "driver": "browser",
    "reauth": "login_password",
    "roxy_fallback": "browser",
    "plan_request": "plan_check",
}

_FLOW = dict[str, tuple[dict[str, Any], ...]]


def _step(step_id: str, label: str, group: str, *raw_stages: str, depends_on: tuple[str, ...] = ()) -> dict[str, Any]:
    """构建一个规范业务步骤。

    模板保留 ``raw_stages``，因为一个业务步骤可能对应多个 raw stage，
    后续投影仍需显示实际发生的具体阶段。
    """
    raw_values = list(raw_stages or (step_id,))
    return {
        "id": step_id,
        "step_id": step_id,
        "key": "complete" if step_id == "result" else raw_values[0],  # 兼容旧版 flow_for() 返回值
        "label": label,
        "group": group,
        "raw_stages": raw_values,
        "depends_on": tuple(depends_on),
    }


def _result() -> dict[str, Any]:
    return _step("result", "结果", "system", "complete", "interrupted", "cancelling")


def _flow(*steps: dict[str, Any]) -> tuple[dict[str, Any], ...]:
    return (*steps, _result())


def _s(step_id: str, *raw: str, depends_on: tuple[str, ...] = ()) -> dict[str, Any]:
    info = STAGES.get(step_id, {})
    return _step(step_id, info.get("label", step_id), info.get("group", "other"), *(raw or (step_id,)), depends_on=depends_on)


# 这里是唯一模板源。即使执行器新增 raw stage，也保持业务 ID 稳定；
# 列表覆盖 operation 层当前发出的全部任务类型，包括此前缺失的两个 change 变体。
TASK_TEMPLATES: _FLOW = {
    "registration": _flow(
        _s("network"), _s("email"), _s("browser", depends_on=("network",)),
        _s("authenticate", *REGISTRATION_AUTH_STAGES, depends_on=("network", "email")),
        _s("profile", depends_on=("authenticate",)), _s("token", depends_on=("authenticate",)),
        _s("codex", "codex", "oauth", depends_on=("token",)),
        _s("set_twofa", "twofa", "twofa_result", depends_on=("token",)),
        _s("plan_check", depends_on=("token",)),
    ),
    "registration_resume": _flow(
        _s("network"), _step("email", "复用账号邮箱", "resource", "email"),
        _s("browser", depends_on=("network",)),
        _s("authenticate", *REGISTRATION_AUTH_STAGES, depends_on=("network", "email")),
        _s("profile", depends_on=("authenticate",)), _s("token", depends_on=("authenticate",)),
        _s("codex", "codex", "oauth", depends_on=("token",)),
        _s("set_twofa", "twofa", "twofa_result", depends_on=("token",)),
        _s("plan_check", depends_on=("token",)),
    ),
    "codex_retry": _flow(
        _s("preflight"), _s("network", depends_on=("preflight",)),
        _s("browser", depends_on=("network",)), _s("auth_url", depends_on=("network",)),
        _s("authenticate", "login", "login_password", "login_mfa", "email_otp", "mfa_challenge", depends_on=("auth_url",)),
        _s("workspace", depends_on=("authenticate",)),
        _s("phone_verify", "phone_check", "phone_acquire", "phone_otp", depends_on=("authenticate",)),
        _s("consent", depends_on=("authenticate",)), _s("callback", depends_on=("authenticate",)),
        _s("credential", "credential_confirm", "credential_persist", depends_on=("callback",)),
        _s("sub2api_sync", depends_on=("credential",)),
    ),
    "twofa_retry": _flow(
        _s("network"), _s("browser", depends_on=("network",)),
        _s("authenticate", "login", "login_password", "email_otp", "mfa_challenge", depends_on=("network",)),
        _s("set_twofa", "twofa", "twofa_result", depends_on=("authenticate",)),
        _s("plan_check", depends_on=("set_twofa",)),
    ),
    "account_setup_retry": _flow(
        _s("network"), _s("plan_check", depends_on=("network",)), _s("browser", depends_on=("network",)),
        _s("authenticate", "login", "email_otp", "mfa_challenge", *PASSWORD_RESET_AUTH_STAGES, depends_on=("network",)),
        _s(
            "set_password",
            "login_password", "password_reset", "password_reset_otp", "password_checkpoint",
            *PASSWORD_RESET_SUB_STAGES, *PASSWORD_COMPLETION_STAGES,
            depends_on=("authenticate",),
        ),
        _s("set_twofa", "twofa", "twofa_result", depends_on=("authenticate",)),
    ),
    "password_setup": _flow(
        _s("network"), _s("browser", depends_on=("network",)),
        _s("authenticate", "login", "email_otp", "mfa_challenge", *PASSWORD_RESET_AUTH_STAGES, depends_on=("network",)),
        _s(
            "set_password",
            "login_password", "password_reset", "password_reset_otp", "password_checkpoint",
            *PASSWORD_RESET_SUB_STAGES, *PASSWORD_COMPLETION_STAGES,
            depends_on=("authenticate",),
        ),
    ),
    "password_change": _flow(
        _s("network"), _s("browser", depends_on=("network",)),
        _s("authenticate", "login", "email_otp", "mfa_challenge", *PASSWORD_RESET_AUTH_STAGES, depends_on=("network",)),
        _s(
            "set_password",
            "login_password", "password_reset", "password_reset_otp", "password_checkpoint",
            *PASSWORD_RESET_SUB_STAGES,
            depends_on=("network",),
        ),
        _s("password_completion", *PASSWORD_COMPLETION_STAGES, depends_on=("set_password",)),
    ),
    "password_reset_required": _flow(
        _s("network"),
        _s("authenticate", "login_password", "email_otp", depends_on=("network",)),
        _s(
            "set_password",
            "password_reset", "password_reset_otp", "password_checkpoint",
            *PASSWORD_RESET_SUB_STAGES,
            depends_on=("authenticate",),
        ),
        _s("password_completion", *PASSWORD_COMPLETION_STAGES, depends_on=("set_password",)),
    ),
    "twofa_setup": _flow(_s("network"), _s("set_twofa", "twofa", "twofa_result", depends_on=("network",))),
    "twofa_change": _flow(
        _s("network"), _s("browser", depends_on=("network",)),
        _s("authenticate", "login", "email_otp", "mfa_challenge", depends_on=("network",)),
        _s("set_twofa", "twofa", "twofa_result", depends_on=("authenticate",)),
    ),
    "account_completion": _flow(
        _s("plan"), _s("refresh_dispatch", "refresh_token", "dispatch"), _s("account_setup_dispatch", "account_setup"), _s("network"), _s("plan_check"), _s("browser"),
        _s("authenticate", "login", "login_password", "email_otp", "mfa_challenge", *PASSWORD_RESET_AUTH_STAGES),
        _s("set_password", "password_reset", "password_checkpoint", *PASSWORD_RESET_SUB_STAGES, *PASSWORD_COMPLETION_STAGES),
        _s("set_twofa", "twofa", "twofa_result"), _s("codex_dispatch", "codex", "oauth", "dispatch"),
    ),
    # 依赖只说明明确失败后哪些本地步骤无法进入，不强制按模板顺序运行。
    # 补全子任务分支各自独立调度，保持无依赖推断。
    "live_check": _flow(_s("preflight"), _s("network", depends_on=("preflight",)), _s("access_token", depends_on=("network",))),
    "token_refresh": _flow(
        _s("preflight"), _s("network", depends_on=("preflight",)),
        _s("authenticate", "browser", "page", "login", "login_password", "login_mfa", "email_otp",
           "mfa_challenge", depends_on=("network",)),
        _s("refresh_token", depends_on=("authenticate",)), _s("token", depends_on=("refresh_token",)),
    ),
    "codex_token_refresh": _flow(_s("preflight"), _s("refresh_token", depends_on=("preflight",)), _s("credential", "credential_confirm", "credential_persist", depends_on=("refresh_token",))),
    "c2a_scan": _flow(
        _s("preflight"), _s("c2a_scan", depends_on=("preflight",)), _s("c2a_repair", depends_on=("c2a_scan",)),
    ),
    "c2a_session_reimport": _flow(
        _s("preflight"), _s("c2a_resolve", depends_on=("preflight",)),
        _s("c2a_authenticate", depends_on=("c2a_resolve",)),
        _s("c2a_platform_oauth", depends_on=("c2a_authenticate",)),
        _s("c2a_safety", depends_on=("c2a_platform_oauth",)),
        _s("c2a_update", depends_on=("c2a_safety",)),
    ),
    "sub2api_scan": _flow(
        _s("preflight"), _s("sub2api_scan", depends_on=("preflight",)), _s("sub2api_repair", depends_on=("sub2api_scan",)),
    ),
    "sub2api_sync": _flow(_s("preflight"), _s("sub2api_sync", depends_on=("preflight",))),
    "sub2api_manual_upload": _flow(_s("preflight"), _s("sub2api_sync", depends_on=("preflight",))),
    "bulk_mutation": _flow(_s("bulk_mutation")),
    "bulk_terminate": _flow(_s("bulk_terminate")),
    "task_terminate_bulk": _flow(_s("bulk_terminate")),
    "account_inspection": _flow(
        _s("preflight"), _s("network", depends_on=("preflight",)),
        _s("authenticate", "browser", "page", "login", "login_password", "login_mfa", "email_otp",
           "mfa_challenge", depends_on=("network",)),
        _step("token", "检查与保存 AT", "account", "token", "refresh_token", depends_on=("authenticate",)),
        _s("plan_check", depends_on=("token",)),
    ),
    "account_inspection_batch": _flow(_s("preflight"), _s("dispatch", depends_on=("preflight",))),
    "account_inspection_item": _flow(
        _s("preflight"), _s("network", depends_on=("preflight",)),
        _s("authenticate", "browser", "page", "login", "login_password", "login_mfa", "email_otp",
           "mfa_challenge", depends_on=("network",)),
        _s("token", depends_on=("authenticate",)), _s("plan_check", depends_on=("token",)),
    ),
    "team_probe": _flow(_s("manager_auth"), _s("workspace_discovery"), _s("permission_check")),
    "team_sync": _flow(_s("manager_verify"), _s("state_check"), _s("persist")),
    "team_reverify": _flow(_s("manager_verify"), _s("persist")),
    "team_join_request": _flow(_s("state_check"), _s("dispatch")),
    "team_join": _flow(
        _s("manager_verify"), _s("state_check"), _s("invite"), _s("member_auth"),
        _s("accept"), _s("member_verify"), _s("persist"),
    ),
    "team_invite": _flow(_s("manager_verify"), _s("state_check"), _s("invite"), _s("persist")),
    "team_accept": _flow(_s("member_auth"), _s("accept"), _s("member_verify"), _s("persist")),
    "team_member_roles": _flow(_s("manager_verify"), _s("state_check"), _s("role_change"), _s("persist")),
    "team_member_leave": _flow(_s("member_auth"), _s("state_check"), _s("member_leave"), _s("persist")),
    "team_outbox_drain": _flow(_s("dispatch")),
    "sentinel_maintenance_check": _flow(_s("preflight"), _s("sentinel_check", depends_on=("preflight",))),
    "sales_sync": _flow(
        _s("preflight"), _s("sales_sync", depends_on=("preflight",)),
        _s("sales_listing", depends_on=("preflight",)),
        _s("sales_archive", depends_on=("preflight",)),
    ),
    "plan_check": _flow(
        _s("preflight"), _s("network", depends_on=("preflight",)),
        _step("refresh_token", "刷新 AT", "account", "refresh_token", "authenticate", "login", "login_password",
              "login_mfa", "email_otp", "mfa_challenge", "reauth", "token", "browser", "page", "nested_live_check",
              depends_on=("preflight",)),
        _s("plan_check", depends_on=("network",)),
    ),
    "deactivation_mail": _flow(_s("preflight"), _s("mailbox_scan", depends_on=("preflight",))),
    "extract_link": _flow(
        _s("preflight"), _s("access_token", depends_on=("preflight",)),
        _s("refresh_token", "refresh_token", "nested_live_check", depends_on=("preflight",)),
        _s("extract_link", "extract_link", "extraction", depends_on=("preflight",)),
        _s("remote_sync"), _s("payment"), _s("plus"), _s("aftercare"),
    ),
    "email_change": _flow(
        _s("email"), _s("network", depends_on=("email",)),
        _s("submit_email", "submit_email", "change_email", "change_email_begin", "change_email_verify", "writeback", depends_on=("network",)),
        _s("login_password", "login_password", "reauth", "recent_login", depends_on=("submit_email",)),
        _s("email_otp", "email_otp", "new_email_otp", depends_on=("submit_email",)),
    ),
}

# 公开兼容视图仍保留 raw stage 元组，供只需要旧诊断词汇的调用方使用；
# 新投影统一读取模板。
TASK_FLOWS: dict[str, tuple[str, ...]] = {
    task_type: tuple(raw for step in flow for raw in step["raw_stages"])
    for task_type, flow in TASK_TEMPLATES.items()
}

# 仅供进度读模型使用；不参与执行器调度、模板过滤或失败传播。
# 模板中相邻的节点没有隐含顺序，也不表示并行。动态条件只能由本次
# Run 的冻结配置、计划或真实阶段事件确认，不能查询当前账号状态补猜。
_PRESENTATION_CONDITIONS: dict[str, dict[str, tuple[str, str | None, tuple[str, ...]]]] = {
    task_type: {
        "browser": ("所选驱动需要浏览器时进入", None, ()),
        "profile": ("认证页面要求补充账号资料时进入", None, ()),
        "codex": ("本次任务启用 Codex 授权", "codex_enabled", ()),
        "set_twofa": ("本次任务启用 2FA 配置", "twofa_enabled", ()),
        "plan_check": ("本次任务启用套餐查询", "plan_check_enabled", ()),
    } for task_type in ("registration", "registration_resume")
}
for _task_type in ("twofa_retry", "account_setup_retry", "password_setup", "twofa_setup", "twofa_change", "account_completion"):
    _PRESENTATION_CONDITIONS[_task_type] = {
        "browser": ("所选驱动或回退流程需要浏览器时进入", None, ()),
        "authenticate": ("当前登录态需要认证时进入", None, ()),
        "set_password": ("计划要求设置或更改密码", None, ("password",)),
        "set_twofa": ("计划要求配置或更改 2FA", None, ("twofa",)),
        "plan_check": ("计划要求查询套餐", None, ("plan_check",)),
    }
_PRESENTATION_CONDITIONS["password_change"] = {
    "browser": ("所选驱动或回退流程需要浏览器时进入", None, ()),
    "authenticate": ("改密前刷新会话或需要登录认证时进入", None, ()),
}
_PRESENTATION_CONDITIONS.update({
    "codex_retry": {
        "browser": ("所选授权驱动需要浏览器时进入", None, ()),
        "workspace": ("授权页面要求选择工作区时进入", None, ()),
        "phone_verify": ("授权页面要求手机验证时进入", None, ()),
        "sub2api_sync": ("本次任务启用自动上传 Sub2API", "auto_upload_sub2api", ()),
    },
    "plan_check": {"refresh_token": ("AT 失效且本次允许自动刷新时进入", None, ())},
    "extract_link": {
        "preflight": ("启用提炼前在线检查时进入", None, ()),
        "refresh_token": ("AT 失效且启用预检刷新时进入", None, ()),
        "remote_sync": ("本次查询已知远端提链或支付订单时进入", None, ()),
        "payment": ("本次模式包括支付时进入", None, ()),
        "plus": ("本次核验套餐到账时进入", None, ()),
        "aftercare": ("启用支付后查活时进入", None, ()),
    },
    "sales_sync": {
        "sales_sync": ("本次操作为同步库存与订单", None, ()),
        "sales_listing": ("本次操作为上架账号", None, ()),
        "sales_archive": ("本次操作为处理来源账号归档", None, ()),
    },
    "account_inspection": {
        "network": ("本地 AT 失效且账号仍可巡检时进入", None, ()),
        "authenticate": ("本地 AT 失效且账号需要刷新会话时进入", None, ()),
        "token": ("本次巡检需要检查或获取 AT", None, ()),
        "plan_check": ("当前登录会话支持复用查询套餐时进入", None, ()),
    },
    "email_change": {"login_password": ("远端要求重新认证时进入", None, ())},
    "deactivation_mail": {"mailbox_scan": ("邮箱来源支持扫描且预检通过时进入", None, ())},
})
_PRESENTATION_CONDITIONS["account_completion"].update({
    "refresh_dispatch": ("补全计划需要刷新 AT", None, ("refresh_at",)),
    "account_setup_dispatch": ("补全计划需要账号配置", None, ("account_setup", "password", "twofa", "plan_check")),
    "codex_dispatch": ("补全计划需要 Codex 授权", None, ("codex",)),
})


def stage_presentation_for(task_type: str, step_id: str) -> dict[str, Any]:
    """返回展示约定；runtime_contract 不代表执行事件或顺序已确认。"""
    known = step_id in {item["id"] for item in TASK_TEMPLATES.get(task_type, ())}
    condition = _PRESENTATION_CONDITIONS.get(task_type, {}).get(step_id)
    kind = "result" if step_id == "result" else "conditional" if condition else "stage" if known else "unknown"
    if task_type == "account_completion" and step_id in {"refresh_dispatch", "account_setup_dispatch", "codex_dispatch"}:
        kind = "child_task"
    return {
        "kind": kind,
        "condition_label": condition[0] if condition else None,
        "condition_config": condition[1] if condition else None,
        "condition_plan": condition[2] if condition else (),
        "source": "runtime_contract" if known else "unknown",
    }


def normalize_stage(stage: Any) -> str:
    value = str(stage or "event").strip().lower().removesuffix("_result")
    return ALIASES.get(value, value)


def normalize_step_state(state: Any) -> str | None:
    """返回任务步骤协议允许的五态；无效值不进入事件投影。"""
    value = str(state or "").strip().lower()
    return value if value in STEP_STATES else None


def normalize_wait_reason(reason: Any) -> str:
    value = str(reason or "").strip().lower()
    return value if value in WAIT_REASONS else "unknown"


def stage_label(stage: Any) -> str:
    key = normalize_stage(stage)
    return STAGES.get(key, {}).get("label") or key


def flow_for(task_type: Any, run: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """返回任务的规范 v2 业务模板。

    只有 run summary 明确提供计划子集时才过滤计划项；实际观测到的 raw
    stage 不在这里丢弃，投影层会追加动态节点，避免执行器更新抹掉证据。
    """
    task_key = str(task_type or "").strip().lower()
    flow = TASK_TEMPLATES.get(task_key, _flow())
    summary_value = (run or {}).get("result_summary")
    result_summary = summary_value if isinstance(summary_value, dict) else {}
    data_value = (run or {}).get("data")
    data = data_value if isinstance(data_value, dict) else {}
    if task_key == "sales_sync":
        # 只使用本 Run 冻结的操作；未知操作保留条件未知，实际事件由投影补回。
        action = data.get("action")
        selected = "sales_listing" if action == "list" else (
            "sales_archive" if data.get("archive_only") else "sales_sync"
        ) if action == "sync" else None
        if selected:
            flow = tuple(item for item in flow if item["id"] in {"preflight", selected, "result"})
    if task_key == "extract_link":
        mode = result_summary.get("mode") or data.get("mode")
        progress_value = (run or {}).get("progress_steps")
        observed = set(progress_value) if isinstance(progress_value, dict) else set()
        optional_available = {
            "remote_sync": data.get("workbench_action") == "sync_status" or data.get("extract_poll_continuation") is True,
            "payment": mode in {"manual_payment", "auto_payment"},
            "plus": result_summary.get("plus_status") in {"pending", "confirmed", "not_confirmed", "failed"},
            "aftercare": result_summary.get("aftercare_status") in {"pending", "succeeded", "token_invalid", "failed", "cancelled"},
        }
        flow = tuple(item for item in flow if item["id"] not in optional_available
                     or optional_available[item["id"]] or item["id"] in observed)
    config_value = data.get("config_snapshot") or (run or {}).get("config_snapshot")
    config = config_value if isinstance(config_value, dict) else {}
    registration_driver = str(config.get("registration_driver") or "").lower()
    if task_key in {"registration", "registration_resume"} and registration_driver == "sentinel_rs":
        # Rust 内核不启动浏览器；它的预热/认证阶段由 authenticate 承载。
        flow = tuple(item for item in flow if item["id"] != "browser")
    password_driver = str(result_summary.get("password_driver") or config.get("password_driver") or "").lower()
    twofa_driver = str(result_summary.get("twofa_driver") or config.get("twofa_driver") or "").lower()
    if (
        task_key in {"password_setup", "password_change", "password_reset_required", "account_setup_retry", "account_completion"}
        and password_driver == "protocol"
        and not result_summary.get("browser_opened")
        and not data.get("force_twofa_change")
        and (task_key in {"password_setup", "password_change", "password_reset_required"} or twofa_driver not in {"browser", "roxy", "roxybrowser", "browser_fallback"})
    ):
        flow = tuple(item for item in flow if item["id"] != "browser")
    if task_key == "codex_retry" and run is not None:
        if not (config.get("auto_upload_sub2api") or result_summary.get("sub2api_sync")):
            flow = tuple(item for item in flow if item["id"] != "sub2api_sync")
    planned_value = result_summary.get("planned_steps")
    planned_steps = planned_value if isinstance(planned_value, (list, tuple)) else []
    planned = {str(value).strip().lower() for value in planned_steps if str(value).strip()}
    if not planned or task_key not in {"password_setup", "password_change", "password_reset_required", "twofa_setup", "twofa_change", "twofa_retry", "account_setup_retry", "account_completion"}:
        return [dict(item, raw_stages=list(item["raw_stages"])) for item in flow]
    allowed = set()
    # planned_steps 使用 operation 层名称而非 UI ID；在此做兼容翻译，
    # 保证模板和投影共用一套定义，明确收窄的计划不会重新展示全部分支。
    if task_key == "password_setup":
        allowed = {"network", "browser", "authenticate", "set_password"}
    elif task_key in {"password_change", "password_reset_required"}:
        allowed = {"network", "browser", "authenticate", "set_password", "password_completion"}
    elif task_key in {"twofa_setup", "twofa_change", "twofa_retry", "account_setup_retry"}:
        allowed = {"network"}
        if "plan_check" in planned:
            allowed.add("plan_check")
        if "password" in planned:
            allowed |= {"browser", "authenticate", "set_password"}
        if "twofa" in planned:
            allowed |= {"browser", "authenticate", "set_twofa"}
        # 没有计划详情时使用规范形状；有计划详情时，省略项表示明确跳过。
    elif task_key == "account_completion":
        allowed = {"plan"}
        if "refresh_at" in planned:
            allowed.add("refresh_dispatch")
        if "account_setup" in planned:
            allowed.add("account_setup_dispatch")
        if "plan_check" in planned:
            allowed |= {"network", "plan_check"}
        if "password" in planned:
            allowed |= {"browser", "authenticate", "set_password"}
        if "twofa" in planned:
            allowed |= {"set_twofa"}
        if "codex" in planned:
            allowed.add("codex_dispatch")
    return [dict(item, raw_stages=list(item["raw_stages"])) for item in flow if item["id"] in allowed or item["id"] == "result"]


def step_for_raw_stage(task_type: Any, raw_stage: Any, run: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """将执行器阶段解析为共享业务步骤描述。

    函数无副作用，operation 写入方和日志补全可与进度投影使用同一映射。
    未知阶段返回 ``None``，由投影层创建动态节点，不会静默归入邻近阶段。
    """
    raw = normalize_stage(raw_stage)
    for item in flow_for(task_type, run):
        if raw in {normalize_stage(value) for value in item.get("raw_stages", [])}:
            return item
    return None


def business_step_id(task_type: Any, raw_stage: Any, run: dict[str, Any] | None = None) -> str | None:
    """返回已知 raw stage 对应的稳定业务 ID。"""
    item = step_for_raw_stage(task_type, raw_stage, run)
    return item.get("id") if item else None


_ACCOUNT_SETUP_TASK_TYPES = {
    "account_setup_retry", "password_setup", "password_change", "password_reset_required",
    "twofa_setup", "twofa_change", "twofa_retry",
}


def is_task_lifecycle_stage(task_type: Any, stage: Any) -> bool:
    """账号配置执行器的外层起止记录不代表某个业务步骤已经开始。"""
    task_key = str(task_type or "").strip().lower()
    return normalize_stage(stage) == "account_setup" and task_key in _ACCOUNT_SETUP_TASK_TYPES


def resolve_step(task_type: Any, stage: Any, detail: dict[str, Any] | None = None, run: dict[str, Any] | None = None) -> str | None:
    """将 raw event 解析为稳定的顶层业务步骤 ID。

    worker 已发出稳定 ID 时优先使用 ``detail.step_id``；其余兼容别名与
    读侧投影一致。未知阶段返回 ``None``，调用方可保留为动态节点。
    """
    detail_value = detail if isinstance(detail, dict) else {}
    task_key = str(task_type or "").strip().lower()
    if is_task_lifecycle_stage(task_key, stage):
        return None
    explicit = str(detail_value.get("main_step_id") or detail_value.get("step_id") or "").strip()
    raw = normalize_stage(stage)
    known = {item["id"] for item in flow_for(task_key, run)}
    if explicit in known:
        return explicit
    # 实际事件在运行结果写入前也能关联到可选步骤。
    if task_key == "codex_retry" and raw == "sub2api_sync":
        return "sub2api_sync"
    if raw == "account_status" and task_key in _ACCOUNT_SETUP_TASK_TYPES:
        return "result"
    if raw in known:
        return raw
    item = step_for_raw_stage(task_key, raw, run)
    if item:
        return item["id"]
    aliases = {
        "page": "authenticate", "submit_email": "authenticate", "auth_redirect": "authenticate",
        "oauth": "codex", "phone_check": "phone_verify", "phone_acquire": "phone_verify",
        "phone_otp": "phone_verify", "credential_confirm": "credential", "credential_persist": "credential",
        "change_email": "submit_email", "change_email_begin": "submit_email", "change_email_verify": "submit_email",
        "writeback": "submit_email", "reauth": "login_password", "proxy": "network",
        "mailbox": "email", "email_prepare": "email", "dispatch": "refresh_dispatch",
    }
    mapped = aliases.get(raw)
    if mapped in known:
        return mapped
    if raw == "account_setup":
        if "account_setup_dispatch" in known:
            return "account_setup_dispatch"
        if "set_twofa" in known:
            return "set_twofa"
    if raw == "nested_live_check":
        for candidate in ("refresh_token", "token", "access_token"):
            if candidate in known:
                return candidate
    if raw == "refresh_token" and "token" in known:
        return "token"
    if raw in PASSWORD_COMPLETION_STAGES:
        for candidate in ("password_completion", "set_password"):
            if candidate in known:
                return candidate
    if raw in PASSWORD_RESET_AUTH_STAGES and "authenticate" in known:
        return "authenticate"
    if raw in PASSWORD_RESET_SUB_STAGES and "set_password" in known:
        return "set_password"
    if raw in {"login", "login_password", "login_mfa", "email_otp", "mfa_challenge", "password_reset", "password_reset_otp", "token"}:
        for candidate in ("authenticate", "login_password", "set_password"):
            if candidate in known:
                return candidate
    if raw == "browser" and "set_twofa" in known and "browser" not in known:
        return "set_twofa"
    if raw in {"complete", "interrupted", "cancelling"} and "result" in known:
        return "result"
    return None
