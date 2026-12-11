"""任务列表错误短语目录：只压缩展示，不推断错误或改变执行策略。

目录中的短语均按 Unicode 字符计数限制为十个字符；完整诊断留在既有 error_info。
前端 JSON 由 tools/maintenance/generate_task_error_labels.py 生成，不另写原文匹配规则。
"""
from __future__ import annotations

import re
from typing import Any, Mapping

from .error_label_data import (
    aliases_account_and_workflow,
    aliases_mail_and_runtime,
    causes_account_and_integrations,
    causes_workflow_and_runtime,
    registration_device,
    sales,
    teams,
)

MAX_LABEL_LENGTH = 10
FALLBACK_LABEL = "原因未分类"

CODE_LABELS = {'account.deactivated': '账号已停用',
 'account.email_already_used': '邮箱已被使用',
 'account.email_matches_current': '邮箱未变化',
 'browser_unavailable_on_deployment': '浏览器未配置',
 'configuration.invalid': '配置无效',
 'configuration.missing': '配置缺失',
 'external.c2a.auth': '集成鉴权失败',
 'external.c2a.configuration': '集成配置无效',
 'external.c2a.confirmation': '集成回执未确认',
 'external.c2a.contract': '集成回执异常',
 'external.c2a.credential': '集成凭据异常',
 'external.c2a.http': '集成接口异常',
 'external.c2a.identity': '集成身份不符',
 'external.c2a.local_execution': '本地执行异常',
 'external.c2a.local_policy': '本地策略限制',
 'external.c2a.local_writeback': '本地写回未完成',
 'external.c2a.remote_rejected': '集成请求被拒',
 'external.c2a.safety': '远端策略待核验',
 'external.c2a.transport': '集成网络异常',
 'external.c2a.workflow': '平台授权需要交互',
 'external.email': '邮箱服务异常',
 'external.email.account_missing': '邮箱账号不存在',
 'external.email.email_butler_prepare': '邮箱准备失败',
 'external.email.service_unavailable': '邮箱服务不可用',
 'external.network': '网络服务异常',
 'external.network.mfa_transport': '双重验证网络异常',
 'external.network.registration_timeout': '注册认证超时',
 'external.openai': '上游服务异常',
 'external.openai.account_creation_rejected': '账号创建被拒',
 'external.openai.auth_reauth_required': '需要重新登录',
 'external.openai.auth_route_rejected': '授权路由被拒',
 'external.openai.credential_expired': '授权已失效',
 'external.openai.email_change_account_too_new': '账号注册时间不足',
 'external.openai.email_change_failed': '邮箱换绑失败',
 'external.openai.email_change_forbidden': '当前会话禁止换绑',
 'external.openai.email_change_incomplete': '邮箱换绑未完成',
 'external.openai.email_change_recent_login': '换绑认证失败',
 'external.openai.email_change_rejected': '邮箱换绑被拒',
 'external.openai.email_domain_rejected': '邮箱域名被拒',
 'external.openai.plan_forbidden': '套餐请求被拒',
 'external.openai.registration_rejected': '注册请求被拒',
 'external.proxy': '代理获取失败',
 'external.roxy': '浏览器服务异常',
 'external.roxy_capacity': '浏览器额度不足',
 'external.sub2api.auth': '集成鉴权失败',
 'external.sub2api.configuration': '集成配置无效',
 'external.sub2api.confirmation': '集成回执未确认',
 'external.sub2api.contract': '集成回执异常',
 'external.sub2api.credential': '集成凭据异常',
 'external.sub2api.http': '集成接口异常',
 'external.sub2api.identity': '集成身份不符',
 'external.sub2api.local_execution': '本地执行异常',
 'external.sub2api.local_policy': '本地策略限制',
 'external.sub2api.local_writeback': '本地写回未完成',
 'external.sub2api.remote_rejected': '集成请求被拒',
 'external.sub2api.safety': '远端策略待核验',
 'external.sub2api.transport': '集成网络异常',
 'internal.browser': '浏览器自动化异常',
 'internal.code': '本地代码错误',
 'internal.request_prepare': '请求准备失败',
 'internal.storage': '数据存储异常',
 'service.interrupted': '服务重启中断',
 'task.pending': '等待执行',
 'unknown.unclassified': '诊断证据不足',
 'user.interrupted': '任务已取消',
 'workflow.page_state': '页面未推进',
 'workflow.password_entry_not_hydrated': '密码页未加载',
 'workflow.password_entry_not_offered': '密码入口缺失',
 'workflow.password_entry_recovery_exhausted': '密码页恢复失败',
 'workflow.password_settings_entry_unavailable': '密码设置入口缺失',
 'workflow.retry_blocked': '原邮箱无法重试',
 'workflow.unsupported': '功能不支持',
 'workflow.verification': '验证流程失败'}

# 按原目录顺序合并，已生成的前端目录依赖该顺序。
CAUSE_CODE_LABELS = {
    **causes_account_and_integrations.CAUSE_CODE_LABELS,
    **causes_workflow_and_runtime.CAUSE_CODE_LABELS,
    **teams.CAUSE_CODE_LABELS,
    **sales.CAUSE_CODE_LABELS,
    **registration_device.CAUSE_CODE_LABELS,
}

# 显示码只关联规范原因码，短语改名只需修改对应原因。
DISPLAY_CODE_ALIASES = {
    **aliases_account_and_workflow.DISPLAY_CODE_ALIASES,
    **aliases_mail_and_runtime.DISPLAY_CODE_ALIASES,
    **teams.DISPLAY_CODE_ALIASES,
    **registration_device.DISPLAY_CODE_ALIASES,
}
DISPLAY_CODE_LABELS = {
    display: CAUSE_CODE_LABELS.get(code) or CODE_LABELS[code]
    for display, code in DISPLAY_CODE_ALIASES.items()
}
DISPLAY_CODE_LABELS.update(sales.DISPLAY_CODE_LABELS)

CATEGORY_LABELS = {'account': '账号异常',
 'auth': '认证异常',
 'browser': '浏览器异常',
 'c2a': '凭据导入异常',
 'configuration': '配置异常',
 'email': '邮箱验证异常',
 'external': '外部服务异常',
 'internal': '本地执行异常',
 'network': '网络异常',
 'sub2api': '凭据同步异常',
 'system': '任务协调异常',
 'unknown': '原因未分类',
 'user': '用户已停止',
 'workflow': '流程未完成'}

# 动态规则只读取已分类的结构化码，不读取 message/summary/raw。
# 规则模式同时兼容 Python re 与 JavaScript RegExp。
RULES: list[dict[str, Any]] = []
_CODE_FIELDS = ['cause_code', 'code', 'error_code']
_DISPLAY_FIELDS = ['cause_display_code', 'display_code']


def _rule(fields: list[str], pattern: str, label: str) -> None:
    RULES.append({'fields': fields, 'pattern': pattern, 'label': label})


_TRANSPORT_LABELS = {
    'proxy_dns': ('005', '代理解析失败'), 'dns': ('006', '域名解析失败'),
    'connect': ('007', '连接失败'), 'partial_response': ('018', '响应不完整'),
    'timeout': ('001', '请求超时'), 'tls': ('002', '加密连接失败'),
    'empty_response': ('052', '响应缺失'), 'send': ('055', '发送中断'),
    'connection': ('003', '连接中断'), 'certificate': ('004', '证书校验失败'),
    'proxy': ('097', '代理隧道失败'), 'error': ('000', '网络请求失败'),
}
_REQUEST_LABELS = {
    'team_auth': ('团队认证', 'NET-TEAM-AUTH', 'OA-TEAM-AUTH'),
    'network_preflight': ('预检', 'NET-PREFLIGHT', 'OA-PREFLIGHT'),
    'password_sentinel': ('密码预检', 'NET-SENTINEL', 'OA-SENTINEL'),
    'password_verify': ('密码', 'NET-PWD', 'OA-PWD'),
    'mfa_verify': ('双重验证', 'NET-MFA', 'OA-MFA'),
    'oauth_callback': ('回调', 'NET-CALLBACK', 'OA-CALLBACK'),
    'session_fetch': ('会话', 'NET-SESSION-READ', 'OA-SESSION'),
    'email_otp': ('收件', 'NET-MAILBOX', 'MAIL-OTP-HTTP'),
    'email_otp_send': ('发码', 'NET-OTP-SEND', 'OA-OTP-SEND'),
    'email_otp_validate': ('验码', 'NET-OTP-VALIDATE', 'OA-OTP-VALIDATE'),
    'roxy_at': ('浏览器', 'NET-ROXY-AT', 'OA-ROXY-AT'),
}
for _operation, (_request_label, _network_prefix, _http_prefix) in _REQUEST_LABELS.items():
    for _suffix, (_display_suffix, _transport_label) in _TRANSPORT_LABELS.items():
        _rule(_CODE_FIELDS, f'^{_operation}_transport_{_suffix}$', _request_label + _transport_label)
        _rule(_DISPLAY_FIELDS, f'^{_network_prefix}-{_display_suffix}$', _request_label + _transport_label)
    _rule(_CODE_FIELDS, f'^{_operation}_http_rejected$', _request_label + '请求被拒')
    _rule(_CODE_FIELDS, f'^{_operation}_http_error$', _request_label + '接口异常')

# HTTP 状态只能描述请求回执；401 不等于账号停用，超时不等于远端拒绝。
for _http_prefix, _request_label in {
    **{value[2]: value[0] for value in _REQUEST_LABELS.values()},
    'OA-REG': '注册', 'OA-AUTH': '授权',
}.items():
    for _status_pattern, _status_label in (
        ('401', '请求未授权'), ('403', '请求被禁止'), ('429', '请求受限流'),
        ('5[0-9]{2}', '服务端异常'), ('4[0-9]{2}', '接口异常'),
    ):
        _rule(_DISPLAY_FIELDS, f'^{_http_prefix}-{_status_pattern}$', _request_label + _status_label)

_rule(_CODE_FIELDS, '^[a-z][a-z0-9_]*_failure_diagnostics_missing$', '失败诊断缺失')
_rule(_CODE_FIELDS, '^[a-z][a-z0-9_]*_receipt_missing$', '执行回执缺失')
_rule(_CODE_FIELDS, '^password_recovery_database_[a-z0-9_]+$', '恢复检查点存储失败')
_rule(_CODE_FIELDS, '^workflow\\.password_recovery\\.[a-z0-9_]+$', '密码恢复流程异常')
_rule(_DISPLAY_FIELDS, '^SYS-DIAG-[A-Z0-9-]+$', '失败诊断缺失')
_rule(_DISPLAY_FIELDS, '^[A-Z][A-Z0-9-]*-RECEIPT(?:-[0-9]+)?$', '执行回执缺失')

LOOKUP_FIELDS = ('cause_display_code', 'cause_code', 'code', 'error_code', 'display_code')


def label_for_code(field: str, value: Any) -> str | None:
    """命中结构化细因才返回短语；未登记值留给上一级分类兜底。"""
    code = str(value or '').strip()
    if not code:
        return None
    if field in _DISPLAY_FIELDS:
        exact = DISPLAY_CODE_LABELS.get(code)
    else:
        exact = CAUSE_CODE_LABELS.get(code) or CODE_LABELS.get(code)
    if exact:
        return exact
    for rule in RULES:
        if field in rule['fields'] and re.search(rule['pattern'], code):
            return rule['label']
    return None


def short_error_label(info: Mapping[str, Any] | None) -> str:
    """将既有 error_info 压缩成分类短语；不修改记录、重试资格或远端状态。"""
    info = info if isinstance(info, Mapping) else {}
    for field in LOOKUP_FIELDS:
        found = label_for_code(field, info.get(field))
        if found:
            return found
    for field in ('category', 'source'):
        if found := CATEGORY_LABELS.get(str(info.get(field) or '')):
            return found
    return FALLBACK_LABEL


def label_catalog() -> dict[str, Any]:
    """前端使用相同有序规则，不能自行用原始错误文本重做分类。"""
    return {
        'version': 1, 'maxLength': MAX_LABEL_LENGTH, 'lookupFields': list(LOOKUP_FIELDS),
        'codeLabels': CODE_LABELS, 'causeCodeLabels': CAUSE_CODE_LABELS,
        'displayCodeLabels': DISPLAY_CODE_LABELS, 'categoryLabels': CATEGORY_LABELS,
        'rules': RULES, 'fallback': FALLBACK_LABEL,
    }
