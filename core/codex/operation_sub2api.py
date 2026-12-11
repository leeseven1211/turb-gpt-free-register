"""Codex 授权确认后的 Sub2API 同步及最终回执。"""
from __future__ import annotations

import json
from pathlib import Path

from core.codex.operation_execution_state import OAuthExecution
from core.operations import task_gateway
from core.operations.runtime import OperationCancelled


def finish_oauth(state: OAuthExecution, email: str, final_status: str, final_error: str | None, run_summary: dict) -> dict:
    report = state.report
    run_id, result, snapshot = state.run_id, state.result, state.snapshot
    current, lease_guard, token = state.current, state.lease_guard, state.token
    oauth_observer = state.oauth_observer
    sub2api_targets = (current.get("data") or {}).get("sub2api_targets") or {}
    if final_status == "success" and sub2api_targets:
        from core.integrations.sub2api import automatic_sync, client as sub2api_client, jobs as sub2api_jobs
        from core.storage import codex as codex_store

        try:
            token.checkpoint()
            filename = Path(str(result.get("file_path") or "")).name
            text, filename = codex_store.read_codex_credential(filename)
            credential_id = sub2api_jobs.sync_credential_id(filename, json.loads(text))
            backend = sub2api_targets.get("backend_identity") or sub2api_client.configured_backend_identity()
            synced = automatic_sync.queue_associated_targets(
                filename, credential_id, backend,
                remote_account_ids=sub2api_targets.get("remote_account_ids") or [],
                trigger="sub2api_monitor",
            )
            message = f"Codex 授权成功，{synced['message']}"
        except OperationCancelled:
            synced = {"status": "cancelled", "error_code": "sub2api_sync_cancelled"}
            message = "Codex 授权成功，已按取消请求停止后续 sub2api 同步"
        except Exception as exc:
            oauth_observer.sync_details["exception"] = exc
            synced = {"status": "failed", "error_code": "sub2api_sync_enqueue_failed", "error": f"同步入队失败（{type(exc).__name__}）"}
            message = "Codex 授权成功，sub2api 同步入队未完成，巡检将继续恢复"
        result.update({"sub2api_sync": synced, "message": message})
        run_summary.update({"sub2api_sync": synced, "message": message})
        persisted = state.finish(final_status, message=message, error=final_error, summary=run_summary)
        return {**result, "status": final_status, "run_id": run_id, "persisted": persisted}
    if final_status == "success" and snapshot.get("auto_upload_sub2api", False):
        from core.codex.sub2api_sync import sync_confirmed_credential

        def _assert_sync_lease() -> None:
            if lease_guard is not None and lease_guard.lost:
                raise task_gateway.OperationLeaseLost("sub2api 同步期间账号租约丢失")

        def _sync_checkpoint() -> None:
            _assert_sync_lease()
            token.checkpoint()

        report(stage="sub2api_sync", message="开始检查 Sub2API 自动同步目标", state="running")
        synced = sync_confirmed_credential(
            result, email=email, checkpoint=_sync_checkpoint, assert_lease=_assert_sync_lease,
            diagnostic_details=oauth_observer.sync_details,
        )
        sync_status = synced["status"]
        if sync_status == "success":
            sync_message = "Codex 授权成功，已上传 sub2api 并启用调度"
            sync_state = "success"
        elif sync_status in {"skipped", "pending"}:
            sync_message = f"Codex 授权成功，{synced['message']}"
            sync_state = sync_status
        else:
            sync_message = f"Codex 授权成功；sub2api 自动同步未完成：{synced['error']}"
            sync_state = "failed"
        report(
            stage="sub2api_sync", message=sync_message,
            state=sync_state, level="WARNING" if sync_state == "failed" else "INFO", detail=synced,
        )
        result.update({"sub2api_sync": synced, "message": sync_message})
        run_summary.update({"sub2api_sync": synced, "message": sync_message})
        persisted = state.finish(
            final_status, message=sync_message, error=final_error, summary=run_summary,
        )
        return {**result, "status": final_status, "run_id": run_id, "task_persistence_confirmed": persisted}
    state.finish(final_status, message=str(result.get("message") or ""),
                   error=final_error, summary=run_summary)
    return {**result, "status": final_status, "run_id": run_id}
