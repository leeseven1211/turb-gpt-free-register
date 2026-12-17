"""Sub2API 巡检目标分类、修复与续接。"""
from __future__ import annotations

from . import monitor
from .monitor_reauthorization import selected_target
from core.codex.workspace_policy import CodexWorkspaceError


def _automatic_login_ready(account: dict) -> bool:
    """只读检查已保存的登录/收件资料；不申请邮箱或改动认证设置。"""
    scan = monitor._SCAN.get()
    if scan is not None:
        return scan.login_ready(account)
    if account.get("email_invalid"):
        return False
    email = str(account.get("email") or "")
    password, secret = monitor.get_account_login_credentials(email)
    if str(account.get("twofa_status") or "").lower() in {"success", "enabled"} and not secret:
        return False
    if password:
        return True
    if not bool(getattr(monitor.email_config, "USE_EMAIL_SERVICE", True)):
        return False
    source = str(account.get("email_source") or "").strip()
    if not source:
        return False
    from core.email.derivation import find_binding
    if find_binding(email):
        return True
    if source == "cloudflare_domain":
        return bool(monitor.db.get_domain_email_by_email(email))
    if source == "email_butler":
        from core.email.email_butler.client import get_account_context, restore_local_account
        return bool(get_account_context(email) or restore_local_account(email))
    if source in {"outlook", "generic_api", "icloud_hide", "gptmail", "cloudflare", "mailnest", "cloudmail", "remail", "mailcode", "xigua"}:
        module = monitor.importlib.import_module(f"core.email.{source}.client")
        return bool(module.get_account_context(email))
    return False


def _save(backend: str, account_id: int, state: dict, **changes) -> dict:
    scan = monitor._SCAN.get()
    if scan is not None:
        return scan.save(account_id, state, **changes)
    fields = {key: value for key, value in state.items() if key in {
        "stage", "remote_account_ids", "source_generation", "source_credential", "run_id", "task_id", "next_attempt_at",
        "last_code", "attempt_count", "last_sync_generation", "last_sync_at", "manual_requested",
        "superseded_targets",
    }}
    fields.update(changes)
    return monitor.repair_store.save_repair(backend, account_id, **fields)


def _reason(summary: dict, code: str, *, stage=None, exception=None) -> None:
    summary["reasons"][code] = summary["reasons"].get(code, 0) + 1
    if (observer := monitor.diagnostics.current_scan.get()) is not None and (stage or exception):
        observer.record(code, stage=stage, exception=exception)


def _cool(backend: str, account_id: int, state: dict, code: str, *, stage="cooldown") -> dict:
    return monitor._save(backend, account_id, state, stage=stage, last_code=code,
                 manual_requested=False, next_attempt_at=monitor._now() + monitor._cooldown())


def _queue_sync(backend: str, account_id: int, state: dict, filename: str, generation: str, summary: dict) -> None:
    targets = list(state.get("remote_account_ids") or [])
    newly_queued = state.get("stage") != "sync_wait" or state.get("source_generation") != generation
    # 先持久化阶段。即使排队完成后进程退出，下轮也只会幂等补传。
    state = monitor._save(backend, account_id, state, stage="sync_wait", source_generation=generation, last_code="sync_pending")
    items = []
    scan = monitor._SCAN.get()
    if not newly_queued and scan is None:
        items = [row for row in monitor.repair_store.list_jobs(filename=filename, backend=backend)
                 if row.get("generation") == generation and row.get("remote_account_id") in targets]
    if scan is not None:
        result = scan.queue_sync(account_id, state, filename, generation)
        items = result.get("items") or []
    else:
        # 已经排队的目标由补传生产者继续投递；查询状态不能重新启用失败重试。
        queue_targets = monitor.monitor_collections.sync_targets_to_queue(targets, items)
        result = {"accepted": True}
        if queue_targets:
            result = monitor.jobs.queue_sync(filename, remote_account_ids=queue_targets, trigger=monitor._TASK, expected_backend=backend)
            items = [row for row in items if row["remote_account_id"] not in queue_targets]
            items.extend(result.get("items") or [])
    complete = bool(items) and all(str(item.get("status") or "").lower() in monitor._SUCCESS for item in items)
    if complete:
        monitor._save(backend, account_id, state, stage="idle", last_sync_generation=generation,
              last_sync_at=monitor._now(), next_attempt_at=monitor._now() + monitor._cooldown(), last_code="sync_complete", manual_requested=False)
    elif any(item.get("status") in {"cancelled", "blocked_archived", "blocked_missing_credential", "blocked_credential_identity"}
             or (not monitor._enabled() and item.get("status") == "pending" and item.get("error_code") and not item.get("dispatch_requested"))
             for item in items):
        code = "sub2api_sync_cancelled" if any(item.get("status") == "cancelled" for item in items) else "sync_requires_manual_review"
        monitor._cool(backend, account_id, state, code, stage="waiting_manual")
    if result.get("accepted") and newly_queued:
        summary["sync_queued"] += 1
    elif not result.get("accepted"):
        monitor._reason(summary, "sync_queue_failed", stage="sync_submit")
    if scan is not None and (observer := monitor.diagnostics.current_scan.get()) is not None:
        for item in items:
            run_id = item.get("run_id")
            run = scan.runs.get(run_id) or {}
            if run.get("status") in monitor._CHILD_FAILURE_STATUSES and run.get("task_type") in {None, monitor.jobs.TASK_TYPE}:
                observer.child_run(run, "repair_failed", task_id=item.get("task_id"),
                                   run_id=run_id, account_id=account_id)


def _start_reauth(backend: str, account: dict, state: dict, generation: str, summary: dict) -> None:
    account_id = int(account["id"])
    try:
        ready = monitor._automatic_login_ready(account)
    except Exception:
        ready = False
    if not ready:
        monitor._cool(backend, account_id, state, "automatic_login_material_missing")
        monitor._reason(summary, "automatic_login_material_missing")
        if (observer := monitor.diagnostics.current_scan.get()) is not None:
            observer.account("automatic_login_material_missing", account_id=account_id, remote_ids=state.get("remote_account_ids") or [])
        return
    scan = monitor._SCAN.get()
    if scan is not None:
        scan.start_reauth(account, state, generation)
        return
    try:
        reference = selected_target(account, state)
    except CodexWorkspaceError:
        code = "sub2api_credential_identity_mismatch"
        monitor._cool(backend, account_id, state, code, stage="waiting_manual")
        monitor._reason(summary, code, stage="reauth_submit")
        if (observer := monitor.diagnostics.current_scan.get()) is not None:
            observer.account(code, account_id=account_id, remote_ids=state.get("remote_account_ids") or [])
        return
    state = monitor._save(backend, account_id, state, stage="reauth_submitting", source_generation=generation,
                  run_id=None, task_id=None, last_code="reauth_submitting", next_attempt_at=monitor._now() + monitor._cooldown())
    result = monitor.operation_service.enqueue_oauth(account_id, trigger=monitor._TASK,
        remote_account_ids=state["remote_account_ids"], backend_identity=backend,
        **({"selected_credential_target": reference} if reference is not None else {}))
    if result.get("accepted") or result.get("busy"):
        monitor._save(backend, account_id, state, stage="reauth_wait", run_id=result.get("run_id"), task_id=result.get("task_id"), last_code="reauth_pending")
        summary["reauth_queued"] += int(bool(result.get("accepted")))
    else:
        monitor._cool(backend, account_id, state, "reauth_queue_failed")
        monitor._reason(summary, "reauth_queue_failed", stage="reauth_submit")


def _run_failure_code(run: dict, row: dict) -> str:
    result = monitor._object(run.get("result_summary"))
    text = " ".join(str(value or "") for value in (
        result.get("error_code"), result.get("code"), result.get("error"), result.get("reason"), row.get("oauth_refresh_error"),
    ))
    if "reauth_required" in text or monitor.token_refresh_service.refresh_error_requires_reauth(text):
        return "reauth_required"
    if any(word in text for word in ("request_unknown", "needs_reconciliation", "request_pending")):
        return "needs_reconciliation"
    return "repair_failed"


def _stop_repair(backend, account_id, state, run, code, summary, **changes):
    if run and (observer := monitor.diagnostics.current_scan.get()) is not None:
        observer.child_run(run, code, run_id=run.get("id"), task_id=state.get("task_id"), account_id=account_id)
    monitor._save(backend, account_id, state, stage="waiting_manual", manual_requested=False, last_code=code, **changes)
    monitor._reason(summary, code)


def _process(backend: str, account: dict, rows: list[dict], remote: list[dict], summary: dict) -> None:
    account_id = int(account["id"])
    scan = monitor._SCAN.get()
    state = (scan.states.get(account_id) if scan is not None else monitor.repair_store.get_repair(backend, account_id)) or {}
    stage = str(state.get("stage") or "")
    excluded = set(state.get("superseded_targets") or {}) | {
        str(target) for target in state.get("disconnected_targets") or []
    }
    # 网络扫描早于账号锁；只读对账期间取得的旧快照不能重新触发授权。
    remote = [row for row in remote if str(row.get("id")) not in excluded]
    scoped_scan = bool(summary.get("group_ids"))
    if stage not in monitor._CONTINUATION_STAGES and not remote:
        return
    previous_targets = set(state.get("remote_account_ids") or [])
    current_targets = {int(row["id"]) for row in remote if str(row.get("id") or "").isdigit() and int(row["id"]) > 0}
    # 已提交修复保留原目标；新的分组巡检只使用本轮范围内的远端账号。
    targets = sorted(current_targets if scoped_scan and stage not in monitor._CONTINUATION_STAGES else previous_targets | current_targets)
    changes = {"remote_account_ids": targets}
    if set(targets) - previous_targets:
        # 同邮箱新增远端账号也需要同步；已成功的旧目标由补传队列幂等保留。
        changes["last_sync_generation"] = ""
    def skip(code):
        if (observer := monitor.diagnostics.current_scan.get()) is not None:
            observer.account(code, account_id=account_id, remote_ids=targets)
        if stage in monitor._CONTINUATION_STAGES and code in {
            "remote_account_id_missing", "account_deactivated", "codex_credential_archived", "local_credential_missing",
        }:
            monitor._cool(backend, account_id, state, code, stage="waiting_manual")
        elif stage not in monitor._CONTINUATION_STAGES and state.get("manual_requested"):
            monitor._save(backend, account_id, state, manual_requested=False, last_code=code)
        monitor._reason(summary, code)
    if not targets:
        skip("remote_account_id_missing")
        return
    if monitor.db.account_is_deactivated(account):
        skip("account_deactivated")
        return
    credentials = [row for row in rows if str(row.get("email") or "").strip().lower() == str(account.get("email") or "").strip().lower()]
    available = [row for row in credentials if not row.get("archived")]
    if not available:
        skip("codex_credential_archived" if credentials else "local_credential_missing")
        return
    run_id = int(state.get("run_id") or 0)
    run = ((scan.runs.get(run_id) if scan is not None else monitor.operation_runtime_store.get_run(run_id))
           if run_id else None)
    run_status = str((run or {}).get("status") or "").lower()
    sync_receipt = monitor._object(monitor._object((run or {}).get("result_summary")).get("sub2api_sync"))
    stopped_code = str(state.get("last_code") or "")
    if str(sync_receipt.get("status") or "").lower() == "cancelled" or stopped_code == "sub2api_sync_cancelled":
        stopped_code = "sub2api_sync_cancelled"
    elif run_status in {"cancelled", "canceled", "cancelling", "stopping", "stopped", "terminated"} or (run or {}).get("cancel_requested_at") or stopped_code == "repair_cancelled":
        stopped_code = "repair_cancelled"
    else:
        stopped_code = ""
    normalized, _ = monitor.repair_store.repair_targets({**state, "remote_account_ids": targets})
    row = monitor.monitor_ownership.select_credential(
        backend, str(account["email"]), credentials, scan.jobs if scan is not None else monitor.repair_store.list_jobs(backend=backend),
        state, normalized, remote,
    )
    if row is None:
        if stopped_code:
            monitor._stop_repair(backend, account_id, state, run, stopped_code, summary)
            return
        reason = ("sub2api_credential_identity_mismatch" if any(isinstance(item.get("content"), dict)
                                                               for item in available)
                  else "local_credential_unreadable")
        skip(reason)
        return
    changes["source_credential"] = monitor.source_credential(row, normalized)
    state = monitor._save(backend, account_id, state, **changes)
    if str(row.get("oauth_account_status") or "").lower() == "deactivated":
        skip("account_deactivated")
        return
    filename = str(row.get("filename") or "")
    try:
        content = (monitor._object((scan.by_filename.get(filename) or {}).get("content")) if scan is not None
                   else monitor._object(monitor.db.read_codex_credential(filename)[0]))
        if not content or (content.get("email") and str(content["email"]).lower() != str(account["email"]).lower()):
            raise ValueError("credential_identity_mismatch")
        generation = monitor.jobs.credential_generation(content)
    except Exception:
        skip("local_credential_unreadable")
        return
    source = str(state.get("source_generation") or "")
    if stopped_code:
        monitor._stop_repair(backend, account_id, state, run, stopped_code, summary, source_generation=generation)
        return
    if stage in monitor._WAIT_STAGES:
        if source and source != generation:
            monitor._queue_sync(backend, account_id, state, filename, generation, summary)
            return
        if not run:
            active = (scan.active.get(account_id) if scan is not None
                      else monitor.operation_runtime_store.active_run_for_account(account_id))
            if active:
                monitor._save(backend, account_id, state, stage=stage.replace("submitting", "wait"), run_id=active.get("id"), task_id=active.get("task_id"))
            else:
                monitor._cool(backend, account_id, state, "repair_submission_unconfirmed", stage="waiting_manual")
            monitor._reason(summary, "repair_in_progress")
            return
        if run_status in monitor._ACTIVE:
            monitor._reason(summary, "repair_in_progress")
            return
        if run_status in monitor._SUCCESS:
            monitor._queue_sync(backend, account_id, state, filename, generation, summary)
            return
        code = monitor._run_failure_code(run, row)
        if (observer := monitor.diagnostics.current_scan.get()) is not None:
            observer.child_run(run, code, run_id=run_id, task_id=state.get("task_id"), account_id=account_id)
        if stage.startswith("refresh") and code == "reauth_required":
            monitor._start_reauth(backend, account, state, generation, summary)
        else:
            monitor._cool(backend, account_id, state, code, stage="waiting_manual")
            monitor._reason(summary, code)
        return
    if stage == "sync_wait":
        monitor._queue_sync(backend, account_id, state, filename, generation, summary)
        return
    if (scan.active.get(account_id) if scan is not None else monitor.operation_runtime_store.active_run_for_account(account_id)):
        monitor._reason(summary, "account_busy")
        return
    if float(state.get("next_attempt_at") or 0) > monitor._now():
        monitor._reason(summary, "cooldown")
        return
    if not remote:
        return
    codes = {monitor._remote_error(item) for item in remote}
    if "remote_account_deactivated" in codes:
        monitor._cool(backend, account_id, state, "remote_account_deactivated")
        monitor._reason(summary, "remote_account_deactivated")
        return
    monitor._start_reauth(backend, account, state, generation, summary)
