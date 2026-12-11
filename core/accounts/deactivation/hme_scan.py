"""一次扫描共享 iCloud HME 邮箱，并按别名分别写回结果。"""
from __future__ import annotations

from core.accounts.deactivation import settings
from core.accounts.deactivation.hme_targets import _normalise_hme_entries
from core.accounts.deactivation.reporting import _checkpoint, _provider_failure_code, logger
from core.email.forward_imap import ForwardIMAPError
from core.email.forward_imap import scan_openai_deactivation_bulk as scan_hme_deactivation_bulk
from core.operations import task_gateway as account_task_store
from core.operations.diagnostics.adapters import accounts_health
from core.operations.runtime import OperationCancelled
from core.storage.accounts import deactivation_mail as mail_store


def _scan_hme_group(
    context,
    entries: list[dict],
    trigger: str,
    config_snapshot: dict | None = None,
) -> None:
    """Scan all HME aliases once and fan out terminal business results.

    The durable Run owns the shared mailbox lease through its anchor account.
    This function intentionally contains no queue or worker thread: one
    operation handler performs one read-only bulk IMAP search and records each
    alias independently so a missing result or a write error cannot erase the
    other aliases' evidence.
    """
    submitted_entries = entries
    entries = []
    active_stage = "preflight"
    processed: dict[int, str] = {}
    encountered = {}
    failure_code = None

    def terminal_diagnostic(status, *, code=None, exception=None):
        counts = {
            "total": len(entries),
            "succeeded": sum(value == "success" for value in processed.values()),
            "failed": sum(value == "failed" for value in processed.values()),
            "skipped": sum(value == "unsupported" for value in processed.values()),
            "cancelled": sum(value == "cancelled" for value in processed.values()),
            "pending": len(entries) - len(processed),
        }
        return accounts_health.scan_observation(
            status=status, stage=active_stage, source="icloud_hide", code=code,
            exception=exception, counts=counts, encountered=encountered,
        )

    def report_accounts(results: dict[int, dict]) -> None:
        if not results:
            return
        items = []
        for account_id, result in results.items():
            status = result["status"]
            item = {
                "account_id": account_id, "result_status": status,
                "message": "发现高置信度封号邮件" if result.get("detected") else
                    "未发现封号邮件" if status == "success" else
                    "当前邮箱服务不支持封号邮件扫描" if status == "unsupported" else
                    "封号邮件扫描已取消" if status == "cancelled" else "封号邮件扫描失败",
            }
            if result.get("error"):
                item["error"] = str(result["error"])[:500]
            items.append(item)
        detail = {
            "email_source": "icloud_hide",
            "scan_mode": settings._HME_SCAN_MODE,
            "account_count": len(items),
            "account_results": items,
            "completed_count": len(processed),
            **{f"{status}_count": sum(value == status for value in processed.values())
               for status in ("success", "unsupported", "failed", "cancelled")},
        }
        errors = [item["error"] for item in items if item.get("error")]
        if errors:
            detail["error"] = errors[-1]
        statuses = {item["result_status"] for item in items}
        level = "ERROR" if "failed" in statuses else "WARNING" if statuses & {"cancelled", "unsupported"} else "INFO"
        # 一个事件保存本块所有逐项结果，避免每个别名开启一个日志事务。
        # 块大小不超过 100，保证通用日志清洗的 120 项限制不会截掉任何明细。
        # 分块结果不代表共享扫描已完成；主阶段只由最终汇总收口。
        event = {
            "stage": active_stage, "message": f"已保存 {len(items)} 个 HME 别名扫描结果", "detail": detail,
            "event_type": f"note.{level.lower()}", "level": level,
        }
        try:
            context.report(**event)
        except (account_task_store.OperationLeaseLost, account_task_store.OperationSettlementPending, account_task_store.OperationSettlementConflict, account_task_store.OperationSettlementFenced):
            raise
        except Exception:
            # A reporting failure must not prevent the remaining aliases from
            # receiving their independent database result.
            logger.exception("[DeactivationMail] HME 分块结果事件写入失败")

    def mark_remaining(status: str, error: str) -> int:
        remaining = [entry for entry in entries if int(entry["account_id"]) not in processed]
        count = 0
        for offset in range(0, len(remaining), settings._HME_PAYLOAD_CHUNK_SIZE):
            block = remaining[offset:offset + settings._HME_PAYLOAD_CHUNK_SIZE]
            safe_error = str(error or "封号邮件扫描未完成")[:500]
            try:
                committed = mail_store.update_many({int(entry["account_id"]): {
                    "status": status, "trigger": trigger, "error": safe_error,
                } for entry in block})
            except (account_task_store.OperationLeaseLost, account_task_store.OperationSettlementPending,
                    account_task_store.OperationSettlementConflict, account_task_store.OperationSettlementFenced):
                raise
            except Exception:
                logger.exception("[DeactivationMail] HME 未完成账号集合状态写入失败")
                continue
            for account_id in committed:
                processed[account_id] = status
                count += 1
            report_accounts({account_id: {"status": status, "error": safe_error} for account_id in committed})
        return count

    try:
        context.report(stage="preflight", state="running", message="校验 HME 批量扫描账号与邮箱")
        entries = _normalise_hme_entries(submitted_entries)
        lookback_days = settings._snapshot_lookback_days(config_snapshot)
        _checkpoint(context, "批量读取 HME 邮箱前检查取消状态")
        if not entries:
            error = "iCloud HME 批量扫描缺少有效账号"
            context.report(stage="preflight", state="failed", message=error, level="ERROR")
            context.finish(
                status="failed", message=error, error=error,
                result_summary={"account_count": 0, "scan_mode": settings._HME_SCAN_MODE},
                diagnostic=terminal_diagnostic("failed", code="mailbox_scan_target_invalid"),
            )
            return
        for offset in range(0, len(entries), settings._HME_PAYLOAD_CHUNK_SIZE):
            _checkpoint(context, "写入 HME 批量运行状态前检查取消状态")
            mail_store.update_many({int(entry["account_id"]): {"status": "running", "trigger": trigger}
                for entry in entries[offset:offset + settings._HME_PAYLOAD_CHUNK_SIZE]})
        _checkpoint(context, "HME 批量扫描预检完成前检查取消状态")
        context.report(
            stage="preflight", state="success", message="HME 批量扫描预检通过",
            detail={"account_count": len(entries), "email_source": "icloud_hide", "lookback_days": lookback_days},
        )
        active_stage = "mailbox_scan"
        context.report(
            stage="mailbox_scan",
            state="running",
            message=f"一次读取 iCloud HME 共享邮箱并检索 {len(entries)} 个别名",
            detail={
                "account_count": len(entries),
                "email_source": "icloud_hide",
                "lookback_days": lookback_days,
                "scan_mode": settings._HME_SCAN_MODE,
            },
        )
        _checkpoint(context, "批量 HME 检索前检查取消状态")
        results = scan_hme_deactivation_bulk(
            [entry["email"] for entry in entries],
            lookback_days=lookback_days,
        )
        if not isinstance(results, dict):
            failure_code = "mailbox_scan_response_invalid"
            raise ForwardIMAPError("批量封号邮件扫描未返回结果映射")
        _checkpoint(context, "批量 HME 检索完成后确认取消状态")

        for offset in range(0, len(entries), settings._HME_PAYLOAD_CHUNK_SIZE):
            _checkpoint(context, "写回 HME 账号结果前检查取消状态")
            payloads = {}
            reasons = {}
            for entry in entries[offset:offset + settings._HME_PAYLOAD_CHUNK_SIZE]:
                account_id = int(entry["account_id"])
                result = results.get(entry["email"])
                if not isinstance(result, dict):
                    reasons[account_id] = "mailbox_scan_response_missing"
                    payload = {"status": "failed", "error": f"批量封号邮件扫描未返回账号结果: {account_id}"}
                elif result.get("ok", True) is False:
                    status = "unsupported" if result.get("error_code") == "signal_scan_unsupported" else "failed"
                    reasons[account_id] = _provider_failure_code(result.get("error_code"))
                    payload = {**result, "status": status, "error": str(result.get("error") or "该别名扫描失败")[:500]}
                    if status == "unsupported":
                        payload["preserve_checked_at"] = True
                else:
                    payload = {**result, "status": "success", "ok": True}
                payloads[account_id] = {**payload, "trigger": trigger}
            try:
                committed = mail_store.update_many(payloads)
            except (account_task_store.OperationLeaseLost, account_task_store.OperationSettlementPending,
                    account_task_store.OperationSettlementConflict, account_task_store.OperationSettlementFenced):
                raise
            except Exception as exc:
                error = f"账号结果写回失败: {type(exc).__name__}: {str(exc)[:300]}"
                payloads = {account_id: {"status": "failed", "trigger": trigger, "error": error} for account_id in payloads}
                reasons = {account_id: "mailbox_scan_local_commit_failed" for account_id in payloads}
                failure_code = "mailbox_scan_local_commit_failed"
                committed = mail_store.update_many(payloads)
                failure_code = None
            for account_id in committed:
                processed[account_id] = payloads[account_id]["status"]
                reason = reasons.get(account_id)
                if reason:
                    encountered[reason] = encountered.get(reason, 0) + 1
            report_accounts({account_id: payloads[account_id] for account_id in committed})
            if len(committed) != len(payloads):
                failure_code = "mailbox_scan_local_commit_failed"
                raise RuntimeError("部分 HME 账号不存在，未写入扫描结果")

        failed_count = sum(status == "failed" for status in processed.values())
        unsupported_count = sum(status == "unsupported" for status in processed.values())
        summary = {
            "account_count": len(entries),
            "completed_count": len(processed),
            "success_count": len(entries) - failed_count - unsupported_count,
            "failed_count": failed_count,
            "unsupported_count": unsupported_count,
            "partial_failure": bool(failed_count),
            "email_source": "icloud_hide",
            "scan_mode": settings._HME_SCAN_MODE,
            "validation_method": settings._HME_VALIDATION_METHOD,
        }
        if failed_count:
            error = f"{failed_count}/{len(entries)} 个 HME 别名扫描失败"
            context.report(stage="mailbox_scan", state="failed", message=error, level="ERROR", detail=summary)
            context.finish(status="failed", message=error, error=error, result_summary=summary,
                           diagnostic=terminal_diagnostic("failed", code="mailbox_scan_partial_failure"))
        elif unsupported_count:
            context.report(stage="mailbox_scan", state="skipped",
                message=f"{unsupported_count} 个账号的邮箱服务不支持封号邮件扫描", level="WARNING", detail=summary)
            status = "unsupported" if unsupported_count == len(entries) else "partial_success"
            context.finish(status=status, message="部分或全部邮箱服务不支持封号邮件扫描", result_summary=summary,
                           diagnostic=terminal_diagnostic(status, code="mailbox_scan_unsupported"))
        else:
            context.report(
                stage="mailbox_scan", state="success", message=f"已完成 {len(entries)} 个 HME 别名扫描",
                detail=summary,
            )
            context.finish(
                status="success",
                message=f"已完成 {len(entries)} 个 HME 别名扫描",
                result_summary=summary,
                diagnostic=terminal_diagnostic("success"),
            )
    except account_task_store.OperationLeaseLost:
        raise
    except OperationCancelled as exc:
        reason = str(exc) or "封号邮件扫描任务已取消"
        cancelled_count = mark_remaining("cancelled", reason)
        context.report(stage=active_stage, message=reason, event_type="note.warning", detail={"cancelled": True})
        context.finish(
            status="cancelled",
            message="封号邮件扫描任务已取消",
            error=reason,
            diagnostic=terminal_diagnostic("cancelled"),
            result_summary={
                "account_count": len(entries),
                "completed_count": len(processed) - cancelled_count,
                "cancelled_count": cancelled_count,
                "email_source": "icloud_hide",
                "scan_mode": settings._HME_SCAN_MODE,
            },
        )
    except (account_task_store.OperationSettlementPending, account_task_store.OperationSettlementConflict, account_task_store.OperationSettlementFenced):
        raise
    except Exception as exc:
        error = f"{type(exc).__name__}: {str(exc)[:500]}"
        failed_count = mark_remaining("failed", error)
        context.report(
            stage=active_stage, state="failed",
            message="HME 批量扫描预检失败" if active_stage == "preflight" else "iCloud HME 批量扫描失败",
            level="ERROR", detail={"error": error},
        )
        context.finish(
            status="failed",
            message="iCloud HME 批量扫描失败",
            error=error,
            diagnostic=terminal_diagnostic(
                "failed", code=failure_code or (_provider_failure_code(getattr(exc, "error_code", None))
                                               if isinstance(exc, ForwardIMAPError) else "task_failure_diagnostics_missing"),
                exception=exc,
            ),
            result_summary={
                "account_count": len(entries),
                "completed_count": len(processed) - failed_count,
                "failed_count": failed_count,
                "partial_failure": bool(failed_count and failed_count < len(entries)),
                "email_source": "icloud_hide",
                "scan_mode": settings._HME_SCAN_MODE,
                "validation_method": settings._HME_VALIDATION_METHOD,
            },
        )
