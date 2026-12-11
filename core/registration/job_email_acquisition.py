"""为待执行注册任务准备身份资料并领取批次邮箱。"""

import logging

from core import db

logger = logging.getLogger("core.registration_service")


def _random_display_name() -> str:
    """生成符合 OpenAI 限制的英文字母显示名。"""
    from core.registration.name_samples import random_display_name

    return random_display_name()


def _release_rejected_batch_email(email: str, *, batch_id: str, job_id: int) -> None:
    """释放本次领取但已被批次去重拒绝的邮箱租约。"""
    try:
        from core.email.provider import release_email

        release_email(
            email,
            status="available",
            note=f"注册批次 {batch_id} 已使用该邮箱，任务 #{job_id} 改领新邮箱",
        )
    except Exception:
        logger.exception(
            "[Service] 释放批次重复邮箱失败: batch_id=%s job_id=%s email=%s",
            batch_id,
            job_id,
            email,
        )


def _prepare_registration_args(
    email_source: str | None = None,
    *,
    batch_id: str | None = None,
    job_id: int | None = None,
    owner_kind: str | None = None,
    owner_id: str | int | None = None,
    acquisition_id: str | None = None,
) -> tuple[str, str, str]:
    """复用 CLI 的默认规则，为旧 Web 任务入口补齐注册参数。"""
    from core.registration import service

    # 用模块属性读，支持 WebUI 热加载
    from config import register as _r, email as _e
    from core.email.provider import acquire_email
    from core.registration.profile_utils import generate_random_birthday

    email = str(getattr(_r, "REGISTER_EMAIL", "") or "").strip()
    name = str(getattr(_r, "REGISTER_NAME", "") or "").strip()
    # WebUI/配置里有时会把空值存成 "-"，这不是合法 OpenAI 显示名，按空处理并自动生成
    if name in {"-", "—", "无", "空", "none", "None", "null", "NULL"}:
        name = ""

    if not name:
        # 手动模式也自动生成显示名，减少配置负担
        name = service._random_display_name()

    birthday = generate_random_birthday()

    # 邮箱领取会把池状态置为 used，因此放在所有其他准备逻辑之后。
    # 同一注册批次的 claim 历史即使任务失败也保留，避免释放回池的邮箱被批次内
    # 后续任务再次领取。重复候选暂时保持租约，先领取到新地址后再释放，避免本地
    # 邮箱池按 id 排序时反复拿到同一候选。
    normalized_batch_id = str(batch_id or "").strip()
    rejected: list[str] = []
    rejected_keys: set[str] = set()
    try:
        if email:
            if normalized_batch_id and not db.claim_registration_batch_email(
                normalized_batch_id,
                email,
                job_id=job_id,
                email_source=email_source,
            ):
                raise RuntimeError(
                    f"注册批次 {normalized_batch_id} 已使用邮箱，不能重复提交：{email}"
                )
        elif _e.USE_EMAIL_SERVICE:
            attempt = 0
            while not email:
                attempt += 1
                acquire_kwargs = {
                    "batch_id": normalized_batch_id or None,
                    "job_id": job_id,
                }
                # Remail 付费领取必须有 root owner 与稳定 acquisition_id；
                # 旧的无身份入口只继续支持非付费邮箱来源，不能静默生成临时 ID。
                from core.email.provider import requires_acquisition_identity

                if (requires_acquisition_identity(str(email_source or "").strip().lower())
                        or owner_kind is not None or owner_id is not None or acquisition_id is not None):
                    if not owner_kind or owner_id is None or not str(acquisition_id or "").strip():
                        raise RuntimeError("付费邮箱注册领取缺少稳定 owner/acquisition_id，已停止下单")
                    acquire_kwargs.update({
                        "owner_kind": owner_kind,
                        "owner_id": owner_id,
                        "acquisition_id": str(acquisition_id).strip(),
                    })
                candidate = str(acquire_email(email_source, **acquire_kwargs) or "").strip()
                if not candidate:
                    raise RuntimeError("邮箱来源返回空地址，无法继续注册")
                try:
                    accepted = not normalized_batch_id or db.claim_registration_batch_email(
                        normalized_batch_id,
                        candidate,
                        job_id=job_id,
                        email_source=email_source,
                    )
                except Exception:
                    _release_rejected_batch_email(
                        candidate,
                        batch_id=normalized_batch_id or f"job-{job_id or 0}",
                        job_id=int(job_id or 0),
                    )
                    raise
                if accepted:
                    email = candidate
                    break
                candidate_key = str(candidate or "").strip().lower()
                if candidate_key in rejected_keys:
                    raise RuntimeError(
                        f"注册批次 {normalized_batch_id} 的邮箱来源重复返回同一候选，"
                        f"无法领取新邮箱：{candidate}"
                    )
                rejected_keys.add(candidate_key)
                rejected.append(candidate)
                logger.warning(
                    "[Job %s] 批次邮箱重复，改领新邮箱: batch_id=%s email=%s attempt=%s",
                    job_id or "-",
                    normalized_batch_id,
                    candidate,
                    attempt,
                )
                # 拒绝的候选会保持 used，直到拿到新地址后才释放，因此邮箱池不会
                # 反复返回同一个地址；循环会一直尝试到池确实没有可用邮箱为止。
        else:
            raise RuntimeError(
                "手动模式未配置邮箱。请在 WebUI 配置页设置 REGISTER_EMAIL，"
                "或开启 USE_EMAIL_SERVICE 并从邮箱池领取。"
            )
    finally:
        for duplicate in rejected:
            _release_rejected_batch_email(
                duplicate,
                batch_id=normalized_batch_id or f"job-{job_id or 0}",
                job_id=int(job_id or 0),
            )

    return email, name, birthday
