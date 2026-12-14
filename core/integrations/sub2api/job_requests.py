"""Sub2API 凭证读取、补传意图与同步回执。"""
from __future__ import annotations

from . import jobs


def _credential_reference(filename, credential_id=None, *, conn=None):
    if conn is not None:
        return conn.credential_reference(filename, credential_id)
    return jobs.sub2api_work.credential_reference(filename, credential_id)


def _checked_reference(row, *, conn=None):
    credential = jobs._credential_reference(row["filename"], row.get("credential_id"), conn=conn)
    if not credential or not isinstance(credential.get("content"), dict):
        raise jobs._Blocked(
            "blocked_missing_credential",
            "sub2api_credential_missing",
            "本地 Codex 凭证已不存在，等待手动恢复后再次排队",
        )
    if credential.get("archived"):
        raise jobs._Blocked("blocked_archived", "sub2api_target_archived", "Codex 凭证已归档，已停止补传")
    if (str(credential["content"].get("email") or "").casefold() != str(row["email"]).casefold()
            or ((row.get("credential_scope") is not None or not row.get("credential_id") or row.get("remote_account_id"))
                and not jobs.job_binding_matches(row, credential))):
        raise jobs._Blocked(
            "blocked_credential_identity", "sub2api_credential_identity_mismatch", "本地凭证身份发生变化，等待手动核对"
        )
    return credential


def _read(filename):
    record = jobs._credential_reference(filename)
    if record is None:
        # OAuth 可能在保存新套餐时改名，旧任务通过稳定凭证行 ID 找到当前名称。
        for row in reversed(jobs.store.list_jobs(filename=filename)):
            record = jobs._credential_reference(filename, row.get("credential_id"))
            if record:
                break
    if not record or not isinstance(record.get("content"), dict):
        raise jobs._Blocked(
            "blocked_missing_credential",
            "sub2api_credential_missing",
            "本地 Codex 凭证已不存在，等待手动恢复后再次排队",
        )
    return record["content"], record["filename"]


def _ids(remote_ids):
    if remote_ids is None:
        return None
    if not isinstance(remote_ids, (list, tuple)) or any(type(value) is not int or value <= 0 for value in remote_ids):
        raise ValueError("Sub2API 账号 ID 必须为正整数列表")
    return list(dict.fromkeys(remote_ids))


def _response(items):
    active = [row for row in items if row["status"] in jobs.store.ACTIVE]
    first = active[0] if active else (items[0] if items else {})
    return {
        "accepted": True,
        "pending": any(row["status"] not in ("success", "superseded", "disconnected") for row in items),
        "items": items,
        "run_id": first.get("run_id"),
        "task_id": first.get("task_id"),
    }


def _queue(filename, *, remote_account_ids=None, trigger="manual", delay_seconds=0, backend=None, failure=None,
           preferred_job_id=None, expected_credential_id=None):
    expected_scope = None
    if expected_credential_id is not None:
        reference = jobs._credential_reference(filename, expected_credential_id)
        expected_scope = jobs.binding_scope(reference) if reference else None
        if not expected_scope or reference.get("archived"):
            return []
        auth, name = reference["content"], reference["filename"]
    elif preferred_job_id is not None:
        original = next((item for item in jobs.store.list_jobs() if item["id"] == preferred_job_id), None)
        if original is None:
            raise ValueError("原补传记录已不存在，无法确定重跑目标")
        reference = jobs._checked_reference(original)
        auth, name = reference["content"], reference["filename"]
    else:
        auth, name = jobs._read(filename)
        reference = jobs._credential_reference(name)
    email = str(auth.get("email") or "").strip()
    account = jobs.codex.get_account_by_email(email) if email else None
    backend = jobs.client.configured_backend_identity() if backend is None else backend
    if not backend:
        raise jobs.client.Sub2ApiSyncError("configuration", "sub2api_config_invalid", "Sub2API 后端尚未配置")
    return jobs.store.queue(
        name,
        backend=backend,
        generation=jobs.credential_generation(auth),
        credential_id=int(reference["id"]),
        account_id=int(account["id"]) if account else None,
        email=email,
        remote_account_ids=jobs._ids(remote_account_ids),
        trigger=str(trigger or "manual")[:80],
        delay_seconds=max(0, float(delay_seconds)),
        failure=failure,
        **({"preferred_job_id": preferred_job_id} if preferred_job_id is not None else {}),
        **({"expected_credential_scope": expected_scope} if expected_scope is not None else {}),
    )


def queue_sync(filename: str, *, remote_account_ids=None, trigger="manual", delay_seconds=0, expected_backend=None,
               preferred_job_id=None, expected_credential_id=None):
    """显式请求先持久化；父授权占租约时保留 pending，稍后再次扫描。"""
    items = jobs._queue(
        filename,
        remote_account_ids=remote_account_ids,
        trigger=trigger,
        delay_seconds=delay_seconds,
        backend=expected_backend,
        preferred_job_id=preferred_job_id,
        expected_credential_id=expected_credential_id,
    )
    jobs.enqueue_due()
    selected = {row["id"] for row in items}
    current_name = items[0]["filename"] if items else filename
    return jobs._response([row for row in jobs.store.list_jobs(filename=current_name) if row["id"] in selected])


def record_sync_failure(filename: str, summary: dict):
    """保存原请求的后端与已确认远端 ID，不因配置切换迁移旧目标。"""
    remote_id = summary.get("sub2api_account_id")
    backend = summary.get("backend_identity") or summary.get("backend") or jobs.client.configured_backend_identity()
    failure = {
        "stage": str(summary.get("stage") or "upload")[:80],
        "error_code": str(summary.get("error_code") or "sub2api_sync_failed")[:120],
        # 不接收远端正文；调用方只传分类后的本地文案。
        "error": str(summary.get("error") or "Sub2API 同步失败")[:500],
    }
    items = jobs._queue(
        filename,
        remote_account_ids=[int(remote_id)] if remote_id else None,
        trigger="oauth_failure",
        delay_seconds=15,
        backend=backend,
        failure=failure,
    )
    return jobs._response(items)


def sync_credential_id(filename: str, auth: dict) -> int | None:
    """在远端请求前固定本次凭据行，防止同名凭据被替换后误记成功。"""
    reference = jobs._credential_reference(filename)
    if (
        not reference or not isinstance(reference.get("content"), dict)
        or jobs.credential_generation(reference["content"]) != jobs.credential_generation(auth)
    ):
        return None
    return int(reference["id"])


def record_sync_success(credential_id: int | None, auth: dict, result: dict) -> bool:
    """将同次真实上传回执与稳定凭据行对账，不重新上传或改写其他远端目标。"""
    if (
        not credential_id or not result.get("uploaded") or not result.get("enabled")
        or not result.get("backend_identity")
        or type(result.get("sub2api_account_id")) is not int
        or result["sub2api_account_id"] <= 0
    ):
        return False
    return jobs.store.confirm_sync(
        credential_id=credential_id,
        backend=result["backend_identity"],
        generation=jobs.credential_generation(auth),
        remote_account_id=result["sub2api_account_id"],
        count_upload=True,
    )
