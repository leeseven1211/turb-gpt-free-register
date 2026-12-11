"""封号邮件扫描的运行时注册与兼容受理入口。"""
from __future__ import annotations

import hashlib
import uuid

from core.accounts.deactivation import settings
from core.accounts.deactivation.hme_scan import _scan_hme_group
from core.accounts.deactivation.hme_targets import _hme_entries_from_run_data, _normalise_hme_entries, _pack_hme_entries
from core.accounts.deactivation.reporting import logger
from core.accounts.deactivation.single_scan import _scan
from core.accounts.deactivation.submission import _numeric_batch_id
from core.operations import task_gateway as account_task_store
from core.operations.diagnostics.adapters import accounts_health
from core.storage import accounts as db


def _hme_anchor(entries: list[dict]) -> tuple[int, str]:
    """Choose one real HME account as the durable shared-mailbox anchor.

    ``operation_runs`` can fence an account/resource pair, not an arbitrary
    mailbox configuration.  All iCloud HME submissions therefore use the
    lowest current HME account as their stable anchor, so two disjoint alias
    requests cannot start two simultaneous full shared-mailbox scans.  The
    submitted aliases remain the fanout set; the anchor is only a lease key.
    """
    fallback = min(
        ((int(entry["account_id"]), str(entry.get("email") or "").strip().lower()) for entry in entries),
        key=lambda item: item[0],
    )
    candidates: list[tuple[int, str]] = []
    try:
        for account in db.list_accounts(limit=50000, archived=False):
            if str(account.get("email_source") or "").strip().lower() != "icloud_hide":
                continue
            try:
                account_id = int(account.get("id") or 0)
            except (TypeError, ValueError):
                continue
            if account_id > 0:
                candidates.append((
                    account_id,
                    str(account.get("email") or "").strip().lower(),
                ))
    except Exception:
        # The submitted aliases are already enough to make a valid lease. A
        # scheduling inventory failure must not turn a user request into a
        # silent drop; it only weakens the global-anchor serialization for
        # this one submission.
        logger.exception("[DeactivationMail] HME lease anchor inventory failed")
    if not candidates:
        return fallback
    anchor_id, anchor_email = min(candidates, key=lambda item: item[0])
    return anchor_id, anchor_email or fallback[1]


def _handle_deactivation_operation(context):
    if context.account_id is None:
        context.report(stage="preflight", state="failed", message="封号邮件扫描缺少账号", level="ERROR")
        context.finish(status="failed", message="封号邮件扫描缺少账号", error="封号邮件扫描缺少账号",
                       diagnostic=accounts_health.scan_observation(
                           status="failed", stage="preflight", source="", code="maintenance_account_missing",
                       ))
        return None
    data = context.run.get("data")
    if not isinstance(data, dict):
        data = {}
    trigger = str(context.run.get("trigger") or "manual")
    with context.lease(resource_family="mailbox_scan", scope_kind="final"):
        if bool(data.get("bulk")):
            _scan_hme_group(
                context,
                _hme_entries_from_run_data(data),
                trigger,
                context.config_snapshot,
            )
        else:
            account = db.get_account(int(context.account_id))
            source = str((account or {}).get("email_source") or "").strip().lower()
            if source == "icloud_hide":
                _scan_hme_group(
                    context,
                    [{
                        "account_id": int(context.account_id),
                        "email": str((account or {}).get("email") or context.email),
                    }],
                    trigger,
                    context.config_snapshot,
                )
            else:
                _scan(
                    int(context.account_id),
                    trigger,
                    task_id=int(context.task_id),
                    operation_context=context,
                    config_snapshot=context.config_snapshot,
                )
    return None


def register_actions() -> None:
    account_task_store.register_operation_actions(
        "deactivation_mail",
        retry_handler=account_task_store.default_operation_retry,
        cancel_handler=account_task_store.default_operation_cancel,
        terminate_handler=account_task_store.default_operation_terminate,
    )


def register_operation_handlers() -> bool:
    register = getattr(account_task_store, "register_operation_handler", None)
    if not callable(register):
        return False
    register(
        "deactivation_mail",
        _handle_deactivation_operation,
        source_systems=("native_operations",),
        config_allowlist=settings.DEACTIVATION_CONFIG_ALLOWLIST,
    )
    register_actions()
    return True


def start_dispatcher() -> bool:
    if not register_operation_handlers():
        return False
    starter = getattr(account_task_store, "start_dispatcher", None)
    return bool(starter()) if callable(starter) else False


def _submit_native_scan(
    *, account_id: int, email: str, trigger: str, batch_id: str | None,
    idempotency_key: str | None,
    account_request_key: str | None = None,
) -> dict:
    register_operation_handlers()
    key = str(idempotency_key or "").strip() or None
    source_id = (
        f"maintenance:deactivation_mail:{account_id}:{key}"
        if key else f"maintenance:deactivation_mail:{account_id}:{uuid.uuid4().hex}"
    )
    return account_task_store.submit_durable_operation(
        task_type="deactivation_mail",
        account_id=account_id,
        email=email,
        trigger=trigger,
        source_system="native_operations",
        source_id=source_id,
        idempotency_key=key,
        **({"account_request_key": account_request_key} if account_request_key else {}),
        batch_id=_numeric_batch_id(batch_id),
        resource_family="mailbox_scan",
        data={
            "email_source": "mailbox_cache",
            "lookback_days": settings._LOOKBACK_DAYS,
        },
        config_snapshot_provider=settings._config_snapshot_provider,
        config_allowlist=settings.DEACTIVATION_CONFIG_ALLOWLIST,
        dispatch=True,
    )


def _submit_native_hme_group(
    *, anchor_account_id: int, anchor_email: str, entries: list[dict], trigger: str,
    batch_id: str | None, idempotency_key: str | None,
    account_request_key: str | None = None,
) -> dict:
    """Persist one durable coordinator Run for one shared HME bulk search."""
    register_operation_handlers()
    normalized = _normalise_hme_entries(entries)
    if not normalized:
        raise ValueError("iCloud HME 批量扫描缺少有效账号")
    if len(normalized) > settings._HME_PAYLOAD_MAX_ACCOUNTS:
        raise ValueError(
            f"iCloud HME 单次批量扫描最多 {settings._HME_PAYLOAD_MAX_ACCOUNTS} 个账号"
        )
    packed_entries = _pack_hme_entries(normalized)
    key = str(idempotency_key or "").strip() or None
    source_id = (
        f"maintenance:deactivation_mail:bulk:{key}"
        if key else f"maintenance:deactivation_mail:bulk:{uuid.uuid4().hex}"
    )
    request_fields = {}
    if account_request_key:
        targets = ",".join(str(account_id) for account_id in sorted(item["account_id"] for item in normalized))
        request_fields = {
            "account_request_key": account_request_key,
            "account_request_target": "hme:" + hashlib.sha256(targets.encode("ascii")).hexdigest(),
        }
    return account_task_store.submit_durable_operation(
        task_type="deactivation_mail",
        account_id=int(anchor_account_id),
        email=str(anchor_email or normalized[0]["email"]),
        trigger=trigger,
        source_system="native_operations",
        source_id=source_id,
        idempotency_key=key,
        **request_fields,
        batch_id=_numeric_batch_id(batch_id),
        resource_family="mailbox_scan",
        data={
            "bulk": True,
            "scan_mode": settings._HME_SCAN_MODE,
            "lookback_days": settings._LOOKBACK_DAYS,
            "account_count": len(normalized),
            "account_batches": packed_entries,
        },
        config_snapshot_provider=settings._config_snapshot_provider,
        config_allowlist=settings.DEACTIVATION_CONFIG_ALLOWLIST,
        dispatch=True,
    )
