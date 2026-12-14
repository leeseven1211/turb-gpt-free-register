"""Sub2API 补传执行与远端回执收口。"""
from __future__ import annotations

from . import jobs


def _handle(context):
    from core.integrations.sub2api import automatic_sync

    data = context.run.get("data") or {}
    report = getattr(context, "report", None)
    with context.lease(resource_family=jobs.RESOURCE_FAMILY, scope_kind="final"):
        if callable(report):
            report(stage="preflight", state="running", message="正在核验 Sub2API 同步任务与本地凭证")
        row = jobs.store.begin(int(data["sync_job_id"]), generation=str(data["generation"]), run_id=context.run_id)
        if row is None:
            if callable(report):
                report(stage="preflight", state="success", message="旧代际补传已由新凭证接续")
                report(stage="sub2api_sync", state="skipped", message="旧代际补传无需执行")
            return jobs.task_gateway.OperationResult.success(
                {"superseded": True}, message="旧代际补传已由新凭证接续",
                diagnostic=jobs.diagnostics.sub2api_result({
                    "status": "skipped", "reason_code": "sub2api_credential_generation_changed",
                }, started=False),
            )
        generation = row["generation"]

        def checkpoint():
            context.checkpoint()
            if context.is_cancel_requested(force=True):
                raise jobs.OperationCancelled("用户已取消 Sub2API 补传")
            if jobs.client.configured_backend_identity() != row["backend"]:
                raise jobs.client.Sub2ApiSyncError(
                    "configuration", "sub2api_backend_changed", "Sub2API 后端已变化，旧目标保留等待原后端"
                )
            credential = jobs._checked_reference(row)
            if jobs.credential_generation(credential["content"]) != generation:
                jobs.store.requeue_generation(row, credential)
                raise jobs._Superseded()
            if credential["filename"] != row["filename"]:
                jobs.store.rename_reference(
                    row["id"], filename=credential["filename"], generation=generation, run_id=context.run_id
                )
                row["filename"] = credential["filename"]
            if not row["remote_account_id"] and row["trigger"] != "manual":
                automatic_sync.checkpoint(row["filename"], row["credential_id"], row["backend"])

        sync_started = False
        remote_result = None
        writeback_started = False

        def observed_sync(summary, exc=None):
            facts = {**(remote_result or {}), **summary}
            if getattr(exc, "sub2api_uploaded", False) is True:
                facts["uploaded"] = True
            if stage := getattr(exc, "sub2api_stage", None):
                facts["stage"] = stage
            return jobs.diagnostics.sub2api_result(facts, started=False if not sync_started else None)

        def superseded(exc=None):
            return observed_sync({
                "status": "skipped",
                "reason_code": "sub2api_credential_generation_changed",
            }, exc)

        try:
            checkpoint()
            auth = jobs._checked_reference(row)["content"]
            if callable(report):
                report(stage="preflight", state="success", message="Sub2API 凭证与后端校验通过")
                report(stage="sub2api_sync", state="running", message="正在上传并启用 Sub2API 凭证")
            sync_started = True
            if row["remote_account_id"]:
                result = jobs.client.update_and_enable_configured_account(
                    auth, int(row["remote_account_id"]), checkpoint=checkpoint, expected_backend=row["backend"]
                )
            else:
                # 旧上传入口每个请求前执行 checkpoint，配置切换也不得继续发送。
                result = jobs.client.upload_and_enable_configured_codex_oauth_credential(
                    auth, checkpoint=checkpoint, expected_backend=row["backend"]
                )
            remote_result = result
            checkpoint()
            if not result.get("uploaded") or not result.get("enabled"):
                raise jobs.client.Sub2ApiSyncError(
                    "confirm",
                    "sub2api_sync_unconfirmed",
                    "Sub2API 尚未确认凭证更新和调度启用",
                    uploaded=bool(result.get("uploaded")),
                    sub2api_account_id=result.get("sub2api_account_id"),
                )
            writeback_started = True
            saved = jobs.store.finish(
                row["id"],
                generation=generation,
                run_id=context.run_id,
                status="success",
                stage="complete",
                remote_account_id=result.get("sub2api_account_id"),
                fence=context.execution_fence,
                credential_scope=jobs.binding_scope({"email": row["email"], "content": auth}),
                metadata={"kind": "uploaded", "filename": row["filename"]},
            )
            if callable(report):
                report(stage="sub2api_sync", state="success", message="Sub2API 凭证同步与调度启用已确认")
            diagnostic = jobs.diagnostics.sub2api_result({
                **result, "status": "success", "local_confirmation": saved is True,
                **({"stage": "persist_metadata", "error_code": "sub2api_local_confirmation_conflict"} if not saved else {}),
            })
            return jobs.task_gateway.OperationResult.success(
                {"synced": saved, "sub2api_account_id": result.get("sub2api_account_id")},
                message="Sub2API 凭证同步与调度启用已确认",
                diagnostic=diagnostic,
            )
        except automatic_sync.AutomaticSyncRedirected as exc:
            context.checkpoint()
            if context.is_cancel_requested(force=True):
                jobs.store.cancel(row["id"], generation=generation, run_id=context.run_id,
                             execution_id=context.execution_id)
                raise jobs.OperationCancelled("用户已取消 Sub2API 补传")
            summary = exc.result()
            status = "superseded" if summary.get("pending") else (
                "cancelled" if summary.get("reason_code") == "sub2api_sync_cancelled" else "disconnected"
            )
            jobs.store.finish(
                row["id"], generation=generation, run_id=context.run_id,
                status=status, stage="redirected", error_code=summary.get("reason_code"),
                fence=context.execution_fence,
            )
            if callable(report):
                report(stage="sub2api_sync", state="skipped", message=summary["message"])
            return jobs.task_gateway.OperationResult.success(
                summary, message=summary["message"],
                diagnostic=observed_sync(summary, exc),
            )
        except jobs._Superseded as exc:
            if callable(report):
                report(stage="sub2api_sync" if sync_started else "preflight", state="success", message="凭证代际已更新，等待新代际补传")
                if not sync_started:
                    report(stage="sub2api_sync", state="skipped", message="等待新代际补传")
            return jobs.task_gateway.OperationResult.success({"superseded": True}, message="凭证代际已更新，等待新代际补传",
                                                        diagnostic=superseded(exc))
        except jobs.OperationCancelled:
            jobs.store.cancel(row["id"], generation=generation, run_id=context.run_id, execution_id=context.execution_id)
            raise
        except jobs.task_gateway.OperationLeaseLost:
            raise
        except jobs._Blocked as exc:
            if callable(report):
                report(stage="sub2api_sync" if sync_started else "preflight", state="failed", message=str(exc), detail={"error_code": exc.code})
            return jobs._blocked_result(context, row, exc)
        except Exception as exc:
            known = isinstance(exc, jobs.client.Sub2ApiSyncError)
            code = exc.code if known else "sub2api_sync_execution_error"
            stage = exc.stage if known else "sync"
            error = str(exc) if known else f"Sub2API 补传在 {stage} 阶段发生 {type(exc).__name__}"
            if code == "sub2api_account_missing" and row.get("remote_account_id"):
                try:
                    # 明确的原目标 404 直接解绑；写入前仍复核取消、后端及凭证代际。
                    checkpoint()
                    detached = jobs.store.disconnect_target(
                        int(row["credential_id"]), row["backend"], int(row["remote_account_id"]),
                        generation=generation, run_id=context.run_id, fence=context.execution_fence,
                    )
                    if detached:
                        message = "远端账号已删除，已解除对应关联并结束自动补传"
                        if callable(report):
                            report(stage="sub2api_sync", state="success", message=message,
                                   detail={"reason_code": "sub2api_remote_deleted"})
                        return jobs.task_gateway.OperationResult.success(
                            {"disconnected": True, "reason_code": "sub2api_remote_deleted",
                             "previous_sub2api_account_id": row["remote_account_id"], "retry_pending": False},
                            message=message,
                            diagnostic=jobs.diagnostics.sub2api_result({
                                "status": "skipped", "stage": "resolve_account",
                                "reason_code": "sub2api_remote_deleted",
                            }),
                        )
                except jobs.OperationCancelled:
                    jobs.store.cancel(row["id"], generation=generation, run_id=context.run_id,
                                 execution_id=context.execution_id)
                    raise
                except jobs.task_gateway.OperationLeaseLost:
                    raise
                except jobs._Superseded as superseded_error:
                    if callable(report):
                        report(stage="sub2api_sync", state="success", message="旧补传失败已由新凭证代际接续")
                    return jobs.task_gateway.OperationResult.success(
                        {"superseded": True}, message="旧补传失败已由新凭证代际接续",
                        diagnostic=superseded(superseded_error),
                    )
                except jobs._Blocked as blocked:
                    if callable(report):
                        report(stage="sub2api_sync" if sync_started else "preflight", state="failed", message=str(blocked), detail={"error_code": blocked.code})
                    return jobs._blocked_result(context, row, blocked)
                except jobs.client.Sub2ApiSyncError as disconnect_error:
                    code, stage, error = disconnect_error.code, disconnect_error.stage, str(disconnect_error)
                except Exception as disconnect_error:
                    jobs.logger.warning("Sub2API 远端删除关联收口暂未完成：%s", type(disconnect_error).__name__)
            backend_changed = code == "sub2api_backend_changed"
            delay = min(300, 15 * 2 ** min(max(0, row["attempt_count"] - 1), 5))
            context.checkpoint()
            # 远端异常也可能晚于凭证更新，旧失败不能写入新代际元数据。
            try:
                credential = jobs._checked_reference(row)
            except jobs._Blocked as blocked:
                if callable(report):
                    report(stage="sub2api_sync" if sync_started else "preflight", state="failed", message=str(blocked), detail={"error_code": blocked.code})
                return jobs._blocked_result(context, row, blocked)
            if jobs.credential_generation(credential["content"]) != generation:
                jobs.store.requeue_generation(row, credential)
                if callable(report):
                    report(stage="sub2api_sync" if sync_started else "preflight", state="success", message="旧补传失败已由新凭证代际接续")
                return jobs.task_gateway.OperationResult.success(
                    {"superseded": True}, message="旧补传失败已由新凭证代际接续",
                    diagnostic=superseded(),
                )
            if credential["filename"] != row["filename"]:
                jobs.store.rename_reference(
                    row["id"], filename=credential["filename"], generation=generation, run_id=context.run_id
                )
                row["filename"] = credential["filename"]
            saved = jobs.store.finish(
                row["id"],
                generation=generation,
                run_id=context.run_id,
                status="blocked_backend" if backend_changed else "pending",
                stage=stage,
                error_code=code,
                error=error,
                remote_account_id=getattr(exc, "sub2api_account_id", None),
                delay_seconds=delay,
                fence=context.execution_fence,
                metadata={"kind": "failed", "filename": row["filename"], "error": f"{code}: {error}"},
            )
            if callable(report):
                report(stage="sub2api_sync" if sync_started else "preflight", state="failed", message=error, detail={"error_code": code})
            diagnostic = jobs.diagnostics.sub2api_result({
                "status": "failed",
                "stage": "persist_metadata" if writeback_started else stage,
                "error_code": "sub2api_sync_metadata_write_failed" if writeback_started else code,
                "uploaded": bool((remote_result or {}).get("uploaded") or getattr(exc, "uploaded", False)),
                "enabled": (remote_result or {}).get("enabled"),
                **({"local_confirmation": False} if writeback_started else {}),
            }, started=False if not sync_started else None, exception=exc)
            return jobs.task_gateway.OperationResult.failed(
                error, {"retry_pending": saved, "stage": stage, "error_code": code}, diagnostic=diagnostic,
            )


def _blocked_result(context, row, exc):
    jobs.store.finish(
        row["id"],
        generation=row["generation"],
        run_id=context.run_id,
        status=exc.blocked_status,
        stage=exc.stage,
        error_code=exc.code,
        error=str(exc),
        fence=context.execution_fence,
    )
    summary = {"blocked": True, "stage": exc.stage, "error_code": exc.code}
    return jobs.task_gateway.OperationResult.failed(
        str(exc), summary, diagnostic=jobs.diagnostics.sub2api_result({**summary, "status": "failed"}, exception=exc),
    )
