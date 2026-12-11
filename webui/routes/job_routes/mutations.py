"""状态修改和批量控制接口。"""
from __future__ import annotations

from flask import jsonify, request
from core import operation_task_store
from core.registration import service as svc
from webui.runtime import WebUIContext
from webui.routes.job_routes.common import logger


def register_mutations_routes(bp, context: WebUIContext):
    logger = context.logger

    @bp.post("/api/jobs/cancel-pending")
    def api_jobs_cancel_pending():
        """取消所有还在排队（status=pending）的任务。已在 running 的不动。"""
        cancelled = operation_task_store.cancel_pending_jobs_many()
        return jsonify({"ok": True, "cancelled": cancelled})

    @bp.post("/api/jobs/batches/<batch_id>/cancel")
    def api_batch_jobs_cancel(batch_id: str):
        """只取消指定批次中尚未启动的任务。"""
        cancelled = operation_task_store.cancel_pending_jobs_many(batch_id=batch_id)
        return jsonify({"ok": True, "batch_id": batch_id, "cancelled": cancelled})

    @bp.post("/api/jobs/batches/<batch_id>/stop")
    def api_batch_jobs_stop(batch_id: str):
        """一次停止指定批次的运行中任务，避免前端逐任务并发请求。"""
        data = request.get_json(silent=True) or {}
        result = svc.request_stop_batch(
            batch_id,
            cancel_pending=bool(data.get("cancel_pending", False)),
        )
        if not result.get("ok"):
            return jsonify(result), int(result.get("status") or 400)
        return jsonify(result)

    @bp.post("/api/jobs/<int:job_id>/stop")
    def api_job_stop(job_id: int):
        """手动停止单个注册任务。pending 取消；running 发送停止信号。"""
        result = svc.request_stop_job(job_id)
        if not result.get("ok"):
            return jsonify({"ok": False, "error": result.get("error") or "停止失败"}), int(result.get("status") or 400)
        return jsonify(result)

    @bp.post("/api/jobs/<int:job_id>/retry")
    def api_job_retry(job_id: int):
        """重试失败/停止/取消任务；服务端自动判断完整注册或 Codex 补跑。"""
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "请求体必须是对象"}), 400
        registration_driver = data.get("registration_driver") if "registration_driver" in data else None
        if "registration_driver" in data and registration_driver not in {"roxy", "protocol_oss_2"}:
            return jsonify({"ok": False, "error": "registration_driver 仅支持 roxy 或 protocol_oss_2"}), 400
        if "debug_enabled" in data and type(data["debug_enabled"]) is not bool:
            return jsonify({"ok": False, "error": "debug_enabled 必须是布尔值"}), 400
        proxy_country = None
        if "proxy_country" in data:
            value = data["proxy_country"]
            if not isinstance(value, str) or not svc._normalize_registration_country(value):
                return jsonify({"ok": False, "error": "proxy_country 必须是有效的两位国家码"}), 400
            proxy_country = svc._normalize_registration_country(value)
        try:
            workers = svc.validate_registration_workers(data.get("workers", svc.get_executor_workers()))
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        retry_kwargs = {"registration_driver": registration_driver} if registration_driver else {}
        if "debug_enabled" in data:
            retry_kwargs["debug_enabled"] = data["debug_enabled"]
        if proxy_country is not None:
            retry_kwargs["proxy_country"] = proxy_country
        import time as _time

        _started = _time.monotonic()
        result = svc.retry_job(job_id, workers=workers, **retry_kwargs)
        _elapsed = _time.monotonic() - _started
        if _elapsed >= 0.5:
            logger.info(
                "[retry] job=%s ok=%s elapsed=%.2fs",
                job_id, bool(result.get("ok")), _elapsed,
            )
        if not result.get("ok"):
            return jsonify(result), int(result.get("status") or 400)
        return jsonify(result)

    @bp.post("/api/jobs/retry-bulk")
    def api_jobs_retry_bulk():
        """批量重试任务；不支持项逐条跳过并返回原因。"""
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "请求体必须是对象"}), 400
        if "registration_driver" in data:
            return jsonify({"ok": False, "error": "registration_driver 仅支持单任务待验证账号续跑"}), 400
        if "proxy_country" in data:
            return jsonify({"ok": False, "error": "proxy_country 仅支持单任务 Roxy 重跑"}), 400
        if "debug_enabled" in data and type(data["debug_enabled"]) is not bool:
            return jsonify({"ok": False, "error": "debug_enabled 必须是布尔值"}), 400
        retry_kwargs = {"debug_enabled": data["debug_enabled"]} if "debug_enabled" in data else {}
        job_ids = data.get("job_ids") or data.get("ids") or []
        if not isinstance(job_ids, list) or not job_ids:
            return jsonify({"ok": False, "error": "job_ids 必须是非空数组"}), 400
        if len(job_ids) > 500:
            return jsonify({"ok": False, "error": "单次最多重试 500 个任务"}), 400
        try:
            workers = svc.validate_registration_workers(data.get("workers", svc.get_executor_workers()))
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

        started: list[dict] = []
        reused: list[dict] = []
        skipped: list[dict] = []
        affected_batch_ids: set[str] = set()
        seen: set[int] = set()
        normalized_ids: list[int] = []
        for raw_id in job_ids:
            try:
                one_id = int(raw_id)
            except (TypeError, ValueError):
                skipped.append({"id": raw_id, "reason": "ID 非法"})
                continue
            if one_id in seen:
                continue
            seen.add(one_id)
            normalized_ids.append(one_id)
        results = svc.retry_jobs(normalized_ids, workers=workers, **retry_kwargs)
        for one_id in normalized_ids:
            result = results[one_id]
            result_job = result.get("job") or {}
            if result_job.get("batch_id"):
                affected_batch_ids.add(str(result_job.get("batch_id")))
            if not result.get("ok"):
                skipped.append({"id": one_id, "reason": result.get("error") or "不能重试"})
            elif result.get("reused"):
                reused.append(result)
            else:
                started.append(result)
        return jsonify({
            "ok": True,
            "started": started,
            "started_count": len(started),
            "reused": reused,
            "reused_count": len(reused),
            "skipped": skipped,
            "skipped_count": len(skipped),
            "debug_warnings": [row["debug_warning"] for row in started + reused if row.get("debug_warning")],
            "workers": workers,
            "batch_id": next(iter(affected_batch_ids)) if len(affected_batch_ids) == 1 else "",
            "affected_batch_ids": sorted(affected_batch_ids),
        })

    @bp.post("/api/jobs/<int:job_id>/delete")
    def api_job_delete(job_id: int):
        """删除一个任务记录。运行中的任务不允许删除；排队任务删除后执行前会自动跳过。"""
        deleted, skipped = operation_task_store.delete_registration_jobs_many([job_id])
        if not deleted:
            reason = skipped[0]["reason"] if skipped else "任务不存在"
            status_code = 409 if "运行中" in reason else 404
            return jsonify({"ok": False, "error": reason}), status_code
        try:
            from core.registration.debug import delete_job_artifacts
            delete_job_artifacts(deleted[0])
        except Exception:
            logger.exception("删除任务 #%s 的调试产物失败", job_id)
        return jsonify({"ok": True, "deleted": True})

    @bp.post("/api/jobs/delete-bulk")
    def api_jobs_delete_bulk():
        """批量删除任务记录。running 任务跳过，其它任务删除记录和日志。"""
        data = request.get_json(silent=True) or {}
        job_ids = data.get("job_ids") or data.get("ids") or []
        if not isinstance(job_ids, list) or not job_ids:
            return jsonify({"ok": False, "error": "job_ids 必须是非空数组"}), 400
        if len(job_ids) > 1000:
            return jsonify({"ok": False, "error": "单次最多删除 1000 个任务"}), 400

        invalid: list[dict] = []
        seen: set[int] = set()
        valid_ids: list[int] = []
        for raw_id in job_ids:
            try:
                job_id = int(raw_id)
            except (TypeError, ValueError):
                invalid.append({"id": raw_id, "reason": "ID 非法"})
                continue
            if job_id in seen:
                continue
            seen.add(job_id)
            valid_ids.append(job_id)

        deleted_rows, skipped = operation_task_store.delete_registration_jobs_many(valid_ids)
        skipped = invalid + skipped
        deleted = [int(row["id"]) for row in deleted_rows]
        from core.registration.debug import delete_job_artifacts
        for deleted_job in deleted_rows:
            try:
                delete_job_artifacts(deleted_job)
            except Exception:
                logger.exception("删除任务 #%s 的调试产物失败", deleted_job["id"])
        return jsonify({"ok": True, "deleted": deleted, "deleted_count": len(deleted), "skipped": skipped})
