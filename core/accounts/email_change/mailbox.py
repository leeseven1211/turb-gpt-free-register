"""换绑目标邮箱的领取、重复号回收和使用确认。"""
from __future__ import annotations

import logging
from typing import Any, Mapping

from core.accounts.email_change.settings import EMAIL_CHANGE_MAX_DUPLICATE_TARGET_REACQUISITIONS
from core.email import provider as email_provider
from core.operations import task_gateway
from core.storage import accounts as db

logger = logging.getLogger('core.email_change_service')


def _release_unconsumed(email: str, account_id: int, error: str) -> None:
    if not email:
        return
    try:
        email_provider.release_email_if_unconsumed(
            email, note=f"账号 #{int(account_id)} 邮箱换绑失败: {str(error)[:240]}"
        )
    except Exception:
        logger.exception("邮箱换绑失败邮箱回收异常: account_id=%s", account_id)


def _acquire_email_change_target(
    context: Any,
    *,
    account_id: int,
    source: str,
    current_email: str,
) -> tuple[str, task_gateway.OperationResult | None]:
    """领取未登记的新邮箱；Email Butler 的已用目标先收口再有限重领。"""
    duplicate_count = 0
    while True:
        context.checkpoint()
        from core.email import derivation as email_derivation
        from core.email.provider import requires_acquisition_identity

        snapshot = getattr(context, "config_snapshot", None)
        snapshot = snapshot if isinstance(snapshot, Mapping) else {}
        raw_sources = snapshot.get("email_derivation_sources", "")
        sources = raw_sources.replace(";", ",").split(",") if isinstance(raw_sources, str) else list(raw_sources or [])
        policy = {
            "enabled": bool(snapshot.get("email_derivation_enabled", False)),
            "sources": [str(value).strip() for value in sources if str(value).strip()],
            "max_children": int(snapshot.get("email_derivation_max_children", 3)),
            "tag_length": int(snapshot.get("email_derivation_tag_length", 6)),
        }
        run_data = context.run.get("data") if isinstance(context.run, Mapping) and isinstance(context.run.get("data"), Mapping) else {}
        acquisition_id = str(run_data.get("remail_acquisition_id") or "").strip() or None
        if source == "email_butler" and acquisition_id and duplicate_count:
            # A positively identified, reported used target may advance to a
            # deterministic successor. Unknown claims never reach this step.
            acquisition_id = f"{acquisition_id}:duplicate:{duplicate_count}"
        supported_derivation = str(source or "").strip().lower() in email_derivation._SUPPORTED_SOURCES
        previous = email_derivation.store.find_allocation(acquisition_id=acquisition_id) if acquisition_id and supported_derivation else None
        from core.storage.accounts.email_change_submission import is_local_source
        if is_local_source(source) or requires_acquisition_identity(source) or email_derivation.enabled_for(source, policy=policy) or previous:
            if acquisition_id:
                with email_derivation.use_policy(policy):
                    target = str(email_provider.acquire_email(
                        source,
                        owner_kind="email_change",
                        owner_id=int(context.task_id),
                        acquisition_id=acquisition_id,
                    ) or "").strip()
            else:
                raise RuntimeError("邮箱换绑运行缺少稳定 acquisition_id，已保留原业务意图")
        else:
            target = str(email_provider.acquire_email(source) or "").strip()
        if not target:
            return "", task_gateway.OperationResult.failed(
                "邮箱池未返回新邮箱",
                {"cause_code": "email_change_target_unavailable", "account_id": account_id},
            )

        same_email = target.casefold() == str(current_email or "").strip().casefold()
        if same_email and source != "email_butler":
            reason = "领取到的邮箱与当前邮箱相同，已停止换绑"
            return target, task_gateway.OperationResult.failed(
                reason,
                {"cause_code": "email_change_same_email", "account_id": account_id},
            )

        owner = db.get_account_by_email(target)
        if not same_email and owner is None:
            return target, None
        if source != "email_butler":
            reason = "目标邮箱已被本地账号占用，已停止换绑"
            return target, task_gateway.OperationResult.failed(
                reason,
                {"cause_code": "email_change_target_in_use", "account_id": account_id},
            )

        owner_id = int((owner or {}).get("id") or account_id)
        try:
            email_provider.release_email(
                target,
                status="used",
                source=source,
                note=f"本地账号 #{owner_id} 已使用该邮箱",
            )
        except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
            raise
        except Exception as exc:
            logger.warning(
                "Email Butler 已登记邮箱标记为已使用失败: account_id=%s owner_id=%s error_type=%s",
                account_id,
                owner_id,
                type(exc).__name__,
            )
            reason = "Email Butler 未能将已登记目标邮箱标记为已使用，已停止换绑"
            return target, task_gateway.OperationResult.failed(
                reason,
                {
                    "cause_code": "email_change_target_in_use",
                    "account_id": account_id,
                    "target_account_id": owner_id,
                    "target_closeout_error_type": type(exc).__name__,
                },
            )

        context.report(
            stage="email",
            state="running",
            message="Email Butler 返回的邮箱已属于本地账号，已标记为已使用，正在重新领取",
            detail={"target_account_id": owner_id, "target_marked_used": True},
        )
        duplicate_count += 1
        if duplicate_count > EMAIL_CHANGE_MAX_DUPLICATE_TARGET_REACQUISITIONS:
            reason = f"连续领取到 {duplicate_count} 个本地已使用邮箱，已标记为已使用并停止换绑"
            summary = {
                "cause_code": "email_change_target_in_use",
                "account_id": account_id,
                "target_account_id": owner_id,
                "duplicate_targets_marked_used": duplicate_count,
            }
            context.report(stage="email", state="failed", message=reason, detail=summary)
            return target, task_gateway.OperationResult.failed(reason, summary)


def _finalize_consumed_email(email: str, account_id: int, source: str) -> dict[str, str]:
    """在换绑成功后把新邮箱收口为已使用，但不覆盖已确认的换绑结果。"""
    normalized_source = str(source or "").strip().lower()
    try:
        resolved_source = email_provider.release_email(
            email,
            status="used",
            source=normalized_source,
            note=f"账号 #{int(account_id)} 邮箱换绑成功",
        )
        return {
            "status": "success",
            "source": str(resolved_source or normalized_source),
        }
    except Exception as exc:
        # OpenAI 远端换绑和本地写回已经确认；供应商收口失败不能把已完成的
        # 换绑降级为 request_unknown，只保留无凭据的异常类型供任务中心追踪。
        logger.exception(
            "邮箱换绑成功后的邮箱收口失败: account_id=%s source=%s",
            account_id,
            normalized_source,
        )
        return {
            "status": "failed",
            "source": normalized_source,
            "error_type": type(exc).__name__,
        }
