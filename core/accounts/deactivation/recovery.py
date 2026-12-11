"""恢复中断的封号邮件扫描投影。"""
from __future__ import annotations

from datetime import datetime, timezone

from core.accounts.deactivation import settings
from core.accounts.deactivation.hme_targets import _hme_entries_from_run_data
from core.accounts.deactivation.reporting import logger
from core.storage import records as record_store
from core.storage.accounts import deactivation_mail as mail_store
from core.storage.operations import runtime as operation_runtime_store


def _parse_time(value: object) -> datetime | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _local_time(value: object) -> datetime | None:
    """把账号兼容投影里的本地无时区时间转换成 UTC。"""
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.now().astimezone().tzinfo)
    return parsed.astimezone(timezone.utc)


def _projection_was_requeued_after_recovery(account: dict, run: dict) -> bool:
    """避免旧 Run 的恢复结果覆盖恢复后重新入队的扫描。"""
    recovered_at = _parse_time(run.get("completed_at"))
    if recovered_at is None:
        return False
    return any(
        (timestamp := _local_time(account.get(key))) is not None and timestamp > recovered_at
        for key in (
            "deactivation_mail_scan_queued_at",
            "deactivation_mail_scan_started_at",
        )
    )


_INTERRUPTED_SCAN_ERROR = "WebUI 重启导致封号邮件扫描中断，请重新扫描"


def reconcile_interrupted_scans(*, limit: int = 500) -> int:
    """清理 worker 重启留下的封号邮件扫描投影，不覆盖后续新任务。"""
    runs = operation_runtime_store.list_interrupted_runtime_runs(
        task_type="deactivation_mail",
        recovery_reason="worker_restart",
        limit=limit,
    )
    repaired = 0
    for run in runs:
        run_repaired = 0
        data = run.get("data") if isinstance(run.get("data"), dict) else {}
        if bool(data.get("bulk")):
            entries = _hme_entries_from_run_data(data)
        elif run.get("account_id") is not None:
            entries = [{"account_id": int(run["account_id"])}]
        else:
            entries = []
        for offset in range(0, len(entries), settings._HME_PAYLOAD_CHUNK_SIZE):
            block = entries[offset:offset + settings._HME_PAYLOAD_CHUNK_SIZE]
            with record_store.transaction() as conn:
                accounts = mail_store.load_many([int(entry["account_id"]) for entry in block], conn=conn)
                changes = {}
                for account_id, account in accounts.items():
                    if str(account.get("deactivation_mail_scan_status") or "") not in {"queued", "running"}:
                        continue
                    if _projection_was_requeued_after_recovery(account, run):
                        continue
                    changes[account_id] = {"status": "failed", "trigger": str(run.get("trigger") or "scheduled"),
                        "error": _INTERRUPTED_SCAN_ERROR, "preserve_checked_at": True}
                count = len(mail_store.update_many(changes, conn=conn, accounts=accounts))
            repaired += count
            run_repaired += count
        operation_runtime_store.mark_runtime_run_projection_reconciled(
            int(run["id"]), repaired_count=run_repaired,
        )
    if repaired:
        logger.warning(
            "[DeactivationMail] 已收口 %s 个因 WebUI 重启中断的扫描投影",
            repaired,
        )
    return repaired
