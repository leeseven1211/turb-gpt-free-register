"""任务调试产物与控制接口。"""
from __future__ import annotations

import json
from flask import Response, jsonify, request
from core import db
from webui.runtime import WebUIContext


def register_debug_routes(bp, context: WebUIContext):
    @bp.get("/api/jobs/<int:job_id>/debug")
    def api_job_debug(job_id: int):
        job = db.get_job(job_id)
        if not job:
            return jsonify({"ok": False, "error": "任务不存在"}), 404
        if not bool(job.get("debug_enabled", False)):
            return jsonify({"ok": True, "enabled": False, "job_id": job_id, "events": []})
        from core.registration.debug import active_summary, read_events
        errors_only = str(request.args.get("errors_only", "") or "").lower() in {"1", "true", "yes"}
        try:
            limit = max(1, min(1000, int(request.args.get("limit", 300) or 300)))
        except (TypeError, ValueError):
            return jsonify({"ok": False, "error": "limit 必须是整数"}), 400
        try:
            events = read_events(job, limit=limit, errors_only=errors_only)
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 409
        return jsonify({
            "ok": True,
            "enabled": True,
            "job_id": job_id,
            "state": job.get("debug_state") or "",
            "hold_until": job.get("debug_hold_until") or "",
            "pause_reason": job.get("debug_pause_reason") or "",
            "summary": active_summary(job_id) or job.get("debug_capture_summary") or {},
            "events": events,
        })

    @bp.post("/api/jobs/<int:job_id>/debug/release")
    def api_job_debug_release(job_id: int):
        data = request.get_json(silent=True) or {}
        from core.registration.debug import release_job
        result = release_job(job_id, action=str(data.get("action") or "finish"))
        if not result.get("ok"):
            return jsonify(result), int(result.get("status") or 409)
        return jsonify(result)

    @bp.get("/api/jobs/<int:job_id>/debug/har")
    def api_job_debug_har(job_id: int):
        job = db.get_job(job_id)
        if not job:
            return jsonify({"ok": False, "error": "任务不存在"}), 404
        if not bool(job.get("debug_enabled", False)):
            return jsonify({"ok": False, "error": "该任务未开启调试抓包"}), 409
        from core.registration.debug import build_har
        try:
            har = build_har(job)
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 409
        payload = json.dumps(har, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        response = Response(payload, mimetype="application/json")
        response.headers["Content-Disposition"] = f'attachment; filename="registration-job-{job_id}-raw.har"'
        response.headers["Cache-Control"] = "no-store"
        return response

    @bp.get("/api/jobs/<int:job_id>/debug/compare")
    def api_job_debug_compare(job_id: int):
        job = db.get_job(job_id)
        if not job:
            return jsonify({"ok": False, "error": "任务不存在"}), 404
        if not bool(job.get("debug_enabled", False)):
            return jsonify({"ok": False, "error": "该任务未开启调试抓包"}), 409
        baseline_id = request.args.get("baseline_job_id", default=None, type=int)
        baseline = db.get_job(baseline_id) if baseline_id else None
        if baseline is not None and (
            not bool(baseline.get("debug_enabled", False))
            or str(baseline.get("batch_id") or "") != str(job.get("batch_id") or "")
            or str(baseline.get("status") or "") not in {"success", "partial_success"}
        ):
            return jsonify({"ok": False, "error": "对比任务必须是同批次的成功调试任务"}), 400
        if baseline is None:
            same_batch = [
                row for row in db.list_jobs(limit=2000)
                if int(row.get("id") or 0) != job_id
                and str(row.get("batch_id") or "") == str(job.get("batch_id") or "")
                and str(row.get("status") or "") in {"success", "partial_success"}
                and bool(row.get("debug_enabled", False))
            ]
            baseline = same_batch[0] if same_batch else None
        if baseline is None:
            return jsonify({"ok": False, "error": "同批次没有可用于对比的成功调试任务"}), 409
        from core.registration.debug import compare_jobs
        return jsonify({"ok": True, **compare_jobs(job, baseline)})
