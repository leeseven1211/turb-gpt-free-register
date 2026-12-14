# -*- coding: utf-8 -*-
"""
邮箱来源调度层。

EMAIL_SOURCE 支持单个或多个来源：
    "outlook"
    "cloudflare_domain"   # 自有域名 + QQ IMAP
    "cloudflare"          # Cloudflare Worker 临时邮箱
    "email_butler"        # Email Butler 通用 /v1 API
    "generic_api"
    "gptmail"
    "mailnest"
    "cloudmail"
    "remail"
    "icloud_hide"
    "outlook,generic_api,mailnest,cloudmail"          # WebUI 可选来源列表
    ["outlook", "generic_api", "mailnest", "cloudmail"]  # 也兼容列表写法

WebUI 注册任务始终传入一个明确来源并严格使用。未传 source 的 CLI/兼容调用仍按
EMAIL_SOURCE 顺序尝试，以免破坏旧入口。
"""
import logging
from typing import Iterable

logger = logging.getLogger('core.email_provider')

_VALID_SOURCES = ("outlook", "generic_api", "cloudflare_domain", "cloudflare", "email_butler", "gptmail", "mailnest", "cloudmail", "remail", "mailcode", "xigua", "icloud_hide")
EMAIL_SOURCE_LABELS = {
    "outlook": "Outlook 邮箱池",
    "generic_api": "通用 API 邮箱",
    "cloudflare_domain": "Cloudflare 域名邮箱",
    "cloudflare": "Cloudflare 临时邮箱",
    "email_butler": "Email Butler 导入邮箱",
    "gptmail": "GPTMail",
    "mailnest": "MailNest",
    "cloudmail": "CloudMail",
    "remail": "Remail",
    "mailcode": "域名邮箱 MailCode",
    "xigua": "西瓜邮箱",
    "icloud_hide": "iCloud 隐藏邮箱",
}

# 注册驱动只接收邮箱字符串；任务执行时记住明确选择的来源，避免临时邮箱在
# 配置顺序变化或进程缓存存在时被错误识别为其他来源。
_EMAIL_SOURCE_HINTS: dict[str, str] = {}


def parse_email_sources(value=None) -> list[str]:
    """把 EMAIL_SOURCE 解析为有序来源列表，去重并过滤空值。"""
    if value is None:
        from config import email as _email_cfg
        value = _email_cfg.EMAIL_SOURCE
    if isinstance(value, str):
        raw = value.replace(";", ",").replace("|", ",").split(",")
    elif isinstance(value, Iterable):
        raw = list(value)
    else:
        raw = [value]

    out: list[str] = []
    for item in raw:
        s = str(item or "").strip().strip('"\'')
        if not s:
            continue
        if s not in _VALID_SOURCES:
            logger.warning(f"[EmailProvider] 未知邮箱来源 {s!r}，已忽略")
            continue
        if s not in out:
            out.append(s)
    return out or ["outlook"]


def validate_email_source(source: str) -> str:
    """校验任务明确选择的单个邮箱来源，不接受逗号分隔和静默回退。"""
    selected = str(source or "").strip().strip('"\'').lower()
    if not selected:
        raise ValueError("请选择本次注册使用的邮箱来源")
    if any(separator in selected for separator in (",", ";", "|")):
        raise ValueError("每个注册批次只能明确选择一个邮箱来源")
    if selected not in _VALID_SOURCES:
        raise ValueError(f"不支持的邮箱来源: {selected}")
    return selected


def requires_acquisition_identity(source: str) -> bool:
    """旧远端意图仍需稳定身份；本地直接调用会在领取事务生成身份。"""
    return source in {"remail", "mailcode", "xigua"}


def remember_email_source(email: str, source: str) -> str:
    """记录任务已明确选择的邮箱来源，供同一任务链后续恢复使用。"""
    address = str(email or "").strip()
    if not address:
        raise ValueError("邮箱不能为空")
    selected = validate_email_source(source)
    _EMAIL_SOURCE_HINTS[address.lower()] = selected
    return selected


def _is_configured_manual_email(email: str) -> bool:
    """手动配置的固定邮箱不依赖邮箱池上下文，也必须原样重跑。"""
    try:
        from config import register as _register_cfg

        configured = str(getattr(_register_cfg, "REGISTER_EMAIL", "") or "").strip()
    except Exception:
        configured = ""
    return bool(configured and configured.lower() == str(email or "").strip().lower())


def _require_retained_local_email(row: dict | None, email: str, source: str) -> None:
    from core.email.resource_lifetime import require_usable
    require_usable(row or {})
    status = str((row or {}).get("status") or "").strip().lower()
    if status != "used":
        raise RuntimeError(
            f"原注册邮箱不再处于保留状态（source={source}, status={status or 'unknown'}），"
            "不能改用其他邮箱重跑"
        )


def _pick_from_source(
    source: str,
    *,
    batch_id: str | None = None,
    job_id: int | None = None,
    owner_kind: str | None = None,
    owner_id: str | int | None = None,
    acquisition_id: str | None = None,
    legacy_remail_compatibility: bool = False,
) -> str:
    from core.email import derivation as email_derivation
    from core.email.inventory import LocalEmailInventoryError, TABLES

    if acquisition_id and email_derivation.store.find_allocation(acquisition_id=acquisition_id):
        return email_derivation.acquire_address(
            source, owner_kind=owner_kind, owner_id=owner_id, acquisition_id=acquisition_id, job_id=job_id)
    if source not in TABLES:
        raise LocalEmailInventoryError("local_inventory_source_required", "新注册只从本地邮箱列表领取，请先手动导入")
    kwargs = dict(batch_id=batch_id, job_id=job_id, owner_kind=owner_kind, owner_id=owner_id, acquisition_id=acquisition_id)
    if source == "email_butler":
        from core.email.email_butler.client import pick_local_account
        return pick_local_account(**kwargs).email
    if source == "icloud_hide":
        from core.email.icloud_hide.client import pick_account
        return pick_account(**kwargs).email
    if source == "outlook":
        from core.email.outlook.client import pick_account
        return pick_account(**kwargs).email
    if source == "generic_api":
        from core.email.generic_api.client import pick_account
        return pick_account(**kwargs).email
    from core.email.cloudflare_domain.client import pick_domain_email
    return pick_domain_email(**kwargs)


def acquire_email(
    source: str | None = None,
    *,
    batch_id: str | None = None,
    job_id: int | None = None,
    owner_kind: str | None = None,
    owner_id: str | int | None = None,
    acquisition_id: str | None = None,
    legacy_remail_compatibility: bool = False,
) -> str:
    """领取邮箱；任务传入 source 时严格使用该来源，不自动切换平台。"""
    explicit = source is not None
    from core.email.inventory import TABLES
    sources = [validate_email_source(source)] if explicit else [item for item in parse_email_sources() if item in TABLES]
    if not sources:
        sources = list(TABLES)
    last_exc: Exception | None = None
    for source in sources:
        try:
            kwargs = {"batch_id": batch_id, "job_id": job_id}
            if owner_kind is not None or owner_id is not None or acquisition_id is not None:
                kwargs.update(owner_kind=owner_kind, owner_id=owner_id, acquisition_id=acquisition_id)
            if legacy_remail_compatibility:
                kwargs["legacy_remail_compatibility"] = True
            email = _pick_from_source(source, **kwargs)
            remember_email_source(email, source)
            logger.info(f"[EmailProvider] 使用邮箱来源: {source}, email={email}")
            return email
        except Exception as exc:
            if source in {"mailcode", "xigua"}:
                # 付费供应商的普通失败仍可由原任务重跑；本次领取不跨平台重购。
                raise
            # 邮箱下单结果不明时必须保留核验状态，不能包装成普通失败或换平台。
            if getattr(exc, "request_unknown", False) or getattr(exc, "identity_locked", False):
                raise
            last_exc = exc
            logger.warning(f"[EmailProvider] 来源 {source} 领取邮箱失败: {type(exc).__name__}: {exc}")
            if explicit:
                break
            continue
    if explicit:
        raise RuntimeError(f"所选邮箱来源 {sources[0]} 领取失败: {last_exc}")
    raise RuntimeError(f"所有邮箱来源均领取失败: {sources}; last={last_exc}")


def resolve_email_source(email: str, *, fallback: bool = True) -> str | None:
    """根据邮箱在各池中的归属判断实际来源；可禁止按当前配置猜测。"""
    from core.email.derivation import find_binding

    binding = find_binding(email)
    if binding is not None:
        return str(binding["source"])
    registered_source = _registered_email_source(email)
    if registered_source:
        return registered_source

    from core.storage.email.butler_identity_reads import local_claim
    from core.email.inventory import find_local_email
    stable = local_claim(str(email or '').strip().lower())
    if stable:
        return str(stable['source'])
    local = find_local_email(email)
    if local:
        return local[0]

    hinted_source = _EMAIL_SOURCE_HINTS.get(str(email or "").strip().lower())
    if hinted_source:
        return hinted_source

    from core.storage.email import provider_orders as mail_provider_orders
    try:
        durable_source = mail_provider_orders.find_source(email)
    except Exception:
        durable_source = None
    if durable_source:
        return durable_source

    from core.email.gptmail.client import get_account_context as get_gptmail_context
    if get_gptmail_context(email):
        return "gptmail"
    from core.email.cloudflare.client import get_account_context as get_cf_context
    if get_cf_context(email):
        return "cloudflare"
    from core.email.email_butler.client import get_account_context as get_email_butler_context
    if get_email_butler_context(email):
        return "email_butler"
    from core.email.mailnest.client import get_account_context as get_mailnest_context
    if get_mailnest_context(email):
        return "mailnest"
    from core.email.cloudmail.client import get_account_context as get_cloudmail_context
    if get_cloudmail_context(email):
        return "cloudmail"
    from core.email.remail.client import get_account_context as get_remail_context
    if get_remail_context(email):
        return "remail"
    from core.email.icloud_hide.client import get_account_context as get_icloud_context
    if get_icloud_context(email):
        return "icloud_hide"

    from core import db
    if db.get_generic_api_email_by_email(email):
        return "generic_api"
    if db.get_outlook_by_email(email):
        return "outlook"
    from core.storage.email.provider_inventory import contains_domain_email
    if contains_domain_email(email):
        return "cloudflare_domain"
    # 兜底：如果域名匹配 EMAIL_DOMAIN，则按域名邮箱处理
    try:
        from config import email as _email_cfg
        domain = (_email_cfg.EMAIL_DOMAIN or "").lower().strip()
        if domain and domain != "-" and email.lower().endswith("@" + domain):
            return "cloudflare_domain"
    except Exception:
        pass
    return parse_email_sources()[0] if fallback else None


from .provider_restore import (
    restore_existing_remail_order as restore_existing_remail_order,
    require_email_resource_usable as require_email_resource_usable,
    restore_email_context as restore_email_context,
    _registered_email_source as _registered_email_source,
)

from .provider_wait import (
    wait_for_otp as wait_for_otp,
)

from .provider_mutations import (
    retain_email as retain_email,
    mark_email_permanently_unusable as mark_email_permanently_unusable,
    email_material_line as email_material_line,
    release_email as release_email,
    release_email_if_unconsumed as release_email_if_unconsumed,
)
