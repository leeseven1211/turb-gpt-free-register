"""封号邮件扫描受理、分类与生成回执。"""
from __future__ import annotations

import hashlib
import uuid

from core.accounts.deactivation import settings
from core.accounts.deactivation.hme_targets import _pack_hme_entries
from core.operations import task_gateway as account_task_store
from core.operations.account_receipts import source_prefix
from core.storage import records as record_store
from core.storage.accounts import deactivation_mail as mail_store
from core.storage.operations import bulk_submission, common, schema


def _numeric_batch_id(value: str | int | None) -> int | None:
    try:
        return int(value) if value is not None and str(value).strip().isdigit() else None
    except (TypeError, ValueError):
        return None


def _enqueue_native_bulk(
    account_ids: list[int], trigger: str = "manual_bulk", batch_id: str | None = None,
    idempotency_key: str | None = None,
    account_request_key: str | None = None,
) -> dict:
    from core.accounts.bulk_submission import _ids
    ids, invalid = _ids(account_ids)
    skipped = [{"id": item.get("id"), "error": "ID 非法"} for item in invalid]
    started, busy = [], []
    trigger = str(trigger or "manual_bulk")
    request_key = str(idempotency_key or "").strip() or None
    snapshot = settings._config_snapshot_provider()
    record_store.init()
    schema.init_operation_schema()
    batch_value = _numeric_batch_id(batch_id)
    fresh_count = 0
    with common._connect() as conn:
        accounts, lock_ids, anchor = mail_store.lock_submission_targets(ids, conn=conn)
        hme, ordinary, projections = [], [], {}
        for account_id in ids:
            account = accounts.get(account_id)
            if not account:
                skipped.append({"id": account_id, "error": "账号不存在"})
                continue
            source = str(account.get("email_source") or "").strip().lower()
            if source not in settings._SUPPORTED_SOURCES or source == "email_butler":
                error = settings._BUTLER_SCAN_ERROR if source == "email_butler" else "该账号邮箱来源暂不支持封号邮件扫描"
                projections[account_id] = {"status": "unsupported", "trigger": trigger, "error": error, "preserve_checked_at": True}
                skipped.append({"id": account_id, "unsupported": True, "error": error,
                    "error_code": "signal_scan_unsupported" if source == "email_butler" else "email_scan_connector_unsupported"})
                continue
            email = str(account.get("email") or "").strip()
            if source == "icloud_hide":
                if "@" not in email:
                    skipped.append({"id": account_id, "error": "待扫描隐藏邮箱地址无效"})
                else:
                    hme.append({"account_id": account_id, "email": email.lower()})
            else:
                ordinary.append({"account_id": account_id, "email": email})
        if len(hme) > settings._HME_PAYLOAD_MAX_ACCOUNTS:
            raise ValueError(f"iCloud HME 单次批量扫描最多 {settings._HME_PAYLOAD_MAX_ACCOUNTS} 个账号")
        groups = []
        for entry in ordinary:
            account_id = entry["account_id"]
            source = (f"{source_prefix(account_request_key)}:deactivation_mail:{trigger}:{account_id}" if account_request_key else
                f"maintenance:deactivation_mail:{account_id}:{request_key + ':' + str(account_id) if request_key else uuid.uuid4().hex}")
            groups.append(({"task_type": "deactivation_mail", "account_id": account_id, "email": entry["email"],
                "source_system": "native_operations", "source_id": source, "trigger": trigger,
                "resource_family": "mailbox_scan", "data": {"email_source": "mailbox_cache", "lookback_days": settings._LOOKBACK_DAYS},
                "config_snapshot": snapshot, "config_allowlist": settings.DEACTIVATION_CONFIG_ALLOWLIST}, [entry]))
        if hme:
            target_ids = ",".join(str(item["account_id"]) for item in sorted(hme, key=lambda item: item["account_id"]))
            source = (f"{source_prefix(account_request_key)}:deactivation_mail:{trigger}:hme:" + hashlib.sha256(target_ids.encode("ascii")).hexdigest()
                if account_request_key else f"maintenance:deactivation_mail:bulk:{request_key + ':accounts:' + target_ids if request_key else uuid.uuid4().hex}")
            chosen = anchor or min(hme, key=lambda item: item["account_id"])
            groups.append(({"task_type": "deactivation_mail", "account_id": int(chosen.get("id") or chosen["account_id"]),
                "email": chosen["email"], "source_system": "native_operations", "source_id": source,
                "trigger": trigger, "resource_family": "mailbox_scan", "data": {"bulk": True,
                    "scan_mode": settings._HME_SCAN_MODE, "lookback_days": settings._LOOKBACK_DAYS, "account_count": len(hme),
                    "account_batches": _pack_hme_entries(hme)}, "config_snapshot": snapshot,
                "config_allowlist": settings.DEACTIVATION_CONFIG_ALLOWLIST}, hme))
        prior, active = mail_store.submission_runs(
            lock_ids, [spec["source_id"] for spec, _ in groups],
            first_run=bool(account_request_key), conn=conn,
        )
        fresh = []
        def append_receipts(submitted, entries, *, shared=False):
            for entry in entries:
                started.append({"id": entry["account_id"], "account_id": entry["account_id"], "accepted": True,
                    "task_id": submitted["task_id"], "run_id": submitted["run_id"], "reused": bool(submitted.get("reused")),
                    **({"shared_scan": True} if shared else {})})
        for spec, entries in groups:
            shared = bool(spec["data"].get("bulk"))
            owned = prior.get(spec["source_id"])
            if not account_request_key and common._account_is_deactivated(accounts.get(spec["account_id"])):
                skipped.extend({"id": item["account_id"], "error": "账号已废号，禁止创建任务", "error_code": "account_deactivated"}
                    for item in entries)
            elif owned:
                if account_request_key and common._task_is_user_deleted({"data": owned.get("data") or {}}):
                    skipped.extend({"id": item["account_id"], "error": "原任务已从任务中心删除，请重新发起操作"} for item in entries)
                else:
                    append_receipts({**owned, "reused": True}, entries, shared=shared)
                    batch_value = batch_value or owned.get("batch_id")
            elif common._account_is_deactivated(accounts.get(spec["account_id"])):
                skipped.extend({"id": item["account_id"], "error": "账号已废号，禁止创建任务", "error_code": "account_deactivated"}
                    for item in entries)
            elif spec["account_id"] in active:
                existing = active[spec["account_id"]]
                busy.extend({"id": item["account_id"], "task_id": existing["task_id"], "run_id": existing["run_id"],
                    "busy": True, "error": "封号邮件扫描正在进行", **({"shared_scan": True} if shared else {})} for item in entries)
            else:
                fresh.append((spec, entries))
        if fresh:
            if batch_value is None:
                batch_value = int(bulk_submission.create_batch(conn=conn, task_type="deactivation_mail",
                    requested_count=len(ids), trigger=trigger, title="批量封号邮件扫描")["id"])
            for ordinal, (spec, _) in enumerate(fresh, 1):
                spec.update(batch_id=batch_value, batch_ordinal=ordinal)
            receipts = []
            for offset in range(0, len(fresh), settings._ACCEPTANCE_CHUNK_SIZE):
                receipts.extend(bulk_submission.create_specs(
                    [spec for spec, _ in fresh[offset:offset + settings._ACCEPTANCE_CHUNK_SIZE]], conn=conn,
                ))
            for receipt, (spec, entries) in zip(receipts, fresh):
                append_receipts(receipt, entries, shared=bool(spec["data"].get("bulk")))
                if not receipt.get("reused"):
                    fresh_count += 1
                    projections.update({item["account_id"]: {"status": "queued", "trigger": trigger} for item in entries})
        projection_ids = list(projections)
        for offset in range(0, len(projection_ids), settings._ACCEPTANCE_CHUNK_SIZE):
            mail_store.update_many(
                {value: projections[value] for value in projection_ids[offset:offset + settings._ACCEPTANCE_CHUNK_SIZE]},
                conn=conn, accounts=accounts,
            )
    if fresh_count:
        account_task_store.notify_dispatch()
    order = {account_id: index for index, account_id in enumerate(ids)}
    started.sort(key=lambda item: order[item["account_id"]])
    return {"started": started, "busy": busy, "skipped": skipped, "batch_id": batch_value}


def enqueue_bulk(
    account_ids: list[int], trigger: str = "manual_bulk", batch_id: str | None = None,
    idempotency_key: str | None = None,
    account_request_key: str | None = None,
) -> dict:
    """Submit mailbox scans to the durable queue; the scheduler remains a producer."""
    return _enqueue_native_bulk(
        account_ids, trigger=trigger, batch_id=batch_id, idempotency_key=idempotency_key,
        **({"account_request_key": account_request_key} if account_request_key else {}),
    )
