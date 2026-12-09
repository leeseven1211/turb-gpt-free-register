# -*- coding: utf-8 -*-
"""任务错误的统一展示分类。

这里只做稳定、无副作用的展示投影，不改写原始错误和数据库记录。注册任务、Codex/2FA
补跑及账号操作任务都可复用同一套分类口径；完整技术信息仍保留在日志中。
"""
from __future__ import annotations

import json
import re
from enum import Enum
from typing import Any

from core.operations.stages import STAGES, normalize_stage
from core.accounts.liveness.roxy.refresh_errors import ROXY_LOGIN_CAUSES, roxy_login_failure_code


class TaskErrorCode(str, Enum):
    """任务层共享的稳定错误码，不携带远端原文或敏感上下文。"""

    CONFIGURATION = "configuration.missing"
    BROWSER_UNAVAILABLE = "browser_unavailable_on_deployment"
    USER_INTERRUPTED = "user.interrupted"
    SERVICE_INTERRUPTED = "service.interrupted"
    EXTERNAL_PROXY = "external.proxy"
    EXTERNAL_ROXY_CAPACITY = "external.roxy_capacity"
    EXTERNAL_ROXY = "external.roxy"
    EXTERNAL_EMAIL = "external.email"
    EXTERNAL_EMAIL_EMAIL_BUTLER_PREPARE = "external.email.email_butler_prepare"
    EXTERNAL_EMAIL_SERVICE_UNAVAILABLE = "external.email.service_unavailable"
    EXTERNAL_EMAIL_ACCOUNT_MISSING = "external.email.account_missing"
    EXTERNAL_EXTRACT_REJECTED = "external.extract_link.rejected"
    EXTERNAL_OPENAI = "external.openai"
    EXTERNAL_OPENAI_ACCOUNT_CREATION_REJECTED = "external.openai.account_creation_rejected"
    EXTERNAL_OPENAI_REGISTRATION_REJECTED = "external.openai.registration_rejected"
    EXTERNAL_OPENAI_CREDENTIAL_EXPIRED = "external.openai.credential_expired"
    EXTERNAL_OPENAI_AUTH_REAUTH_REQUIRED = "external.openai.auth_reauth_required"
    EXTERNAL_OPENAI_AUTH_ROUTE_REJECTED = "external.openai.auth_route_rejected"
    EXTERNAL_OPENAI_PLAN_FORBIDDEN = "external.openai.plan_forbidden"
    EXTERNAL_OPENAI_EMAIL_CHANGE_ACCOUNT_TOO_NEW = "external.openai.email_change_account_too_new"
    EXTERNAL_OPENAI_EMAIL_CHANGE_FORBIDDEN = "external.openai.email_change_forbidden"
    EXTERNAL_OPENAI_EMAIL_CHANGE_RECENT_LOGIN = "external.openai.email_change_recent_login"
    EXTERNAL_OPENAI_EMAIL_CHANGE_REJECTED = "external.openai.email_change_rejected"
    EXTERNAL_OPENAI_EMAIL_CHANGE_INCOMPLETE = "external.openai.email_change_incomplete"
    EXTERNAL_OPENAI_EMAIL_CHANGE_FAILED = "external.openai.email_change_failed"
    EXTERNAL_OPENAI_EMAIL_DOMAIN_REJECTED = "external.openai.email_domain_rejected"
    EXTERNAL_NETWORK_MFA_TRANSPORT = "external.network.mfa_transport"
    EXTERNAL_NETWORK_REGISTRATION_TIMEOUT = "external.network.registration_timeout"
    EXTERNAL_NETWORK = "external.network"
    ACCOUNT_DEACTIVATED = "account.deactivated"
    ACCOUNT_TARGET_UNAVAILABLE = "account.target_unavailable"
    ACCOUNT_EMAIL_ALREADY_USED = "account.email_already_used"
    ACCOUNT_EMAIL_MATCHES_CURRENT = "account.email_matches_current"
    INTERNAL_STORAGE = "internal.storage"
    INTERNAL_CODE = "internal.code"
    INTERNAL_BROWSER = "internal.browser"
    INTERNAL_REQUEST_PREPARE = "internal.request_prepare"
    WORKFLOW_VERIFICATION = "workflow.verification"
    WORKFLOW_PAGE_STATE = "workflow.page_state"
    WORKFLOW_PASSWORD_ENTRY_NOT_HYDRATED = "workflow.password_entry_not_hydrated"
    WORKFLOW_PASSWORD_ENTRY_NOT_OFFERED = "workflow.password_entry_not_offered"
    WORKFLOW_PASSWORD_ENTRY_RECOVERY_EXHAUSTED = "workflow.password_entry_recovery_exhausted"
    WORKFLOW_PASSWORD_SETTINGS_ENTRY_UNAVAILABLE = "workflow.password_settings_entry_unavailable"
    WORKFLOW_RETRY_BLOCKED = "workflow.retry_blocked"
    WORKFLOW_UNSUPPORTED = "workflow.unsupported"
    TASK_PENDING = "task.pending"
    REQUEST_UNKNOWN = "request_unknown"
    UNKNOWN = "unknown.unclassified"


# Some callers use the shorter domain name; keep one enum rather than creating
# a second set of values that could drift from the task projection rules.
ErrorCode = TaskErrorCode


SALES_ERROR_DETAILS: dict[str, tuple[str, str]] = {
    # 销售域只登记稳定的领域短语，不复制 SalesError 的长原文。
    "external_inventory_conflict": ("SALES-INVENTORY-409", "外部库存冲突"),
    "external_inventory_immutable": ("SALES-INVENTORY-002", "外部库存不可改"),
    "historical_listing_invalid_status": ("SALES-HISTORY-001", "历史上架状态无效"),
    "historical_listing_already_bound": ("SALES-HISTORY-002", "历史条目已有归属"),
    "invalid_listing_binding": ("SALES-TARGET-400", "上架绑定无效"),
    "invalid_source_id": ("SALES-SOURCE-001", "来源编号无效"),
    "invalid_status": ("SALES-REQUEST-006", "销售状态无效"),
    "listing_decryption_failed": ("SALES-MATERIAL-503", "交付材料解密失败"),
    "listing_encryption_unavailable": ("SALES-MATERIAL-502", "交付材料加密失败"),
    "listing_fingerprint_conflict": ("SALES-MATERIAL-409", "交付材料冲突"),
    "listing_intent_changed": ("SALES-INTENT-409", "上架意图已变化"),
    "listing_intent_active": ("SALES-INTENT-001", "上架意图待确认"),
    "listing_intent_missing": ("SALES-INTENT-404", "上架意图缺失"),
    "listing_inventory_conflict": ("SALES-INVENTORY-409", "库存已冲突"),
    "listing_inventory_unconfirmed": ("SALES-INVENTORY-002", "库存未确认"),
    "listing_binding_immutable": ("SALES-TARGET-003", "商品绑定不可改"),
    "listing_material_changed": ("SALES-MATERIAL-409", "交付材料已变化"),
    "listing_material_email_mismatch": ("SALES-MATERIAL-003", "交付邮箱不匹配"),
    "listing_material_incomplete": ("SALES-MATERIAL-001", "交付资料不完整"),
    "listing_material_immutable": ("SALES-MATERIAL-004", "交付材料不可改"),
    "listing_material_unavailable": ("SALES-MATERIAL-002", "交付资料不可用"),
    "listing_order_conflict": ("SALES-ORDER-409", "订单已冲突"),
    "listing_state_conflict": ("SALES-STATE-409", "上架状态冲突"),
    "listing_target_changed": ("SALES-TARGET-409", "上架目标已变化"),
    "listing_target_immutable": ("SALES-TARGET-002", "上架目标不可改"),
    "listing_target_unbound": ("SALES-TARGET-001", "上架目标未绑定"),
    "product_not_found": ("SALES-PRODUCT-404", "商品不存在"),
    "product_shop_mismatch": ("SALES-PRODUCT-409", "商品店铺不匹配"),
    "sales_browser_unsupported": ("SALES-BROWSER-UNSUPPORTED", "当前部署不支持浏览器读取"),
    "sales_browser_unavailable": ("SALES-BROWSER-UNAVAILABLE", "Chrome 不可用"),
    "sales_browser_permission_denied": ("SALES-BROWSER-PERMISSION", "浏览器读取权限不足"),
    "sales_browser_timeout": ("SALES-BROWSER-TIMEOUT", "浏览器读取超时"),
    "sales_browser_tab_missing": ("SALES-BROWSER-TAB", "未打开链动页面"),
    "sales_browser_token_missing": ("SALES-BROWSER-TOKEN", "链动页面未登录"),
    "sales_browser_response_invalid": ("SALES-BROWSER-RESPONSE", "浏览器返回内容无效"),
    "sales_browser_multiple_accounts": ("SALES-BROWSER-ACCOUNTS", "多个商户登录态需选择"),
    "sales_executor_disabled": ("SALES-EXECUTOR-403", "销售执行端未配置"),
    "sales_item_released": ("SALES-RELEASED", "销售条目已释放"),
    "sales_readd_requires_reconciliation": ("SALES-READD-RECONCILE", "重新加入前需核对历史"),
    "sales_release_busy": ("SALES-RELEASE-BUSY", "销售释放等待任务结束"),
    "sales_release_sold": ("SALES-RELEASE-SOLD", "销售条目已有订单事实"),
    "sales_release_inventory_present": ("SALES-RELEASE-INVENTORY", "平台库存尚未撤回"),
    "sales_invalid_base_url": ("SALES-CONFIG-001", "销售地址无效"),
    "sales_invalid_body": ("SALES-REQUEST-007", "请求体无效"),
    "sales_invalid_env_reference": ("SALES-CONFIG-002", "环境变量无效"),
    "sales_invalid_field": ("SALES-FIELD-002", "销售字段无效"),
    "sales_invalid_ids": ("SALES-REQUEST-001", "销售条目编号无效"),
    "sales_invalid_price": ("SALES-REQUEST-002", "销售价格无效"),
    "sales_invalid_query": ("SALES-REQUEST-008", "查询参数无效"),
    "sales_invalid_request_key": ("SALES-REQUEST-003", "销售请求标识无效"),
    "sales_invalid_sold_at": ("SALES-REQUEST-004", "售出时间无效"),
    "sales_invalid_source_id": ("SALES-REQUEST-005", "来源编号无效"),
    "sales_invalid_status": ("SALES-REQUEST-006", "销售状态无效"),
    "sales_invalid_sync_interval": ("SALES-SHOP-INTERVAL", "同步周期无效"),
    "sales_platform_unsupported": ("SALES-PLATFORM-001", "销售平台不支持"),
    "sales_product_not_found": ("SALES-PRODUCT-405", "销售商品不存在"),
    "sales_product_unavailable": ("SALES-PRODUCT-002", "销售商品不可用"),
    "sales_request_conflict": ("SALES-REQUEST-409", "销售请求冲突"),
    "sales_shop_not_found": ("SALES-SHOP-404", "销售店铺不存在"),
    "sales_source_disabled": ("SALES-SOURCE-002", "账号来源已停用"),
    "sales_source_not_found": ("SALES-SOURCE-404", "账号来源不存在"),
    "sales_task_action_invalid": ("SALES-TASK-001", "销售任务操作无效"),
    "sales_task_retry_failed": ("SALES-TASK-RETRY", "销售任务重试失败"),
    "sales_task_submission_failed": ("SALES-TASK-503", "销售任务入队失败"),
    "shop_auth_invalid": ("SALES-SHOP-AUTH", "店铺鉴权失败"),
    "shop_config_busy": ("SALES-SHOP-BUSY", "店铺配置繁忙"),
    "shop_delete_busy": ("SALES-SHOP-DELETE-BUSY", "店铺删除繁忙"),
    "sales_shop_archived": ("SALES-SHOP-ARCHIVED", "店铺已归档"),
    "shop_configuration_changed": ("SALES-SHOP-409", "店铺配置已变化"),
    "shop_executor_mismatch": ("SALES-SHOP-403", "店铺执行端不匹配"),
    "shop_http_error": ("SALES-SHOP-HTTP", "店铺接口异常"),
    "shop_identity_mismatch": ("SALES-SHOP-IDENTITY", "店铺身份不匹配"),
    "shop_import_rejected": ("SALES-SHOP-IMPORT", "库存导入被拒"),
    "shop_network_error": ("SALES-SHOP-NET", "店铺网络异常"),
    "shop_protocol_error": ("SALES-SHOP-PROTOCOL", "店铺协议异常"),
    "shop_response_incomplete": ("SALES-SHOP-RESPONSE", "店铺响应不完整"),
    "shop_response_invalid": ("SALES-SHOP-INVALID", "店铺响应无效"),
    "shop_timeout": ("SALES-SHOP-TIMEOUT", "店铺请求超时"),
    "shop_url_invalid": ("SALES-SHOP-URL", "店铺地址无效"),
    "shop_auth_missing": ("SALES-SHOP-AUTH-MISSING", "店铺鉴权未配置"),
    "shop_not_found": ("SALES-SHOP-NOTFOUND", "店铺不存在"),
    "sold_listing_immutable": ("SALES-LISTING-SOLD", "已售条目不可改"),
    "sold_status_immutable": ("SALES-STATUS-SOLD", "已售状态不可改"),
    "source_account_not_found": ("SALES-SOURCE-ACCOUNT", "来源账号不存在"),
    "source_archive_failed": ("SALES-SOURCE-ARCHIVE", "来源账号归档失败"),
    "source_archive_unconfirmed": ("SALES-SOURCE-UNCONFIRMED", "来源归档未确认"),
    "source_auth_invalid": ("SALES-SOURCE-AUTH", "来源鉴权失败"),
    "source_url_invalid": ("SALES-SOURCE-URL", "来源地址无效"),
    "source_auth_missing": ("SALES-SOURCE-AUTH-MISSING", "来源鉴权未配置"),
    "source_http_error": ("SALES-SOURCE-HTTP", "来源接口异常"),
    "source_kind_invalid": ("SALES-SOURCE-KIND", "来源类型无效"),
    "source_match_ambiguous": ("SALES-SOURCE-MATCH", "来源匹配不唯一"),
    "source_match_not_found": ("SALES-SOURCE-MISSING", "来源账号未找到"),
    "source_match_unavailable": ("SALES-SOURCE-UNAVAILABLE", "来源匹配不可用"),
    "source_network_error": ("SALES-SOURCE-NET", "来源网络异常"),
    "source_protocol_error": ("SALES-SOURCE-PROTOCOL", "来源协议异常"),
    "source_response_incomplete": ("SALES-SOURCE-RESPONSE", "来源响应不完整"),
    "source_response_invalid": ("SALES-SOURCE-INVALID", "来源响应无效"),
    "source_timeout": ("SALES-SOURCE-TIMEOUT", "来源请求超时"),
    "source_configuration_changed": ("SALES-SOURCE-409", "来源配置已变"),
    "source_identity_immutable": ("SALES-SOURCE-IMMUTABLE", "来源身份不可改"),
    "source_local_identity_invalid": ("SALES-SOURCE-LOCAL", "本地来源无效"),
    "source_not_found": ("SALES-SOURCE-404", "来源不存在"),
    "order_ref_conflict": ("SALES-ORDER-409", "订单号冲突"),
    "sales_scheduler_storage_failed": ("SALES-SCHEDULER-STORAGE", "调度存储失败"),
}

_SALES_CONTEXT_ERROR_DETAILS = {
    "invalid_field": ("SALES-FIELD-001", "销售字段无效"),
    "item_not_found": ("SALES-ITEM-404", "销售条目不存在"),
}


def stable_error_code(value: Any, *, default: str = TaskErrorCode.UNKNOWN.value) -> str:
    """从异常、mapping 或结构化步骤结果读取安全错误码。"""
    if isinstance(value, Enum):
        value = value.value
    if isinstance(value, dict):
        value = value.get("error_code") or value.get("code") or value.get("error")
    code = str(value or "").strip()
    if not code:
        return default
    return code[:120]


def is_request_unknown(value: Any) -> bool:
    """兼容读取远端回执状态；只决定恢复约束，不作为展示的主错误码。"""
    if isinstance(value, dict) and (
        value.get("request_unknown") is True
        or value.get("reconcile_required") is True
        or str(value.get("outcome") or "").strip().lower() == "request_unknown"
    ):
        return True
    return stable_error_code(value, default="").lower() in {
        "request_unknown",
        "password_result_unknown",
    }


_RULES: tuple[tuple[str, str, str, str, tuple[str, ...]], ...] = (
    (
        "browser_unavailable_on_deployment",
        "configuration",
        "部署能力",
        "当前部署未提供浏览器",
        ("browser_unavailable_on_deployment", "当前部署未提供浏览器"),
    ),
    (
        "account.deactivated",
        "account",
        "账号状态",
        "账号已停用",
        ("account_deactivated", "账号已废", "账号已停用"),
    ),
    (
        "account.target_unavailable",
        "account",
        "账号状态",
        "操作目标已不可用",
        ("账号已删除或提链状态已被重置",),
    ),
    (
        "external.network.mfa_transport",
        "external",
        "网络 / 上游服务",
        "2FA 通道网络错误",
        ("twofaprotocoltransporterror", "transport failed after retry", "enroll transport failed", "activate transport failed"),
    ),
    (
        "task.pending",
        "system",
        "任务状态",
        "套餐查询等待执行",
        ("套餐查询待处理", "套餐查询待重试", "套餐查询已入队"),
    ),
    (
        "workflow.password_entry_not_hydrated",
        "workflow",
        "流程错误",
        "密码入口页面未加载",
        ("password_entry_page_not_hydrated",),
    ),
    (
        "workflow.password_entry_not_offered",
        "workflow",
        "流程错误",
        "当前流程未提供密码入口",
        ("password_entry_not_offered",),
    ),
    (
        "workflow.password_entry_recovery_exhausted",
        "workflow",
        "流程错误",
        "密码入口页面恢复已用尽",
        ("password_entry_recovery_exhausted",),
    ),
    (
        "workflow.password_settings_entry_unavailable",
        "workflow",
        "流程错误",
        "账号设置页没有添加密码入口",
        ("未找到“add password/设置密码”入口", "只提供当前密码输入框"),
    ),
    (
        "configuration.missing",
        "configuration",
        "配置错误",
        "缺少配置",
        ("未配置", "配置缺失", "请填写", "api key 为空", "token 为空", "不能为空", "cloudflare 邮箱凭据缺失"),
    ),
    (
        "service.interrupted",
        "system",
        "系统事件",
        "服务重启中断",
        (
            "webui 进程重启导致任务中断",
            "webui 重启导致任务中断，请重新执行",
            "执行进程中断，等待同一 attempt 恢复",
            "worker_interrupted",
            "run.interrupted",
        ),
    ),
    (
        "user.interrupted",
        "user",
        "用户操作",
        "任务被停止",
        ("用户手动停止", "用户手动取消", "用户取消", "已取消", "收到停止请求", "收到取消请求", "取消请求"),
    ),
    (
        "external.openai.credential_expired",
        "external",
        "OpenAI / ChatGPT",
        "授权已失效",
        (
            "at已过期", "at已失效", "accesstoken 已过期", "access token 已过期",
            "access_token 已过期", "现有 accesstoken 已过期", "token expired", "token invalid",
        ),
    ),
    (
        "external.openai.auth_reauth_required",
        "external",
        "OpenAI / ChatGPT",
        "授权已失效",
        ("reauth_required", "refresh_token_reused", "invalid_refresh_token", "refresh_token_invalidated"),
    ),
    (
        "external.email.account_missing",
        "external",
        "邮箱 / 验证码服务",
        "邮箱服务账号不存在",
        ("email is not registered for openai", "email account not found", "account not found"),
    ),
    (
        "external.email.service_unavailable",
        "external",
        "邮箱 / 验证码服务",
        "邮箱服务暂时不可用",
        (
            "email butler 请求失败", "email butler request failed", "signals/scan",
            "passwordless/send-otp", "email butler", "邮箱服务暂时不可用",
        ),
    ),
    (
        "external.openai.auth_route_rejected",
        "external",
        "OpenAI / ChatGPT",
        "授权路由被拒绝",
        ("auth_route_rejected", "auth authorize 路由被拒绝"),
    ),
    (
        "internal.code",
        "internal",
        "内部错误",
        "本地代码错误",
        ("syntaxerror", "cannot schedule new futures after interpreter shutdown", "账号配置重试未返回结果"),
    ),
    (
        "workflow.retry_blocked",
        "workflow",
        "流程错误",
        "原邮箱不可用，不能安全重试",
        ("原注册邮箱不再处于保留状态", "不能改用其他邮箱重跑"),
    ),
    (
        "workflow.page_state",
        "workflow",
        "流程错误",
        "页面未进入下一步",
        ("资料页点击提交后", "仍未离开", "页面未继续", "提交本地 totp 后页面 20 秒未继续"),
    ),
    (
        "external.roxy_capacity",
        "external",
        "外部错误",
        "Roxy 窗口容量",
        (
            "窗口额度不足", "窗口数量已达上限", "窗口数已达上限", "窗口达到上限",
            "窗口单日创建次数已经超出", "window quota", "window limit",
            "maximum number of windows", "too many windows",
        ),
    ),
    (
        "external.roxy",
        "external",
        "外部错误",
        "Roxy 浏览器服务",
        (
            "roxy api", "roxybrowser", "roxy 创建环境", "/browser/create",
            "/browser/open", "selenium/调试地址",
        ),
    ),
    (
        "external.proxy",
        "external",
        "外部错误",
        "代理服务",
        ("proxy", "代理", "duplicateproxy", "提取 ip", "出口 ip"),
    ),
    (
        "external.email",
        "external",
        "外部错误",
        "邮箱 / 验证码服务",
        (
            "邮箱池", "邮箱服务", "收码", "otp service", "邮件服务", "验证码接口",
            "imap", "gmail", "验证码邮件", "等待验证码超时", "otp_request_unconfirmed",
            "otp_reused_after_resend", "otp_invalid_or_expired", "otp_delivery_missing",
            "验证码重发", "icloud hme 批量扫描缺少有效账号",
        ),
    ),
    (
        "external.openai.account_creation_rejected",
        "external",
        "OpenAI / ChatGPT",
        "账号创建被上游拒绝",
        (
            "account_create_rejected",
            "利用規約のため、お客様のアカウントを作成できません",
            "アカウントを作成できません",
            "can't create your account",
            "cannot create your account",
            "account cannot be created",
            "无法创建账号",
            "无法创建您的账号",
        ),
    ),
    (
        "external.openai",
        "external",
        "外部错误",
        "OpenAI / Codex",
        (
            "openai", "chatgpt", "codex", "oauth", "authenticator", "2fa", "/api/auth/session",
            "otp_page_navigation_failed",
            "/accounts/change_email/",
        ),
    ),
    (
        "internal.storage",
        "internal",
        "内部错误",
        "数据存储",
        ("postgres", "database", "数据库", "数据写入", "持久化", "undefinedcolumn", "deadlock detected"),
    ),
    (
        "internal.browser",
        "internal",
        "内部错误",
        "浏览器自动化",
        (
            "playwright", "浏览器启动", "roxybrowser", "browsercontext", "page crashed",
            "staleelementreferenceexception", "invalidsessionidexception", "javascriptexception",
        ),
    ),
    (
        "workflow.verification",
        "workflow",
        "流程错误",
        "验证流程",
        ("验证码超时", "邮箱验证码", "验证失败", "verification"),
    ),
    (
        "workflow.page_state",
        "workflow",
        "流程错误",
        "页面状态不符合预期",
        ("未识别到", "无法切换", "未进入", "页面状态", "当前页面", "state="),
    ),
    (
        "workflow.unsupported",
        "workflow",
        "流程错误",
        "当前功能不支持",
        ("不支持", "unsupported", "not supported"),
    ),
    (
        "external.network.registration_timeout",
        "external",
        "网络 / 上游服务",
        "注册认证跳转超时",
        (
            "roxy registration stage timeout exhausted",
            "邮箱提交/认证跳转超过总预算",
        ),
    ),
    (
        "external.network",
        "external",
        "外部错误",
        "网络 / 上游服务",
        (
            "httperror", "connection", "timeout", "timed out", "http error 5", "网络",
            "password_result_unknown", "ssl_error", "err_ssl_", "socket hang up",
            "connection reset", "client network socket", "tls connect", "read timeout",
        ),
    ),
)

_SOURCE_LABELS = {
    "configuration": "配置错误",
    "user": "用户操作",
    "external": "外部错误",
    "internal": "内部错误",
    "workflow": "流程错误",
    "unknown": "诊断证据不足",
    "system": "系统事件",
}

_COARSE_PROJECTED_ERROR_CODES = {
    TaskErrorCode.EXTERNAL_EMAIL.value,
    TaskErrorCode.EXTERNAL_OPENAI.value,
    TaskErrorCode.UNKNOWN.value,
    TaskErrorCode.REQUEST_UNKNOWN.value,
}

_EMAIL_CHANGE_RULES: tuple[tuple[str, str, str, str, tuple[str, ...]], ...] = (
    (
        TaskErrorCode.ACCOUNT_EMAIL_ALREADY_USED.value,
        "账号状态",
        "目标邮箱已被使用",
        "目标邮箱已被本地账号使用，换绑尚未提交；请更换邮箱后重试",
        ("目标邮箱已被本地账号占用",),
    ),
    (
        TaskErrorCode.ACCOUNT_EMAIL_MATCHES_CURRENT.value,
        "邮箱准备",
        "目标邮箱与当前邮箱相同",
        "领取到的邮箱与当前邮箱相同，换绑尚未提交；请重新领取邮箱后重试",
        ("领取到的邮箱与当前邮箱相同",),
    ),
    (
        TaskErrorCode.EXTERNAL_OPENAI_EMAIL_DOMAIN_REJECTED.value,
        "OpenAI / ChatGPT",
        "目标邮箱域名被拒绝",
        "OpenAI 拒绝该目标邮箱域名，请更换域名后再试",
        ("email_domain_rejected",),
    ),
    (
        TaskErrorCode.EXTERNAL_OPENAI_EMAIL_CHANGE_ACCOUNT_TOO_NEW.value,
        "OpenAI / ChatGPT",
        "账号注册时间不足",
        "账号注册时间不足，暂不允许换绑邮箱",
        ("email_change_account_too_new",),
    ),
    (
        TaskErrorCode.EXTERNAL_OPENAI_EMAIL_CHANGE_RECENT_LOGIN.value,
        "OpenAI / ChatGPT",
        "Recent Login 认证失败",
        "Recent Login 认证失败，尚未提交目标邮箱",
        ("recent login",),
    ),
    (
        TaskErrorCode.EXTERNAL_EMAIL_EMAIL_BUTLER_PREPARE.value,
        "EmailButler",
        "EmailButler 邮箱准备失败",
        "EmailButler 未能准备目标邮箱（HTTP {http_status}）",
        ("邮箱准备失败", "email butler"),
    ),
)

# These values are intentionally strings rather than booleans.  A retry can be
# technically possible while still being unsafe after an irreversible remote
# request, so consumers need the distinction for recovery UX.
_ERROR_METADATA: dict[str, dict[str, str]] = {
    "account.deactivated": {
        "retryability": "not_retryable",
        "remote_state_impact": "remote_confirmed",
        "next_action": "none",
    },
    "account.email_already_used": {
        "retryability": "retryable",
        "remote_state_impact": "not_started",
        "next_action": "retry_email_prepare",
    },
    "account.email_matches_current": {
        "retryability": "retryable",
        "remote_state_impact": "not_started",
        "next_action": "retry_email_prepare",
    },
    "account.target_unavailable": {
        "retryability": "not_retryable",
        "remote_state_impact": "not_started",
        "next_action": "inspect_account_state",
    },
    "task.pending": {
        "retryability": "conditional",
        "remote_state_impact": "unknown",
        "next_action": "wait_for_task",
    },
    "service.interrupted": {
        "retryability": "retryable",
        "remote_state_impact": "unknown",
        "next_action": "resume_or_reconcile",
    },
    "configuration.missing": {
        "retryability": "not_retryable",
        "remote_state_impact": "not_started",
        "next_action": "fix_configuration",
    },
    "browser_unavailable_on_deployment": {
        "retryability": "manual_only",
        "remote_state_impact": "not_started",
        "next_action": "fix_configuration",
    },
    "user.interrupted": {
        "retryability": "manual_only",
        "remote_state_impact": "unknown",
        "next_action": "resume_or_reconcile",
    },
    "external.proxy": {
        "retryability": "retryable",
        "remote_state_impact": "not_started_or_unknown",
        "next_action": "retry_with_new_proxy",
    },
    "external.roxy_capacity": {
        "retryability": "retryable",
        "remote_state_impact": "not_started",
        "next_action": "retry_when_capacity_available",
    },
    "external.roxy": {
        "retryability": "conditional",
        "remote_state_impact": "not_started_or_unknown",
        "next_action": "reconcile_roxy_profile",
    },
    "external.email": {
        "retryability": "retryable",
        "remote_state_impact": "unchanged_or_unknown",
        "next_action": "retry_email_wait",
    },
    "external.email.email_butler_prepare": {
        "retryability": "retryable",
        "remote_state_impact": "not_started",
        "next_action": "retry_email_prepare",
    },
    "external.email.service_unavailable": {
        "retryability": "retryable",
        "remote_state_impact": "unknown",
        "next_action": "retry_email_service",
    },
    "external.email.account_missing": {
        "retryability": "conditional",
        "remote_state_impact": "unknown",
        "next_action": "check_email_service",
    },
    "external.openai": {
        "retryability": "conditional",
        "remote_state_impact": "unknown",
        "next_action": "reconcile_session",
    },
    "external.openai.registration_rejected": {
        "retryability": "conditional",
        "remote_state_impact": "remote_rejected",
        "next_action": "inspect_remote_rejection",
    },
    "external.openai.credential_expired": {
        "retryability": "conditional",
        "remote_state_impact": "unknown",
        "next_action": "refresh_credential",
    },
    "external.openai.auth_reauth_required": {
        "retryability": "manual_only",
        "remote_state_impact": "unknown",
        "next_action": "reauthenticate_before_retry",
    },
    "external.openai.auth_route_rejected": {
        "retryability": "conditional",
        "remote_state_impact": "remote_rejected",
        "next_action": "inspect_remote_rejection",
    },
    "external.openai.plan_forbidden": {
        "retryability": "conditional",
        "remote_state_impact": "remote_unchanged",
        "next_action": "inspect_plan_auth_route",
    },
    "external.openai.email_domain_rejected": {
        "retryability": "not_retryable",
        "remote_state_impact": "remote_rejected",
        "next_action": "change_email_domain",
    },
    "external.openai.email_change_account_too_new": {
        "retryability": "conditional",
        "remote_state_impact": "remote_rejected",
        "next_action": "wait_for_account_age",
    },
    "external.openai.email_change_forbidden": {
        "retryability": "conditional",
        "remote_state_impact": "remote_rejected",
        "next_action": "reauthenticate_before_retry",
    },
    "external.openai.email_change_recent_login": {
        "retryability": "retryable",
        "remote_state_impact": "not_started",
        "next_action": "reauthenticate_before_retry",
    },
    "external.openai.email_change_rejected": {
        "retryability": "manual_only",
        "remote_state_impact": "remote_rejected",
        "next_action": "inspect_remote_rejection",
    },
    "external.openai.email_change_incomplete": {
        "retryability": "manual_only",
        "remote_state_impact": "unknown",
        "next_action": "inspect_remote_state",
    },
    "external.openai.email_change_failed": {
        "retryability": "manual_only",
        "remote_state_impact": "unknown",
        "next_action": "inspect_remote_state",
    },
    "external.openai.account_creation_rejected": {
        "retryability": "retryable",
        "remote_state_impact": "remote_rejected_or_pending",
        "next_action": "registration_resume",
    },
    "external.network.mfa_transport": {
        "retryability": "retryable",
        "remote_state_impact": "account_core_confirmed",
        "next_action": "retry_twofa_with_fresh_transport",
    },
    "external.network.registration_timeout": {
        "retryability": "retryable",
        "remote_state_impact": "not_started_or_unknown",
        "next_action": "retry_with_new_proxy",
    },
    "internal.storage": {
        "retryability": "retryable",
        "remote_state_impact": "remote_unchanged",
        "next_action": "retry_persistence",
    },
    "internal.code": {
        "retryability": "not_retryable",
        "remote_state_impact": "unknown",
        "next_action": "fix_local_code",
    },
    "internal.browser": {
        "retryability": "retryable",
        "remote_state_impact": "unknown",
        "next_action": "resume_or_reconcile",
    },
    "workflow.verification": {
        "retryability": "conditional",
        "remote_state_impact": "remote_may_be_confirmed",
        "next_action": "resume_email_verification",
    },
    "workflow.page_state": {
        "retryability": "conditional",
        "remote_state_impact": "unknown",
        "next_action": "reconcile_session",
    },
    "workflow.password_entry_not_hydrated": {
        "retryability": "retryable",
        "remote_state_impact": "remote_may_be_pending",
        "next_action": "retry_registration",
    },
    "workflow.password_entry_not_offered": {
        "retryability": "conditional",
        "remote_state_impact": "remote_may_be_pending",
        "next_action": "retry_registration",
    },
    "workflow.password_entry_recovery_exhausted": {
        "retryability": "retryable",
        "remote_state_impact": "remote_may_be_pending",
        "next_action": "retry_registration",
    },
    "workflow.password_settings_entry_unavailable": {
        "retryability": "conditional",
        "remote_state_impact": "remote_unchanged",
        "next_action": "inspect_account_settings",
    },
    "workflow.retry_blocked": {
        "retryability": "not_retryable",
        "remote_state_impact": "unknown",
        "next_action": "restore_email_lease",
    },
    "workflow.unsupported": {
        "retryability": "not_retryable",
        "remote_state_impact": "remote_rejected",
        "next_action": "none",
    },
    "external.network": {
        "retryability": "retryable",
        "remote_state_impact": "unknown",
        "next_action": "retry_request_or_reconcile",
    },
    "sensitive_action_cooldown": {
        "retryability": "retryable",
        "remote_state_impact": "unknown",
        "next_action": "retry_after_cooldown",
    },
    "unknown.unclassified": {
        "retryability": "manual_only",
        "remote_state_impact": "unknown",
        "next_action": "manual_reconcile",
    },
}

_DISPLAY_CODES = {
    "browser_unavailable_on_deployment": "DEPLOY-BROWSER-001",
    "configuration.missing": "CFG-001",
    "user.interrupted": "USR-001",
    "service.interrupted": "SYS-002",
    "account.deactivated": "ACCT-001",
    "account.target_unavailable": "ACCT-002",
    "account.email_already_used": "ACCT-003",
    "account.email_matches_current": "ACCT-004",
    "task.pending": "STATE-001",
    "external.proxy": "PROXY-001",
    "external.roxy_capacity": "ROXY-002",
    "external.roxy": "ROXY-001",
    "external.email": "MAIL-001",
    "external.email.email_butler_prepare": "MAIL-004",
    "external.email.service_unavailable": "MAIL-002",
    "external.email.account_missing": "MAIL-003",
    "external.extract_link.rejected": "LINK-HTTP-000",
    "external.openai": "OA-000",
    "external.openai.account_creation_rejected": "OA-REG-001",
    "external.openai.registration_rejected": "OA-REG-000",
    "external.openai.credential_expired": "AUTH-001",
    "external.openai.auth_reauth_required": "AUTH-002",
    "external.openai.auth_route_rejected": "OA-AUTH-000",
    "external.openai.plan_forbidden": "OA-PLAN-403",
    "external.openai.email_change_account_too_new": "OA-EMAIL-002",
    "external.openai.email_change_forbidden": "OA-EMAIL-003",
    "external.openai.email_change_recent_login": "OA-EMAIL-004",
    "external.openai.email_change_rejected": "OA-EMAIL-005",
    "external.openai.email_change_incomplete": "OA-EMAIL-001",
    "external.openai.email_change_failed": "OA-EMAIL-000",
    "external.openai.email_domain_rejected": "OA-EMAIL-006",
    "external.network.mfa_transport": "NET-002",
    "external.network.registration_timeout": "NET-003",
    "external.network": "NET-001",
    "internal.storage": "SYS-DB-001",
    "internal.code": "SYS-CODE-001",
    "internal.browser": "SYS-BROWSER-001",
    "internal.request_prepare": "SYS-REQ-001",
    "sensitive_action_cooldown": "AUTH-PWD-RESET-013",
    "sentinel_rs_binary_unavailable": "SYS-KERNEL-001",
    "sentinel_rs_remote_account_exists": "SYS-KERNEL-005",
    "sentinel_rs_twofa_failed": "SYS-KERNEL-006",
    "sentinel_rs_result_invalid": "SYS-KERNEL-002",
    "sentinel_rs_otp_timeout": "SYS-KERNEL-003",
    "sentinel_rs_registration_failed": "SYS-KERNEL-004",
    "sentinel_rs_email_source_unsupported": "SYS-KERNEL-007",
    "workflow.verification": "FLOW-VERIFY-001",
    "workflow.page_state": "FLOW-PAGE-001",
    "workflow.password_entry_not_hydrated": "FLOW-PWD-001",
    "workflow.password_entry_not_offered": "FLOW-PWD-002",
    "workflow.password_entry_recovery_exhausted": "FLOW-PWD-003",
    "workflow.password_settings_entry_unavailable": "FLOW-PWD-004",
    "workflow.retry_blocked": "FLOW-RETRY-001",
    "workflow.unsupported": "FLOW-UNSUPPORTED-001",
    "unknown.unclassified": "UNK-000",
}

_DISPLAY_SUMMARIES = {
    "browser_unavailable_on_deployment": "当前部署未提供浏览器",
    "configuration.missing": "配置缺失",
    "user.interrupted": "任务已取消",
    "service.interrupted": "服务重启导致任务中断",
    "account.deactivated": "账号已停用",
    "account.target_unavailable": "账号已删除或提链状态已重置",
    "account.email_already_used": "目标邮箱已被使用",
    "account.email_matches_current": "目标邮箱与当前邮箱相同",
    "task.pending": "套餐查询等待执行",
    "external.proxy": "代理获取失败",
    "external.roxy_capacity": "Roxy 窗口额度不足",
    "external.roxy": "Roxy 浏览器服务异常",
    "external.email": "邮箱 / 验证码服务异常",
    "external.email.email_butler_prepare": "邮箱准备失败",
    "external.email.service_unavailable": "邮箱服务暂时不可用",
    "external.email.account_missing": "邮箱服务账号不存在",
    "external.extract_link.rejected": "提链创建请求被远端拒绝",
    "external.openai": "OpenAI / Codex 服务异常",
    "external.openai.account_creation_rejected": "账号创建被上游拒绝",
    "external.openai.credential_expired": "授权已失效，请刷新 AT",
    "external.openai.auth_reauth_required": "授权已失效，请重新登录",
    "external.openai.auth_route_rejected": "授权路由被拒绝",
    "external.openai.plan_forbidden": "套餐查询接口返回 HTTP 403",
    "external.openai.email_change_account_too_new": "账号注册时间不足，暂不允许换绑",
    "external.openai.email_change_forbidden": "当前会话不允许换绑邮箱",
    "external.openai.email_change_recent_login": "Recent Login 认证失败",
    "external.openai.email_change_rejected": "邮箱换绑请求被拒绝",
    "external.openai.email_change_incomplete": "邮箱换绑未完成",
    "external.openai.email_change_failed": "邮箱换绑失败",
    "external.openai.email_domain_rejected": "目标邮箱域名被拒绝",
    "external.network.mfa_transport": "2FA 通道网络异常",
    "external.network.registration_timeout": "注册认证跳转超时",
    "external.network": "网络 / 上游服务异常",
    "internal.storage": "数据存储异常",
    "internal.code": "本地代码错误",
    "internal.browser": "浏览器自动化异常",
    "internal.request_prepare": "请求在本地准备阶段失败",
    "sensitive_action_cooldown": "重置密码请求处于冷却期，请等待后重试",
    "sentinel_rs_binary_unavailable": "Rust 内核不可用",
    "sentinel_rs_remote_account_exists": "远端已存在该邮箱账号",
    "sentinel_rs_twofa_failed": "Rust 内核 2FA 设置失败",
    "sentinel_rs_result_invalid": "Rust 内核未返回可核验的账号结果",
    "sentinel_rs_otp_timeout": "Rust 内核等待邮箱验证码超时",
    "sentinel_rs_registration_failed": "Rust 内核注册进程失败",
    "sentinel_rs_email_source_unsupported": "Rust 内核不支持当前邮箱来源",
    "workflow.verification": "验证流程失败",
    "workflow.page_state": "页面未进入下一步",
    "workflow.password_entry_not_hydrated": "密码入口页面未加载",
    "workflow.password_entry_not_offered": "当前流程未提供密码入口",
    "workflow.password_entry_recovery_exhausted": "密码入口页面恢复失败",
    "workflow.password_settings_entry_unavailable": "账号设置页没有添加密码入口",
    "workflow.retry_blocked": "原邮箱不可用，不能安全重试",
    "workflow.unsupported": "当前功能不支持",
    "unknown.unclassified": "诊断记录缺少错误细项",
}


def _summary(message: str, limit: int = 160) -> str:
    value = re.sub(r"\s+", " ", str(message or "")).strip()
    value = re.sub(r"^(?:[A-Za-z_][\w.]*Error|Exception):\s*", "", value)
    return value[:limit] + ("…" if len(value) > limit else "")


def _error_projection(
    code: str,
    source: str,
    source_label: str,
    kind_label: str,
    *,
    stage: str,
    error_code: str,
    raw: str,
    summary: str | None = None,
    display_code: str | None = None,
) -> dict[str, Any]:
    resolved_display_code = display_code or _DISPLAY_CODES.get(code, "UNK-000")
    if code == TaskErrorCode.EXTERNAL_OPENAI_AUTH_ROUTE_REJECTED.value:
        status_match = re.search(r"\bHTTP(?:\s+Error)?\s*:?\s*(\d{3})\b", raw, flags=re.IGNORECASE)
        if status_match:
            resolved_display_code = f"OA-AUTH-{status_match.group(1)}"
            summary = f"授权路由被拒绝（HTTP {status_match.group(1)}）"
    result = {
        "code": code,
        "error_code": code,
        "display_code": resolved_display_code,
        "source": source,
        "source_label": source_label,
        "kind_label": kind_label,
        "title": f"{source_label} · {kind_label}",
        "summary": summary or _DISPLAY_SUMMARIES.get(code) or _summary(raw),
        "is_error": code != TaskErrorCode.TASK_PENDING.value,
    }
    result.update(_ERROR_METADATA.get(code, {}))
    supplied_error_code = str(error_code or "").strip()
    result["error_code"] = (
        code if supplied_error_code in _COARSE_PROJECTED_ERROR_CODES else supplied_error_code or code
    )
    result["stage"] = normalize_stage(stage) if stage else "unknown"
    if supplied_error_code:
        result["original_error_code"] = supplied_error_code
    return result


_PASSWORD_RECOVERY_STORAGE_CAUSES = {
    'encryption_key_missing': ('configuration.missing', 'CFG-PWD-REC-001', '密码恢复主密钥未配置'),
    'encryption_key_invalid': ('configuration.invalid', 'CFG-PWD-REC-002', '密码恢复主密钥格式无效'),
    'credential_context_invalid': ('internal.storage', 'SYS-PWD-REC-001', '密码恢复私有凭据格式无效'),
    'credential_decryption_failed': ('internal.storage', 'SYS-PWD-REC-002', '密码恢复私有凭据解密失败'),
    'candidate_generation_failed': ('internal.code', 'SYS-PWD-REC-003', '密码恢复候选密码生成失败'),
    'candidate_invalid': ('internal.code', 'SYS-PWD-REC-004', '密码恢复候选密码不符合保存要求'),
    'recovery_intent_invalid': ('internal.code', 'SYS-PWD-REC-006', '密码检查点的操作类型无效'),
}
_PASSWORD_RECOVERY_WORKFLOW_CAUSES = {
    'owner_invalid': ('FLOW-PWD-REC-001', '密码恢复执行归属参数无效'),
    'operation_inactive': ('FLOW-PWD-REC-002', '密码恢复操作已不在执行中'),
    'operation_execution_mismatch': ('FLOW-PWD-REC-003', '密码恢复操作执行身份不匹配'),
    'operation_identity_mismatch': ('FLOW-PWD-REC-004', '密码恢复操作与账号或邮箱不匹配'),
    'registration_identity_mismatch': ('FLOW-PWD-REC-005', '密码恢复原注册任务身份不匹配'),
    'registration_execution_mismatch': ('FLOW-PWD-REC-006', '密码恢复注册执行身份不匹配'),
    'registration_operation_mapping_mismatch': ('FLOW-PWD-REC-007', '密码恢复注册任务与操作 Run 映射不匹配'),
    'manual_operation_mismatch': ('FLOW-PWD-REC-008', '密码恢复手动操作归属不匹配'),
    'account_identity_mismatch': ('FLOW-PWD-REC-009', '密码恢复账号与原邮箱不匹配'),
    # 这是本地账号状态检查，不足以证明 OpenAI 已停用账号。
    'account_deactivated': ('FLOW-PWD-REC-010', '本地账号已停用，密码恢复身份检查未通过'),
    'operation_lease_invalid': ('FLOW-PWD-REC-011', '密码恢复当前账号租约无效'),
    'owner_active': ('FLOW-PWD-REC-012', '密码恢复检查点仍由其他执行持有'),
    'registration_attempt_conflict': ('FLOW-PWD-REC-013', '密码恢复检查点与当前注册 Attempt 冲突'),
    'password_conflict': ('FLOW-PWD-REC-014', '密码恢复时账号密码版本冲突'),
    'recovery_not_found': ('FLOW-PWD-REC-015', '密码恢复私有检查点不存在'),
    'recovery_owner_mismatch': ('FLOW-PWD-REC-016', '密码恢复检查点执行归属不匹配'),
    'attempt_password_conflict': ('FLOW-PWD-REC-017', '密码恢复时原注册 Attempt 密码版本冲突'),
    'state_invalid': ('FLOW-PWD-REC-018', '密码恢复目标状态无效'),
    'confirmation_invalid': ('FLOW-PWD-REC-019', '密码恢复缺少有效的明确确认类型'),
    'version_conflict': ('FLOW-PWD-REC-020', '密码恢复检查点版本冲突'),
    'state_transition_invalid': ('FLOW-PWD-REC-021', '密码恢复检查点不允许本次状态推进'),
    'checkpoint_missing': ('FLOW-PWD-REC-022', '密码恢复尚未建立私有检查点'),
    'owner_missing': ('FLOW-PWD-REC-023', '密码恢复缺少当前操作执行或原账号归属'),
    'identity_unconfirmed': ('FLOW-PWD-REC-024', '密码恢复未取得原邮箱登录入口，候选已保留且未提交重置'),
    'candidate_login_context_invalid': ('FLOW-PWD-REC-025', '候选密码认证上下文或私有候选与当前注册续跑不匹配，请保留候选并核对执行归属'),
    'candidate_login_receipt_invalid': ('FLOW-PWD-REC-026', '候选密码认证回执缺少有效配对成功证据，请保留候选并核对本次密码提交回执'),
    'candidate_login_fact_invalid': ('FLOW-PWD-REC-027', '候选密码认证的持久化提交事实不匹配，请保留候选并核对同 Run 提交记录'),
    'recovery_intent_conflict': ('FLOW-PWD-REC-028', '存在另一种密码操作的候选检查点，请继续原操作'),
    'password_add_context_invalid': ('FLOW-PWD-REC-029', '添加密码回执与当前补密码候选不匹配'),
    'password_login_confirmation_not_prepared': ('FLOW-PWD-REC-030', '上次密码候选已提交，不能用原密码登录结果确认候选'),
    'password_login_confirmation_mismatch': ('FLOW-PWD-REC-031', '本轮验证的原密码与检查点保存值不匹配'),
    'password_login_confirmation_unverified': ('FLOW-PWD-REC-032', '密码确认缺少本轮密码验证证据'),
    'session_context_invalid': ('FLOW-PWD-REC-033', '密码恢复会话或 Token 与目标账号身份无法对应'),
}
_PASSWORD_RECOVERY_UNKNOWN_CAUSES = {
    'unconfirmed': ('AUTH-PWD-REC-001', '密码恢复候选未取得有效认证回执，已保留私有检查点'),
    'candidate_login_unconfirmed': ('AUTH-PWD-REC-002', '密码恢复候选认证缺少本次配对成功响应，已保留私有检查点'),
    'reset_result_unknown': ('AUTH-PWD-REC-003', '密码恢复新密码提交后未取得重置回执，已保留私有检查点'),
}


def _password_recovery_error_projection(
    raw: str, *, stage: str, error_code: str, summary: dict[str, Any],
) -> dict[str, Any] | None:
    """只读投影限定用途的恢复错误，不用裸版本冲突推断密码或远端状态。"""
    suffix = ''
    for candidate in (summary.get('cause_code'), error_code):
        if isinstance(candidate, str) and candidate.startswith('password_recovery_'):
            suffix = candidate.removeprefix('password_recovery_')
            break
    if not suffix:
        matched = re.search(r'密码恢复失败[：:]\s*([A-Za-z0-9_]{1,100})(?![\w])', raw)
        if matched:
            suffix = matched.group(1)
        else:
            matched = re.search(r'(?<![\w])password_recovery_([a-z_]{1,100})(?![\w])', raw)
            if matched:
                suffix = matched.group(1)
    if not suffix and '候选密码认证未取得本次配对成功响应，保留恢复检查点' in raw:
        suffix = 'candidate_login_unconfirmed'
    if not suffix and re.search(r'密码重置新密码已提交，但 \d+ 秒内未确认远端结果', raw):
        suffix = 'reset_result_unknown'
    if not suffix:
        return None
    if re.fullmatch(r'database_[A-Za-z0-9_]{1,80}', suffix):
        suffix = 'database_error'
        code, display, message = 'internal.storage', 'SYS-DB-PWD-REC', '密码恢复私有检查点数据库操作失败'
    elif suffix in _PASSWORD_RECOVERY_STORAGE_CAUSES:
        code, display, message = _PASSWORD_RECOVERY_STORAGE_CAUSES[suffix]
    elif suffix in _PASSWORD_RECOVERY_WORKFLOW_CAUSES:
        display, message = _PASSWORD_RECOVERY_WORKFLOW_CAUSES[suffix]
        code = f'workflow.password_recovery.{suffix}'
    elif suffix in _PASSWORD_RECOVERY_UNKNOWN_CAUSES:
        display, message = _PASSWORD_RECOVERY_UNKNOWN_CAUSES[suffix]
        code = f'workflow.password_recovery.{suffix}'
    else:
        # 将来出现未登记固定码时仍明确归为本地诊断遗漏，不冒充远端改密失败。
        suffix = 'cause_unregistered'
        code, display, message = 'internal.code', 'SYS-PWD-REC-005', '密码恢复返回未登记的本地错误原因'
    source, source_label = (
        ('internal', '内部存储' if code == 'internal.storage' else '内部错误') if code.startswith('internal.')
        else ('configuration', '本地配置') if code.startswith('configuration.')
        else ('workflow', '密码恢复流程')
    )
    projection = _error_projection(
        code, source, source_label, message, stage=stage, error_code='', raw=raw,
        summary=message, display_code=display,
    )
    projection.update(cause_code=f'password_recovery_{suffix}', cause_display_code=display, cause_summary=message)
    if error_code:
        projection['original_error_code'] = error_code
    return projection


def _email_change_error_projection(
    raw: str,
    haystack: str,
    *,
    stage: str,
    error_code: str,
) -> dict[str, Any] | None:
    if "undefinedcolumn" in haystack:
        return None
    for code, source_label, kind_label, summary, needles in _EMAIL_CHANGE_RULES:
        if not all(needle in haystack for needle in needles):
            continue
        if code == TaskErrorCode.EXTERNAL_EMAIL_EMAIL_BUTLER_PREPARE.value:
            status_match = re.search(r"\bHTTP\s+(\d{3})\b", raw, flags=re.IGNORECASE)
            if not status_match:
                continue
            summary = summary.format(http_status=status_match.group(1))
            source = "external"
        else:
            source = "external"
        return _error_projection(
            code,
            source,
            source_label,
            kind_label,
            stage=stage,
            error_code=error_code,
            raw=raw,
            summary=summary,
        )

    if "邮箱换绑未完成" in haystack or "email_change_incomplete" in haystack:
        return _error_projection(
            TaskErrorCode.EXTERNAL_OPENAI_EMAIL_CHANGE_INCOMPLETE.value,
            "external",
            "OpenAI / ChatGPT",
            "邮箱换绑未完成",
            stage=stage,
            error_code=error_code,
            raw=raw,
            summary="邮箱换绑未完成",
        )

    if "远端拒绝邮箱换绑请求" in haystack:
        return _error_projection(
            TaskErrorCode.EXTERNAL_OPENAI_EMAIL_CHANGE_REJECTED.value,
            "external",
            "OpenAI / ChatGPT",
            "邮箱换绑请求被拒绝",
            stage=stage,
            error_code=error_code,
            raw=raw,
            summary="邮箱换绑请求被拒绝",
        )

    if "邮箱换绑失败" in haystack or "email_change_failed" in haystack:
        return _error_projection(
            TaskErrorCode.EXTERNAL_OPENAI_EMAIL_CHANGE_FAILED.value,
            "external",
            "OpenAI / ChatGPT",
            "邮箱换绑失败",
            stage=stage,
            error_code=error_code,
            raw=raw,
            summary="邮箱换绑失败",
        )

    if "/backend-api/accounts/change_email/" not in haystack:
        return None
    status_match = re.search(r"\b返回\s*(\d{3})\b", raw)
    status = status_match.group(1) if status_match else ""
    if status == "403":
        return _error_projection(
            TaskErrorCode.EXTERNAL_OPENAI_EMAIL_CHANGE_FORBIDDEN.value,
            "external",
            "OpenAI / ChatGPT",
            "邮箱换绑请求被拒绝",
            stage=stage,
            error_code=error_code,
            raw=raw,
            summary="OpenAI 拒绝当前会话的邮箱换绑请求（HTTP 403）",
        )
    suffix = f"（HTTP {status}，未返回可识别细码）" if status else "（未返回可识别细码）"
    return _error_projection(
        TaskErrorCode.EXTERNAL_OPENAI_EMAIL_CHANGE_REJECTED.value,
        "external",
        "OpenAI / ChatGPT",
        "邮箱换绑请求被拒绝",
        stage=stage,
        error_code=error_code,
        raw=raw,
        summary=f"OpenAI 拒绝邮箱换绑请求{suffix}",
    )


def _registration_error_projection(
    raw: str,
    *,
    haystack: str,
    stage: str,
    task_type: str,
    error_code: str,
) -> dict[str, Any] | None:
    if str(task_type or "").strip().lower() not in {"registration", "registration_resume"}:
        return None
    if "http error" not in haystack and "registration_failed" not in haystack:
        return None
    status_match = re.search(r"(?:HTTP\s+Error|HTTP)\s*:?[\s(]*(\d{3})", raw, flags=re.IGNORECASE)
    if not status_match:
        return None
    status = status_match.group(1)
    return _error_projection(
        TaskErrorCode.EXTERNAL_OPENAI_REGISTRATION_REJECTED.value,
        "external",
        "OpenAI / ChatGPT",
        "注册请求被拒绝",
        stage=stage,
        error_code=error_code,
        raw=raw,
        summary=f"注册请求被拒绝（HTTP {status}）",
        display_code=f"OA-REG-{status}",
    )


_BUTLER_RECIPIENT_CAUSES: dict[str, tuple[str, str]] = {
    'butler_client_response_invalid': ('MAIL-BUTLER-V2-001', 'Butler 客户端身份回执无效'),
    'butler_request_invalid': ('MAIL-BUTLER-V2-002', 'Butler 请求路径或参数无效'),
    'butler_lease_id_invalid': ('MAIL-BUTLER-V2-003', 'Butler 原租约编号无效'),
    'butler_wait_invalid': ('MAIL-BUTLER-V2-004', 'Butler 取码等待参数无效'),
    'butler_since_invalid': ('MAIL-BUTLER-V2-005', 'Butler 验证码时间边界无效'),
    'butler_release_response_invalid': ('MAIL-BUTLER-V2-006', 'Butler 退租结果回执无效'),
    'butler_availability_response_invalid': ('MAIL-BUTLER-V2-007', 'Butler 可用库存回执无效'),
    'idempotency_key_invalid': ('MAIL-BUTLER-V2-008', 'Butler 原幂等键无效'),
    'idempotency_key_required': ('MAIL-BUTLER-V2-009', 'Butler 缺少原幂等键'),
    'provider_not_supported': ('MAIL-BUTLER-V2-010', 'Butler 邮箱来源不受支持'),
    'service_not_found': ('MAIL-BUTLER-V2-011', 'Butler 目标服务未配置'),
    'ttl_out_of_range': ('MAIL-BUTLER-V2-012', 'Butler 租约时长超出授权范围'),
    'allocation_busy': ('MAIL-BUTLER-V2-013', 'Butler 邮箱分配正在竞争，请沿原意图重试'),
    'invalid_code_cursor': ('MAIL-BUTLER-V2-014', 'Butler 验证码事件游标无效'),
    'invalid_since': ('MAIL-BUTLER-V2-015', 'Butler 验证码时间边界被服务端拒绝'),
    'api_version_retired': ('MAIL-BUTLER-V2-API', '旧邮箱接口已退役，请使用 Butler v2'),
    'invalid_api_key': ('MAIL-BUTLER-V2-AUTH', 'Butler API Key 无效或已停用'),
    'permission_denied': ('MAIL-BUTLER-V2-PERMISSION', 'Butler 客户端缺少当前操作权限'),
    'service_not_allowed': ('MAIL-BUTLER-V2-SERVICE', 'Butler 客户端未授权 OpenAI 服务'),
    'lease_restore_required': ('MAIL-BUTLER-V2-RESTORE', '原邮箱未找到可恢复的有效租约'),
    'lease_not_found': ('MAIL-BUTLER-V2-NOTFOUND', '原租约不存在或当前客户端无权读取'),
    'lease_expired': ('MAIL-BUTLER-V2-EXPIRED', '原邮箱租约已到期，保留原账号与任务'),
    'lease_released': ('MAIL-BUTLER-V2-RELEASED', '原邮箱租约已退租'),
    'lease_revoked': ('MAIL-BUTLER-V2-REVOKED', '原邮箱租约已被管理员回收'),
    'lease_mapping_ambiguous': ('MAIL-BUTLER-V2-MAPPING', '原地址匹配多个租约，无法确定读取归属'),
    'lease_client_mismatch': ('MAIL-BUTLER-V2-CLIENT', '原租约客户端与当前凭据不一致'),
    'lease_identity_mismatch': ('MAIL-BUTLER-V2-IDENTITY', '租约回执的完整地址、服务或客户端不一致'),
    'lease_original_mapping_required': ('MAIL-BUTLER-V2-ORIGINAL', '退租尚缺原操作对应的精确租约映射'),
    'lease_expiry_invalid': ('MAIL-BUTLER-V2-EXPIRY', '原租约到期时间无效'),
    'provider_unavailable': ('MAIL-BUTLER-V2-PROVIDER', '邮箱来源暂时不可用'),
    'inbound_code_ambiguous': ('MAIL-BUTLER-V2-AMBIGUOUS', '本次挑战存在多个验证码投递候选'),
    'otp_format_invalid': ('MAIL-BUTLER-V2-FORMAT', 'OpenAI 验证码格式不符合六位数字要求'),
    'otp_before_challenge': ('MAIL-BUTLER-V2-TIME', '验证码邮件早于本次挑战'),
    'signal_scan_unsupported': ('MAIL-BUTLER-V2-SCAN', 'Butler v2 未提供封号邮件扫描接口'),
    'butler_transport_timeout': ('MAIL-BUTLER-V2-TIMEOUT', 'Butler 网络请求超时，原意图保留'),
    'butler_transport_connection': ('MAIL-BUTLER-V2-CONNECT', 'Butler 网络连接未完成'),
    'butler_transport_failed': ('MAIL-BUTLER-V2-NETWORK', 'Butler 网络传输失败'),
    'butler_endpoint_redirect': ('MAIL-BUTLER-V2-REDIRECT', 'Butler 接口发生跳转，需要核对固定入口'),
    'butler_configuration_invalid': ('MAIL-BUTLER-V2-CONFIG', 'Butler v2 连接配置无效'),
    'butler_credentials_missing': ('MAIL-BUTLER-V2-KEY', 'Butler 原连接凭据缺失'),
    'butler_code_response_invalid': ('MAIL-BUTLER-V2-CODE', 'Butler 验证码回执不符合合同'),
    'butler_lease_response_invalid': ('MAIL-BUTLER-V2-RECEIPT', 'Butler 租约回执不符合合同'),
    'butler_lease_identity_mismatch': ('MAIL-BUTLER-V2-RECEIPT-ID', 'Butler 返回了不同租约身份'),
    'butler_response_invalid': ('MAIL-BUTLER-V2-RESPONSE', 'Butler 响应结构无效'),
    'butler_response_not_json': ('MAIL-BUTLER-V2-JSON', 'Butler 未返回有效 JSON'),
    'butler_pagination_invalid': ('MAIL-BUTLER-V2-PAGE', 'Butler 租约分页回执无效'),
    'inventory_exhausted': ('MAIL-BUTLER-V2-EMPTY', 'Butler 当前没有可分配库存'),
    'idempotency_conflict': ('MAIL-BUTLER-V2-INTENT', 'Butler 原幂等键对应的请求内容冲突'),
    'idempotency_result_expired': ('MAIL-BUTLER-V2-INTENT-EXPIRED', '原幂等结果已过保留期，等待查询原租约'),
    'rate_limited': ('MAIL-BUTLER-V2-RATE', 'Butler 接口请求受到限流'),
    'active_lease_limit': ('MAIL-BUTLER-V2-LIMIT', 'Butler 客户端有效租约数达到上限'),
    'service_unavailable': ('MAIL-BUTLER-V2-UNAVAILABLE', 'Butler 当前服务暂停新租用'),
    "email_scan_connector_unsupported": ("MAIL-SCAN-001", "固定收件连接器尚不支持封号邮件扫描"),
    "source_untrusted": ("MAIL-SOURCE-001", "验证码邮件缺少可信 OpenAI 来源证据"),
    "source_authentication_failed": ("MAIL-SOURCE-002", "验证码邮件的 OpenAI 来源认证失败或矛盾"),
    "recipient_contract_unsupported": ("MAIL-RECIPIENT-001", "Email Butler 尚未支持严格收件契约"),
    "recipient_evidence_missing": ("MAIL-RECIPIENT-002", "验证码邮件缺少完整收件证据"),
    "recipient_ambiguous": ("MAIL-RECIPIENT-003", "验证码邮件存在同母地址收件歧义"),
    "recipient_mismatch": ("MAIL-RECIPIENT-004", "验证码邮件的完整收件地址不匹配"),
    "mailbox_mismatch": ("MAIL-RECIPIENT-005", "验证码邮件的最终收件箱不匹配或未配置"),
    "inbound_code_timeout": ("MAIL-RECIPIENT-006", "等待窗口内未收到符合条件的入站验证码"),
}


# 通用上游原因码只能结合 Butler 来源或结构化邮箱诊断解释。
_BUTLER_V2_SCOPED_CAUSES = frozenset(['permission_denied', 'invalid_api_key', 'service_not_allowed', 'lease_not_found', 'provider_unavailable', 'inventory_exhausted', 'idempotency_conflict', 'rate_limited', 'active_lease_limit', 'service_unavailable', 'provider_not_supported', 'service_not_found', 'ttl_out_of_range', 'allocation_busy', 'invalid_code_cursor', 'invalid_since', 'idempotency_key_invalid', 'idempotency_key_required'])


_OTP_PAGE_NETWORK_CAUSES: dict[str, tuple[str, str]] = {
    "otp_network_tunnel_connection_failed": (
        "NET-OTP-TUNNEL", "OTP 页面代理隧道连接失败（ERR_TUNNEL_CONNECTION_FAILED）",
    ),
    "otp_network_proxy_connection_failed": (
        "NET-OTP-PROXY", "OTP 页面代理连接失败（ERR_PROXY_CONNECTION_FAILED）",
    ),
    "otp_network_connection_reset": (
        "NET-OTP-RESET", "OTP 页面连接被重置（ERR_CONNECTION_RESET）",
    ),
    "otp_network_connection_closed": (
        "NET-OTP-CLOSED", "OTP 页面连接被关闭（ERR_CONNECTION_CLOSED）",
    ),
    "otp_network_http2_ping_failed": (
        "NET-OTP-HTTP2", "OTP 页面 HTTP/2 连接探测失败（ERR_HTTP2_PING_FAILED）",
    ),
    "otp_network_name_not_resolved": (
        "NET-OTP-DNS", "OTP 页面域名解析失败（ERR_NAME_NOT_RESOLVED）",
    ),
    "otp_network_failed_to_fetch": (
        "NET-OTP-FETCH", "OTP 页面请求读取失败（Failed to fetch）",
    ),
}


_TEAM_CAUSE_DETAILS: dict[str, tuple[str, str]] = {
    "probe_not_ready": ("TEAM-PROBE-NOT-READY", "管理账号探测尚未完成，请等待原探测结果"),
    "probe_expired": ("TEAM-PROBE-EXPIRED", "管理账号探测证据已过期，请重新探测"),
    "probe_revision_conflict": ("TEAM-PROBE-REVISION", "管理账号探测证据版本已变化，请读取当前证据"),
    "probe_identity_mismatch": ("TEAM-PROBE-IDENTITY", "探测证据与本次管理账号或目标工作区不一致"),
    "manager_permission_unconfirmed": ("TEAM-MANAGER-UNCONFIRMED", "尚未确认管理账号对目标工作区的管理权限"),
    "team_already_bound": ("TEAM-ALREADY-BOUND", "目标工作区已经绑定本地 Team，请读取原绑定记录"),
    "already_in_another_team": ("TEAM-OTHER-OWNERSHIP", "目标账号已被其他本地 Team 占用，保留原归属"),
    "already_member": ("TEAM-ALREADY-MEMBER", "目标账号已经是当前 Team 成员，本次无需重复加入"),
    "missing_auth_materials": ("TEAM-AUTH-MISSING", "目标账号已确认缺少本次加入所需的认证材料"),
    "account_identity_changed": ("TEAM-ACCOUNT-IDENTITY", "当前账号身份与固定邮箱快照不符，保留原定目标"),
    "team_limit_required": ("TEAM-LIMIT-REQUIRED", "缺少已购席位及本地人数上限，请先配置或同步"),
    "selection_team_mismatch": ("TEAM-SELECTION-MISMATCH", "固定名单所属 Team 与本次目标 Team 不一致"),
    "no_eligible_targets": ("TEAM-NO-TARGETS", "当前固定名单中没有可处理的加入目标"),
    "team_workspace_unavailable": ("TEAM-WORKSPACE-UNAVAILABLE", "管理账号当前无法读取目标工作区，请核对远端证据"),
    "team_workspace_deactivated": ("TEAM-WORKSPACE-DEACTIVATED", "远端已明确确认目标工作区停用，请查看对应工作区状态证据"),
    "team_workspace_not_visible": ("TEAM-WORKSPACE-NOT-VISIBLE", "当前核验身份的工作区名单中未找到目标，请核对该身份的工作区可见性"),
    "team_workspace_access_unconfirmed": ("TEAM-WORKSPACE-ACCESS-UNCONFIRMED", "已读取目标工作区，但尚未取得该身份可访问工作区的明确证据，请继续核验"),
    "team_workspace_status_unknown": ("TEAM-WORKSPACE-STATUS-UNKNOWN", "尚未取得目标工作区的明确状态证据，可继续同步核验"),
    "team_workspace_status_check_failed": ("TEAM-WORKSPACE-STATUS-CHECK-FAILED", "目标工作区状态核验发生执行异常，请读取原异常类型后重跑"),
    "team_permission_denied": ("TEAM-PERMISSION-DENIED", "远端已明确拒绝当前管理账号的工作区管理操作"),
    "team_invite_rate_limited": ("TEAM-INVITE-RATE", "远端邀请请求受到限流，请按实际回执延后或重跑"),
    "team_invite_rejected": ("TEAM-INVITE-REJECTED", "远端已明确拒绝本次邀请，请查看具体拒绝依据"),
    "team_invite_receipt_missing": ("TEAM-INVITE-RECEIPT", "邀请请求未取得有效回执，重跑时先核对远端邀请事实"),
    "team_invitation_expired": ("TEAM-INVITATION-EXPIRED", "目标邀请已明确过期，重跑时核对是否需要重新邀请"),
    "team_invitation_revoked": ("TEAM-INVITATION-REVOKED", "目标邀请已明确撤回，重跑时核对是否需要重新邀请"),
    "team_workspace_mismatch": ("TEAM-WORKSPACE-MISMATCH", "接受或成员核验取得的工作区与本次目标不一致"),
    "team_member_unconfirmed": ("TEAM-MEMBER-UNCONFIRMED", "尚未确认目标账号属于指定 Team，请继续成员核验"),
    "team_save_failed": ("TEAM-SAVE-FAILED", "本次加入结果尚未完成本地保存，保留已确认的远端成员事实"),
    "team_execution_lost": ("TEAM-EXECUTION-LOST", "当前执行租约已经失效，请恢复核验后开启有效执行"),
    "waiting_account": ("TEAM-WAIT-ACCOUNT", "等待目标账号的其他执行释放使用权"),
    "waiting_sync": ("TEAM-WAIT-SYNC", "等待 Team 成员与邀请事实同步完成"),
    "waiting_capacity": ("TEAM-WAIT-CAPACITY", "等待目标 Team 的可用名额"),
    "team_join_endpoint_required": ("TEAM-JOIN-ENDPOINT", "请从 Team 管理发起加入，保留固定名单与目标团队的关联"),
    "selection_transaction_required": ("TEAM-SELECTION-TRANSACTION", "Team 固定名单消费缺少事务，尚未完成持久受理"),
    "team_outbox_store_failed": ("TEAM-OUTBOX-SAVE", "Team 出站任务尚未完成持久入队，可重跑原意图"),
    "team_child_failed": ("TEAM-CHILD-FAILED", "Team 加入子任务未完成，请读取对应子任务的具体失败原因"),
    "team_execution_failed": ("TEAM-EXECUTION-FAILED", "Team 执行阶段发生程序异常，请读取原阶段及异常类型"),
    "team_accept_receipt_missing": ("TEAM-ACCEPT-RECEIPT", "接受邀请未取得有效回执，重跑时先核对远端成员事实"),
    "team_account_busy": ("TEAM-ACCOUNT-BUSY", "等待目标账号的其他执行释放使用权"),
    "team_store_unavailable": ("TEAM-STORE-UNAVAILABLE", "Team 存储暂不可用，尚未完成本次本地读取或持久受理"),
    "team_auth_network_failed": ("TEAM-AUTH-NETWORK", "恢复 Team 认证会话的网络请求未完成"),
    "team_auth_required": ("TEAM-AUTH-REQUIRED", "当前 Team 会话需要重新认证，不据此推断账号停用"),
    "team_auth_response_invalid": ("TEAM-AUTH-RESPONSE", "Team 认证响应无法解析或格式不符合约定"),
    "team_auth_context_invalid": ("TEAM-AUTH-CONTEXT", "Team 工作区认证材料无法恢复，请重新取得对应认证上下文"),
    "team_remote_network_failed": ("TEAM-REMOTE-NETWORK", "Team 远端请求发生网络传输错误"),
    "team_remote_http_failed": ("TEAM-REMOTE-HTTP", "Team 远端接口返回异常 HTTP 响应，请读取原始状态证据"),
    "team_remote_response_invalid": ("TEAM-REMOTE-RESPONSE", "Team 远端响应结构无效，无法确认本次业务事实"),
    "team_invite_unsupported": ("TEAM-INVITE-UNSUPPORTED", "当前 Team 适配器尚不支持发送邀请，可在支持后重跑"),
    "team_accept_unsupported": ("TEAM-ACCEPT-UNSUPPORTED", "当前 Team 适配器尚不支持接受邀请，可在支持后重跑"),
    "team_role_change_owner_required": ("TEAM-ROLE-OWNER-REQUIRED", "当前指定母号尚未确认具有 Owner 权限，请重新核验母号权限后重跑"),
    "team_role_change_member_missing": ("TEAM-ROLE-MEMBER-MISSING", "远端完整成员名单中未找到固定目标，请同步成员名单后重跑"),
    "team_role_change_members_incomplete": ("TEAM-ROLE-MEMBERS-INCOMPLETE", "远端成员名单尚未完整读取，无法确认目标身份及 Owner 数量，重跑时先回读完整名单"),
    "team_role_change_too_early": ("TEAM-ROLE-TOO-EARLY", "远端角色调整受到 30 天限制，请按实际回执期限延后重跑"),
    "team_role_change_rate_limited": ("TEAM-ROLE-RATE-LIMITED", "远端角色调整请求受到限流，请按实际回执延后重跑"),
    "team_role_change_unconfirmed": ("TEAM-ROLE-UNCONFIRMED", "角色调整请求已返回，但目标角色尚未核验一致，重跑时先回读远端角色"),
    "team_role_change_last_owner": ("TEAM-ROLE-LAST-OWNER", "目标是工作区最后一位 Owner，请先确认其他 Owner 后再调整角色"),
    "team_role_change_manager_demotion": ("TEAM-ROLE-MANAGER-DEMOTION", "当前指定母号需要保留 Owner 权限，请先更换管理母号再调整此成员角色"),
    "team_role_change_manager_changed": ("TEAM-ROLE-MANAGER-CHANGED", "固定任务的管理母号或配置版本已变化，请按当前母号重新发起角色调整"),
    "team_role_change_target_changed": ("TEAM-ROLE-TARGET-CHANGED", "成员当前远端身份与固定目标不一致，请核验成员身份后重新发起"),
    "team_role_change_member_ineligible": ("TEAM-ROLE-MEMBER-INELIGIBLE", "固定目标尚未确认加入或缺少远端成员身份，请同步核验后重跑"),
    "team_role_change_receipt_missing": ("TEAM-ROLE-RECEIPT-MISSING", "角色调整未取得有效回执，重跑时先回读目标的远端角色"),
    "team_member_leave_target_changed": ("TEAM-MEMBER-LEAVE-TARGET-CHANGED", "成员当前关联账号、远端身份或目标工作区与固定退出目标不符，请重新核验成员身份"),
    "team_member_leave_manager": ("TEAM-MEMBER-LEAVE-MANAGER", "当前成员是指定管理母号，请先更换管理母号再退出工作区"),
    "team_member_leave_invitation_active": ("TEAM-MEMBER-LEAVE-INVITATION-ACTIVE", "远端退出已核验，本地仍有未决邀请或活跃加入任务占用，请结束相关执行后重跑本地核验"),
    "team_member_leave_manager_changed": ("TEAM-MEMBER-LEAVE-MANAGER-CHANGED", "退出执行期间的管理母号配置已变化，退出回执已保留，请按当前管理关系核验本地绑定"),
    "team_member_leave_newer_evidence": ("TEAM-MEMBER-LEAVE-NEWER-EVIDENCE", "本地已有晚于本次退出核验的成员证据，请回读远端当前成员关系后重跑"),
    "team_member_leave_member_missing": ("TEAM-MEMBER-LEAVE-MEMBER-MISSING", "本地成员记录已不存在，请同步核对固定退出目标"),
    "team_member_leave_unlinked": ("TEAM-MEMBER-LEAVE-UNLINKED", "当前成员未关联本地账号，无法取得该成员自身的认证身份执行退出"),
    "team_member_leave_ineligible": ("TEAM-MEMBER-LEAVE-INELIGIBLE", "当前成员状态或远端身份不满足退出条件，请同步核验后重跑"),
    "team_member_leave_unconfirmed": ("TEAM-MEMBER-LEAVE-UNCONFIRMED", "成员退出请求的远端结果尚未确认，重跑时先回读目标工作区的成员关系"),
    "team_member_leave_receipt_missing": ("TEAM-MEMBER-LEAVE-RECEIPT-MISSING", "成员退出未取得有效回执，重跑时先回读远端成员关系"),
    "team_member_leave_last_owner": ("TEAM-MEMBER-LEAVE-LAST-OWNER", "当前成员是工作区最后一位 Owner，请先确认其他 Owner 后再退出"),
    "team_member_leave_rate_limited": ("TEAM-MEMBER-LEAVE-RATE-LIMITED", "远端成员退出请求受到限流，请按实际回执延后重跑"),
    "team_member_leave_rejected": ("TEAM-MEMBER-LEAVE-REJECTED", "远端已明确拒绝本次成员退出，请查看对应拒绝依据后重跑"),
    "team_member_leave_actor_unavailable": ("TEAM-MEMBER-LEAVE-ACTOR-UNAVAILABLE", "执行退出的本地成员账号不存在或已停用，请恢复可用账号身份后重跑"),
    "team_member_leave_in_progress": ("TEAM-MEMBER-LEAVE-IN-PROGRESS", "所选账号仍有成员退出任务执行中，请等待该任务结束后再设为管理母号"),
    "team_member_leave_join_pending": ("TEAM-MEMBER-LEAVE-JOIN-PENDING", "退出已核验且本地实际归属已释放，原先待处理的加入请求仍可能继续加入，请查看对应加入请求"),
    "team_member_leave_deactivated_owner": ("TEAM-MEMBER-LEAVE-DEACTIVATED-OWNER", "当前成员是已停用工作区的 Owner，请恢复该工作区后从设置中退出"),
    "team_member_leave_active_workspace_required": ("TEAM-MEMBER-LEAVE-ACTIVE-WORKSPACE-REQUIRED", "缺少当前账号既有且可访问的工作区上下文，请恢复有效上下文后重跑退出"),
    "workspace_paid_seat_capacity_exhausted": ("TEAM-WORKSPACE-CAPACITY", "远端工作区已购席位不足，等待名额或同步后继续"),
    "workspace_join_request_pending": ("TEAM-JOIN-APPROVAL", "远端工作区加入申请仍在等待审批，请保留当前意图"),
    "workspace_invite_seat_type_mismatch": ("TEAM-INVITE-SEAT-TYPE", "远端邀请的席位类型与当前加入条件不符，请核对具体回执"),
    "autojoin_retry_pending": ("TEAM-AUTOJOIN-PENDING", "远端工作区加入仍在等待重试，可按原目标继续核验"),
}
_TEAM_REMOTE_WAIT_REASONS = frozenset({
    "workspace_paid_seat_capacity_exhausted", "workspace_join_request_pending", "autojoin_retry_pending",
})
_TEAM_NON_ERROR_REASONS = frozenset({
    "probe_not_ready", "already_in_another_team", "already_member", "missing_auth_materials",
    "account_identity_changed", "no_eligible_targets", "waiting_account", "waiting_sync", "waiting_capacity",
    "team_account_busy", *_TEAM_REMOTE_WAIT_REASONS,
})
_TEAM_RECEIPT_MISSING_CAUSES = frozenset({
    "team_invite_receipt_missing", "team_accept_receipt_missing",
    "team_role_change_receipt_missing", "team_role_change_unconfirmed",
    "team_member_leave_receipt_missing", "team_member_leave_unconfirmed",
})
_TEAM_STAGES = frozenset({
    "manager_auth", "workspace_discovery", "permission_check", "manager_verify", "state_check",
    "invite", "member_auth", "accept", "member_verify", "role_change", "member_leave", "persist",
})

_DEVICE_REPLAY_CAUSE_DETAILS: dict[str, tuple[str, str]] = {
    "registration_snapshot_missing": ("SYS-DEVICE-001", "严格设备重放缺少注册设备快照"),
    "registration_snapshot_read_failed": ("SYS-DEVICE-002", "注册设备快照读取失败"),
    "registration_snapshot_binding_mismatch": ("SYS-DEVICE-003", "注册设备快照与账号绑定不一致"),
    "registration_snapshot_source_mismatch": ("SYS-DEVICE-004", "注册设备快照来源与账号注册驱动不一致"),
    "registration_snapshot_incomplete": ("SYS-DEVICE-005", "注册设备快照缺少严格重放所需字段"),
    "registration_snapshot_invalid": ("SYS-DEVICE-006", "注册设备快照格式无效"),
    "registration_snapshot_provenance_missing": ("SYS-DEVICE-007", "注册设备快照缺少可核验来源标记"),
    "registration_vm_observation_unavailable": ("SYS-DEVICE-008", "注册来源 VM 观察证据不可用"),
    "registration_vm_source_scope_unavailable": ("SYS-DEVICE-009", "注册来源 VM 观察范围或执行状态不可用"),
    "registration_vm_fields_unavailable": ("SYS-DEVICE-010", "注册来源 VM 观察缺少设备字段"),
    "registration_vm_source_driver_unsupported": ("SYS-DEVICE-011", "注册来源驱动不支持 VM 设备证据"),
    "device_replay_snapshot_ineligible": ("SYS-DEVICE-012", "注册设备快照不满足严格重放条件"),
    "recovery_source_binding_missing": ("SYS-DEVICE-013", "密码恢复缺少原注册设备来源绑定"),
    "recovery_source_binding_conflict": ("SYS-DEVICE-014", "密码恢复来源绑定与原注册设备证据冲突"),
    "recovery_source_binding_invalid": ("SYS-DEVICE-015", "密码恢复来源绑定格式无效"),
    "device_replay_mode_invalid": ("SYS-DEVICE-016", "设备证据重放模式无效"),
    "device_replay_transport_unavailable": ("SYS-DEVICE-017", "严格设备重放传输依赖不可用"),
    "device_replay_transport_version_unsupported": ("SYS-DEVICE-018", "严格设备重放传输版本不受支持"),
    "device_replay_emulation_unsupported": ("SYS-DEVICE-019", "严格设备重放模拟配置不受支持"),
    "device_replay_transport_reset_requires_reopen": ("SYS-DEVICE-020", "严格设备重放传输被重置，需要重新建立会话"),
    "device_replay_timezone_unsupported": ("SYS-DEVICE-021", "严格设备重放时区配置不受支持"),
    "device_replay_account_binding_mismatch": ("SYS-DEVICE-022", "严格设备重放账号绑定不一致"),
    "device_replay_device_id_mismatch": ("SYS-DEVICE-023", "严格设备重放设备标识不一致"),
    "device_replay_device_cookie_unobserved": ("SYS-DEVICE-024", "严格设备重放未观察到设备 Cookie"),
    "device_replay_device_cookie_mismatch": ("SYS-DEVICE-025", "严格设备重放设备 Cookie 不一致"),
    "device_replay_device_cookie_missing": ("SYS-DEVICE-026", "严格设备重放缺少受信任域设备 Cookie"),
    "device_replay_sentinel_failed": ("SYS-DEVICE-027", "严格设备重放 Sentinel 设备校验失败"),
    "device_replay_vm_probe_unavailable": ("SYS-DEVICE-028", "严格设备重放 VM 探针不可用"),
    "device_replay_vm_probe_failed": ("SYS-DEVICE-029", "严格设备重放 VM 探针执行失败"),
    "device_replay_vm_probe_invalid_response": ("SYS-DEVICE-030", "严格设备重放 VM 探针响应无效"),
    "device_replay_probe_session_mismatch": ("SYS-DEVICE-031", "设备重放探针会话与注册快照不一致"),
    "device_replay_probe_transport_mismatch": ("SYS-DEVICE-032", "设备重放探针传输与严格会话不一致"),
    "device_replay_probe_emulation_mismatch": ("SYS-DEVICE-033", "设备重放探针模拟配置与严格会话不一致"),
    "device_replay_password_missing": ("SYS-DEVICE-034", "设备重放缺少待验证密码"),
    "device_replay_password_not_submitted": ("SYS-DEVICE-035", "设备重放未提交密码验证"),
    "device_replay_authenticated_session_missing": ("SYS-DEVICE-036", "设备重放认证后缺少可核验会话"),
    "registration_driver_missing": ("SYS-DEVICE-037", "账号缺少可核验的注册设备来源驱动"),
    "registration_driver_not_supported": ("SYS-DEVICE-038", "账号注册设备来源驱动不支持严格设备重放"),
}


_CAUSE_DETAILS: dict[str, tuple[str, str]] = {
    **{code: value for code, value in _BUTLER_RECIPIENT_CAUSES.items()
       if code not in _BUTLER_V2_SCOPED_CAUSES},
    **_OTP_PAGE_NETWORK_CAUSES,
    **_TEAM_CAUSE_DETAILS,
    **SALES_ERROR_DETAILS,
    "local_email_inventory_empty": ("MAIL-LOCAL-STOCK-001", "本地邮箱库存为空"),
    "email_resource_expired": ("MAIL-RESOURCE-001", "原邮箱已超过有效期，请保留原身份并检查邮箱资源"),
    "email_resource_expiry_invalid": ("MAIL-RESOURCE-002", "邮箱有效期格式无效，需要明确带时区的绝对时间"),
    "email_resource_read_failed": ("MAIL-RESOURCE-003", "原邮箱取码接口不可用，请检查其状态及有效期"),
    "email_resource_invalid": ("MAIL-RESOURCE-004", "邮箱失效：邮箱不存在或已撤销"),
    "email_cutover_target_invalid": ("MAIL-ROUTE-001", "Butler 迁移目标配置或回执无效"),
    "email_cutover_route_changed": ("MAIL-ROUTE-002", "收件路由已变化，请重新预览后重跑"),
    "icloud_result_conflict": ("MAIL-REPORT-001", "相同操作的 HME 上报结果发生冲突"),
    "icloud_identity_not_found": ("MAIL-REPORT-002", "Butler 未找到原完整 HME 身份"),
    "email_derivation_inventory_empty": ("MAIL-STOCK-001", "可领取子地址库存不足，请先生成补充"),
    "email_derivation_identity_conflict": ("MAIL-STOCK-002", "子地址领取身份与原业务归属不一致"),
    "email_derivation_source_unsupported": ("MAIL-STOCK-003", "邮箱来源不支持子地址库存"),
    "email_derivation_profile_unavailable": ("MAIL-STOCK-004", "子地址固定收件配置不可用"),
    "email_derivation_capacity_exhausted": ("MAIL-STOCK-005", "母邮箱子地址生成额度不足"),
    "email_derivation_request_conflict": ("MAIL-STOCK-006", "子地址生成请求身份与原参数不一致"),
    "email_derivation_source_disabled": ("MAIL-STOCK-007", "该邮箱来源未启用子地址库存领取"),
    "email_derivation_parent_unavailable": ("MAIL-STOCK-008", "子地址母邮箱当前不可用"),
    "email_derivation_address_invalid": ("MAIL-STOCK-009", "母邮箱地址格式无法生成子地址"),
    "email_derivation_address_collision": ("MAIL-STOCK-010", "子地址生成遇到重复地址，请重新生成"),
    "worker_interrupted": ("SYS-WORKER-001", "执行进程中断"),
    "access_token_missing": ("AUTH-AT-001", "账号缺少可用 AT"),
    "auth_page_unknown": ("AUTH-PAGE-001", "认证页面状态未识别"),
    "auth_page_response_headers_invalid": (
        "SYS-AUTH-PAGE-001", "认证页面响应头格式无法解析",
    ),
    "auth_route_rejected": ("OA-AUTH-000", "授权路由被拒绝"),
    "auth_cloudflare_challenge": ("OA-AUTH-CF-CHALLENGE", "认证请求被 Cloudflare 挑战阻断"),
    "browser_auth_navigation_failed": ("NET-AUTH-NAVIGATION", "浏览器认证导航失败"),
    "cf_proxy_new_ip_unverified": ("NET-ROXY-CF-001", "CF 换线后未取得新的出口 IP 证据"),
    "codex_consent_unverifiable": (
        "OA-CODEX-CONSENT-001", "Codex 授权确认页无法继续，需浏览器驱动",
    ),
    "codex_phone_verification_disabled": (
        "CFG-CODEX-PHONE-001", "Codex OAuth 需要手机号验证，但手机接码已关闭，已退出授权",
    ),
    "codex_workspace_missing": (
        "OA-CODEX-WORKSPACE-001", "本轮授权未找到目标工作区，可在确认成员关系后重跑",
    ),
    "codex_workspace_ambiguous": (
        "OA-CODEX-WORKSPACE-002", "Codex 授权目标工作区不唯一，未自动选择默认项",
    ),
    "codex_workspace_mismatch": (
        "OA-CODEX-WORKSPACE-003", "Codex 凭证所属工作区与目标不符，未覆盖已有本地凭证",
    ),
    "codex_workspace_unconfirmed": (
        "OA-CODEX-WORKSPACE-004", "Codex 凭证未提供可核验的目标工作区，授权结果待确认",
    ),
    "email_otp_failed": ("MAIL-OTP-001", "邮箱验证码验证未完成"),
    "email_otp_code_rejected": ("OA-OTP-CODE-001", "验证码被远端拒绝（wrong_email_otp_code）"),
    "email_otp_send_failed": ("MAIL-SEND-001", "验证码发送请求失败"),
    "email_otp_send_rejected": ("MAIL-SEND-002", "验证码发送请求被拒绝"),
    "email_otp_send_unconfirmed": ("MAIL-SEND-003", "验证码发送请求缺少有效发码回执"),
    "email_otp_send_no_response": ("MAIL-SEND-004", "验证码发送请求未收到响应"),
    "email_otp_send_unknown": ("MAIL-SEND-005", "验证码发送请求缺少响应记录"),
    "email_otp_no_mail": ("MAIL-OTP-005", "等待窗口内未取得符合条件的验证码"),
    "email_otp_mailbox_failed": ("MAIL-OTP-READ", "验证码邮箱读取失败"),
    "email_submit_unconfirmed": ("FLOW-EMAIL-001", "邮箱提交后未取得下一步页面或有效响应"),
    "email_transition_timeout": ("FLOW-EMAIL-002", "邮箱提交或认证跳转预算耗尽"),
    "email_entry_not_ready": ("FLOW-EMAIL-003", "邮箱输入框或邮箱入口尚未就绪"),
    "browser_stage_timeout": ("FLOW-STAGE-001", "浏览器阶段等待预算耗尽，具体原因证据不足"),
    "email_change_verify_prepare_failed": (
        "OA-EMAIL-VERIFY-001", "新邮箱验证请求在本地准备阶段失败",
    ),
    "extract_create_invalid_json": ("OA-EXTRACT-001", "提链创建响应无法解析"),
    "extract_create_missing_job_id": ("OA-EXTRACT-002", "提链创建响应缺少任务 ID"),
    "extract_create_http_unknown": ("OA-EXTRACT-HTTP", "提链创建请求返回 HTTP 错误"),
    "extract_create_transport_error": ("NET-EXTRACT-001", "提链创建网络请求中断"),
    "extract_provider_response_missing": ("LINK-RESPONSE-MISSING", "提链平台请求未收到响应"),
    "payment_provider_response_missing": ("PAYMENT-RESPONSE-MISSING", "支付平台请求未收到响应"),
    "extract_provider_failed": ("LINK-FAILED", "平台提链失败"),
    "extract_order_not_found": ("LINK-ORDER-404", "提链原单查询连续返回 HTTP 404"),
    "extract_order_polling_timeout": ("LINK-ORDER-TIMEOUT", "提链原单自动续查达到总时限"),
    "extract_order_query_failures": ("LINK-ORDER-QUERY", "提链原单连续查询失败达到上限"),
    "extract_order_no_progress": ("LINK-ORDER-PROGRESS", "提链原单长时间没有有效进展"),
    "extract_checkout_blocked": ("LINK-CHECKOUT-BLOCKED", "Checkout approval 被阻断，原因未记录"),
    "extract_nonzero_amount": ("LINK-PROMO-AMOUNT", "零元优惠校验失败：今日应付金额不是 0"),
    "extract_country_mismatch": ("LINK-COUNTRY-400", "OpenAI Checkout 账单国家与请求国家不一致（HTTP 400）"),
    "extract_upi_rejected": ("LINK-UPI-REJECTED", "UPI 支付确认被支付提供商拒绝"),
    "extract_checkout_token_revoked": ("LINK-CHECKOUT-TOKEN", "OpenAI Checkout OAuth Token 已撤销（HTTP 401）"),
    "extract_payment_blocked": ("LINK-PAYMENT-BLOCKED", "支付确认被拦截，原因未记录"),
    "extract_promotion_not_applied": ("LINK-PROMO-MISSING", "优惠未生效，具体原因未记录"),
    "extract_provider_task_failed": ("LINK-TASK-FAILED", "提链平台任务处理失败，具体原因未记录"),
    "extract_payment_submit_failed": ("LINK-PAYMENT-SUBMIT", "提链平台报告支付提交失败，具体原因未记录"),
    "extract_sentinel_failed": ("LINK-SENTINEL", "Sentinel 校验发生网络或上游异常，具体原因未记录"),
    "extract_connection_failed": ("NET-LINK-CONNECT", "提链平台报告网络连接失败"),
    "extract_provider_connection_error": ("NET-LINK-CLIENT-CONNECT", "提链平台请求连接失败"),
    "extract_provider_dns_error": ("NET-LINK-DNS", "提链平台请求域名解析失败"),
    "extract_provider_request_error": ("LINK-REQUEST-ERROR", "提链平台请求发生异常，具体原因见异常类型"),
    "extract_provider_response_error": ("LINK-RESPONSE-ERROR", "提链平台响应无效或读取异常"),
    "extract_payment_approval_blocked": ("LINK-PAYMENT-APPROVAL", "支付授权或审批被阻止，具体原因未记录"),
    "extract_checkout_unusual_activity": ("LINK-CHECKOUT-ACTIVITY", "Checkout HTTP 400：上游提示异常活动"),
    "extract_payment_method_failed": ("LINK-PAYMENT-METHOD", "支付方式设置流程失败，具体原因未记录"),
    "extract_checkout_risk_blocked": ("LINK-CHECKOUT-RISK", "平台报告上游结账被风控拦截"),
    "extract_cdk_invalid": ("LINK-CDK-INVALID", "提链平台报告 CDK 无效或不可用"),
    "extract_token_revoked": ("LINK-TOKEN-REVOKED", "提链平台报告 access_token 已失效（token_revoked）"),
    "extract_request_timeout": ("NET-LINK-TIMEOUT", "提链阶段请求超时，具体位置未记录"),
    "extract_tls_error": ("NET-LINK-TLS", "提链阶段 TLS 连接失败"),
    "extract_certificate_error": ("NET-LINK-CERT", "提链阶段 TLS 证书校验失败"),
    "extract_approval_query_failed": ("LINK-APPROVAL-QUERY", "Stripe 确认后的审批或结果查询失败"),
    "plan_country_queries_failed": ("OA-PLAN-COUNTRIES", "诊断记录不完整，缺少逐国套餐失败证据"),
    "mfa_code_missing": ("AUTH-MFA-001", "MFA 验证码不可用"),
    "mfa_factor_missing": ("AUTH-MFA-002", "MFA 验证方式不可用"),
    "mfa_issue_challenge_failed": ("AUTH-MFA-003", "MFA 挑战发起失败"),
    "mfa_issue_challenge_invalid_response": ("AUTH-MFA-004", "MFA 挑战响应无效"),
    "mfa_rejected": ("AUTH-MFA-005", "MFA 验证被拒绝"),
    "mfa_secret_invalid": ("AUTH-MFA-006", "本地 MFA 密钥格式无效"),
    "mfa_secret_missing": ("AUTH-MFA-007", "本地缺少 MFA 密钥"),
    "mfa_verify_failed": ("AUTH-MFA-008", "MFA 验证请求未完成"),
    "mfa_verify_invalid_response": ("AUTH-MFA-009", "MFA 验证响应无效"),
    "mfa_enrollment_page_error": ("AUTH-MFA-PAGE", "MFA 设置页显示明确错误"),
    "mfa_enrollment_unsupported": ("FLOW-MFA-STEP", "MFA 当前验证步骤暂不支持"),
    "mfa_otp_provider_not_cooperative": ("SYS-MFA-OTP", "MFA 收码适配器不支持页面协作检查"),
    "mfa_enrollment_step_changed": ("FLOW-MFA-CHANGED", "MFA 设置期间页面步骤已变化，未继续激活"),
    "mfa_activation_unconfirmed": ("AUTH-MFA-CONFIRM", "MFA 激活结果尚未通过同邮箱远端核验"),
    "mfa_network_error": ("NET-MFA-PAGE", "MFA 页面报告网络传输失败"),
    "totp_rejected": ("AUTH-MFA-TOTP-REJECTED", "Authenticator 验证码未通过验证"),
    "email_otp_invalid": ("MAIL-OTP-004", "邮箱验证码未通过验证"),
    "network_preflight_failed": ("NET-ROUTE-001", "认证线路预检失败"),
    "at_refresh_network_budget_exhausted": ("NET-AT-BUDGET-001", "AT 刷新网络恢复已达到总时限"),
    "oauth_callback_failed": ("AUTH-CALLBACK-001", "OAuth 回调未完成"),
    "oauth_callback_rejected": ("AUTH-CALLBACK-002", "OAuth 回调返回认证错误，未建立有效会话"),
    "password_missing": ("AUTH-PWD-001", "本地缺少账号密码"),
    "password_rejected": ("AUTH-PWD-002", "账号密码被拒绝"),
    "password_change_required": ("AUTH-PWD-RESET", "OpenAI 要求修改密码后重新登录"),
    "password_change_session_required": ("AUTH-PWD-RESET-001", "改密前需要有效登录态或先刷新 AT"),
    "password_reset_send_otp_failed": ("AUTH-PWD-RESET-002", "重置密码发码失败"),
    "password_reset_otp_rejected": ("AUTH-PWD-RESET-003", "重置密码验证码被拒绝"),
    "password_reset_otp_timeout": ("AUTH-PWD-RESET-004", "重置密码验证码超时"),
    "password_reset_rejected": ("AUTH-PWD-RESET-005", "重置密码请求被拒绝"),
    "password_reset_rate_limited": ("AUTH-PWD-RESET-006", "重置密码请求被限流"),
    "password_reset_unconfirmed": ("AUTH-PWD-RESET-007", "新密码已提交但重新登录未确认"),
    "password_reset_checkpoint_failed": ("AUTH-PWD-RESET-008", "密码检查点恢复或写入失败"),
    "password_reset_request_unknown": ("AUTH-PWD-RESET-009", "重置密码结果未知"),
    "password_reset_execution_fence_missing": ("AUTH-PWD-RESET-010", "改密缺少当前执行租约"),
    "password_reset_failed": ("AUTH-PWD-RESET-011", "协议改密执行失败"),
    "password_reset_request_failed": (
        "AUTH-PWD-RESET-012", "重置密码发码请求未完成，未收到远端响应",
    ),
    "sensitive_action_cooldown": ("AUTH-PWD-RESET-013", "重置密码请求处于冷却期，请等待后重试"),
    "password_reset_cooldown": ("AUTH-PWD-RESET-013", "重置密码请求处于冷却期，请等待后重试"),
    "password_page_error": ("AUTH-PWD-PAGE", "密码登录页返回明确错误"),
    "auth_operation_timeout": ("AUTH-PAGE-TIMEOUT", "认证页面操作超时"),
    "auth_context_missing": ("AUTH-PAGE-CONTEXT", "登录上下文缺失，需要重新发起登录"),
    "roxy_password_prepare_timeout": ("AUTH-PWD-PREPARE", "密码表单准备超时"),
    "password_rejected_email_fallback_failed": ("AUTH-PWD-003", "密码被拒且邮箱兜底未完成"),
    "password_result_unknown": ("AUTH-PWD-004", "密码提交后未取得有效响应或下一步页面"),
    "password_sentinel_failed": ("AUTH-PWD-005", "密码认证前置检查失败"),
    "password_verify_failed": ("AUTH-PWD-006", "密码验证请求未完成"),
    "password_verify_invalid_response": ("AUTH-PWD-007", "密码验证响应无效"),
    "passwordless_fallback_unavailable": ("AUTH-PWD-008", "邮箱免密兜底不可用"),
    "password_login_unavailable": ("AUTH-PWD-009", "邮箱已失效，服务端未提供可用的密码登录流程"),
    "email_verification_required": ("AUTH-PWD-010", "邮箱已失效，密码登录后仍需邮箱验证"),
    "password_entry_navigation_timeout": ("FLOW-PWD-005", "密码入口导航超时"),
    "password_entry_navigation_failed": ("FLOW-PWD-006", "密码入口导航失败"),
    "password_entry_not_offered": ("FLOW-PWD-007", "认证下一步未提供可识别入口"),
    "registration_password_entry_unavailable": ("FLOW-REG-PWD-001", "强制密码步骤未能进入创建或验证页面"),
    "registration_password_create_rejected": ("OA-REG-PWD-001", "远端拒绝了本轮强制密码创建请求"),
    "registration_password_unconfirmed": ("AUTH-REG-PWD-001", "注册认证已完成，强制密码步骤缺少有效回执"),
    "registration_completion_dispatch_failed": ("FLOW-REG-COMPLETE-001", "注册认证已完成，自动补密码任务未能入队"),
    "registration_completion_incomplete": ("FLOW-REG-COMPLETE-002", "注册认证已完成，自动补密码尚未完成"),
    "registration_auth_state_unrecognized": ("FLOW-REG-AUTH-001", "注册认证返回未支持的页面状态"),
    "registration_session_invalid_response": ("AUTH-REG-SESSION-001", "注册认证未返回可核验的完整会话"),
    "registration_profile_submission_unresolved": ("FLOW-REG-PROFILE-001", "上次资料提交结果待确认，不能重复创建账号"),
    "registration_identity_verification_required": ("AUTH-REG-IDENTITY-001", "OpenAI 要求继续身份验证，尚未取得登录会话"),
    "password_setup_result_unconfirmed": ("AUTH-PWD-SETUP-001", "密码已提交，尚未取得明确设置成功证据"),
    "password_setup_already_set": ("AUTH-PWD-SETUP-002", "远端账号已有密码，添加密码请求被拒绝"),
    "password_setup_execution_fence_missing": ("FLOW-PWD-SETUP-001", "补密码缺少当前执行租约"),
    "password_setup_unconfirmed": ("AUTH-PWD-SETUP-003", "添加密码请求缺少有效回执"),
    "password_setup_session_missing": ("AUTH-PWD-SETUP-004", "补密码登录未取得有效会话"),
    "password_setup_auth_failed": ("AUTH-PWD-SETUP-005", "补密码登录认证未完成"),
    "password_setup_runtime_failed": ("SYS-PWD-SETUP-001", "补密码执行异常，候选与已有密码已保留"),
    "password_setup_input_invalid": ("FLOW-PWD-SETUP-002", "补密码输入不完整或格式无效"),
    "password_setup_csrf_missing": ("FLOW-PWD-SETUP-003", "补密码认证页面缺少 CSRF 状态"),
    "password_setup_network_failed": ("NET-PWD-SETUP-001", "补密码请求发生网络错误"),
    "account_action_route_exhausted": ("NET-ACCOUNT-ROUTE-001", "账号操作换线次数已用完"),
    "account_action_request_unknown": ("AUTH-ACCOUNT-UNKNOWN-001", "账号请求结果待确认，已停止重复提交"),
    "account_action_route_unavailable": ("NET-ACCOUNT-ROUTE-002", "账号操作未取得可用的新线路"),
    "account_action_rate_limited": ("OA-ACCOUNT-RATE-001", "账号操作受到远端限流，已停止继续提交"),
    "account_action_http_rejected": ("OA-ACCOUNT-HTTP-001", "账号请求被远端拒绝，已停止重复提交"),
    "password_setup_sentinel_failed": ("NET-PWD-SETUP-002", "补密码前置安全检查未完成"),
    "password_setup_http_rejected": ("OA-PWD-SETUP-001", "远端拒绝了补密码请求"),
    "password_setup_security_check": ("OA-PWD-SETUP-002", "补密码请求未通过远端安全校验"),
    "password_setup_rate_limited": ("OA-PWD-SETUP-003", "补密码请求受到远端限流"),
    "password_setup_session_expired": ("AUTH-PWD-SETUP-006", "补密码登录会话已失效"),
    "password_setup_session_cooling_down": ("AUTH-PWD-SETUP-007", "补密码会话尚在等待期"),
    "password_setup_mfa_secret_missing": ("AUTH-PWD-SETUP-008", "补密码需要额外 MFA 验证"),
    "password_setup_page_unexpected": ("FLOW-PWD-SETUP-004", "补密码未进入预期认证页面"),
    "password_setup_redirect_invalid": ("FLOW-PWD-SETUP-005", "补密码跳转缺少有效目标"),
    "password_setup_redirect_limit": ("FLOW-PWD-SETUP-006", "补密码跳转次数超出限制"),
    "password_setup_untrusted_redirect": ("FLOW-PWD-SETUP-007", "补密码返回不受信任的跳转目标"),
    "password_setup_otp_invalid": ("MAIL-PWD-SETUP-001", "补密码邮箱验证码格式无效"),
    "password_setup_otp_rejected": ("MAIL-PWD-SETUP-002", "补密码邮箱验证码被远端拒绝"),
    "password_setup_otp_unavailable": ("MAIL-PWD-SETUP-003", "补密码未取得本轮邮箱验证码"),
    "password_setup_request_unknown": ("AUTH-PWD-SETUP-009", "添加密码请求已发出，未取得有效远端响应"),
    "password_setup_response_invalid": ("AUTH-PWD-SETUP-010", "补密码接口响应格式无法确认"),
    "password_setup_mfa_rejected": ("AUTH-PWD-SETUP-MFA-001", "补密码 2FA 验证未通过"),
    "password_setup_mfa_factor_missing": ("AUTH-PWD-SETUP-MFA-002", "补密码重新验证缺少有效的 2FA 挑战"),
    "password_setup_mfa_secret_invalid": ("CFG-PWD-SETUP-MFA-001", "补密码使用的 2FA 密钥格式无效"),
    "password_setup_otp_send_unconfirmed": ("MAIL-PWD-SETUP-004", "补密码验证码发送未取得有效的发码回执"),
    "password_setup_otp_context_invalid": ("AUTH-PWD-SETUP-OTP-001", "补密码邮箱验证上下文缺失或与目标账号不一致"),
    "password_setup_otp_context_changed": ("AUTH-PWD-SETUP-OTP-002", "补密码邮箱验证会话已变化，当前发码步骤未执行"),
    "password_setup_previous_result_unknown": ("AUTH-PWD-SETUP-011", "原密码已验证，上次密码提交缺少有效回执"),
    "password_setup_password_reset_required": ("AUTH-PWD-SETUP-RESET", "远端要求重置密码，原密码当前无法用于登录"),
    "password_setup_password_rejected": ("AUTH-PWD-SETUP-012", "补密码登录时原密码被拒绝"),
    "password_setup_email_otp_failed": ("MAIL-PWD-SETUP-005", "补密码登录邮箱验证码验证未完成"),
    "password_setup_oauth_callback_failed": ("AUTH-PWD-SETUP-CALLBACK", "补密码登录回调未完成，尚未取得新会话"),
    "password_setup_access_token_missing": ("AUTH-PWD-SETUP-013", "补密码登录未取得有效 Token"),
    "password_setup_protocol_network_error": ("NET-PWD-SETUP-003", "补密码登录网络请求未完成"),
    "profile_session_read_failed": ("FLOW-PROFILE-001", "资料提交后的会话读取未完成"),
    "profile_session_unconfirmed": ("FLOW-PROFILE-002", "资料提交后未取得有效登录会话"),
    "profile_auth_error": ("FLOW-PROFILE-003", "资料阶段进入认证错误页"),
    "account_create_invalid_state": ("OA-REG-SESSION-001", "资料提交时认证会话已失效"),
    "post_register_failure": ("OA-REG-POST-001", "注册请求之后流程失败（细项未记录）"),
    "protocol_network_error": ("NET-AUTH-001", "协议认证网络请求失败"),
    "protocol_v2_unknown_error": ("AUTH-PROTOCOL-001", "协议认证异常（细项未记录）"),
    "protocol_v3_unknown_error": ("AUTH-PROTOCOL-003", "协议 v3 认证异常，诊断记录缺少错误细项"),
    "protocol_rust_unknown_error": ("AUTH-PROTOCOL-004", "Rust 刷新内核认证异常，诊断记录缺少错误细项"),
    "identity_mismatch": ("AUTH-IDENTITY-001", "认证返回的账号身份与目标账号不一致"),
    "identity_unconfirmed": ("AUTH-IDENTITY-002", "认证响应缺少可核验的账号身份"),
    "account_reference_mismatch": ("AUTH-IDENTITY-003", "本地账号与刷新目标邮箱不一致"),
    "session_identity_mismatch": ("AUTH-IDENTITY-004", "认证后的 Session 身份与目标账号不一致"),
    "access_token_expired": ("AUTH-SESSION-003", "认证返回的 AT 已过期，刷新失败"),
    "auth_context_ambiguous": ("AUTH-PAGE-AMBIGUOUS", "认证 Cookie 上下文存在冲突，无法确认当前挑战"),
    "workspace_ambiguous": ("AUTH-WORKSPACE-001", "存在多个工作区，无法确认目标工作区"),
    "workspace_missing": ("AUTH-WORKSPACE-002", "认证响应缺少可用工作区"),
    "account_profile_required": ("AUTH-PROFILE-001", "账号资料尚未完成，请从原注册任务继续"),
    "untrusted_auth_url": ("AUTH-URL-001", "认证响应指向非受信任的地址"),
    "auth_challenge_loop": ("AUTH-CHALLENGE-001", "认证挑战重复或超出本次处理次数"),
    "cached_session_network_failed": ("NET-SESSION-001", "复用登录会话时网络请求失败"),
    "cached_session_http_failed": ("NET-SESSION-002", "复用登录会话时服务端拒绝或暂不可用"),
    "cached_session_invalid_response": ("AUTH-SESSION-001", "复用登录会话时返回格式无效"),
    "auth_redirect_invalid": ("AUTH-URL-002", "认证跳转缺少有效目标地址"),
    "auth_redirect_limit": ("AUTH-URL-003", "认证跳转超出本次处理次数"),
    "auth_navigation_failed": ("NET-AUTH-002", "认证页面请求未完成"),
    "session_fetch_failed": ("NET-SESSION-003", "认证后读取登录会话失败"),
    "session_invalid_response": ("AUTH-SESSION-002", "认证后的登录会话响应无效"),
    "email_otp_validate_failed": ("AUTH-OTP-VALIDATE-001", "邮箱验证码验证请求未完成"),
    "email_otp_validate_invalid_response": ("AUTH-OTP-VALIDATE-002", "邮箱验证码验证响应无效"),
    "workspace_select_failed": ("AUTH-WORKSPACE-003", "工作区选择请求未完成"),
    "workspace_select_invalid_response": ("AUTH-WORKSPACE-004", "工作区选择响应无效"),
    "refresh_driver_exception": ("SYS-REFRESH-001", "AT 刷新执行异常"),
    "roxy_not_configured": ("ROXY-REFRESH-000", "Roxy 连接配置不完整"),
    "roxy_profile_open_failed": ("ROXY-REFRESH-001", "Roxy 环境创建或启动失败"),
    "roxy_driver_attach_failed": ("ROXY-REFRESH-002", "连接 Roxy 浏览器调试端口失败"),
    "roxy_navigation_failed": ("ROXY-REFRESH-003", "Roxy 登录页面加载失败"),
    "roxy_login_failed": ("ROXY-REFRESH-004", "Roxy 登录未完成"),
    **{code: detail[:2] for code, detail in ROXY_LOGIN_CAUSES.items()},
    "roxy_session_fetch_failed": ("ROXY-REFRESH-005", "Roxy 登录后读取会话失败"),
    "roxy_authenticated_callback_failed": ("ROXY-REFRESH-006", "Roxy 登录成功后的账号处理失败"),
    "roxy_proxy_tunnel_failed": ("NET-ROXY-001", "Roxy 代理隧道连接失败"),
    "refresh_result_invalid": ("SYS-REFRESH-RESULT", "AT 刷新驱动返回结果无效"),
    "refresh_cancelled": ("USR-REFRESH-001", "AT 刷新已取消"),
    "refresh_local_commit_failed": ("SYS-REFRESH-WRITEBACK", "AT 刷新本地写回或读回未完成"),
    "account_setup_local_commit_failed": ("SYS-SETUP-WRITEBACK", "账号配置本地写回或读回未完成"),
    "account_setup_step_not_executed": ("FLOW-SETUP-001", "请求的账号配置步骤尚未执行"),
    "account_setup_step_not_completed": ("FLOW-SETUP-002", "请求的账号配置步骤尚未完成"),
    "password_setup_unsupported": ("AUTH-PWD-SETUP-014", "本轮未能添加账号密码，可保留原任务重跑"),
    "password_setup_page_not_ready": ("FLOW-PWD-SETUP-008", "本轮密码设置页面尚未就绪"),
    "twofa_setup_failed": ("AUTH-MFA-SETUP-001", "本轮 Authenticator 2FA 设置未完成"),
    "remote_response_missing": ("REQ-RESPONSE-001", "远端响应缺失"),
    "registration_checkpoint_failed": ("OA-REG-CHECKPOINT-001", "注册检查点本地写入失败"),
    "registration_route_close_failed": ("FLOW-REG-ROUTE-CLOSE", "旧连接关闭失败，线路切换未完成"),
    "user_register_continue_url_missing": ("OA-REG-RESPONSE-001", "账号创建响应缺少后续验证地址"),
    "user_register_result_unknown": ("OA-REG-REQUEST-001", "账号创建请求缺少有效响应和失败细项"),
    "account_create_user_already_exists": ("OA-REG-EXISTS-001", "远端提示账号已存在，本次未取得完整登录会话"),
    "protocol_preauth_transport_failed": ("NET-REG-PREAUTH", "协议认证前置请求发生传输错误"),
    "protocol_post_otp_transport_failed": ("NET-REG-OTP", "已取得邮箱验证码，后续认证请求发生传输错误"),
    "protocol_auth_transport_failed": ("NET-REG-AUTH", "协议认证请求发生传输错误"),
    "protocol_unmapped_request_transport_failed": ("NET-REG-UNMAPPED", "未映射的认证请求发生传输错误"),
    "protocol_auth_rejected_before_password": ("OA-REG-AUTH-PWD", "认证请求在取得密码验证回执前被拒绝"),
    "protocol_auth_http_failed": ("OA-REG-AUTH-HTTP", "协议认证请求返回 HTTP 错误"),
    "protocol_session_incomplete": ("FLOW-REG-SESSION", "注册资料已确认，后续登录态尚未取得"),
    "protocol_failure_evidence_missing": ("FLOW-REG-EVIDENCE", "协议失败未保留足够请求证据，无法确认具体原因"),
    "local_config_schema_mismatch": ("SYS-CONFIG-SCHEMA", "配置 schema 不匹配，请重启后重跑"),
    "sentinel_rs_binary_unavailable": ("SYS-KERNEL-001", "Rust 内核不可用，请检查二进制与执行权限"),
    "sentinel_rs_remote_account_exists": ("SYS-KERNEL-005", "远端已存在该邮箱账号，不能重复注册"),
    "sentinel_rs_twofa_failed": ("SYS-KERNEL-006", "Rust 内核 2FA 设置失败，账号已保留"),
    "sentinel_rs_result_invalid": ("SYS-KERNEL-002", "Rust 内核退出但未写回可核验的账号结果"),
    "sentinel_rs_otp_timeout": ("SYS-KERNEL-003", "Rust 内核在等待窗口内未收到邮箱验证码"),
    "sentinel_rs_registration_failed": ("SYS-KERNEL-004", "Rust 内核注册进程失败，详见内核诊断"),
    "sentinel_rs_email_source_unsupported": ("SYS-KERNEL-007", "Rust 内核不支持当前邮箱来源"),
    **_DEVICE_REPLAY_CAUSE_DETAILS,
    "refresh_confirmation_missing": ("SYS-BULK-AT-RECEIPT", "AT 刷新成功记录缺少本轮认证或写回凭据"),
    "plan_result_confirmation_missing": ("SYS-BULK-PLAN-RESULT", "套餐查询成功记录缺少完整查询结果"),
    "setup_confirmation_missing": ("SYS-BULK-SETUP-RECEIPT", "配置任务成功记录缺少设置回执"),
    "codex_credential_confirmation_missing": ("SYS-BULK-CODEX-CREDENTIAL", "Codex 授权成功记录缺少有效凭据"),
    "completion_confirmation_missing": ("SYS-BULK-COMPLETION-RESULT", "账号补全成功记录缺少必需步骤结果"),
    "adapter_status_unmapped": ("SYS-BULK-ADAPTER-STATUS", "任务适配器返回未登记状态"),
    "adapter_operation_unmapped": ("SYS-BULK-ADAPTER-OPERATION", "批量任务操作类型未登记"),
    "diagnostic_cause_unresolved": ("SYS-BULK-DIAGNOSTICS", "失败记录未保存错误原因"),
}

# 旧记录的正文匹配优先选择最长原因码。同长度仍按原因表的顺序处理。
# 前瞻允许后续位置继续匹配，整词边界仍由同一组 Unicode 规则判定。
_LEGACY_TEXT_CAUSE_ORDER = {
    code: index for index, code in enumerate(sorted(_CAUSE_DETAILS, key=len, reverse=True))
    if code not in {"auth_cloudflare_challenge", "email_otp_code_rejected", "auth_route_rejected"}
    and code not in _TEAM_CAUSE_DETAILS
}
_LEGACY_TEXT_CAUSE_PATTERN = re.compile(
    r"(?<!\w)(?=(" + "|".join(re.escape(code) for code in _LEGACY_TEXT_CAUSE_ORDER) + r")(?!\w))"
)


# 注册驱动可以写入 Run 的固定原因码；拒绝从异常正文推断或透传任意字符串。
REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES = frozenset({
    "account_create_invalid_state",
    "account_create_user_already_exists",
    "user_register_result_unknown",
    "registration_checkpoint_failed",
    "registration_route_close_failed",
    "user_register_continue_url_missing",
    "email_otp_send_rejected",
    "email_otp_send_failed",
    "email_otp_send_unconfirmed",
    "email_otp_send_no_response",
    "email_otp_send_unknown",
    "email_otp_no_mail",
    "email_otp_mailbox_failed",
    "email_resource_expired",
    "email_resource_expiry_invalid",
    "email_resource_read_failed",
    "email_resource_invalid",
    "password_entry_navigation_failed",
    "password_entry_navigation_timeout",
    "password_entry_not_offered",
    "registration_password_entry_unavailable",
    "registration_password_create_rejected",
    "registration_password_unconfirmed",
    "registration_auth_state_unrecognized",
    "registration_session_invalid_response",
    "registration_profile_submission_unresolved",
    "registration_identity_verification_required",
    "identity_mismatch",
    *_BUTLER_RECIPIENT_CAUSES,
    *_OTP_PAGE_NETWORK_CAUSES,
    "post_register_failure",
    "protocol_preauth_transport_failed",
    "protocol_post_otp_transport_failed",
    "protocol_auth_transport_failed",
    "protocol_unmapped_request_transport_failed",
    "protocol_auth_rejected_before_password",
    "protocol_auth_http_failed",
    "protocol_session_incomplete",
    "protocol_failure_evidence_missing",
})


_REGISTRATION_DIAGNOSTIC_OPERATIONS = frozenset({
    "preauth", "email_submit", "password_submit", "otp_send", "otp_validate", "profile_submit",
    "callback", "session", "auth_session", "mailbox_wait", "other",
})
_REGISTRATION_DIAGNOSTIC_STAGES = frozenset({
    "browser", "submit_email", "auth_redirect", "password", "login_password", "email_otp", "profile", "token",
})
_REGISTRATION_DIAGNOSTIC_FAILURE_KINDS = frozenset({
    "transport_error", "http_error", "invalid_response", "missing_session", "no_mail", "mailbox_error", "unknown",
})
_REGISTRATION_REQUEST_METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "OTHER"})
_REGISTRATION_REQUEST_HOST_CLASSES = frozenset({"auth", "chatgpt", "sentinel", "other", "invalid"})
_REGISTRATION_REQUEST_PATH_CLASSES = frozenset({
    "preauth", "email_submit", "password_create", "password_verify", "otp_send", "otp_validate",
    "profile_submit", "callback", "session", "auth_session", "twofa_enroll", "twofa_activate",
    "unmapped", "invalid",
})
_REGISTRATION_EXCEPTION_TYPES = frozenset({
    "Exception", "RuntimeError", "ValueError", "TypeError", "KeyError", "AttributeError", "JSONDecodeError",
    "TimeoutError", "Timeout", "ReadTimeout", "ConnectTimeout", "RequestTimeout", "TimeoutException",
    "ConnectionError", "ConnectionResetError", "ConnectionAbortedError", "BrokenPipeError", "OSError",
    "SSLError", "SSLCertVerificationError", "CertificateError", "TlsError", "ProxyConnectionError", "ProxyError",
    "HTTPError", "HTTPStatusError", "RequestException", "RequestError", "TransportError", "ProtocolError",
    "ConnectError", "ReadError", "WriteError", "ConnectTimeoutError", "ReadTimeoutError", "ProtocolOssRequestUnknown",
    "EmailButlerClientError", "GenericApiMailError",
})


def safe_registration_diagnostics(value: object) -> dict[str, Any]:
    """只保留固定请求与进度事实，不信任异常正文或任意属性字符串。"""
    if not isinstance(value, dict):
        return {}
    result: dict[str, Any] = {}
    for key, allowed in (
        ("operation", _REGISTRATION_DIAGNOSTIC_OPERATIONS),
        ("failure_kind", _REGISTRATION_DIAGNOSTIC_FAILURE_KINDS),
        ("failure_stage", _REGISTRATION_DIAGNOSTIC_STAGES),
        ("last_confirmed_stage", _REGISTRATION_DIAGNOSTIC_STAGES | {""}),
        ("request_method", _REGISTRATION_REQUEST_METHODS),
        ("request_host_class", _REGISTRATION_REQUEST_HOST_CLASSES),
        ("request_path_class", _REGISTRATION_REQUEST_PATH_CLASSES),
    ):
        item = value.get(key)
        if isinstance(item, str) and item in allowed:
            result[key] = item
    status = value.get("http_status")
    if type(status) is int and 100 <= status <= 599:
        result["http_status"] = status
    if isinstance(value.get("auth_error"), dict):
        from core.network.response_diagnostics import safe_auth_error

        auth_error = safe_auth_error(value["auth_error"])
        if auth_error:
            result["auth_error"] = auth_error
    for key in ("otp_received", "profile_confirmed"):
        if type(value.get(key)) is bool:
            result[key] = value[key]
    mailbox_code = value.get("mailbox_error_code")
    if isinstance(mailbox_code, str) and mailbox_code in (_BUTLER_RECIPIENT_CAUSES.keys() | {
        "inbound_request_failed", "invalid_key", "email_otp_no_mail", "email_resource_read_failed",
        "email_resource_expired", "email_resource_expiry_invalid", "email_resource_invalid",
    }):
        result["mailbox_error_code"] = mailbox_code
    exception_type = value.get("exception_type")
    if isinstance(exception_type, str):
        result["exception_type"] = exception_type if exception_type in _REGISTRATION_EXCEPTION_TYPES else "Exception"
    chain = value.get("exception_chain")
    if isinstance(chain, (list, tuple)):
        result["exception_chain"] = [
            item if isinstance(item, str) and item in _REGISTRATION_EXCEPTION_TYPES else "Exception"
            for item in chain[:8]
        ]
    return result


def registration_diagnostic_cause_code(value: object) -> str:
    """同一次失败请求的受控证据决定原因，较早响应不参与推断。"""
    diagnostics = safe_registration_diagnostics(value)
    if not diagnostics:
        return ""
    operation = diagnostics.get("operation")
    kind = diagnostics.get("failure_kind")
    status = diagnostics.get("http_status")
    if operation == "mailbox_wait" and diagnostics.get("otp_received") is False:
        if kind == "no_mail" and status in {None, 408}:
            return "email_otp_no_mail"
        if kind in {"no_mail", "mailbox_error"}:
            mailbox_code = diagnostics.get("mailbox_error_code")
            if mailbox_code in _BUTLER_RECIPIENT_CAUSES and mailbox_code != "inbound_code_timeout":
                return mailbox_code
            if mailbox_code in {"email_resource_read_failed", "email_resource_expired", "email_resource_expiry_invalid",
                                "email_resource_invalid"}:
                return mailbox_code
            return "email_otp_mailbox_failed"
    if kind == "http_error" and operation == "profile_submit":
        code = diagnostics.get("auth_error", {}).get("code")
        if status == 409 and code == "invalid_state":
            return "account_create_invalid_state"
        if status == 400 and code == "user_already_exists":
            return "account_create_user_already_exists"
    if (kind == "transport_error" and operation == "other"
            and diagnostics.get("request_host_class") in {"auth", "chatgpt", "sentinel"}
            and diagnostics.get("request_path_class") == "unmapped"):
        return "protocol_unmapped_request_transport_failed"
    if kind == "transport_error" and operation not in {None, "other"}:
        if diagnostics.get("otp_received") is True:
            return "protocol_post_otp_transport_failed"
        if operation == "preauth":
            return "protocol_preauth_transport_failed"
        return "protocol_auth_transport_failed"
    if kind == "http_error" and isinstance(status, int) and 400 <= status <= 599:
        if (status < 500 and operation in {"email_submit", "password_submit", "auth_session"}
                and diagnostics.get("last_confirmed_stage") in {"", "browser", "submit_email", "auth_redirect"}
                and diagnostics.get("failure_stage") in {"submit_email", "auth_redirect", "password", "login_password"}):
            return "protocol_auth_rejected_before_password"
        return "protocol_auth_http_failed"
    if diagnostics.get("profile_confirmed") is True:
        return "protocol_session_incomplete"
    return "protocol_failure_evidence_missing"


_AT_CALLBACK_CAUSE_CODES = frozenset({
    "oauth_callback_failed", "oauth_callback_rejected", "session_fetch_failed", "session_invalid_response",
    "access_token_missing", "session_identity_mismatch", "access_token_expired",
    "auth_redirect_invalid", "auth_redirect_limit",
})


def _at_callback_diagnostic_cause(
    diagnostics: dict[str, Any], *, operation: str, failure_kind: str, code: str,
) -> dict[str, str] | None:
    """回调与 Session 读取分别显示根因，不从网络异常推断凭据或账号状态。"""
    label, network_prefix, http_prefix = {
        "oauth_callback": ("OAuth 回调", "NET-CALLBACK", "OA-CALLBACK"),
        "session_fetch": ("认证后的 Session 读取", "NET-SESSION-READ", "OA-SESSION"),
        "team_auth": ("Team 认证会话核验", "NET-TEAM-AUTH", "OA-TEAM-AUTH"),
    }[operation]
    if operation == "oauth_callback" and (failure_kind == "rejected" or code == "oauth_callback_rejected"):
        display, message = _CAUSE_DETAILS["oauth_callback_rejected"]
        auth_error = diagnostics.get("auth_error")
        auth_code = auth_error.get("code") if isinstance(auth_error, dict) else None
        if isinstance(auth_code, str) and auth_code in {
            "OAuthCallback", "OAuthSignin", "Configuration", "AccessDenied", "invalid_state", "invalid_grant",
        }:
            message += f"（回调错误码：{auth_code}）"
        return {"cause_code": "oauth_callback_rejected", "cause_display_code": display, "cause_summary": message}
    semantic_code = {
        "invalid_response": "session_invalid_response" if operation == "session_fetch" else "auth_redirect_invalid",
        "missing_token": "access_token_missing",
        "identity_mismatch": "session_identity_mismatch",
        "token_expired": "access_token_expired",
        "redirect_invalid": "auth_redirect_invalid",
        "redirect_limit": "auth_redirect_limit",
    }.get(failure_kind)
    if semantic_code is None and code in _AT_CALLBACK_CAUSE_CODES - {"oauth_callback_failed", "session_fetch_failed"}:
        semantic_code = code
    if semantic_code:
        display, message = _CAUSE_DETAILS[semantic_code]
        if semantic_code == "access_token_missing":
            message = "认证后的 Session 响应缺少 AT，登录态尚未建立"
        return {"cause_code": semantic_code, "cause_display_code": display, "cause_summary": message}

    curl_code = diagnostics.get("curl_error_code")
    curl_code = curl_code if isinstance(curl_code, int) and not isinstance(curl_code, bool) else None
    transport = {
        5: ("proxy_dns", "005", "代理域名解析失败"),
        6: ("dns", "006", "目标域名解析失败"),
        7: ("connect", "007", "连接建立失败"),
        18: ("partial_response", "018", "响应传输截断"),
        28: ("timeout", "001", "请求超时"),
        35: ("tls", "002", " TLS 握手失败"),
        52: ("empty_response", "052", "连接关闭且未收到有效响应"),
        55: ("send", "055", "请求发送中断"),
        56: ("connection", "003", "连接中断"),
        60: ("certificate", "004", " TLS 证书校验失败"),
        97: ("proxy", "097", "代理隧道连接失败"),
    }.get(curl_code)
    if transport is None:
        exception_type = str(diagnostics.get("exception_type") or "").strip()
        transport = {
            "Timeout": ("timeout", "001", "请求超时"),
            "ReadTimeout": ("timeout", "001", "请求超时"),
            "ConnectTimeout": ("timeout", "001", "请求超时"),
            "TimeoutError": ("timeout", "001", "请求超时"),
            "SSLCertVerificationError": ("certificate", "004", " TLS 证书校验失败"),
            "SSLError": ("tls", "002", " TLS 握手失败"),
            "ProxyError": ("proxy", "097", "代理隧道连接失败"),
            "ConnectionError": ("connection", "003", "连接中断"),
            "ConnectionResetError": ("connection", "003", "连接中断"),
            "ConnectionAbortedError": ("connection", "003", "连接中断"),
            "IncompleteRead": ("partial_response", "018", "响应传输截断"),
            "ChunkedEncodingError": ("partial_response", "018", "响应传输截断"),
        }.get(exception_type)
    if transport:
        suffix, display, message = transport
        return {"cause_code": f"{operation}_transport_{suffix}",
                "cause_display_code": f"{network_prefix}-{display}", "cause_summary": label + message}
    status = diagnostics.get("http_status")
    if isinstance(status, int) and not isinstance(status, bool) and 400 <= status <= 599:
        return {"cause_code": f"{operation}_http_error", "cause_display_code": f"{http_prefix}-{status}",
                "cause_summary": f"{label}请求返回 HTTP {status}"}
    if failure_kind == "transport_error":
        return {"cause_code": f"{operation}_transport_error", "cause_display_code": f"{network_prefix}-000",
                "cause_summary": f"{label}网络请求失败"}
    return None


def _email_otp_diagnostic_cause(diagnostics: dict[str, Any], *, code: str) -> dict[str, str] | None:
    """按同一次取码、发码或提交请求的证据展示细因，保留驱动原始错误码。"""
    if code not in {"email_otp_failed", "email_otp_send_failed", "email_otp_validate_failed", "protocol_network_error"}:
        return None
    operation = str(diagnostics.get("cause_operation") or diagnostics.get("operation") or "").strip()
    failure_kind = str(diagnostics.get("cause_failure_kind") or diagnostics.get("failure_kind") or "").strip()
    request = {
        "email_otp": ("验证码收件服务请求", "NET-MAILBOX", "MAIL-OTP-HTTP"),
        "email_otp_send": ("OpenAI 验证码发送请求", "NET-OTP-SEND", "OA-OTP-SEND"),
        "email_otp_validate": ("OpenAI 验证码提交请求", "NET-OTP-VALIDATE", "OA-OTP-VALIDATE"),
    }.get(operation)
    if request is None:
        return None

    def cause(display_code: str, message: str) -> dict[str, str]:
        return {"cause_code": code, "cause_display_code": display_code, "cause_summary": message}

    if operation == "email_otp":
        mailbox_code = diagnostics.get("mailbox_error_code")
        if isinstance(mailbox_code, str):
            if mailbox_code == "email_resource_invalid":
                return cause(*_CAUSE_DETAILS[mailbox_code])
            if mailbox_code in _BUTLER_RECIPIENT_CAUSES and mailbox_code != "inbound_code_timeout":
                return cause(*_BUTLER_RECIPIENT_CAUSES[mailbox_code])
            if re.fullmatch(r"butler_http_[45][0-9]{2}", mailbox_code):
                status = int(mailbox_code.rsplit("_", 1)[1])
                return cause(f"MAIL-OTP-HTTP-{status}", f"验证码收件服务请求返回 HTTP {status}")
            mailbox_detail = {
                "invalid_key": ("MAIL-BUTLER-AUTH-001", "Email Butler API Key 校验失败"),
                "service_not_authorized": ("MAIL-BUTLER-AUTH-002", "Email Butler 客户端无权使用 OpenAI 服务"),
                "inbound_storage_error": ("MAIL-BUTLER-STORAGE-001", "Email Butler 入站存储查询失败"),
                "inbound_request_failed": ("MAIL-BUTLER-REQUEST-001", "Email Butler 入站取码请求失败"),
            }.get(mailbox_code)
            if mailbox_detail:
                return cause(*mailbox_detail)
        if mailbox_code == "inbound_code_timeout" or failure_kind == "no_mail":
            status = diagnostics.get("http_status")
            if status is None or (type(status) is int and status == 408):
                return cause("MAIL-OTP-002", "未收到新的验证码邮件")
            return cause(*_CAUSE_DETAILS["email_otp_mailbox_failed"])
        if failure_kind == "mailbox_error":
            return cause(*_CAUSE_DETAILS["email_otp_mailbox_failed"])

    if operation == "email_otp_send":
        send_code = {"rejected": "email_otp_send_rejected", "unconfirmed": "email_otp_send_unconfirmed"}.get(failure_kind)
        if send_code:
            return cause(*_CAUSE_DETAILS[send_code])
    if failure_kind == "http_error":
        status = diagnostics.get("http_status")
        if type(status) is int and 400 <= status <= 599:
            return cause(f"{request[2]}-{status}", f"{request[0]}返回 HTTP {status}")

    # 旧记录中的网络类名不能证明异常发生在哪个请求，只在明确传输失败时采用。
    if failure_kind != "transport_error":
        return None
    curl_code = diagnostics.get("curl_error_code")
    curl_code = curl_code if type(curl_code) is int else None
    transport = {
        5: ("005", "代理域名解析失败"),
        6: ("006", "目标域名解析失败"),
        7: ("007", "连接建立失败"),
        18: ("018", "响应传输截断"),
        28: ("001", "超时"),
        35: ("002", " TLS 握手失败"),
        52: ("052", "连接关闭且未收到有效响应"),
        55: ("055", "发送中断"),
        56: ("003", "连接中断"),
        60: ("004", " TLS 证书校验失败"),
        97: ("097", "代理隧道连接失败"),
    }.get(curl_code)
    if transport is None:
        exception_type = diagnostics.get("transport_exception_type") or diagnostics.get("exception_type")
        transport = {
            "Timeout": ("001", "超时"), "ReadTimeout": ("001", "超时"),
            "ConnectTimeout": ("001", "超时"), "TimeoutError": ("001", "超时"),
            "SSLCertVerificationError": ("004", " TLS 证书校验失败"),
            "SSLError": ("002", " TLS 握手失败"), "TlsError": ("002", " TLS 握手失败"),
            "ProxyError": ("097", "代理隧道连接失败"),
            "ProxyConnectionError": ("097", "代理隧道连接失败"), "ConnectionRefusedError": ("007", "连接建立失败"),
            "ConnectionError": ("003", "连接中断"), "ConnectionResetError": ("003", "连接中断"),
            "ConnectionAbortedError": ("003", "连接中断"), "BrokenPipeError": ("055", "发送中断"),
            "IncompleteRead": ("018", "响应传输截断"), "ChunkedEncodingError": ("018", "响应传输截断"),
            "BodyError": ("018", "响应传输截断"), "DecodingError": ("018", "响应解码失败"),
        }.get(exception_type) if isinstance(exception_type, str) else None
    suffix, message = transport or ("000", "失败")
    return cause(f"{request[1]}-{suffix}", request[0] + message)


def _auth_request_diagnostic_cause(diagnostics: dict[str, Any], *, code: str) -> dict[str, str] | None:
    """同一诊断来源内的请求操作和网络细项一起解析，避免跨请求拼接根因。"""
    operation = str(diagnostics.get("cause_operation") or diagnostics.get("operation") or "").strip()
    failure_kind = str(diagnostics.get("cause_failure_kind") or diagnostics.get("failure_kind") or "").strip()
    exception_type = str(diagnostics.get("exception_type") or "").strip()
    email_cause = _email_otp_diagnostic_cause(diagnostics, code=code)
    if email_cause is not None:
        return email_cause
    if operation in {"oauth_callback", "session_fetch"}:
        return _at_callback_diagnostic_cause(diagnostics, operation=operation, failure_kind=failure_kind, code=code)
    if not operation and code == "password_sentinel_failed":
        operation = "password_sentinel"
    request_template = {
        "network_preflight": ("认证线路预检", "NET-PREFLIGHT", "OA-PREFLIGHT"),
        "password_sentinel": ("密码认证前置检查", "NET-SENTINEL", "OA-SENTINEL"),
        "password_verify": ("密码验证", "NET-PWD", "OA-PWD"),
        "mfa_verify": ("MFA 验证", "NET-MFA", "OA-MFA"),
    }.get(operation)
    if request_template is None or code in {"password_rejected", "mfa_rejected"}:
        return None
    label, network_prefix, http_prefix = request_template
    curl_code = diagnostics.get("curl_error_code")
    curl_code = curl_code if isinstance(curl_code, int) and not isinstance(curl_code, bool) else None
    transport_detail = {
        28: ("timeout", "001", "请求超时"),
        35: ("tls", "002", " TLS 握手失败"),
        56: ("connection", "003", "连接中断"),
        60: ("certificate", "004", " TLS 证书校验失败"),
    }.get(curl_code)
    if transport_detail is None:
        if exception_type in {"Timeout", "ReadTimeout", "ConnectTimeout", "TimeoutError"}:
            transport_detail = ("timeout", "001", "请求超时")
        elif exception_type == "SSLCertVerificationError":
            transport_detail = ("certificate", "004", " TLS 证书校验失败")
        elif exception_type in {"SSLError", "TlsError"}:
            transport_detail = ("tls", "002", " TLS 握手失败")
        elif exception_type in {"BodyError", "DecodingError"}:
            transport_detail = ("connection", "003", "连接中断")
        elif exception_type in {"ConnectionError", "ConnectionResetError", "ConnectionAbortedError"}:
            transport_detail = ("connection", "003", "连接中断")
    if transport_detail is not None:
        return {
            "cause_code": f"{operation}_transport_{transport_detail[0]}",
            "cause_display_code": f"{network_prefix}-{transport_detail[1]}",
            "cause_summary": f"{label}{transport_detail[2]}",
        }
    status = diagnostics.get("http_status")
    if isinstance(status, int) and not isinstance(status, bool) and 400 <= status <= 599:
        if operation == "password_sentinel" and status < 500:
            code_suffix, message = "http_rejected", f"{label}被拒绝（HTTP {status}）"
        else:
            code_suffix, message = "http_error", f"{label}请求返回 HTTP {status}"
        from core.network.response_diagnostics import safe_auth_error

        auth_error = safe_auth_error(diagnostics.get("auth_error"))
        auth_code = auth_error.get("code")
        if auth_code and auth_code != "unknown":
            message += f"（服务端错误码：{auth_code}）"
        return {
            "cause_code": f"{operation}_{code_suffix}",
            "cause_display_code": f"{http_prefix}-{status}", "cause_summary": message,
        }
    if failure_kind == "transport_error":
        return {
            "cause_code": f"{operation}_transport_error", "cause_display_code": f"{network_prefix}-000",
            "cause_summary": f"{label}网络请求失败",
        }
    return None


def _team_auth_diagnostic_cause(
    summary: dict[str, Any], *, task_type: str, error_code: str,
) -> dict[str, str] | None:
    """只细化 Team 已记录的认证请求，其他任务沿用原分类。"""
    if not str(task_type or "").startswith("team_"):
        return None
    saved_error = summary.get("error_info")
    saved_error = saved_error if isinstance(saved_error, dict) else {}
    code = str(summary.get("error_code") or saved_error.get("code") or error_code or "")
    if code not in {"team_auth_network_failed", "team_auth_required", "team_auth_response_invalid"}:
        return None
    for source in (summary, saved_error):
        for key in ("auth_diagnostics", "request_diagnostics"):
            diagnostics = source.get(key)
            if not isinstance(diagnostics, dict):
                continue
            path = diagnostics.get("request_path")
            if path not in {"/backend-api/accounts/check/v4-2023-04-27", "/api/auth/session"}:
                continue
            method = diagnostics.get("request_method")
            request = f"{method} {path}" if method in {"GET", "POST"} else path
            auth_error = diagnostics.get("auth_error")
            remote_code = diagnostics.get("remote_code") or (
                auth_error.get("code") if isinstance(auth_error, dict) else None
            )
            if diagnostics.get("http_status") == 401 and remote_code == "token_revoked":
                return {
                    "cause_code": "team_auth_token_revoked", "cause_display_code": "TEAM-AUTH-TOKEN-REVOKED",
                    "cause_summary": f"Team 认证 AT 已撤销（HTTP 401，{request}）",
                }
            cause = _at_callback_diagnostic_cause(
                diagnostics, operation="team_auth",
                failure_kind=str(diagnostics.get("failure_kind") or ""), code=code,
            )
            if cause is not None:
                return {**cause, "cause_summary": f"{cause['cause_summary']}（{request}）"}
    return None


def _specific_error_cause(summary: dict[str, Any], *, task_type: str = "") -> dict[str, str] | None:
    """从固定原因码和安全诊断选出主错误，不让远端回执状态盖住失败原因。"""
    diagnostic_sources = [value for key in ("auth_diagnostics", "cause_diagnostics")
                          if isinstance(value := summary.get(key), dict)]
    diagnostics = diagnostic_sources[0] if diagnostic_sources else {}
    code = str(summary.get("cause_code") or "").strip()
    if code == "password_reset_cooldown":
        code = "sensitive_action_cooldown"
    if not code:
        setup_code = str(summary.get("error_code") or "").strip()
        if setup_code.startswith("password_setup_") and setup_code in _CAUSE_DETAILS:
            code = setup_code
    task_key = str(task_type or "").strip().lower()
    sales_details = SALES_ERROR_DETAILS
    if task_key in {"sales_sync", "sales_listing"}:
        sales_details = {**_SALES_CONTEXT_ERROR_DETAILS, **SALES_ERROR_DETAILS}
    if code in sales_details:
        display_code, cause_summary = sales_details[code]
        return {"cause_code": code, "cause_display_code": display_code, "cause_summary": cause_summary}
    if code == "codex_phone_verification_failed":
        from core.codex.phone_errors import phone_failure_cause

        return phone_failure_cause(diagnostics) or {
            "cause_code": code,
            "cause_display_code": "OA-PHONE-DETAILS-MISSING",
            "cause_summary": "手机验证失败，未保留有效响应详情",
        }
    if code in _OTP_PAGE_NETWORK_CAUSES:
        # OTP 页面已有明确传输细因时，不拼接其他认证请求的旧诊断。
        display_code, cause_summary = _OTP_PAGE_NETWORK_CAUSES[code]
        return {"cause_code": code, "cause_display_code": display_code, "cause_summary": cause_summary}
    registration_cause = registration_diagnostic_cause_code(summary.get("registration_diagnostics"))
    registration_diagnostics = safe_registration_diagnostics(summary.get("registration_diagnostics"))
    if (code == "protocol_failure_evidence_missing"
            and registration_diagnostics.get("failure_stage") == "email_otp"
            and registration_diagnostics.get("otp_received") is not True
            and registration_diagnostics.get("failure_kind") == "unknown"
            and registration_diagnostics.get("operation") == "other"):
        # 历史记录只有阶段事实；不推断实际是否发码、投递或取码超时。
        return {"cause_code": "email_otp_evidence_missing", "cause_display_code": "MAIL-OTP-EVIDENCE",
                "cause_summary": "邮箱验证码阶段失败，未保留具体原因"}
    if registration_cause and code in ({"", "registration_failed", "user_register_result_unknown"} | {
        item for item in REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES if item.startswith("protocol_")
    }):
        code = registration_cause
    if code == "password_rejected_email_fallback_failed":
        inner_code = str(diagnostics.get("cause_code") or "").strip()
        if inner_code in _CAUSE_DETAILS:
            code = inner_code
    if code.startswith("roxy_") and diagnostics.get("failure_kind") == "transport_error":
        browser_error = diagnostics.get("network_error")
        browser_transport = {
            "ERR_CONNECTION_RESET": ("connection", "003", "连接中断"),
            "ERR_CONNECTION_CLOSED": ("connection", "003", "连接中断"),
            "ERR_CONNECTION_REFUSED": ("connect", "007", "连接建立失败"),
            "ERR_HTTP2_PROTOCOL_ERROR": ("connection", "003", "HTTP/2 连接中断"),
            "ERR_HTTP2_PING_FAILED": ("connection", "003", "HTTP/2 连接中断"),
            "Failed to fetch": ("connection", "003", "请求连接中断"),
            "ERR_CONNECTION_TIMED_OUT": ("timeout", "028", "网络请求超时"),
            "ERR_TIMED_OUT": ("timeout", "028", "网络请求超时"),
            "ERR_NAME_NOT_RESOLVED": ("dns", "006", "域名解析失败"),
            "ERR_DNS_TIMED_OUT": ("dns", "006", "域名解析超时"),
            "ERR_SSL_PROTOCOL_ERROR": ("tls", "035", "TLS 握手失败"),
            "ERR_CERT_AUTHORITY_INVALID": ("certificate", "060", "TLS 证书校验失败"),
            "ERR_CERT_DATE_INVALID": ("certificate", "060", "TLS 证书有效期校验失败"),
            "ERR_TUNNEL_CONNECTION_FAILED": ("proxy", "097", "代理隧道连接失败"),
            "ERR_PROXY_CONNECTION_FAILED": ("proxy", "097", "代理连接失败"),
        }.get(browser_error) if isinstance(browser_error, str) else None
        if browser_transport:
            kind, suffix, message = browser_transport
            return {"cause_code": f"roxy_at_transport_{kind}", "cause_display_code": f"NET-ROXY-AT-{suffix}",
                    "cause_summary": "Roxy AT 刷新" + message}
    for diagnostic_source in diagnostic_sources:
        cause = _auth_request_diagnostic_cause(diagnostic_source, code=code)
        if cause is not None:
            return cause
    failure_kind = str(diagnostics.get("cause_failure_kind") or diagnostics.get("failure_kind") or "").strip()
    if code == "email_otp_failed":
        detail = {
            "no_mail": ("MAIL-OTP-002", "未收到新的验证码邮件"),
            "imap_error": ("MAIL-IMAP-001", "转发邮箱读取失败"),
            "manual_timeout": ("MAIL-OTP-003", "等待手动验证码超时"),
            "invalid_code": ("MAIL-OTP-004", "邮箱验证码被拒绝"),
        }.get(failure_kind)
        if detail:
            return {"cause_code": code, "cause_display_code": detail[0], "cause_summary": detail[1]}
    if code == "extract_create_http_unknown":
        cause_diagnostics = summary.get("cause_diagnostics")
        cause_diagnostics = cause_diagnostics if isinstance(cause_diagnostics, dict) else {}
        status = cause_diagnostics.get("http_status")
        if isinstance(status, int) and not isinstance(status, bool) and 100 <= status <= 599:
            return {"cause_code": code, "cause_display_code": "OA-EXTRACT-HTTP", "cause_summary": f"提链创建请求返回 HTTP {status}"}
    if code == "email_change_verify_prepare_failed" and summary.get("remote_begin_accepted") is True:
        return {
            "cause_code": code,
            "cause_display_code": "OA-EMAIL-VERIFY-001",
            "cause_summary": "新邮箱验证请求在本地准备阶段失败；begin 已接受，验证未执行",
        }
    if code in _CAUSE_DETAILS:
        display_code, cause_summary = _CAUSE_DETAILS[code]
        return {"cause_code": code, "cause_display_code": display_code, "cause_summary": cause_summary}
    return None


def _registration_browser_error_cause(raw: str, *, task_type: str) -> dict[str, str] | None:
    """识别浏览器已记录的阶段症状，不把类名里的 Timeout 当作网络证据。"""
    task_key = str(task_type or "").strip().lower()
    registration_task_types = {"", "registration", "registration_resume"}
    account_login_task_types = {"twofa_retry", "account_setup_retry", "password_setup", "account_completion"}
    if task_key not in registration_task_types | account_login_task_types:
        return None
    markers = (
        ("ERR_TUNNEL_CONNECTION_FAILED", "roxy_proxy_tunnel_failed"),
        ("ERR_PROXY_CONNECTION_FAILED", "roxy_proxy_tunnel_failed"),
        ("_EmailSubmissionUnknown", "email_submit_unconfirmed"),
        ("_PasswordTransitionTimeout", "password_result_unknown"),
        ("password_form_not_ready:", "roxy_password_prepare_timeout"),
        ("找不到邮箱输入框/邮箱入口", "email_entry_not_ready"),
    )
    if task_key in registration_task_types:
        markers += (
            ("资料提交后的会话读取未完成", "profile_session_read_failed"),
            ("资料提交后的会话尚未确认登录态", "profile_session_unconfirmed"),
            ("资料提交后进入认证错误页", "profile_auth_error"),
            ("资料阶段进入认证错误页", "profile_auth_error"),
        )
    markers += (("邮箱提交/认证跳转超过总预算", "email_transition_timeout"),)
    if task_key in registration_task_types:
        markers += (("create_account_password_navigation_timeout", "password_entry_navigation_timeout"),)
    for marker, code in markers:
        if marker in raw:
            return _specific_error_cause({"cause_code": code})
    if re.fullmatch(
        r"(?:registration_failed:\s*)?RuntimeError:\s*浏览器导航失败：path=(?:-|/[a-z0-9/*_-]+)", raw,
    ):
        # Chrome 错误页只证明导航失败；原异常没有保存代理或 TLS 的具体细因。
        return _specific_error_cause({"cause_code": "browser_auth_navigation_failed"})
    if re.fullmatch(
        r"(?:registration_failed:\s*)?RuntimeError:\s*邮箱提交后未进入密码页/验证码页，最后状态=\{[\s\S]*\}", raw,
    ):
        return _specific_error_cause({"cause_code": "email_submit_unconfirmed"})
    if re.search(r"(?<![\w])StageTimeout(?=[:：\s]|$)", raw):
        return _specific_error_cause({"cause_code": "browser_stage_timeout"})
    return None


_SENTINEL_RS_OTP_MARKERS = (
    '"code":"no_code"',
    '"code": "no_code"',
    "暂未收到验证码",
    "还没有验证码",
    "等待邮箱验证码超时",
)


def _sentinel_rs_error_cause(raw: str) -> dict[str, str] | None:
    """识别 Rust 内核固定失败形态，不把内核诊断误归为“诊断缺失”。"""
    text = str(raw or "")
    if not text:
        return None
    if ("SentinelRsUnavailable" in text or "未找到 sentinel-rs 二进制" in text
            or "sentinel-rs 无法启动" in text):
        return _specific_error_cause({"cause_code": "sentinel_rs_binary_unavailable"})
    if any(marker in text for marker in (
            "mfa/enroll", "mfa/user/activate_enrollment", "2fa.enroll", "2fa.activate",
            "2FA 失败", "2FA：enroll", "2FA：activate")):
        return _specific_error_cause({"cause_code": "sentinel_rs_twofa_failed"})
    if ("registered_no_token" in text
            or "账号缺少 Access Token" in text
            or "缺少 Access Token" in text):
        # 远端账号已经建立，但内核没有写回可核验的登录态。
        return _specific_error_cause({"cause_code": "protocol_session_incomplete"})
    if "SentinelRsResultInvalid" in text:
        return _specific_error_cause({"cause_code": "sentinel_rs_result_invalid"})
    if ("user_already_exists" in text or "invalid_auth_step" in text
            or "落地判定为已有账号" in text
            or "已有账号" in text and "SentinelRs" in text):
        # 邮箱已在远端建过号：重跑注册只会再次被拒。
        return _specific_error_cause({"cause_code": "sentinel_rs_remote_account_exists"})
    if "SentinelRsFailed" in text or "sentinel-rs 注册超时" in text:
        if any(marker in text for marker in _SENTINEL_RS_OTP_MARKERS):
            return _specific_error_cause({"cause_code": "sentinel_rs_otp_timeout"})
        if "warmup" in text.lower():
            # chatgpt.com 预热失败：403 是 CF 挑战，其余按传输失败处理。
            if "403" in text:
                return _specific_error_cause({"cause_code": "auth_cloudflare_challenge"})
            return _specific_error_cause({"cause_code": "protocol_auth_transport_failed"})
        if any(marker in text for marker in ("sentinel/req", "sentinel.req", "oauth/authorize")):
            return _specific_error_cause({"cause_code": "protocol_auth_transport_failed"})
        if "email-otp/validate" in text and (
                "Wrong code" in text or "HTTP 401" in text or "验证码错误" in text):
            return _specific_error_cause({"cause_code": "email_otp_code_rejected"})
        return _specific_error_cause({"cause_code": "sentinel_rs_registration_failed"})
    return None


def _classify_raw_task_error(
    message: Any,
    *,
    stage: str = "",
    task_type: str = "",
    error_code: str = "",
) -> dict[str, Any] | None:
    """把原始错误投影成前端可读的稳定分类；空错误返回 ``None``。"""
    raw = str(message or "").strip()
    if not raw:
        return None
    if raw in {"net::ERR_HTTP2_PING_FAILED", "ERR_HTTP2_PING_FAILED"}:
        return _error_projection(
            "browser_http2_ping_failed", "external", "网络传输", "HTTP/2连接保活失败",
            stage=stage, error_code=error_code, raw=raw,
            summary="HTTP/2连接保活失败", display_code="NET-HTTP2-001",
        )
    if str(task_type or "").strip().lower() == "plan_check" and raw.upper() == "HTTP 403":
        return _error_projection(
            TaskErrorCode.EXTERNAL_OPENAI_PLAN_FORBIDDEN.value,
            "external", "OpenAI / ChatGPT", "套餐查询接口被拒绝",
            stage=stage, error_code=error_code, raw=raw,
        )
    if str(task_type or "").strip().lower() == "extract_link":
        rejected = re.fullmatch(
            r"(?:ExtractCreateRejected:\s*)?提链创建请求被远端拒绝（HTTP ([1-5]\d{2})）",
            raw,
        )
        if rejected:
            status = rejected.group(1)
            return _error_projection(
                TaskErrorCode.EXTERNAL_EXTRACT_REJECTED.value,
                "external", "提链服务", "创建请求被拒绝",
                stage=stage, error_code=error_code, raw=raw,
                summary=f"提链创建请求被远端拒绝（HTTP {status}）",
                display_code=f"LINK-HTTP-{status}",
            )
    if str(task_type or "").strip().lower() == "email_change" and raw in {
        "邮箱准备失败: begin 请求本地准备失败",
        "邮箱换绑失败: begin 请求本地准备失败",
    }:
        return _error_projection(
            TaskErrorCode.INTERNAL_REQUEST_PREPARE.value,
            "internal", "本地流程", "请求准备失败",
            stage=stage, error_code=error_code, raw=raw,
            summary="邮箱换绑 begin 请求在本地准备阶段失败",
        )
    # 只匹配实际错误；Codex 等阶段名只定位发生位置，不能证明上游服务失败。
    haystack = raw.lower()
    if "remail 库存不足" in haystack:
        return _error_projection(
            TaskErrorCode.EXTERNAL_EMAIL.value,
            "external", "邮箱服务", "库存不足",
            stage=stage, error_code=error_code, raw=raw,
            summary="库存不足",
        )
    if str(task_type or "").strip().lower() == "email_change":
        projection = _email_change_error_projection(
            raw,
            haystack,
            stage=stage,
            error_code=error_code,
        )
        if projection is not None:
            return projection
    registration_projection = _registration_error_projection(
        raw,
        haystack=haystack,
        stage=stage,
        task_type=task_type,
        error_code=error_code,
    )
    if registration_projection is not None:
        return registration_projection
    for code, source, source_label, kind_label, needles in _RULES:
        if any(needle in haystack for needle in needles):
            summary = None
            if code == "external.proxy" and "proxypooltimeout" in haystack:
                summary = (
                    "IP 查询次数已用尽，等待换线超时"
                    if "查询次数上限" in raw else "等待可用线路超时"
                )
            return _error_projection(
                code,
                source,
                source_label,
                kind_label,
                stage=stage,
                error_code=error_code,
                raw=raw,
                summary=summary,
            )
    return _error_projection(
        TaskErrorCode.UNKNOWN.value,
        "unknown",
        _SOURCE_LABELS["unknown"],
        "错误诊断记录缺失",
        stage=stage,
        error_code=error_code,
        raw=raw,
    )


_RECEIPT_TASK_LABELS = {
    "registration": ("OA-REG-RECEIPT", "注册"),
    "registration_resume": ("OA-REG-RESUME-RECEIPT", "继续注册"),
    "token_refresh": ("AUTH-REFRESH-RECEIPT", "AT 刷新"),
    "live_check": ("AUTH-LIVE-RECEIPT", "账号查活"),
    "codex_retry": ("AUTH-CODEX-RECEIPT", "Codex 授权"),
    "codex_token_refresh": ("AUTH-CODEX-REFRESH-RECEIPT", "Codex Token 刷新"),
    "twofa_retry": ("AUTH-MFA-RECEIPT", "2FA 补跑"),
    "twofa_setup": ("AUTH-MFA-SETUP-RECEIPT", "2FA 设置"),
    "twofa_change": ("AUTH-MFA-CHANGE-RECEIPT", "2FA 修改"),
    "password_setup": ("AUTH-PWD-SETUP-RECEIPT", "密码设置"),
    "password_change": ("AUTH-PWD-CHANGE-RECEIPT", "密码修改"),
    "password_reset_required": ("AUTH-PWD-RESET-RECEIPT", "登录后重置密码"),
    "account_completion": ("ACCT-COMPLETE-RECEIPT", "账号补全"),
    "account_setup_retry": ("ACCT-SETUP-RECEIPT", "账号配置补跑"),
    "email_change": ("OA-EMAIL-RECEIPT", "邮箱换绑"),
    "extract_link": ("LINK-RECEIPT", "提链"),
    "plan_check": ("OA-PLAN-RECEIPT", "套餐查询"),
    "deactivation_mail": ("MAIL-SCAN-RECEIPT", "停用邮件检查"),
}


_AUTH_OPERATION_STAGES = {
    "network_preflight": "network",
    "password_sentinel": "login_password",
    "password_verify": "login_password",
    "mfa_issue_challenge": "mfa_challenge",
    "mfa_verify": "mfa_challenge",
    "email_otp": "email_otp",
    "email_otp_send": "email_otp",
    "email_otp_validate": "email_otp",
    "oauth_callback": "callback",
    "session_fetch": "token",
    "profile_submit": "profile",
    "phone_send": "phone_otp",
    "phone_validate": "phone_otp",
    "phone_wait": "phone_otp",
    "phone_provider": "phone_acquire",
}
_RESULT_STAGES = {"result", "complete", "queued", "interrupted"}


def _failure_stage(stage: str, summary: dict[str, Any]) -> str:
    """优先使用持久化失败位置，终态收口和任意诊断字符串不作为失败阶段。"""
    saved = normalize_stage(str(summary.get("failure_stage") or ""))
    if saved in STAGES and saved not in _RESULT_STAGES:
        return saved
    current = normalize_stage(stage) if stage else ""
    if current in STAGES and current not in _RESULT_STAGES:
        return current
    for key in ("auth_diagnostics", "cause_diagnostics"):
        diagnostic = summary.get(key)
        if isinstance(diagnostic, dict):
            operation = diagnostic.get("cause_operation") or diagnostic.get("operation")
            if isinstance(operation, str) and operation in _AUTH_OPERATION_STAGES:
                return _AUTH_OPERATION_STAGES[operation]
    registration = safe_registration_diagnostics(summary.get("registration_diagnostics"))
    saved = str(registration.get("failure_stage") or "")
    if saved in STAGES and saved not in _RESULT_STAGES:
        return saved
    return current if current in STAGES else ""


def _failure_diagnostics_missing_cause(
    *, stage: str, task_type: str,
) -> dict[str, str]:
    """将诊断记录缺失归到实际阶段，不假定上游错误或远端请求结果。"""
    stage_key = normalize_stage(stage) if stage else ""
    if stage_key in STAGES and stage_key not in _RESULT_STAGES:
        return {
            "cause_code": f"{stage_key}_failure_diagnostics_missing",
            "cause_display_code": f"SYS-DIAG-{stage_key.upper().replace('_', '-')}",
            "cause_summary": f"{STAGES[stage_key]['label']}阶段失败，诊断记录缺少错误细项",
        }
    task_key = str(task_type or "").strip().lower()
    if task_key in _RECEIPT_TASK_LABELS:
        _, label = _RECEIPT_TASK_LABELS[task_key]
        return {
            "cause_code": f"{task_key}_failure_diagnostics_missing",
            "cause_display_code": f"SYS-DIAG-{task_key.upper().replace('_', '-')}",
            "cause_summary": f"{label}任务失败，诊断记录缺少错误细项",
        }
    return {
        "cause_code": "task_failure_diagnostics_missing",
        "cause_display_code": "SYS-DIAG-001",
        "cause_summary": "任务失败，诊断记录缺少错误细项",
    }


def _receipt_missing_cause(
    *, stage: str, task_type: str, summary: dict[str, Any],
) -> dict[str, str]:
    """历史记录没有细项时只说已知任务或阶段，不从待核验状态猜测根因。"""
    stage_key = normalize_stage(stage) if stage else ""
    if stage_key in STAGES and stage_key not in {"result", "complete", "queued", "interrupted"}:
        display_code, label = {
            "login_password": ("AUTH-PWD-RECEIPT", "密码验证"),
            "email_otp": ("MAIL-OTP-RECEIPT", "邮箱验证"),
            "mfa_challenge": ("AUTH-MFA-RECEIPT", "MFA 验证"),
            "login_mfa": ("AUTH-MFA-RECEIPT", "MFA 验证"),
        }.get(stage_key, (f"STAGE-{stage_key.upper().replace('_', '-')}-RECEIPT", STAGES[stage_key]["label"]))
        return {
            "cause_code": f"{stage_key}_receipt_missing", "cause_display_code": display_code,
            "cause_summary": f"{label}阶段未保留回执或失败细项",
        }
    category = str(summary.get("error_category") or "").strip()
    if category in {"auth", "email"}:
        display_code, label = {
            "auth": ("AUTH-RECEIPT", "登录认证"),
            "email": ("MAIL-RECEIPT", "邮箱验证"),
        }[category]
        return {
            "cause_code": f"{category}_receipt_missing", "cause_display_code": display_code,
            "cause_summary": f"{label}阶段未保留回执或失败细项",
        }
    task_key = str(task_type or "").strip().lower()
    if task_key in _RECEIPT_TASK_LABELS:
        display_code, label = _RECEIPT_TASK_LABELS[task_key]
        return {
            "cause_code": f"{task_key}_receipt_missing", "cause_display_code": display_code,
            "cause_summary": f"{label}任务未保留回执或失败细项",
        }
    return {
        "cause_code": "task_receipt_missing", "cause_display_code": "TASK-RECEIPT-000",
        "cause_summary": "任务未保留回执或失败细项",
    }


def _cause_error_projection(
    cause: dict[str, str], *, stage: str, error_code: str, raw: str,
) -> dict[str, Any]:
    display_code = cause["cause_display_code"]
    source, source_label = (
        ("user", "用户操作") if display_code.startswith("USR-")
        else ("configuration", "配置错误") if display_code.startswith("CFG-")
        else ("internal", "内部错误") if display_code.startswith("SYS-")
        else ("external", "销售领域") if display_code.startswith("SALES-")
        else ("external", "网络 / 上游服务") if display_code.startswith("NET-")
        else ("external", "邮箱 / 验证码服务") if display_code.startswith("MAIL-")
        else ("workflow", "流程错误") if display_code.startswith("FLOW-") or cause["cause_code"].endswith("_receipt_missing")
        else ("external", "远端服务")
    )
    projection = _error_projection(
        cause["cause_code"], source, source_label, cause["cause_summary"],
        stage=stage, error_code="", raw=raw,
        summary=cause["cause_summary"], display_code=display_code,
    )
    projection.update(cause)
    projection.update({
        "retryability": "conditional", "remote_state_impact": "unknown",
        "next_action": "inspect_failure",
    })
    if cause["cause_code"].startswith("email_derivation_"):
        projection.update(source="internal", source_label="邮箱库存", remote_state_impact="not_started")
        projection["title"] = f"邮箱库存 · {cause['cause_summary']}"
        if cause["cause_code"] == "email_derivation_inventory_empty":
            projection.update(retryability="retryable", next_action="generate_email_inventory")
    if cause["cause_code"] == "local_email_inventory_empty":
        projection.update(source="internal", source_label="邮箱库存", remote_state_impact="not_started")
        projection["title"] = f"邮箱库存 · {cause['cause_summary']}"
    if cause['cause_code'].startswith('email_resource_'):
        projection.update(source='external', source_label='邮箱资源', next_action='inspect_email_resource')
        if cause['cause_code'] in {'email_resource_expired', 'email_resource_expiry_invalid'}:
            projection['retryability'] = 'not_retryable'
    if cause["cause_code"] == "local_config_schema_mismatch":
        projection.update(source="internal", source_label="本地配置", remote_state_impact="unknown",
                          next_action="restart_and_retry")
    if cause["cause_code"] == "sensitive_action_cooldown":
        projection.update(
            retryability="retryable",
            remote_state_impact="unknown",
            next_action="retry_after_cooldown",
        )
    if cause["cause_code"] == "codex_phone_verification_disabled":
        projection.update(remote_state_impact="not_started", next_action="fix_configuration")
    if cause["cause_code"] in _TEAM_CAUSE_DETAILS:
        projection.update(source="workflow", source_label="Team 管理")
        projection["title"] = f"Team 管理 · {cause['cause_summary']}"
        projection["is_error"] = cause["cause_code"] not in _TEAM_NON_ERROR_REASONS
        if cause["cause_code"].startswith("waiting_") or cause["cause_code"] in {"probe_not_ready", "team_account_busy"}:
            projection.update(next_action="wait", remote_state_impact="not_started")
        if cause["cause_code"] in _TEAM_REMOTE_WAIT_REASONS:
            projection["next_action"] = "wait"
        if cause["cause_code"] in _TEAM_RECEIPT_MISSING_CAUSES:
            projection["next_action"] = "retry_with_reconcile"
        if cause["cause_code"] in {
            "team_store_unavailable", "team_outbox_store_failed", "selection_transaction_required",
            "team_auth_context_invalid", "team_execution_failed", "team_workspace_status_check_failed",
        }:
            projection.update(source="internal", source_label="Team 本地执行")
        elif cause["cause_code"] in {"team_auth_network_failed", "team_remote_network_failed",
                                    "team_auth_response_invalid", "team_remote_response_invalid",
                                    "team_auth_required", "team_remote_http_failed"}:
            projection.update(source="external", source_label="Team 远端服务")
        if cause["cause_code"] in {"team_invite_unsupported", "team_accept_unsupported"}:
            projection.update(remote_state_impact="not_started", next_action="retry_when_supported")
    if error_code:
        projection["original_error_code"] = error_code
    return projection


def _stored_specific_error_cause(raw: str, task_type: str, summary: dict[str, Any], *, error_code: str = "") -> dict[str, str] | None:
    """只使用历史记录中的固定状态或明确文本细化通用错误。"""
    task_key = str(task_type or "").strip().lower()
    lower = raw.lower()
    code = ""
    if (task_key == "codex_retry"
            and summary.get("cause_code") in (None, "")
            and not summary.get("auth_diagnostics") and not summary.get("cause_diagnostics")
            and str(error_code or "").strip() in {"", "external.openai", "request_unknown", "unknown.unclassified"}
            and re.fullmatch(
                r"(?:RuntimeError:\s*)?(?:\[Codex\]\s*)?手机号验证重试\s*[1-9]\d{0,3}\s*次仍失败"
                r"(?:（provider=(?:grizzly|l|h)）)?", raw,
            )):
        return {
            "cause_code": "codex_phone_retry_exhausted",
            "cause_display_code": "OA-PHONE-RETRY-EXHAUSTED",
            "cause_summary": "手机验证重试耗尽（历史响应详情未保留）",
        }
    diagnostics = summary.get("auth_diagnostics")
    if (task_key == "token_refresh" and isinstance(diagnostics, dict)
            and set(diagnostics) == {"operation", "failure_kind", "exception_type"}
            and not summary.get("cause_diagnostics")
            and diagnostics.get("operation") == "roxy_email_otp"
            and diagnostics.get("failure_kind") == "runtime_exception"
            and diagnostics.get("exception_type") == "EmailButlerClientError"
            and error_code in {"", "email_otp_failed"}
            and summary.get("cause_code") in {None, "", "email_otp_failed"}
            and raw == "Roxy EmailButlerClientError: inbound_code_timeout: "
                       "等待 Email Butler 验证码超时；尚未收到当前时间窗口内的验证码"):
        # 旧 Roxy 摘要丢失取码细因时，只识别原客户端生成的完整固定超时回执。
        return {"cause_code": "email_otp_failed", "cause_display_code": "MAIL-OTP-002",
                "cause_summary": "未收到新的验证码邮件"}
    mfa_network = re.fullmatch(
        r"(?:registration_failed:\s*)?(?:RuntimeError:\s*)?mfa_network_error:\s*net::"
        r"(ERR_(?:TUNNEL_CONNECTION_FAILED|PROXY_CONNECTION_FAILED|CONNECTION_RESET|"
        r"CONNECTION_CLOSED|HTTP2_PING_FAILED|NAME_NOT_RESOLVED))", raw,
    )
    if mfa_network:
        return {
            "cause_code": "mfa_network_error", "cause_display_code": "NET-MFA-PAGE",
            "cause_summary": f"MFA 页面网络传输失败（{mfa_network.group(1)}）",
        }
    if task_key in {"registration", "registration_resume"}:
        if (not isinstance(summary.get("registration_diagnostics"), dict)
                and summary.get("cause_code") in (None, "", "protocol_failure_evidence_missing")
                and error_code in ("", "request_unknown", "registration_failed", "protocol_failure_evidence_missing")):
            # 旧注册任务将受控诊断附在固定错误格式的末尾；只读取完整 JSON 中
            # 的白名单字段，不根据原始异常正文推断验证码或远端结果。
            match = re.fullmatch(
                r"(?:request_unknown:\s*)?protocol_failure_evidence_missing: "
                r"协议失败未保留足够请求证据，无法确认具体原因：[A-Za-z_][A-Za-z0-9_]{0,79} "
                r"诊断=(\{[^\n]{1,2048}\})", raw,
            )
            if match:
                try:
                    stored_diagnostics = json.loads(match.group(1))
                except (TypeError, ValueError):
                    stored_diagnostics = None
                projected = _specific_error_cause({
                    "cause_code": "protocol_failure_evidence_missing",
                    "registration_diagnostics": safe_registration_diagnostics(stored_diagnostics),
                })
                if projected and projected["cause_code"] == "email_otp_evidence_missing":
                    return projected
        if re.fullmatch(
            r"(?:request_unknown:\s*)?_EmailSubmissionUnknown: email_submit_unconfirmed: "
            r"当前认证入口尚未进入下一步，交回服务层检查线路; "
            r"auth_cloudflare_challenge: 认证入口请求返回 HTTP 403，Cloudflare 挑战阻断邮箱入口", raw,
        ):
            # 只兼容驱动在当前结构化挑战诊断仍有效时生成的完整异常，不猜测普通 403。
            return _specific_error_cause({"cause_code": "auth_cloudflare_challenge"})
        if re.search(
            r"(?:^|\n)\s*(?:registration_failed: )?"
            r"ValueError: 当前 Run 仍有未决浏览器提交，拒绝重复派发请求(?:$|\n)", raw,
        ):
            return {
                "cause_code": "local_browser_submission_conflict",
                "cause_display_code": "SYS-SUBMISSION-001",
                "cause_summary": "本地未决提交回执阻止了新动作派发",
            }
        diagnostics = safe_registration_diagnostics(summary.get("registration_diagnostics"))
        profile_disallowed = (
            diagnostics.get("operation") == "profile_submit"
            and diagnostics.get("failure_kind") == "http_error"
            and diagnostics.get("http_status") == 400
            and diagnostics.get("auth_error", {}).get("code") == "registration_disallowed"
        )
        if not profile_disallowed:
            # 兼容旧 Roxy 固定异常，只解析本动作生成的有限枚举对象。
            match = re.search(
                r"(?:^|\n)(?:RuntimeError: )?request_unknown: account_create_http_400: "
                r"资料创建接口明确返回 HTTP 400；上游错误枚举=(\{[^{}\n]{1,512}\})；"
                r"已保留原身份与密码，需沿原任务链恢复(?:$|\n)", raw,
            )
            if match:
                from core.network.response_diagnostics import auth_error_from_body

                body = match.group(1)
                auth_error = auth_error_from_body('{"error":' + body + '}')
                payload = json.loads(body) if auth_error else {}
                profile_disallowed = (
                    set(payload) <= {"code", "type", "category"}
                    and auth_error.get("code") == "registration_disallowed"
                )
        if profile_disallowed:
            return {
                "cause_code": "account_create_registration_disallowed",
                "cause_display_code": "OA-REG-DISALLOWED-001",
                "cause_summary": "上游拒绝本次注册（registration_disallowed）",
            }
    if "AuthPageError:" in raw:
        for page_code, page_message in (
            ("auth_operation_timeout", "认证页面操作超时"),
            ("auth_context_missing", "登录上下文缺失，需要重新发起登录"),
        ):
            if f"AuthPageError: {page_message}" in raw:
                return _specific_error_cause({"cause_code": page_code})
    if "local_email_inventory_empty" in lower:
        cause = _specific_error_cause({"cause_code": "local_email_inventory_empty"})
        if cause and ("email_butler" in lower or "butler" in lower):
            cause["cause_summary"] = "本地 Butler 邮箱库存为空"
        return cause
    if task_key == "plan_check" and raw.startswith("全部国家查询失败"):
        code = "plan_country_queries_failed"
    elif task_key == "extract_link":
        for prefix, provider_code in (
            ("Provider TLS 证书校验失败", "extract_certificate_error"),
            ("Provider TLS 连接失败", "extract_tls_error"),
            ("Provider 请求超时", "extract_request_timeout"),
            ("Provider 域名解析失败", "extract_provider_dns_error"),
            ("Provider 连接失败", "extract_provider_connection_error"),
            ("Provider 请求异常", "extract_provider_request_error"),
            ("Provider 响应读取异常", "extract_provider_response_error"),
            ("Provider 响应状态码无效", "extract_provider_response_error"),
            ("Provider 返回格式无效", "extract_provider_response_error"),
        ):
            if raw == prefix or raw.startswith(prefix + "（异常类型："):
                code = provider_code
                break
        if summary.get("cause_code") == "extract_reconcile_halted":
            code = {
                "remote_not_found": "extract_order_not_found",
                "timeout": "extract_order_polling_timeout",
                "query_failures": "extract_order_query_failures",
                "no_progress": "extract_order_no_progress",
            }.get(summary.get("local_reconcile_reason"), code)
        if not code and (summary.get("cause_code") == "extract_provider_failed" or "平台提链失败" in raw):
            if "checkout approval" in lower and "result=blocked" in lower:
                code = "extract_checkout_blocked"
            elif "今日应付金额不是 0" in raw:
                code = "extract_nonzero_amount"
            elif "openai checkout http 400" in lower and "billing country must match request country" in lower:
                code = "extract_country_mismatch"
            elif "upi 支付确认" in lower and "支付提供商拒绝" in raw:
                code = "extract_upi_rejected"
            elif "openai checkout http 401" in lower and re.search(r"\btoken_revoked\b", lower):
                code = "extract_checkout_token_revoked"
            elif "支付确认被拦截" in raw:
                code = "extract_payment_blocked"
            elif "优惠未生效" in raw:
                code = "extract_promotion_not_applied"
            elif "支付提交失败" in raw:
                code = "extract_payment_submit_failed"
            elif "sentinel 校验" in lower and "网络或上游校验异常" in raw:
                code = "extract_sentinel_failed"
            elif "网络连接失败" in raw:
                code = "extract_connection_failed"
            elif "支付授权或审批被阻止" in raw:
                code = "extract_payment_approval_blocked"
            elif "checkout create failed" in lower and "http 400" in lower and "unusual activity" in lower:
                code = "extract_checkout_unusual_activity"
            elif "支付方式设置流程失败" in raw:
                code = "extract_payment_method_failed"
            elif "上游结账风控拦截" in raw:
                code = "extract_checkout_risk_blocked"
            elif "cdk is invalid or unavailable" in lower:
                code = "extract_cdk_invalid"
            elif "token_revoked" in lower and "access_token 已失效" in raw:
                code = "extract_token_revoked"
            elif "请求超时" in raw or ("curl: (28)" in lower and "operation timed out" in lower):
                code = "extract_request_timeout"
            elif "curl: (35)" in lower and "tls connect error" in lower:
                code = "extract_tls_error"
            elif "curl: (60)" in lower and "ssl certificate problem" in lower:
                code = "extract_certificate_error"
            elif "stripe confirm 后审批/结果查询阶段失败" in lower:
                code = "extract_approval_query_failed"
            elif "任务处理失败" in raw:
                code = "extract_provider_task_failed"
    return _specific_error_cause({"cause_code": code}) if code else None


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


_CONCURRENCY_ERROR_DETAILS = {
    "concurrency_policy_invalid": ("configuration", "CFG-CONC-001", "并发策略数值或执行范围无效"),
    "concurrency_policy_missing": ("configuration", "CFG-CONC-002", "任务类型尚未登记并发策略"),
    "scheduler_store_unavailable": ("system", "SYS-CONC-001", "调度存储暂不可用，任务保留排队"),
    "executor_submit_failed": ("system", "SYS-CONC-002", "执行器未接收任务，原队列已保留"),
    "permit_owner_lost": ("system", "SYS-CONC-003", "执行许可归属已变化，旧执行停止写回并等待核验"),
}
_CONCURRENCY_WAIT_REASONS = {
    "executor_capacity": "等待当前业务执行承载空位",
    "global_capacity": "等待部署全局执行空位",
    "type_capacity": "等待本任务类型执行空位",
    "batch_paused": "批次已暂停，等待继续执行",
    "batch_capacity": "等待当前批次执行空位",
    "provider_capacity": "等待当前平台执行空位",
    "account_busy": "账号正由其他任务使用",
    "execution_active": "上一次执行仍在退出或清理",
    "resource_capacity": "等待业务资源执行空位",
    "remote_order_capacity": "等待远端订单名额",
    "fairness_turn": "等待其他可运行任务轮转",
    "not_due": "等待下次计划执行时间",
    "concurrency_policy_migration_required": "等待显式确认并保存部署并发策略",
}


def _concurrency_error_projection(raw, error_code, summary, stage):
    candidates = [str(error_code or ""), str(summary.get("error_code") or ""),
                  str(summary.get("cause_code") or ""), raw.partition(":")[0]]
    for name in (*_CONCURRENCY_ERROR_DETAILS, *_CONCURRENCY_WAIT_REASONS):
        if name in candidates or re.search(rf"(?<![a-z_]){re.escape(name)}(?![a-z_])", raw.lower()):
            if name in _CONCURRENCY_WAIT_REASONS:
                result = _error_projection(
                    "task.pending", "system", "并发调度", "等待执行",
                    stage=stage, error_code=name, raw=raw,
                    summary=_CONCURRENCY_WAIT_REASONS[name], display_code="TASK-CONC-WAIT",
                )
                result["is_error"] = False
                return result
            source, display_code, message = _CONCURRENCY_ERROR_DETAILS[name]
            return _error_projection(name, source, "并发调度", "策略错误" if source == "configuration" else "执行协调异常",
                               stage=stage, error_code=name, raw=raw, summary=message, display_code=display_code)
    return None


def _plan_failure_projection(raw: str, summary: dict, *, stage: str, task_status: str,
                             previous: dict | None) -> dict | None:
    """只细化套餐诊断，不改变已有重跑和远端回执语义。"""
    from core.accounts.plans.errors import classify_plan_failure, country_failures_from_summary, summarize_plan_failures

    refresh = summary.get("auto_refresh_at")
    if isinstance(refresh, dict) and refresh.get("attempted") is True and refresh.get("ok") is False:
        refresh_error = str(refresh.get("error") or "AT 自动刷新未完成")
        info = classify_task_error(
            refresh_error, task_type="token_refresh", stage=str(refresh.get("failure_stage") or "reauth"),
            error_code=str(refresh.get("cause_code") or refresh.get("error_code") or ""),
            result_summary=refresh, task_status=task_status,
        )
        if info is not None:
            info = dict(info)
            info["summary"] = "自动刷新 AT 失败：" + str(info.get("summary") or "诊断记录不完整")
            info["title"] = "自动刷新 AT · " + str(info.get("kind_label") or "认证失败")
            info["auto_refresh_at_failed"] = True
            # 刷新过程已有的恢复提示由外层当前任务结果决定，不从内联投影扩张约束。
            for key in ("retryability", "remote_state_impact", "next_action"):
                info.pop(key, None)
                if key in (previous or {}):
                    info[key] = previous[key]
            return info
    failures = country_failures_from_summary(summary)
    if failures:
        codes = {row["code"] for row in failures}
        code = next(iter(codes)) if len(codes) == 1 else "plan_country_mixed_failures"
        message = summarize_plan_failures(failures)
    elif raw.startswith("全部国家查询失败"):
        return previous
    else:
        if stage == "network" and (previous or {}).get("code") not in {None, TaskErrorCode.UNKNOWN.value}:
            return previous
        failure = classify_plan_failure({**summary, "error": raw}, local_check_observed=True)
        if failure["code"] == "detail_incomplete":
            return previous
        code, message = failure["code"], failure["summary"]
    display = {
        "token_http_401": "OA-PLAN-401", "token_local_expired": "AUTH-PLAN-EXP",
        "token_missing": "AUTH-PLAN-MISSING", "token_expired_or_rejected": "AUTH-PLAN-EVIDENCE",
        "plan_http_forbidden": "OA-PLAN-403", "plan_http_rate_limited": "OA-PLAN-429",
        "detail_incomplete": "OA-PLAN-EVIDENCE", "plan_country_mixed_failures": "OA-PLAN-MIXED",
    }.get(code, "NET-PLAN-" + code.upper().replace("_", "-"))
    info = _error_projection(
        code, "external", "套餐查询", message, stage="plan_check", error_code="", raw=raw,
        summary=message, display_code=display,
    )
    for key in ("retryability", "remote_state_impact", "next_action"):
        if key in (previous or {}):
            info[key] = previous[key]
    info.update(cause_code=code, cause_display_code=display, cause_summary=message)
    return info


def classify_task_error(
    message: Any,
    *,
    stage: str = "",
    task_type: str = "",
    error_code: str = "",
    result_summary: dict[str, Any] | None = None,
    task_status: str = "",
    cancel_reason: str = "",
) -> dict[str, Any] | None:
    """具体原因优先展示；回执缺失只约束后续操作，不充当通用主错误。"""
    raw = str(message or "").strip()
    summary_data = result_summary if isinstance(result_summary, dict) else {}
    saved_team_stage = normalize_stage(summary_data.get("failure_stage") or stage)
    stage = _failure_stage(stage, summary_data)
    if str(task_type or "").startswith("team_") and saved_team_stage in _TEAM_STAGES:
        # Team 阶段描述实际执行位置，不用认证子请求阶段覆盖成员认证等业务阶段。
        stage = saved_team_stage
    task_status_key = str(task_status or "").strip().lower()
    concurrency_projection = _concurrency_error_projection(raw, error_code, summary_data, stage)
    if concurrency_projection is not None:
        return concurrency_projection
    reconcile_required = (
        task_status_key == "request_unknown"
        or str(error_code or "").strip().lower() == "request_unknown"
        or is_request_unknown(summary_data)
        or any(marker in raw.lower() for marker in (
            "request_unknown", "password_result_unknown", "远端请求结果待确认", "需人工对账",
            "结果待确认", "结果未知", "远端写请求尚未完成整条任务核验", "远端账号状态待核验",
            "禁止直接重试", "远端结果待确认", "结果待核验",
        ))
    )
    if task_status_key in {"cancelled", "canceled"} and (
        summary_data.get("cancelled") is True
        or summary_data.get("cancel_requested") is True
        or str(error_code or "").lower() == TaskErrorCode.USER_INTERRUPTED.value
        or str(cancel_reason or "").startswith(("用户手动停止", "批量任务请求停止", "批量任务取消未开始"))
    ):
        projection = _error_projection(
            TaskErrorCode.USER_INTERRUPTED.value,
            "user",
            "用户操作",
            "任务被停止",
            stage=stage,
            error_code=error_code,
            raw=raw,
            summary="任务已取消",
            display_code="USR-001",
        )
        if reconcile_required:
            projection.update(reconcile_required=True, retryability="manual_only",
                              remote_state_impact="unknown", next_action="manual_reconcile")
        return projection
    sub2api_projection = _sub2api_error_projection(raw, error_code=error_code, stage=stage, summary=summary_data)
    if sub2api_projection is not None:
        if reconcile_required:
            sub2api_projection.update(reconcile_required=True, retryability="manual_only",
                                     remote_state_impact="unknown", next_action="manual_reconcile")
        return sub2api_projection
    c2a_projection = _c2a_error_projection(raw, error_code=error_code, stage=stage, summary=summary_data)
    if c2a_projection is not None:
        if reconcile_required:
            c2a_projection.update(reconcile_required=True, retryability="manual_only",
                                  remote_state_impact="unknown", next_action="manual_reconcile")
        return c2a_projection
    recovery_projection = _password_recovery_error_projection(
        raw, stage=stage, error_code=error_code, summary=summary_data,
    )
    if recovery_projection is not None:
        # 本次只补主原因展示；沿用旧原文分类的恢复提示，避免细分类改变重跑资格。
        previous = _classify_raw_task_error(raw, stage=stage, task_type=task_type, error_code=error_code) or {}
        for name in ('retryability', 'remote_state_impact', 'next_action'):
            recovery_projection.pop(name, None)
            if name in previous:
                recovery_projection[name] = previous[name]
        if reconcile_required:
            recovery_projection.update({
                'reconcile_required': True, 'retryability': 'manual_only',
                'remote_state_impact': 'unknown', 'next_action': 'manual_reconcile',
            })
        return recovery_projection
    cause = _stored_specific_error_cause(raw, task_type, summary_data, error_code=error_code) or _specific_error_cause(
        summary_data, task_type=task_type,
    )
    cause = _team_auth_diagnostic_cause(summary_data, task_type=task_type, error_code=error_code) or cause
    if cause is None and str(task_type or "").startswith("team_"):
        saved_error = summary_data.get("error_info")
        for saved_code in (
            summary_data.get("error_code"),
            saved_error.get("code") if isinstance(saved_error, dict) else None,
        ):
            if isinstance(saved_code, str) and saved_code in _TEAM_CAUSE_DETAILS:
                # 历史顶层字段可能已降为 external.network，原 Team 原因仍在结果摘要内。
                cause = _specific_error_cause({**summary_data, "cause_code": saved_code}, task_type=task_type)
                break
    if str(task_type or "").strip().lower() in {"registration", "registration_resume"}:
        from core.registration.route_recovery import result_route_failure

        route_failure = result_route_failure(summary_data)
        if route_failure is not None and route_failure.http_status == 403:
            labels = {
                "preauth": "认证准备", "email_submit": "邮箱认证", "password_create": "密码创建",
                "password_verify": "密码校验", "password_submit": "密码提交", "otp_send": "验证码发送",
                "otp_validate": "验证码校验", "profile_submit": "资料提交", "callback": "认证回调",
                "session": "登录态读取", "auth_session": "认证状态读取",
                "twofa_enroll": "2FA 登记", "twofa_activate": "2FA 激活",
            }
            cause = {
                **(cause or {"cause_code": "protocol_auth_http_failed"}),
                "cause_display_code": "NET-REG-403",
                "cause_summary": f"{labels.get(route_failure.operation, '注册认证')}返回 HTTP 403，线路恢复未完成",
            }
    if cause is None and str(error_code or "").strip() in _CAUSE_DETAILS:
        cause = _specific_error_cause({**summary_data, "cause_code": str(error_code).strip()}, task_type=task_type)
    if cause and cause["cause_code"] == "email_otp_evidence_missing":
        # 阶段兜底只补充缺失信息；调用方保存的明确错误码始终优先。
        explicit_code = str(error_code or "").strip()
        if explicit_code in _CAUSE_DETAILS and explicit_code != "protocol_failure_evidence_missing":
            cause = _specific_error_cause({"cause_code": explicit_code}, task_type=task_type) or cause
    if cause is None and raw.strip() == "原密码尚未确认生效" and str(task_type or "").strip().lower() in {
        "registration", "registration_resume", "twofa_retry", "account_setup_retry",
    }:
        cause = _specific_error_cause({"cause_code": "registration_password_unconfirmed"}, task_type=task_type)
    if cause and cause["cause_code"].startswith("extract_order_"):
        stage = "remote_sync"
    auth_diagnostics = summary_data.get("auth_diagnostics")
    if (
        str(task_type or "").strip().lower() in {"token_refresh", "live_check"}
        and str(task_status or "").strip().lower() in {
            "failed", "attention_required", "request_unknown", "deactivated", "partial_success",
            "interrupted", "stopped", "cancelled",
        }
        and isinstance(auth_diagnostics, dict)
        and (
            auth_diagnostics.get("operation") in {"mfa_verify", "mfa_issue_challenge"}
            or (
                auth_diagnostics.get("operation") == "password_email_fallback"
                and auth_diagnostics.get("cause_operation") == "mfa_verify"
            )
        )
    ):
        stage = "mfa_challenge"
    if cause is None and 'butler' in raw.lower():
        for mailbox_code in sorted(_BUTLER_V2_SCOPED_CAUSES, key=len, reverse=True):
            if str(error_code) == mailbox_code or re.search(r'(?<![a-z0-9_])' + re.escape(mailbox_code) + r'(?![a-z0-9_])', raw):
                display, detail = _BUTLER_RECIPIENT_CAUSES[mailbox_code]
                cause = {'cause_code': mailbox_code, 'cause_display_code': display, 'cause_summary': detail}
                break
    if cause is None and re.search(r"\bKeyError\s*:\s*['\"]?schema 未定义字段:\s*[A-Z][A-Z0-9_]*", raw):
        cause = _specific_error_cause({"cause_code": "local_config_schema_mismatch"})
    if (
        cause is None and str(task_type or "").strip().lower() == "codex_retry"
        and raw.removeprefix("RuntimeError: ").startswith("未找到 Node 可执行文件，请确认已安装 Node.js 并加入 PATH，")
    ):
        cause = {
            "cause_code": TaskErrorCode.CONFIGURATION.value,
            "cause_display_code": _DISPLAY_CODES[TaskErrorCode.CONFIGURATION.value],
            "cause_summary": "授权后台运行环境找不到 Node.js",
        }
        if stage in {"", "event", "unknown", "complete", "result", "network", "network_route"}:
            stage = "login"
    if cause is None and (str(error_code).startswith(("roxy_", "email_derivation_", "email_resource_", "password_setup_", "sentinel_rs_"))
                          or str(error_code) in _BUTLER_RECIPIENT_CAUSES
                          or str(error_code) in _AT_CALLBACK_CAUSE_CODES):
        cause = _specific_error_cause({"cause_code": error_code}, task_type=task_type)
    if cause is None and str(task_type or "").strip().lower() == "extract_link" and (
        str(error_code or "").strip() == "extract_provider_failed" or raw == "平台提链失败"
    ):
        # 历史记录的明确平台失败仍可展示；恢复约束继续由已保存的回执状态决定。
        cause = _specific_error_cause({"cause_code": "extract_provider_failed"}, task_type=task_type)
    if cause is None and raw:
        # 精确响应原因仍要求结构化证据，旧授权路由原文交给 HTTP 状态分类。
        candidate = min(
            (match[1] for match in _LEGACY_TEXT_CAUSE_PATTERN.finditer(raw)),
            key=_LEGACY_TEXT_CAUSE_ORDER.__getitem__,
            default=None,
        )
        if candidate is not None:
            cause = _specific_error_cause({"cause_code": candidate}, task_type=task_type)
    if (
        str(task_type or "").strip().lower() in {"token_refresh", "live_check"}
        and (cause is None or cause["cause_code"] == "roxy_login_failed")
        and ((cause or {}).get("cause_code") == "roxy_login_failed" or raw.startswith("Roxy "))
    ):
        # 只细化通用 Roxy 登录失败，明确原因码、HTTP 诊断和代理错误仍优先。
        explicit_cause = _specific_error_cause({"cause_code": error_code}, task_type=task_type)
        if explicit_cause and explicit_cause["cause_code"] != "roxy_login_failed":
            cause = explicit_cause
        elif str(error_code or "").strip() in {"", "roxy_login_failed", "request_unknown", "unknown.unclassified"}:
            if any(marker in raw for marker in ("ERR_TUNNEL_CONNECTION_FAILED", "ERR_PROXY_CONNECTION_FAILED")):
                cause = _specific_error_cause({"cause_code": "roxy_proxy_tunnel_failed"}, task_type=task_type)
            else:
                login_cause = roxy_login_failure_code(raw)
                if login_cause:
                    cause = _specific_error_cause({"cause_code": login_cause}, task_type=task_type)
    if cause is None:
        cause = _registration_browser_error_cause(raw, task_type=task_type)
    if cause is None:
        cause = _sentinel_rs_error_cause(raw)
        if cause is not None and cause["cause_code"] == "sentinel_rs_otp_timeout":
            # 内核诊断已证明失败发生在取码等待；进度阶段可能仍停在认证阶段。
            stage = "email_otp"
    raw_projection = None
    if cause is not None and cause["cause_code"] in _TEAM_CAUSE_DETAILS:
        # Team 摘要只描述业务阶段，已保存的密码、验证码、网络或存储细因仍优先。
        explicit_code = str(error_code or "").strip()
        if explicit_code and explicit_code not in _TEAM_CAUSE_DETAILS:
            explicit_cause = _specific_error_cause({**summary_data, "cause_code": explicit_code})
            if explicit_cause is not None:
                cause = explicit_cause
        if cause["cause_code"] in _TEAM_CAUSE_DETAILS:
            raw_projection = _classify_raw_task_error(raw, stage=stage, task_type=task_type, error_code=error_code)
            raw_override_codes = {
                TaskErrorCode.INTERNAL_STORAGE.value, TaskErrorCode.EXTERNAL_NETWORK.value,
                TaskErrorCode.EXTERNAL_NETWORK_MFA_TRANSPORT.value, TaskErrorCode.EXTERNAL_PROXY.value,
            }
            if cause["cause_code"] in {"team_auth_network_failed", "team_remote_network_failed"}:
                # “团队认证网络失败”自身会命中通用网络文案；保留已记录的请求范围。
                raw_override_codes.discard(TaskErrorCode.EXTERNAL_NETWORK.value)
            if raw_projection is not None and raw_projection["code"] in raw_override_codes:
                cause = None
    if cause is not None and cause["cause_code"] in {
        "refresh_driver_exception", "protocol_v2_unknown_error", "protocol_v3_unknown_error",
        "protocol_rust_unknown_error", "post_register_failure",
    }:
        raw_projection = _classify_raw_task_error(raw, stage=stage, task_type=task_type, error_code=error_code)
        # 驱动兜底异常只定位失败范围；明确的代理、数据库等原始错误仍应作为主原因。
        if raw_projection is not None and raw_projection["code"] != TaskErrorCode.UNKNOWN.value:
            cause = None
    if cause is not None:
        projection = _cause_error_projection(cause, stage=stage, error_code=error_code, raw=raw)
    else:
        projection = raw_projection or _classify_raw_task_error(raw, stage=stage, task_type=task_type, error_code=error_code)
        if (projection is None or projection["code"] == TaskErrorCode.UNKNOWN.value) and (
            raw or error_code or reconcile_required or str(task_status or "").strip().lower() in {
                "failed", "attention_required", "request_unknown", "partial_success", "deactivated",
            }
        ):
            cause = (_receipt_missing_cause(stage=stage, task_type=task_type, summary=summary_data)
                     if reconcile_required else _failure_diagnostics_missing_cause(stage=stage, task_type=task_type))
            previous = projection
            projection = _cause_error_projection(cause, stage=stage, error_code=error_code, raw=raw)
            for name in ("retryability", "remote_state_impact", "next_action"):
                if name in (previous or {}):
                    projection[name] = previous[name]
    if str(task_type or "").strip().lower() == "plan_check":
        projection = _plan_failure_projection(
            raw, summary_data, stage=stage, task_status=task_status, previous=projection,
        )
    if (
        projection is not None
        and projection.get("cause_code") == "sensitive_action_cooldown"
        and summary_data.get("remote_receipt_state") in ("not_submitted", "rejected")
    ):
        projection["remote_state_impact"] = "remote_unchanged"
    if projection is not None and reconcile_required:
        # 保留防重复执行的恢复语义，但主错误仍是已证实的具体失败原因。
        projection.update({
            "reconcile_required": True, "retryability": "manual_only",
            "remote_state_impact": "unknown", "next_action": "manual_reconcile",
        })
        if projection["code"] in _TEAM_RECEIPT_MISSING_CAUSES:
            # 回执未知需要重跑前核对，不永久阻断 Team 批量任务的人工重跑。
            projection.update(retryability="conditional", next_action="retry_with_reconcile")
    sales_task_key = str(task_type or "").strip().lower()
    stored_sales_code = str(summary_data.get("cause_code") or "").strip()
    if (
        sales_task_key in {"sales_sync", "sales_listing"}
        and stored_sales_code
        and stored_sales_code == str(error_code or "").strip()
        and stored_sales_code not in SALES_ERROR_DETAILS
        and stored_sales_code not in _SALES_CONTEXT_ERROR_DETAILS
        and projection is not None
    ):
        # 未登记销售码只保留原始证据，不能被诊断兜底码替换或猜成具体销售原因。
        projection["error_code"] = stored_sales_code
        projection["original_error_code"] = stored_sales_code
    return projection


__all__ = [
    "ErrorCode",
    "REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES",
    "SALES_ERROR_DETAILS",
    "TaskErrorCode",
    "classify_task_error",
    "is_request_unknown",
    "stable_error_code",
    "safe_registration_diagnostics",
    "registration_diagnostic_cause_code",
]
