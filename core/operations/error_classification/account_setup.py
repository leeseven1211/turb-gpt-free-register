"""密码恢复与邮箱换绑的错误投影。"""
from __future__ import annotations

import re
from typing import Any

from .codes import TaskErrorCode
from .projection import _error_projection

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
