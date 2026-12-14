"""Sub2API 一轮集合扫描编排。"""
from __future__ import annotations

from . import monitor


def _run_once(*, force: bool = False, continuation_only: bool = False) -> dict:
    """只发现远端异常并推进已受理修复；目标存在性在定向同步时核验。"""
    enabled = monitor._enabled()
    continuation_only = bool(continuation_only or (not enabled and not force))
    summary = {"enabled": enabled, "continuation_only": continuation_only, "group_ids": [], "remote_errors": 0, "accounts": 0, "processed": 0,
               "refresh_queued": 0, "reauth_queued": 0, "sync_queued": 0, "reasons": {}}
    try:
        summary["group_ids"] = monitor.client.configured_monitor_group_ids()
    except monitor.client.Sub2ApiSyncError as exc:
        monitor._reason(summary, "remote_scan_failed")
        if (observer := monitor.diagnostics.current_scan.get()) is not None:
            observer.alias_problem("remote_scan_failed", exc.code, stage=exc.stage, exception=exc)
        return summary
    try:
        backend = monitor.client.configured_backend_identity()
        if not backend:
            monitor._reason(summary, "backend_not_configured")
            return summary
        monitor.collection_store.initialize()
        monitor.jobs.register_handler()
        try:
            monitor.collection_store.enqueue_due_many(backend, include_retries=monitor.jobs._enabled())
            monitor.task_gateway.notify_dispatch()
        except Exception:
            monitor._reason(summary, "sync_retry_scan_failed")
        repairs = monitor._continuation_repairs(backend) if continuation_only else monitor.repair_store.list_repairs(backend, active_only=True)
    except Exception:
        monitor._reason(summary, "local_state_unavailable")
        return summary
    if continuation_only and not repairs:
        monitor.report_phase(monitor._PHASE_REPORT.get(), stage="sub2api_repair", state="skipped", message="本轮没有需要接续的修复任务")
        return summary
    remote = []
    observer = monitor.diagnostics.current_scan.get()
    if not continuation_only:
        try:
            remote = monitor.client.list_configured_error_accounts(
                group_ids=summary["group_ids"], expected_backend=backend)
            if observer is not None:
                observer.scan_response(confirmed=True)
        except monitor.client.Sub2ApiSyncError as exc:
            monitor._reason(summary, "remote_scan_failed")
            monitor._reason(summary, exc.code, stage=exc.stage, exception=exc)
            summary.update(error_code=exc.code, stage=exc.stage)
            if observer is not None:
                observer.scan_response(confirmed=False, exception=exc)
        except Exception as exc:
            monitor._reason(summary, "remote_scan_failed", stage="sub2api_scan", exception=exc)
            if observer is not None:
                observer.scan_response(confirmed=False, exception=exc)
    summary["remote_errors"] = len(remote)
    by_account: dict[int, tuple[dict, list[dict]]] = {}
    try:
        selected = monitor.collection_store.accounts(
            [int(row.get("account_id") or 0) for row in repairs],
            {monitor._remote_email(row) for row in remote if monitor._remote_email(row)},
        )
    except Exception:
        monitor._reason(summary, "local_state_unavailable")
        return summary
    by_id = {row["id"]: row for row in selected}
    by_email = {str(row.get("email") or "").lower(): row for row in selected}
    for item in remote:
        email = monitor._remote_email(item)
        if not email:
            monitor._reason(summary, "remote_email_missing")
            continue
        account = by_email.get(email)
        if not account:
            monitor._reason(summary, "local_account_missing")
            continue
        account_id = int(account.get("id") or 0)
        if not account_id:
            monitor._reason(summary, "local_account_missing")
            continue
        by_account.setdefault(account_id, (account, []))[1].append(item)
    for repair in repairs:
        account_id = int(repair.get("account_id") or 0)
        if account_id and account_id not in by_account:
            account = by_id.get(account_id)
            if account:
                by_account[account_id] = (account, [])
    summary["accounts"] = len(by_account)
    limit = max(1, int(getattr(monitor._cfg, "SUB2API_MONITOR_MAX_PER_CYCLE", 20) or 20))
    # 待续阶段优先，不让长异常列表挤占已完成授权后的补传。
    pending_ids = {int(item.get("account_id") or 0) for item in repairs}
    monitor.report_phase(monitor._PHASE_REPORT.get(), stage="sub2api_repair", state="running", message="正在处理修复集合并持久提交子任务")
    try:
        candidate_ids = set(by_account) | pending_ids
        with monitor.collection_store.repair_locks(backend, candidate_ids) as acquired:
            facts = monitor.collection_store.snapshot(backend, acquired)
            scan = monitor.monitor_collections.Scan(backend, by_id, facts)
            token = monitor._SCAN.set(scan)
            try:
                for repair in repairs:
                    account_id = int(repair.get("account_id") or 0)
                    if account_id not in acquired or account_id in by_id:
                        continue
                    state = scan.states.get(account_id) or repair
                    if state.get("stage") in monitor._CONTINUATION_STAGES:
                        monitor._cool(backend, account_id, state, "local_account_missing", stage="waiting_manual")
                        monitor._reason(summary, "local_account_missing")
                    elif state.get("manual_requested"):
                        monitor._save(backend, account_id, state, manual_requested=False, last_code="local_account_missing")
                for account_id, (account, items) in sorted(by_account.items(), key=lambda pair: (pair[0] not in pending_ids, pair[0])):
                    if summary["refresh_queued"] + len(scan.oauth) + summary["sync_queued"] >= limit:
                        monitor._reason(summary, "cycle_limit")
                        break
                    if account_id not in acquired:
                        monitor._reason(summary, "account_busy")
                        continue
                    if force:
                        monitor._save(backend, account_id, scan.states.get(account_id) or {}, manual_requested=True)
                    before = dict(scan.states.get(account_id) or {})
                    try:
                        monitor._process(backend, account, scan.credentials, items, summary)
                    except Exception:
                        # 单目标决策错误不把半份阶段留在整批提交中。
                        scan.states[account_id] = before
                        scan.changed.pop(account_id, None)
                        monitor._reason(summary, "repair_processing_failed")
                        continue
                    if force:
                        current = scan.states.get(account_id) or {}
                        if current.get("manual_requested") and current.get("stage") not in monitor._CONTINUATION_STAGES:
                            monitor._save(backend, account_id, current, manual_requested=False)
                    summary["processed"] += 1
                scan.flush(summary, include_retries=monitor.jobs._enabled(), now=monitor._now(), cooldown=monitor._cooldown())
            finally:
                monitor._SCAN.reset(token)
    except Exception:
        # 集合事实和子任务共享事务，存储故障不能返回已受理数量。
        summary.update(reauth_queued=0, sync_queued=0)
        monitor._reason(summary, "repair_processing_failed")
    repair_failed = bool(summary["reasons"].get("repair_processing_failed") or summary["reasons"].get("sync_retry_scan_failed"))
    monitor.report_phase(monitor._PHASE_REPORT.get(), stage="sub2api_repair", state="failed" if repair_failed else "success",
                 message="本轮修复调度或集合提交未完成" if repair_failed else "本轮修复决策与子任务提交已完成")
    return summary
