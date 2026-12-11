"""任务失败诊断与截图接口。"""
from __future__ import annotations

from flask import jsonify, request, send_file
from core import db
from core.operations.errors import classify_task_error
from webui.runtime import WebUIContext
from webui.routes.job_routes.common import _diagnostic_event_contract


def register_diagnostics_routes(bp, context: WebUIContext):
    @bp.get("/api/jobs/<int:job_id>/diagnostics")
    def api_job_diagnostics(job_id: int):
        """读取普通模式失败现场；不会把它伪装成全量调试抓包。"""
        job = db.get_job(job_id)
        if not job:
            return jsonify({"ok": False, "error": "任务不存在"}), 404
        from config import registration_debug as diagnostics_config
        diagnostics_enabled = bool(getattr(diagnostics_config, "REGISTRATION_FAILURE_DIAGNOSTICS_ENABLED", True))
        summary = job.get("failure_diagnostics_summary") or {}
        state = str(job.get("failure_diagnostics_state") or "")
        captured = bool(summary) or state in {"captured", "completed"}
        if not captured:
            return jsonify({
                "ok": True,
                "enabled": diagnostics_enabled,
                "captured": False,
                "job_id": job_id,
                "event_contract": _diagnostic_event_contract(),
            })
        from core.registration.debug import read_events, read_page_state, read_timeline, screenshot_path
        try:
            limit = max(1, min(300, int(request.args.get("limit", 100) or 100)))
        except (TypeError, ValueError):
            return jsonify({"ok": False, "error": "limit 必须是整数"}), 400
        try:
            page_state = read_page_state(job)
            events = read_events(job, limit=limit, errors_only=True)
            timeline = read_timeline(job, limit=limit)
            screenshot = screenshot_path(job)
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 409
        error_info = classify_task_error(
            job.get("error_message") or job.get("error") or page_state.get("reason") or "",
            stage=str(job.get("progress_stage") or page_state.get("failure_stage") or ""),
            task_type=str(job.get("job_type") or "registration"),
            error_code=str(job.get("error_code") or ""),
        )
        summary = dict(summary) if isinstance(summary, dict) else {}
        context = {
            "job_id": job_id,
            "attempt_id": summary.get("attempt_id", job.get("attempt_id") or job.get("registration_attempt_id")),
            "run_id": summary.get("run_id", job.get("run_id") or job.get("registration_run_id")),
            "execution_id": summary.get("execution_id", job.get("execution_id")),
            "trigger_stage": summary.get("trigger_stage") or page_state.get("trigger_stage") or job.get("trigger_stage") or job.get("progress_stage") or "",
            "last_confirmed_state": summary.get("last_confirmed_state") or page_state.get("last_confirmed_state") or job.get("last_confirmed_state") or "",
            "failure_stage": summary.get("failure_stage") or page_state.get("failure_stage") or job.get("failure_stage") or job.get("progress_stage") or "",
        }
        return jsonify({
            "ok": True,
            "enabled": diagnostics_enabled,
            "captured": True,
            "job_id": job_id,
            "state": state or str(summary.get("state") or "captured"),
            "category": job.get("failure_diagnostics_category") or page_state.get("failure_category") or "unknown",
            "category_label": job.get("failure_diagnostics_category_label") or page_state.get("failure_category_label") or "未分类",
            "failure_reason": job.get("failure_diagnostics_failure_reason") or page_state.get("reason") or "",
            "summary": summary,
            "context": context,
            "email_evidence": summary.get("email_evidence") or page_state.get("email_evidence") or job.get("email_evidence") or {},
            "stage_timings": summary.get("stage_timings") or page_state.get("stage_timings") or [],
            "network_error_observed": bool(summary.get("network_error_observed", page_state.get("network_error_observed", False))),
            "error_info": summary.get("error_info") or page_state.get("error_info") or error_info or {},
            "error": summary.get("error") or page_state.get("error") or error_info or {},
            "page_state": page_state,
            "screenshot_url": f"/api/jobs/{job_id}/diagnostics/screenshot" if screenshot else "",
            "events": events,
            "timeline": timeline,
            "event_contract": _diagnostic_event_contract(),
        })

    @bp.get("/api/jobs/<int:job_id>/diagnostics/screenshot")
    def api_job_diagnostics_screenshot(job_id: int):
        job = db.get_job(job_id)
        if not job:
            return jsonify({"ok": False, "error": "任务不存在"}), 404
        from core.registration.debug import screenshot_path
        try:
            path = screenshot_path(job)
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 409
        if path is None:
            return jsonify({"ok": False, "error": "失败现场截图不存在"}), 404
        response = send_file(path, mimetype="image/png", as_attachment=False, max_age=0)
        response.headers["Cache-Control"] = "no-store"
        return response
