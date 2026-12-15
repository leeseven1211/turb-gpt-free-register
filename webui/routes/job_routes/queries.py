"""列表、详情与公开读取接口。"""
from __future__ import annotations

from time import monotonic

from flask import jsonify, request
from core.storage import admin_repository
from core.storage.task_queries import task_query
from core import db
from core import operation_task_store
from core.registration import service as svc
from core.operations.presentation import public_progress_snapshot, public_result_status
from webui.runtime import WebUIContext
from core.registration.batch_progress import ACTIVE_JOB_STATUSES
from webui.presentation.job_batches import _job_attempts_summary, _latest_progress_batch
from webui.route_helpers import _compact_job_for_list, _job_error_info
from webui.routes.job_routes.common import _attach_projection_status


def register_queries_routes(bp, context: WebUIContext):
    logger = context.logger

    @bp.get("/api/jobs")
    @task_query()
    def api_jobs():
        if request.args.get("view", "").strip().lower() != "batch":
            return jsonify({"ok": False, "error": "注册进度请指定 view=batch"}), 400
        progress_detail = request.args.get("progress_detail", "1").lower() not in {"0", "false", "no"}
        started = monotonic()
        result = admin_repository.list_jobs(
            progress_batch_id=request.args.get("progress_batch_id", "").strip(),
            progress_detail=progress_detail,
        )
        batch = result.pop("batch")
        elapsed = monotonic() - started
        if elapsed >= 1.0:
            logger.info("[jobs] 注册批次 %s 个任务，耗时 %.2f 秒", len(batch.current), elapsed)
        if progress_detail:
            active = [row for row in batch.current if row.get("status") in ACTIVE_JOB_STATUSES]
            if active:
                try:
                    snapshots = operation_task_store.get_registration_progress(row["id"] for row in active)
                except Exception:
                    logger.exception("读取注册任务统一进度失败")
                else:
                    for row in active:
                        row.update(snapshots.get(int(row["id"]), {}))
        result["progress_batch"] = _latest_progress_batch(
            batch, summarize_routes=True, public_status=True, progress_detail=progress_detail,
        )
        return jsonify(_attach_projection_status(result))

    @bp.get("/api/jobs/<int:job_id>/progress")
    @task_query()
    def api_job_progress(job_id: int):
        """读取展开卡片对应的执行和阶段证据。"""
        job, attempts = admin_repository.registration_progress_history(job_id)
        if job is None:
            return jsonify({"ok": False, "error": "注册任务不存在"}), 404
        retry = svc.get_retry_info_bulk([job])
        job.update(retry.get(job_id, {}))
        job["display_status"] = job.get("display_status") or job.get("status")
        for attempt in attempts:
            attempt["status"] = public_result_status(attempt.get("status"), attempt)
        try:
            snapshots = operation_task_store.get_registration_progress([job_id])
        except Exception:
            logger.exception("读取注册任务统一进度失败")
            snapshots = {}
        job.update(snapshots.get(job_id, {}))
        compact = _compact_job_for_list(job, summarize_routes=True, public_status=True)
        compact["attempts"] = _job_attempts_summary(attempts, job, compact, public_status=True)
        compact["retry_count"] = max(int(attempt.get("retry_attempt") or 0) for attempt in attempts)
        compact["root_job_id"] = int(job.get("root_job_id") or job_id)
        if job.get("effective_batch_id"):
            compact["batch_id"] = job["effective_batch_id"]
        return jsonify({"ok": True, "job": compact})

    @bp.get("/api/jobs/<int:job_id>/log")
    def api_job_log(job_id: int):
        job = db.get_job(job_id)
        if not job:
            return jsonify({"ok": False, "error": "任务不存在"}), 404
        job = {**job, **admin_repository.registration_log_bindings([job_id]).get(job_id, {})}
        error_info = _job_error_info(job, public_status=True)
        job["status"] = public_result_status(job.get("status"), job)
        if job.get("display_status"):
            job["display_status"] = public_result_status(job["display_status"], job)
        if isinstance(job.get("progress"), dict):
            job["progress"] = public_progress_snapshot(job["progress"])
        if error_info or job.get('diagnostic_state') in {'stale','ready'}:
            job["error_info"] = error_info
        return jsonify({
            "ok": True,
            "job": job,
            "log": svc.read_job_log(job_id),
        })
