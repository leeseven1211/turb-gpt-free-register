"""手动上传沿用原上传步骤，通过持久任务统一取得全局与同步类型许可。"""
from __future__ import annotations

from contextlib import nullcontext
from datetime import datetime
import json
import logging
from typing import Any
import uuid

from core import db
from core.codex import token_refresh_service
from core.integrations.sub2api import client
from core.operations import concurrency, task_gateway
from core.operations.diagnostics.adapters import codex as diagnostics
from core.operations.runtime import OperationCancelled
from core.storage import records, sub2api as sub2api_store
from core.storage import codex as credential_store
from core.storage.operations import store as operation
from core.storage.sub2api import credential_generation

logger = logging.getLogger(__name__)
TASK_TYPE = "sub2api_manual_upload"
RESOURCE_FAMILY = "openai_interactive"


class ManualUploadError(ValueError):
    """只携带明确分类的本地说明，不保存凭据或远端响应正文。"""

    def __init__(self, code: str, message: str, *, stage: str = "read_credential") -> None:
        self.code, self.stage = code, stage
        super().__init__(message)


def register_actions() -> None:
    task_gateway.register_operation_actions(
        TASK_TYPE,
        retry_handler=task_gateway.default_operation_retry,
        cancel_handler=task_gateway.default_operation_cancel,
        terminate_handler=task_gateway.default_operation_terminate,
    )


def register_handler() -> None:
    concurrency.register_admission_alias(TASK_TYPE, "sub2api_sync")
    task_gateway.register_operation_handler(TASK_TYPE, _handle, config_allowlist=())
    register_actions()


def _read(filename: str) -> tuple[dict, str, dict | None, dict | None]:
    try:
        row = credential_store.get_codex_account(filename)
    except ValueError as exc:
        raise ManualUploadError("sub2api_credential_invalid", "Codex 凭证文件名无效") from exc
    account = db.get_account_by_email(str((row or {}).get("email") or "")) if row else None
    if row and (str(row.get("oauth_account_status") or "").lower() == "deactivated" or db.account_is_deactivated(account)):
        raise ManualUploadError("sub2api_account_deactivated", "关联账号已停用，禁止上传 OAuth 凭证")
    if row and token_refresh_service.refresh_error_requires_reauth(row.get("oauth_refresh_error")):
        raise ManualUploadError("sub2api_credential_reauthorization_required", "当前 Codex 凭证需重新授权后才能上传")
    try:
        text, actual_filename = db.read_codex_credential(filename)
        auth = json.loads(text)
    except (ValueError, TypeError) as exc:
        raise ManualUploadError("sub2api_credential_invalid", "Codex 凭证不存在或 JSON 格式无效") from exc
    if not isinstance(auth, dict):
        raise ManualUploadError("sub2api_credential_invalid", "Codex 凭证必须是 JSON 对象")
    email = str(auth.get("email") or "").strip()
    linked = db.get_account_by_email(email) if email else account
    if db.account_is_deactivated(linked):
        raise ManualUploadError("sub2api_account_deactivated", "关联账号已停用，禁止上传 OAuth 凭证")
    return auth, actual_filename, linked, row


def queue_filename(filename: str) -> dict[str, Any]:
    """只保存原存储引用与目标摘要，上传在 worker 获准后执行。"""
    register_handler()
    auth, name, account, _row = _read(str(filename or "").strip())
    backend = client.configured_backend_identity()
    reference = records.get_row_by(records.CODEX_CREDENTIALS, "filename", name)
    if not reference:
        raise ManualUploadError("sub2api_credential_missing", "原 Codex 凭证已不存在，手动上传未入队")
    if not isinstance(reference.get("content"), dict) or credential_generation(reference["content"]) != credential_generation(auth):
        raise ManualUploadError("sub2api_credential_generation_changed", "本地凭证在提交时已更新，请重新上传")
    request_id = f"manual-upload:{uuid.uuid4().hex}"
    result = task_gateway.submit_durable_operation(
        task_type=TASK_TYPE,
        account_id=int(account["id"]) if account else None,
        email=str(auth.get("email") or ""),
        trigger="manual_upload",
        source_id=request_id,
        idempotency_key=request_id,
        resource_family=RESOURCE_FAMILY,
        data={"filename": name, "credential_id": int(reference["id"]),
              "credential_generation": credential_generation(auth), "backend_identity": backend},
    )
    return {**result, "filename": name, "status": str(result.get("status") or "queued")}


def queue_account(account: dict) -> dict[str, Any]:
    if db.account_is_deactivated(account):
        raise ManualUploadError("sub2api_account_deactivated", "关联账号已停用，禁止上传 OAuth 凭证")
    if str(account.get("codex_status") or "") != "success":
        raise ManualUploadError("sub2api_oauth_incomplete", "该账号尚未完成 Codex OAuth")
    email = str(account.get("email") or "").strip().casefold()
    row = credential_store.get_codex_account_by_email(email)
    if row is None:
        raise ManualUploadError("sub2api_credential_missing", "Codex 状态已通过，但本地未找到对应 OAuth JSON")
    return queue_filename(str(row.get("filename") or ""))


def queue_filenames(filenames, *, trigger="manual_upload") -> dict[str, Any]:
    from core.codex.bulk_submission import submit_upload
    return submit_upload(filenames=filenames, trigger=trigger)


def queue_accounts(account_ids, *, trigger="manual_upload") -> dict[str, Any]:
    from core.codex.bulk_submission import submit_upload
    return submit_upload(account_ids=account_ids, trigger=trigger)


def _bound_reference(data: dict, *, expected_email: str, conn=None, for_update: bool = False) -> dict:
    credential_id = int(data.get("credential_id") or 0)
    reference = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn, for_update=for_update) if credential_id else None
    if reference is None:
        raise ManualUploadError("sub2api_credential_missing", "原 Codex 凭证已不存在，同名新凭证不会替代原上传目标")
    content = reference.get("content")
    if not isinstance(content, dict):
        raise ManualUploadError("sub2api_credential_invalid", "原 Codex 凭证内容无效")
    if credential_generation(content) != data.get("credential_generation"):
        raise ManualUploadError("sub2api_credential_generation_changed", "本地凭证代际已更新，原上传回执保留；请按新凭证重新上传")
    if str(content.get("email") or "").strip().casefold() != str(expected_email or "").strip().casefold():
        raise ManualUploadError("sub2api_credential_identity_mismatch", "原 Codex 凭证身份与上传目标不一致")
    if str(reference.get("oauth_account_status") or "").lower() == "deactivated":
        raise ManualUploadError("sub2api_account_deactivated", "关联凭证已确认停用，手动上传未执行")
    if token_refresh_service.refresh_error_requires_reauth(reference.get("oauth_refresh_error")):
        raise ManualUploadError("sub2api_credential_reauthorization_required", "当前 Codex 凭证需重新授权后才能上传")
    return reference


def _commit_upload(context, data: dict, result: dict) -> str:
    """在短事务中锁定原 ID/代际，合并两个计数并读回，避免标记同名新凭证。"""
    fence = context.execution_fence if context.account_id else None
    with records.transaction() as conn, conn.cursor() as cur:
        if fence:
            operation.fence_execution(cur, **fence)
        else:
            operation._remote_checkpoint_fence(cur, context.run_id, execution_id=context.execution_id,
                                               lease_token=None, require_lease=False)
        reference = _bound_reference(data, expected_email=context.email, conn=conn, for_update=True)
        now = datetime.now().isoformat(timespec="seconds")
        changes = {"exported_count": int(reference.get("exported_count") or 0) + 1,
                   "sub2_uploaded_count": int(reference.get("sub2_uploaded_count") or 0) + 1,
                   "exported_at": now, "sub2_uploaded_at": now, "sub2_sync_error": None, "updated_at": now}
        remote_id = result.get("sub2api_account_id")
        has_remote_id = type(remote_id) is int and remote_id > 0
        if has_remote_id:
            changes.update(sub2api_account_id=remote_id, sub2api_backend_identity=data["backend_identity"])
        if not records.patch_row(records.CODEX_CREDENTIALS, int(reference["id"]), changes, conn=conn):
            raise ManualUploadError("sub2api_manual_local_writeback_failed", "原凭证上传状态未写回", stage="local_writeback")
        confirmed = _bound_reference(data, expected_email=context.email, conn=conn)
        if any(confirmed.get(key) != value for key, value in changes.items()):
            raise ManualUploadError("sub2api_manual_local_writeback_failed", "原凭证上传状态读回未确认", stage="local_writeback")
        if has_remote_id and not sub2api_store.restore_manual_association(
            conn, credential_id=int(reference["id"]), backend=data["backend_identity"],
            generation=data["credential_generation"], remote_account_id=remote_id,
        ):
            raise ManualUploadError(
                "sub2api_manual_local_writeback_failed", "Sub2API 远端关联未登记", stage="local_writeback",
            )
        return str(confirmed["filename"])


def _handle(context):
    data = context.run.get("data") or {}
    scope = context.lease(resource_family=RESOURCE_FAMILY, scope_kind="final") if context.account_id else nullcontext()
    with scope:
        stage = "read_credential"
        remote_started = False
        remote_completed = False
        local_confirmation = None
        receipt_operation = None
        receipt_actions = []

        def observe(summary, *, status, error=None):
            values = {**summary, "status": status, "local_confirmation": local_confirmation}
            actions, issues = diagnostics.sub2api_facts(
                values, upload_operation=TASK_TYPE, started=remote_started, exception=error,
            )
            if local_confirmation is True:
                actions.append(diagnostics.readback_action("sub2api_metadata_readback", True))
            actions.extend(receipt_actions)
            primary = issues.pop(0) if status == "failed" and issues else None
            if receipt_operation is not None:
                actions.append(diagnostics.local_action(receipt_operation, False))
                primary = diagnostics.issue("sub2api_manual_receipt_writeback_failed", "sub2api_sync",
                                            receipt_operation, "sub2api", exception=error)
            return diagnostics.observation(primary=primary, issues=issues, actions=actions, stage="sub2api_sync")

        try:
            context.checkpoint()
            context.report(stage="preflight", state="running", message="正在校验本地 Codex 凭证与 Sub2API 配置")
            reference = _bound_reference(data, expected_email=context.email)
            auth, filename = reference["content"], str(reference["filename"])
            if client.configured_backend_identity() != data.get("backend_identity"):
                raise ManualUploadError("sub2api_backend_changed", "Sub2API 后端已变化，原上传目标保留；请恢复原后端或重新提交", stage="configuration")
            sub2api_store.init()
            context.report(stage="preflight", state="success", message="Sub2API 手动上传预检通过")
            stage = "upload"
            context.report(stage="sub2api_sync", state="running", message="开始手动上传 Codex OAuth 凭证", detail={"mode": "manual_upload"})
            context.remote_request_started("sub2api_manual_upload", detail={"backend_identity": data.get("backend_identity")})
            remote_started = True
            result = client.upload_configured_codex_oauth_credential(
                auth, checkpoint=context.checkpoint, expected_backend=str(data.get("backend_identity") or ""),
            )
            remote_completed = True
            receipt_operation = "sub2api_response_receipt"
            context.remote_request_receipt(outcome="received", receipt_state="local_commit_required",
                                           detail={"remote_result_confirmed": True})
            receipt_actions.append(diagnostics.local_action(receipt_operation, True))
            receipt_operation = None
            stage = "local_writeback"
            context.checkpoint()
            local_confirmation = False
            filename = _commit_upload(context, data, result)
            local_confirmation = True
            receipt_operation = "sub2api_confirmation_receipt"
            context.remote_request_receipt(outcome="confirmed", receipt_state="confirmed", detail={
                "remote_result_confirmed": True, "local_business_writeback_confirmed": True,
                "local_readback_confirmed": True,
            })
            receipt_actions.append(diagnostics.local_action(receipt_operation, True))
            receipt_operation = None
            context.report(stage="sub2api_sync", state="success", message="手动上传 Sub2API 已完成")
            summary = {"ok": True, "uploaded": True, "filename": filename, "mode": "manual_upload",
                       "status_code": result.get("status_code"), "sub2api_account_id": result.get("sub2api_account_id")}
            diagnostic = observe(summary, status="success")
            return task_gateway.OperationResult.success(summary, message="手动上传 Sub2API 已完成",
                                                        diagnostic=diagnostic)
        except (OperationCancelled, task_gateway.OperationLeaseLost):
            raise
        except (ManualUploadError, client.Sub2ApiSyncError) as exc:
            code = exc.code
            summary = {"ok": False, "mode": "manual_upload", "error_code": code, "stage": stage if remote_completed else exc.stage,
                       "uploaded": remote_completed or bool(getattr(exc, "uploaded", False))}
            diagnostic = observe(summary, status="failed", error=exc)
            if remote_started:
                if not remote_completed and code in {"sub2api_auth_rejected", "sub2api_upload_rejected"}:
                    context.remote_request_receipt(outcome="rejected", receipt_state="rejected", detail={"error_code": code})
                    context.report(stage="sub2api_sync", state="failed", message=str(exc), detail={"error_code": code})
                else:
                    return task_gateway.OperationResult.request_unknown(str(exc), summary, diagnostic=diagnostic)
            else:
                context.report(stage="sub2api_sync" if stage != "read_credential" else "preflight", state="failed", message=str(exc), detail={"error_code": code})
            return task_gateway.OperationResult.failed(str(exc), summary, diagnostic=diagnostic)
        except Exception as exc:
            code = "sub2api_manual_local_writeback_failed" if remote_completed else "sub2api_manual_execution_failed"
            message = f"手动上传在{stage}阶段发生 {type(exc).__name__}，请查看任务日志"
            logger.exception("手动上传异常：阶段=%s 分类=%s", stage, code)
            summary = {"ok": False, "mode": "manual_upload", "error_code": code, "stage": stage,
                       "uploaded": remote_completed}
            diagnostic = observe(summary, status="failed", error=exc)
            if remote_started:
                return task_gateway.OperationResult.request_unknown(message, summary, diagnostic=diagnostic)
            context.report(stage="sub2api_sync" if stage != "read_credential" else "preflight", state="failed", message=message, detail={"error_code": code})
            return task_gateway.OperationResult.failed(message, summary, diagnostic=diagnostic)
