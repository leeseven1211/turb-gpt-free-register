"""按 Task 和 Run 读取进度、事件、日志及诊断产物。"""
from __future__ import annotations

from flask import Response, jsonify, request, send_file


def register_run_routes(bp, *, query_service, operation_task_store):
    @bp.get("/api/operations/<int:task_id>/runs/<int:run_id>/debug/<artifact>")
    def api_operation_debug_artifact(task_id: int, run_id: int, artifact: str):
        """通过任务归属校验读取对应 Run 的诊断，不接受任意文件路径。"""
        from core.operations import debug as operation_debug
        from core.registration import debug as registration_debug

        task = operation_task_store.get_task(task_id, include_events=False)
        if not task or task.get("source_system") != "native_operations":
            return jsonify({"ok": False, "error": "刷新 AT 调试任务不存在"}), 404
        run = next((item for item in task.get("runs") or [] if int(item["id"]) == run_id), None)
        if run is None or artifact not in {"har", "page-state", "screenshot"}:
            return jsonify({"ok": False, "error": "调试运行或产物不存在"}), 404
        debug = operation_debug.describe(task, run)
        if not debug["available"]:
            return jsonify({"ok": False, "error": "该次运行未生成调试产物"}), 404
        job = operation_debug.artifact_job(task, run)
        if artifact == "screenshot":
            screenshot = registration_debug.screenshot_path(job)
            if screenshot is None:
                return jsonify({"ok": False, "error": "该次运行没有失败截图"}), 404
            response = send_file(screenshot, mimetype="image/png", max_age=0)
        else:
            if artifact == "page-state" and not debug["page_state_available"]:
                return jsonify({"ok": False, "error": "该次运行没有页面现场"}), 404
            payload = registration_debug.build_har(job) if artifact == "har" else registration_debug.read_page_state(job)
            response = jsonify(payload)
            extension = "har" if artifact == "har" else "json"
            response.headers["Content-Disposition"] = f'attachment; filename="at-refresh-{task_id}-{run_id}.{extension}"'
        response.headers["Cache-Control"] = "no-store"
        return response

    @bp.get("/api/operations/<int:task_id>/runs/<int:run_id>/progress")
    def api_operation_run_progress(task_id: int, run_id: int):
        try:
            progress = query_service.get_run_progress(task_id, run_id)
        except LookupError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 404
        return jsonify({"ok": True, "progress": progress})

    @bp.get('/api/operations/<int:task_id>/runs/<int:run_id>/diagnostic-items')
    def api_operation_diagnostic_items(task_id: int, run_id: int):
        try:
            result = query_service.list_diagnostic_items(task_id, run_id,
                kind=str(request.args.get('kind') or ''),
                offset=int(request.args.get('offset', '0')), limit=int(request.args.get('limit', '25')))
        except ValueError as exc:
            return jsonify({'ok': False, 'error': str(exc)}), 400
        except LookupError as exc:
            return jsonify({'ok': False, 'error': str(exc)}), 404
        return jsonify({'ok': True, **result})

    @bp.get("/api/operations/<int:task_id>/runs/<int:run_id>/events")
    def api_operation_run_events(task_id: int, run_id: int):
        try:
            result = query_service.list_run_events(
                task_id,
                run_id,
                after_id=request.args.get("after_id", default=None, type=int),
                limit=request.args.get("limit", default=200, type=int),
            )
        except LookupError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 404
        return jsonify({"ok": True, **result})

    def _log_options(*, download: bool = False):
        options = {}
        for name in ("stage", "q"):
            if name in request.args:
                values = request.args.getlist(name)
                if len(values) != 1 or len(values[0]) > (100 if name == "stage" else 1000):
                    raise ValueError(f"{name} 必须是单个有效文本，长度不超过 {100 if name == 'stage' else 1000}")
                options[name] = values[0].strip() if name == "stage" else values[0]
        if download:
            formats = request.args.getlist("format")
            if len(formats) > 1 or (formats and formats[0] not in {"text", "jsonl"}):
                raise ValueError("format 只能是 text 或 jsonl")
            options["format"] = formats[0] if formats else "text"
            return options
        if "cursor" in request.args and "before" in request.args:
            raise ValueError("cursor 与 before 不能同时使用")
        options.update(cursor=None, limit=500)
        for name in ("cursor", "before", "limit"):
            if name not in request.args:
                continue
            values = request.args.getlist(name)
            raw = values[0] if len(values) == 1 else ""
            if not raw or not raw.isascii() or not raw.isdecimal() or len(raw) > 19:
                raise ValueError(f"{name} 必须是单个非负整数")
            value = int(raw)
            if value > 2**63 - 1 or (name == "limit" and not 1 <= value <= 2000):
                raise ValueError(f"{name} 超出允许范围")
            options[name] = value
        return options

    @bp.get("/api/operations/<int:task_id>/runs/<int:run_id>/logs")
    def api_operation_run_logs(task_id: int, run_id: int):
        try:
            result = query_service.read_run_logs(task_id, run_id, **_log_options())
        except ValueError as exc:
            return jsonify({"ok": False, "error_code": "parameter_invalid", "error": str(exc)}), 422
        except LookupError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 404
        return jsonify({"ok": True, **result})

    @bp.get("/api/operations/<int:task_id>/runs/<int:run_id>/logs/download")
    def api_operation_run_log_download(task_id: int, run_id: int):
        try:
            options = _log_options(download=True)
            content = query_service.export_run_logs(task_id, run_id, **options)
        except (LookupError, FileNotFoundError) as exc:
            return jsonify({"ok": False, "error": str(exc)}), 404
        except ValueError as exc:
            return jsonify({"ok": False, "error_code": "parameter_invalid", "error": str(exc)}), 422
        except OSError:
            return jsonify({"ok": False, "error": "日志文件暂时无法读取"}), 503
        extension = "jsonl" if options["format"] == "jsonl" else "txt"
        return Response(content, mimetype="application/x-ndjson" if extension == "jsonl" else "text/plain",
            headers={"Content-Disposition": f'attachment; filename="task-{task_id}-run-{run_id}.{extension}"',
                     "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
