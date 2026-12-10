"""自动同步按原后端与既有关联排队，首次上传才允许按邮箱导入。"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from core.integrations.sub2api import jobs
from core.integrations.sub2api.client import Sub2ApiSyncError
from core.storage import sub2api as store
from core.storage.sub2api_repair_ownership import monitor_associated_targets


class AutomaticSyncRedirected(RuntimeError):
    def __init__(self, summary: dict[str, Any]) -> None:
        super().__init__(summary["message"])
        self.summary = summary

    def result(self) -> dict[str, Any]:
        if getattr(self, "sub2api_uploaded", False):
            return {**self.summary, "uploaded": True, "sub2api_account_id": getattr(self, "sub2api_account_id", None)}
        return self.summary


def _disconnected(policy: dict) -> dict[str, Any]:
    if policy.get("reason_code") == "sub2api_sync_cancelled":
        return {
            "status": "skipped",
            "reason_code": "sub2api_sync_cancelled",
            "message": "已按用户请求停止 Sub2API 自动同步",
        }
    return {
        "status": "skipped",
        "reason_code": "sub2api_remote_deleted",
        "message": "远端账号已删除，已解除关联，跳过自动同步",
    }


def queue_associated_targets(
    filename: str,
    credential_id: int | None,
    backend: str,
    *,
    remote_account_ids: list[int] | None = None,
    trigger: str = "automatic",
) -> dict[str, Any] | None:
    """仅在允许按邮箱自动同步时返回 None。"""
    if not credential_id:
        raise Sub2ApiSyncError(
            "read_credential", "sub2api_credential_generation_changed",
            "本地 Codex 凭证已变化，跳过本次自动同步",
        )
    policy = store.association_policy(credential_id, backend)
    if policy["disconnected"]:
        associated_ids = policy["remote_account_ids"]
        if remote_account_ids is None:
            remote_account_ids = associated_ids
        else:
            remote_account_ids = [item for item in remote_account_ids if item in associated_ids]
        if not remote_account_ids:
            return _disconnected(policy)
    elif remote_account_ids is None and policy["remote_account_ids"]:
        remote_account_ids = policy["remote_account_ids"]
    if remote_account_ids is None:
        return None
    if not remote_account_ids:
        raise Sub2ApiSyncError("queue_sync", "sub2api_account_id_invalid", "Sub2API 同步缺少有效的远端账号 ID")
    if trigger == "sub2api_monitor":
        owned = set(policy["remote_account_ids"])
        if not set(remote_account_ids) <= owned:
            owned.update(monitor_associated_targets(credential_id, backend))
        remote_account_ids = [item for item in remote_account_ids if item in owned]
        if not remote_account_ids:
            return {
                "status": "skipped", "reason_code": "sub2api_credential_identity_mismatch",
                "message": "本地凭据与 Sub2API 巡检目标身份不符，已跳过同步",
            }
    queued = jobs.queue_sync(
        filename, remote_account_ids=remote_account_ids, trigger=trigger, expected_backend=backend,
        expected_credential_id=credential_id,
    )
    if not queued.get("accepted") or queued.get("items") == []:
        latest = store.association_policy(credential_id, backend)
        if latest["disconnected"] and not set(remote_account_ids).intersection(latest["remote_account_ids"]):
            return _disconnected(latest)
        if trigger == "sub2api_monitor":
            return {
                "status": "skipped", "reason_code": "sub2api_credential_identity_mismatch",
                "message": "本地凭据与 Sub2API 巡检目标身份不符，已跳过同步",
            }
        raise Sub2ApiSyncError("queue_sync", "sub2api_sync_execution_error", "Sub2API 指定目标同步入队失败")
    return {
        "status": "pending", "pending": True, "queued": bool(queued.get("run_id")),
        "message": "仍关联的 Sub2API 账号已进入凭证同步队列",
    }


def checkpoint(
    filename: str,
    credential_id: int | None,
    backend: str,
    *,
    before_request: Callable[[], None] | None = None,
) -> None:
    """在实际远端请求前复核，避免账号查询期间出现的断联被泛导入绕过。"""
    if before_request is not None:
        before_request()
    summary = queue_associated_targets(filename, credential_id, backend)
    if summary is not None:
        raise AutomaticSyncRedirected(summary)
