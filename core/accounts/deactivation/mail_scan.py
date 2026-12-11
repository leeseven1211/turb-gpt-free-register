"""封号邮件扫描的兼容入口与周期生产者。"""
from __future__ import annotations

import threading as threading
from datetime import datetime, timezone

from core.accounts.deactivation import settings
from core.accounts.deactivation.handlers import (  # noqa: F401
    _submit_native_scan, register_actions, register_operation_handlers, start_dispatcher,
)
from core.accounts.deactivation.hme_scan import _scan_hme_group as _scan_hme_group
from core.accounts.deactivation.hme_targets import _hme_entries_from_run_data as _hme_entries_from_run_data
from core.accounts.deactivation.recovery import _parse_time
from core.accounts.deactivation.recovery import reconcile_interrupted_scans as reconcile_interrupted_scans
from core.accounts.deactivation.reporting import logger
from core.accounts.deactivation.settings import (  # noqa: F401
    DEACTIVATION_CONFIG_ALLOWLIST, _BUTLER_SCAN_ERROR, _LOOKBACK_DAYS, _SUPPORTED_SOURCES,
)
from core.accounts.deactivation.single_scan import (  # noqa: F401
    EmailButlerClientError, _is_permanent_email_butler_scan_error, _scan,
)
from core.accounts.deactivation.submission import enqueue_bulk
from core.operations import task_gateway as account_task_store  # noqa: F401
from core.operations.executor import configured_workers
from core.runtime import scheduler_state
from core.runtime.periodic import PeriodicThread
from core.storage import accounts as db
from core.storage.accounts import deactivation_mail as mail_store
from core.storage.operations import bulk_submission, runtime as operation_runtime_store  # noqa: F401


_SCHEDULER = PeriodicThread("deactivation-mail-scheduler")


def enqueue(
    account_id: int, trigger: str = "manual", batch_id: str | None = None,
    idempotency_key: str | None = None,
    account_request_key: str | None = None,
) -> dict:
    result = enqueue_bulk(
        [account_id], trigger=trigger, batch_id=batch_id, idempotency_key=idempotency_key,
        **({"account_request_key": account_request_key} if account_request_key else {}),
    )
    if result["started"]:
        item = result["started"][0]
        return {
            "accepted": True,
            "account_id": int(item["account_id"]),
            "task_id": int(item["task_id"]),
            "run_id": item.get("run_id"),
            "reused": bool(item.get("reused")),
        }
    if result["busy"]:
        return {"accepted": False, **result["busy"][0]}
    if result["skipped"]:
        return {"accepted": False, **result["skipped"][0]}
    return {"accepted": False, "error": "没有可扫描的账号"}


def enqueue_due_accounts() -> dict:
    if not scheduler_enabled():
        return {"started": 0, "skipped": 0}
    now = datetime.now(timezone.utc)
    interval_seconds = scheduler_interval_seconds()
    due_ids: list[int] = []
    unsupported_projections = {}
    skipped = 0
    accounts = db.list_accounts(limit=5000, archived=False)
    unsupported = _butler_scan_account_ids(accounts)
    for account in accounts:
        if str(account.get("email_source") or "").strip().lower() not in _SUPPORTED_SOURCES:
            continue
        if int(account.get('id') or 0) in unsupported:
            skipped += 1
            if (account.get('deactivation_mail_scan_status') != 'unsupported'
                    or account.get('deactivation_mail_error') != _BUTLER_SCAN_ERROR):
                unsupported_projections[int(account['id'])] = {
                    'status': 'unsupported', 'trigger': 'scheduled', 'error': _BUTLER_SCAN_ERROR,
                    'preserve_checked_at': True}
            continue
        checked = _parse_time(account.get("deactivation_mail_checked_at"))
        if checked and (now - checked).total_seconds() < interval_seconds:
            skipped += 1
            continue
        due_ids.append(int(account.get("id") or 0))
    projection_ids = list(unsupported_projections)
    for offset in range(0, len(projection_ids), settings._ACCEPTANCE_CHUNK_SIZE):
        mail_store.update_many({
            value: unsupported_projections[value]
            for value in projection_ids[offset:offset + settings._ACCEPTANCE_CHUNK_SIZE]
        })
    result = enqueue_bulk(due_ids, trigger="scheduled") if due_ids else {"started": [], "busy": [], "skipped": []}
    skipped += len(result.get("busy") or []) + len(result.get("skipped") or [])
    return {"started": len(result.get("started") or []), "skipped": skipped}


def _butler_scan_account_ids(accounts: list[dict]) -> set[int]:
    """按原固定连接批量识别 v2，避免周期任务重复排入不支持的扫描。"""
    from config import email as config
    from core.email.email_butler.bridge import inbox_profiles_for_addresses

    hme = [row for row in accounts if str(row.get('email_source') or '').lower() == 'icloud_hide']
    profiles = inbox_profiles_for_addresses([row.get('email') or '' for row in hme]) if hme else {}
    default_butler = str(getattr(config, 'ICLOUD_HME_INBOX_MODE', '') or '').lower() == 'forward_butler'
    ids = {int(row['id']) for row in accounts if str(row.get('email_source') or '').lower() == 'email_butler'}
    for row in hme:
        profile = profiles.get(str(row.get('email') or '').strip().lower())
        if ((profile or {}).get('connector') == 'forward_butler'
                or profile is None and default_butler):
            ids.add(int(row['id']))
    return ids


SCHEDULER_TASK = "deactivation_mail_scan"


def scheduler_enabled() -> bool:
    """每轮重新读配置：WebUI 改完走 config.reload_all()，不应要求重启。"""
    from config import email as _email_cfg
    return bool(getattr(_email_cfg, "EMAIL_BUTLER_RISK_SCAN_ENABLED", True))


def scheduler_interval_seconds() -> int:
    from config import email as _email_cfg
    raw = int(getattr(_email_cfg, "EMAIL_BUTLER_RISK_SCAN_INTERVAL_SECONDS", 21600) or 21600)
    return max(900, min(604800, raw))


def _scheduler_loop() -> None:
    scheduler_state.run_periodic(
        task=SCHEDULER_TASK,
        label="DeactivationMail",
        work=enqueue_due_accounts,
        enabled=scheduler_enabled,
        interval_seconds=scheduler_interval_seconds,
        initial_delay_seconds=settings._INITIAL_DELAY_SECONDS,
        stop=_SCHEDULER.stop_event,
        lifecycle=_SCHEDULER,
    )


def start_periodic_scanner() -> bool:
    """Start one observable producer; work remains behind runtime admission."""
    try:
        started = _SCHEDULER.start(_scheduler_loop)
    except Exception:
        logger.exception("Periodic scheduler start failed; it may be retried")
        return False

    return started


def stop_periodic_scanner(timeout: float = 2.0) -> bool:
    return _SCHEDULER.stop(timeout)


def scheduler_status() -> dict:
    return _SCHEDULER.status(enabled=scheduler_enabled())


def queue_settings() -> dict:
    return {
        "enabled": scheduler_enabled(),
        "workers": configured_workers(),
        "interval_seconds": scheduler_interval_seconds(),
        "lookback_days": settings._LOOKBACK_DAYS,
        # The durable operation store is the authority for active scans; keep
        # the historical response key without exposing a process-local list.
        "in_flight": [],
        # The old in-process HME queue was removed; queued work is now visible
        # through operation_runs and is therefore restart-safe.
        "icloud_pending": 0,
    }


# Register with the shared dispatcher when the runtime imports this service.
# The runtime owns the single dispatcher thread; this call only installs the
# task-type handler and its allowlist.
register_actions()
