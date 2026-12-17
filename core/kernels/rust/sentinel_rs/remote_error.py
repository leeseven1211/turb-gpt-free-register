"""原生诊断的展示边界。不把未知字段、响应原文或凭据带进任务。"""
from __future__ import annotations

import re

_ALLOWED = re.compile(r"[a-zA-Z0-9一-鿿 .,!?:'()，。！？：（）、’-]{1,180}")
_BLOCKED = (
    "bearer", "cookie", "secret", "password", "passwd", "authorization:", "proxy",
    "private", "api key", "token:", "token is:", "key:", "key is ", "otp:", "passcode:",
    "session:", "session-id", "sessionid", "session id", "密钥", "密码", "令牌",
    "落地判定为已有账号", "订单结果待核验",
)
_SINGLE_WORD = {
    "expired", "forbidden", "unauthorized", "denied", "invalid", "unavailable",
    "timeout", "rejected", "blocked", "failed", "conflict",
}
_KNOWN_EXPLANATIONS = {
    "incorrect password", "invalid password", "invalid email or password", "incorrect email or password",
    "密码错误", "邮箱或密码错误", "令牌已过期",
}
_PLAN_LOCAL = (
    "套餐查询超时", "套餐查询网络错误", "套餐查询限速等待失败", "strict_replay_device_id_changed",
    "套餐响应缺少可解析的 accounts 对象", "响应不是 JSON 对象",
)
_QUOTA_LOCAL = ("额度查询网络错误", "额度查询超时", "额度响应不是 JSON 对象")
_DETAIL = "，远端说明="


def safe_detail(value: object) -> str | None:
    """只接受原生端筛选过的中英文短句，旧内核缺少字段时留空。"""
    if not isinstance(value, str) or not _ALLOWED.fullmatch(value):
        return None
    text = " ".join(value.split())
    lower = text.lower()
    if lower.rstrip(".。") in _KNOWN_EXPLANATIONS:
        return text
    normalized = lower.replace("：", ":").replace(" :", ":")
    if not text or any(marker in normalized for marker in _BLOCKED):
        return None
    if sum(char.isdigit() for char in text) >= 4 or re.search(r"\.[a-zA-Z0-9]", text):
        return None
    groups = 0
    for word in re.findall(r"[A-Za-z0-9-]+", text):
        groups = groups + 1 if len(word) == 4 else 0
        if groups >= 4 or (groups >= 3 and not re.search("[a-z]", word)):
            return None
        if (len(word) >= 20 or (len(word) >= 8 and not re.search("[a-z]", word))
                or (len(word) >= 6 and (re.search("[0-9]", word) or re.search("[A-Z]", word[1:])))):
            return None
    bare = text.strip(".,!?:'()-")
    if not bare or (re.fullmatch(r"[A-Za-z0-9-]+", bare) and bare.lower() not in _SINGLE_WORD):
        return None
    return text


def explain(message: str, detail: object) -> str:
    text = safe_detail(detail)
    return f"{message}{_DETAIL}{text}" if text else message


def http_failure(value: object, *, expected_status: int | None = None) -> str | None:
    """重建带状态的失败说明，拒绝未知前缀和伪造的第二份状态。"""
    if not isinstance(value, str):
        return None
    prefix, _, detail = value.removesuffix("（AT已过期/失效，请手动查活刷新）").partition(_DETAIL)
    match = re.fullmatch(r"(?:bootstrap\.[a-z_]+: |额度查询 )?HTTP ([1-5][0-9]{2})", prefix)
    if not match or (expected_status is not None and int(match[1]) != expected_status):
        return None
    return explain(f"HTTP {match[1]}", detail)


def valid_status(value: object) -> int | None:
    return value if type(value) is int and 100 <= value <= 599 else None


def plan_failure(value: object, status: int | None, *, quota: bool = False) -> str:
    """无有效 HTTP 错误时只接受内核约定的本地原因。"""
    if status is not None and status >= 300:
        reason = http_failure(value, expected_status=status) or f"HTTP {status}"
        if quota:
            return f"额度查询 {reason}" + ("（AT 已过期/失效）" if status == 401 else "")
        return reason + ("（AT已过期/失效，请手动查活刷新）" if status == 401 else "")
    if isinstance(value, str) and value in (_QUOTA_LOCAL if quota else _PLAN_LOCAL):
        return value
    return "额度查询失败" if quota else "套餐查询失败"


def progress_failure(stage: str, value: object) -> str | None:
    """核心注册和后处理失败的远端文字只能进入展示字段。"""
    if stage in {"authenticate", "auth_redirect", "login_password", "email_otp", "profile"}:
        return http_failure(value)
    if stage in {"plan_check", "bootstrap"}:
        if reason := http_failure(value):
            return reason
        if value in _PLAN_LOCAL:
            return value
        if isinstance(value, str) and re.fullmatch(
            r"bootstrap\.[a-z_]+: (?:strict_replay_device_id_changed|timeout|transport_error|requirements_token_failed)",
            value,
        ):
            return value
        return "预热失败" if stage == "bootstrap" else "套餐查询失败"
    return value if isinstance(value, str) else None
