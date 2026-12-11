"""读取和组织一个注册作业的原始账号事实。"""

import logging

from core import db
from core.registration.attempt_identity import (
    _attempt_id_for_job,
    _root_job_id_for_job,
)

logger = logging.getLogger("core.registration_service")


def _account_for_job(job: dict) -> dict | None:
    from core.registration import service

    email = str(job.get("email") or "").strip()
    if _attempt_id_for_job(job) is not None:
        from core.storage.registration.account_links import registration_account_link

        attempt, read_failed = service._read_linked_attempt_for_job(job)
        root_id = _root_job_id_for_job(job)
        root = job if root_id == int(job.get("id") or 0) else db.get_job(root_id)
        link = registration_account_link(job, root, attempt) if not read_failed else None
        if link is None:
            return None
        email, linked_account_id = link
        if linked_account_id is not None:
            account = db.get_account(linked_account_id)
            return account if account and str(account.get("email") or "").strip().casefold() == email else None
        # 有 Attempt 的任务只采用显式账号归属；同邮箱的其他注册不能替它建关联。
        return None
    account_id = job.get("account_id")
    if account_id is not None:
        try:
            account = db.get_account(int(account_id))
            if account is not None and (
                not str(job.get("email") or "").strip()
                or str(account.get("email") or "").strip().casefold() == str(job["email"]).strip().casefold()
            ):
                return account
        except (TypeError, ValueError):
            pass
        return None
    batch_id = str(job.get("batch_id") or "").strip()
    if batch_id and email:
        try:
            # 同批次重复邮箱说明当前任务无法唯一对应到账号；不能因为另一个任务
            # 后来用同一地址建号，就把本任务误判成“已有账号，仅补跑 Codex”。
            if db.count_registration_jobs_by_batch_email(batch_id, email) > 1:
                logger.warning(
                    "[Service] 同批次邮箱关联不唯一，忽略按邮箱回查账号: batch_id=%s email=%s job_id=%s",
                    batch_id,
                    email,
                    job.get("id"),
                )
                return None
        except Exception:
            logger.exception(
                "[Service] 检查同批次邮箱唯一性失败，忽略按邮箱回查账号: batch_id=%s job_id=%s",
                batch_id,
                job.get("id"),
            )
            return None
    return db.get_account_by_email(email) if email else None


def _enrich_account_registration_state(account: dict | None) -> dict | None:
    """Attach normalized Attempt state for an actual resume decision.

    This is deliberately opt-in at execution boundaries. Retry-info list
    projections must stay query-bounded and therefore only use fields already
    present on the account row.
    """
    if not account or str(account.get("access_token") or "").strip():
        return account
    account_id = account.get("id")
    if account_id is None:
        return account
    try:
        from core.storage import registration as registration_store

        attempt = registration_store.get_latest_attempt_by_account(int(account_id))
    except Exception:
        return account
    return _with_registration_state(account, attempt)


def _with_registration_state(account: dict, attempt: dict | None) -> dict:
    if not attempt:
        return account
    enriched = dict(account)
    enriched["registration_target_status"] = attempt.get("target_status")
    enriched["registration_remote_account_state"] = attempt.get("remote_account_state")
    enriched["registration_checkpoint"] = enriched.get("registration_checkpoint") or attempt.get("checkpoint")
    return enriched


def _restore_remail_registration_resume_context(
    *,
    email: str,
    registration_root_id: int,
    acquisition_id: str,
):
    """恢复 registration_resume 的原 Remail 上下文。

    优先读取注册根任务对应的持久领取意图；只有旧数据已经把 service token
    （或原订单号）保存到账号私有字段时，才允许在缺少意图的情况下恢复。这里
    不调用按邮箱搜索订单的兼容入口，避免重启后把同邮箱的其他订单误认成原订单。
    """
    address = str(email or "").strip()
    stable_id = str(acquisition_id or "").strip()
    if not address or not stable_id:
        raise RuntimeError("待邮箱验证账号缺少稳定 Remail 领取身份，无法继续验证")

    from core.storage.email import remail_orders

    intent = remail_orders.get_intent(stable_id, private=True)
    if intent:
        if (
            str(intent.get("owner_kind") or "") != "registration_root"
            or str(intent.get("owner_id") or "") != str(registration_root_id)
            or str(intent.get("acquisition_id") or "") != stable_id
        ):
            raise RuntimeError("原 Remail 领取意图与注册根任务不匹配，不能继续验证")
        from core.email.remail.order_coordinator import RemailOrderCoordinator

        coordinator = RemailOrderCoordinator()
        durable_account = coordinator._account_from_intent(intent)
        if not durable_account and str(intent.get("supplier_identity_ref") or "") != coordinator._supplier_ref():
            raise RuntimeError("原 Remail 订单供应商身份与当前配置不匹配，不能继续验证")
        from core.email.provider import restore_existing_remail_order
        account = restore_existing_remail_order(intent)
    else:
        # 旧账号没有 remail_order_intents 时，只接受账号私有保存的 token/order_no。
        # restore_account_context 默认禁止按邮箱搜索最新订单。
        from core.email.remail.client import restore_account_context

        account = restore_account_context(address)
        if account is None:
            raise RuntimeError("原 Remail 领取意图和账号私有取件凭据均不存在，不能按邮箱猜测订单")

    if str(account.email or "").strip().casefold() != address.casefold():
        raise RuntimeError("原 Remail 订单邮箱与待验证账号不匹配，不能继续")
    return account
