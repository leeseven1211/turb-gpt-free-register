"""列表、详情与公开读取接口。"""
from __future__ import annotations

from flask import jsonify, request
from core.storage import admin_repository
from core.storage.task_query_context import task_query
from core import db
from core import operation_task_store
from core.registration import service as svc
from core.operations.presentation import public_progress_snapshot, public_result_status
from webui.runtime import WebUIContext
from webui.route_helpers import _compact_job_for_list, _current_progress_jobs, _job_attempts_summary, _job_error_info, _latest_progress_batch
from webui.routes.job_routes.common import _attach_projection_status, logger


def register_queries_routes(bp, context: WebUIContext):
    logger = context.logger

    @bp.get("/api/jobs")
    @task_query()
    def api_jobs():
        import time as _time

        _list_started = _time.monotonic()
        view = str(request.args.get("view", default="") or "").strip().lower()
        if view not in {"", "batch", "table"}:
            return jsonify({"ok": False, "error": "view 仅支持 batch 或 table"}), 400
        limit = request.args.get("limit", default=100, type=int)
        status_filter = str(request.args.get("status", default="") or "").strip().lower()
        query = str(request.args.get("q", default="") or "").strip()
        id_filter = str(request.args.get("id", default="") or "").strip().lstrip("#")
        email_filter = str(request.args.get("email", default="") or "").strip().lower()
        email_source_filter = str(request.args.get("email_source", default="") or "").strip().lower()
        proxy_filter = str(request.args.get("proxy", default="") or "").strip().lower()
        error_filter = str(request.args.get("error", default="") or "").strip().lower()
        date_from = str(request.args.get("date_from", default="") or "").strip()
        date_to = str(request.args.get("date_to", default="") or "").strip()
        progress_batch_id = str(request.args.get("progress_batch_id", default="") or "").strip()
        progress_detail = view != "batch" or request.args.get("progress_detail", "1").lower() not in {"0", "false", "no"}
        paged = str(request.args.get("paged", default="") or "").lower() in {"1", "true", "yes"}
        page_arg = request.args.get("page", default=None, type=int)
        page_size_arg = request.args.get("page_size", default=None, type=int)
        from config import email as _email_cfg
        manual_otp_required = not bool(getattr(_email_cfg, "USE_EMAIL_SERVICE", True))
        page = max(1, int(page_arg or 1))
        page_size = max(1, min(500, int(page_size_arg or limit or 50)))
        result = admin_repository.list_jobs(
            admin_repository.PageRequest(
                page=page,
                page_size=page_size,
                filters={
                    "status": status_filter,
                    "q": query,
                    "id": id_filter,
                    "email": email_filter,
                    "email_source": email_source_filter,
                    "proxy": proxy_filter,
                    "error": error_filter,
                    "date_from": date_from,
                    "date_to": date_to,
                },
            ),
            progress_batch_id=progress_batch_id,
            public_status=True,
            **({"view": view} if view else {}),
            **({"include_facets": False} if request.args.get("include_facets", "1").lower() in {"0", "false", "no"} else {}),
            **({"progress_detail": False} if not progress_detail else {}),
        )
        rows = result.get("items") or []
        progress_rows = result.pop("progress_rows", [])
        if _list_started is not None:
            _list_elapsed = _time.monotonic() - _list_started
            if _list_elapsed >= 1.0:
                logger.info("[jobs] view=%s rows=%s elapsed=%.2fs", view or "table", len(rows), _list_elapsed)
        if view != "table" and progress_detail:
            # 完整事件只服务当前卡片；历史尝试保留元数据，详情仍由原接口提供。
            snapshot_rows = _current_progress_jobs(progress_rows) if view == "batch" else [*rows, *progress_rows]
            # 只为当前页可见行和活跃行构建进度快照；历史行不再整批重算。
            _focus_ids = {int(row["id"]) for row in rows if row.get("id")}
            _active_states = {"pending", "running", "stopping", "cancelling", "settling", "waiting"}
            snapshot_rows = [
                row for row in snapshot_rows
                if int(row.get("id") or 0) in _focus_ids
                or str(row.get("status") or "").strip().lower() in _active_states
            ]
            try:
                snapshots = operation_task_store.get_registration_progress(
                    row["id"] for row in snapshot_rows if row.get("id")
                )
            except Exception:
                logger.exception("读取注册任务统一进度失败")
                snapshots = {}
            for row in snapshot_rows:
                row.update(snapshots.get(int(row.get("id") or 0), {}))
        for row in rows:
            row["manual_otp_required"] = manual_otp_required
        result["items"] = [_compact_job_for_list(row, include_progress=view != "table", public_status=True) for row in rows]
        if view != "table":
            result["progress_batch"] = _latest_progress_batch(
                progress_rows, summarize_routes=view == "batch", public_status=True, progress_detail=progress_detail,
            )
            result = _attach_projection_status(result)
        else:
            result.pop("progress_batches", None)
        result["compact"] = True
        if not (view or paged or page_arg is not None or page_size_arg is not None):
            return jsonify(result["items"])
        return jsonify(result)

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
