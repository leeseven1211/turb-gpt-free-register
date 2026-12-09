from __future__ import annotations

from flask import Response, jsonify, request, send_file

from core import operation_task_store
from core.storage.task_query_context import TaskSchemaUnavailable
from core.operations.contracts import OperationQuery
from core.operations import action_service, query_service
from webui.blueprint import LegacyEndpointBlueprint
from webui.runtime import WebUIContext


def create_operations_blueprint(context: WebUIContext):
    bp = LegacyEndpointBlueprint("operations", __name__)
    logger = context.logger

    @bp.app_errorhandler(TaskSchemaUnavailable)
    def task_schema_unavailable(_error):
        return jsonify({"ok": False, "error_code": "task_schema_not_ready", "error": "任务中心数据库结构尚未就绪"}), 503

    @bp.get("/api/account-tasks")
    def api_account_tasks():
        """账号操作任务实例列表；结果与事件均不包含账号凭据。"""
        result = query_service.list_legacy_account_tasks(
            page=request.args.get("page", default=1, type=int),
            page_size=request.args.get("page_size", default=50, type=int),
            task_type=str(request.args.get("type") or "").strip(),
            status=str(request.args.get("status") or "").strip(),
            q=str(request.args.get("q") or "").strip(),
        )
        return jsonify(result)

    @bp.get("/api/account-tasks/<int:task_id>")
    def api_account_task_detail(task_id: int):
        task = query_service.get_legacy_account_task(task_id)
        if not task:
            return jsonify({"ok": False, "error": "任务实例不存在"}), 404
        return jsonify({"ok": True, "task": task})

    @bp.post("/api/account-tasks/<int:task_id>/retry")
    def api_account_task_retry(task_id: int):
        payload, status = action_service.retry_legacy_account_task(task_id, operation_logger=logger)
        return jsonify(payload), status

    @bp.get("/api/operations")
    def api_operations():
        """统一任务中心列表：注册、恢复、Codex 与账号操作共用一个读模型。"""
        team_id = None
        if "team_id" in request.args:
            values = request.args.getlist("team_id")
            value = values[0].strip() if len(values) == 1 else ""
            if (not value or len(value) > 19 or value[0] == "0"
                    or not all("0" <= char <= "9" for char in value)
                    or int(value) > 2**63 - 1):
                return jsonify({
                    "ok": False, "error_code": "parameter_invalid",
                    "error": "team_id 必须是单个 64 位正整数十进制 Team ID",
                }), 422
            team_id = int(value)
        include_facets = str(request.args.get("include_facets") or "1").lower() not in {"0", "false", "no"}
        include_batches = str(request.args.get("include_batches") or "1").lower() not in {"0", "false", "no"}
        query = OperationQuery(
            include_facets=include_facets,
            include_batches=include_batches,
            page=request.args.get("page", default=1, type=int),
            page_size=request.args.get("page_size", default=50, type=int),
            task_type=str(request.args.get("type") or "").strip(),
            status=str(request.args.get("status") or "").strip(),
            source=str(request.args.get("source") or "").strip(),
            q=str(request.args.get("q") or "").strip(),
            batch_id=request.args.get("batch_id", default=None, type=int),
            team_id=team_id,
            task_id=str(request.args.get("task_id") or "").strip(),
            target=str(request.args.get("target") or "").strip(),
            target_status=str(request.args.get("target_status") or "").strip(),
            batch=str(request.args.get("batch") or "").strip(),
            run_count=str(request.args.get("run_count") or "").strip(),
            stage=str(request.args.get("stage") or "").strip(),
            created_from=str(request.args.get("created_from") or "").strip(),
            created_to=str(request.args.get("created_to") or "").strip(),
            result=str(request.args.get("result") or "").strip(),
        )
        result = query_service.list_operations(query)
        return jsonify(result)

    @bp.get("/api/operations/<int:task_id>")
    def api_operation_detail(task_id: int):
        include_events = str(request.args.get("include_events") or "1").strip().lower() not in {
            "0", "false", "no", "off",
        }
        task = query_service.get_operation(task_id, include_events=include_events)
        if not task:
            return jsonify({"ok": False, "error": "任务不存在"}), 404
        for run in task.get("runs") or []:
            if task.get("source_system") == "native_operations":
                from core.operations import debug as operation_debug

                debug = operation_debug.describe(task, run)
                if debug["available"]:
                    base = f"/api/operations/{task_id}/runs/{int(run['id'])}/debug"
                    debug["har_url"] = f"{base}/har"
                    debug["page_state_url"] = f"{base}/page-state" if debug["page_state_available"] else ""
                    debug["screenshot_url"] = f"{base}/screenshot" if debug["screenshot_available"] else ""
                    run["debug_artifacts"] = debug
        return jsonify({"ok": True, "task": task})

    def diagnostic_maintenance_response(method, *args, **kwargs):
        try:
            from core.operations.bulk_mutation_service import public_submission
            return jsonify({'ok': True, **public_submission(method(*args, **kwargs))})
        except ValueError as exc:
            return jsonify({'ok': False, 'error': str(exc), 'error_code': 'diagnostic_request_invalid'}), 400
        except LookupError as exc:
            return jsonify({'ok': False, 'error': str(exc), 'error_code': 'diagnostic_manifest_not_found'}), 404

    def diagnostic_payload():
        payload = request.get_json(silent=True)
        return payload if isinstance(payload, dict) else {}

    @bp.post('/api/operations/diagnostics/preview')
    def preview_diagnostics():
        from core.operations import diagnostic_maintenance
        payload = diagnostic_payload()
        return diagnostic_maintenance_response(diagnostic_maintenance.preview_diagnostics,
            payload.get('run_ids'), after_run_id=payload.get('after_run_id'), limit=payload.get('limit', 100),
            batch_key=payload.get('batch_key'))

    @bp.post('/api/operations/diagnostics/undo-preview')
    def preview_diagnostic_undo():
        from core.operations import diagnostic_maintenance
        payload = diagnostic_payload()
        return diagnostic_maintenance_response(diagnostic_maintenance.preview_undo,
            payload.get('audit_ids'), batch_key=payload.get('batch_key'))

    @bp.post('/api/operations/diagnostics/apply')
    def apply_diagnostic_manifest():
        from core.operations import diagnostic_maintenance
        payload = diagnostic_payload()
        return diagnostic_maintenance_response(diagnostic_maintenance.apply_manifest,
            payload.get('manifest'), idempotency_key=request.headers.get('Idempotency-Key') or payload.get('idempotency_key'),
            trigger='manual')

    @bp.get('/api/operations/diagnostics/manifests/<int:manifest_id>')
    def get_diagnostic_manifest(manifest_id):
        from core.operations import diagnostic_maintenance
        return diagnostic_maintenance_response(diagnostic_maintenance.manifest_status, str(manifest_id))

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

    @bp.post("/api/operations/<int:task_id>/retry")
    def api_operation_retry(task_id: int):
        """由服务端 next_actions 和来源映射选择重跑入口，前端不猜流程。"""
        data = request.get_json(silent=True)
        request_key = request.headers.get("Idempotency-Key")
        if isinstance(data, dict) and "idempotency_key" in data:
            body_key = data["idempotency_key"]
            if not isinstance(body_key, str):
                return jsonify({
                    "ok": False, "error_code": "idempotency_key_invalid",
                    "error": "idempotency_key 必须是字符串",
                }), 422
            body_key = body_key.strip()
            if request_key is not None and request_key.strip() != body_key:
                return jsonify({
                    "ok": False, "error_code": "idempotency_key_mismatch",
                    "error": "请求头与请求体的幂等键必须一致",
                }), 422
            request_key = body_key
        driver_override = None
        if isinstance(data, dict) and "driver" in data:
            driver_override = data["driver"]
            if not isinstance(driver_override, str) or driver_override not in {"roxy", "protocol"}:
                return jsonify({"ok": False, "error": "driver 只能是 roxy 或 protocol"}), 400
        retry_options = {}
        if isinstance(data, dict) and "diagnostic_after_mfa" in data:
            diagnostic_after_mfa = data["diagnostic_after_mfa"]
            if not isinstance(diagnostic_after_mfa, bool):
                return jsonify({"ok": False, "error": "diagnostic_after_mfa 必须是布尔值"}), 400
            if diagnostic_after_mfa:
                if driver_override != "protocol":
                    return jsonify({"ok": False, "error": "diagnostic_after_mfa=true 必须显式指定 driver=protocol"}), 400
                retry_options["diagnostic_after_mfa"] = True
        payload, status = action_service.perform_operation_action(
            task_id, "retry", driver_override=driver_override, **retry_options,
            request_key=request_key, operation_logger=logger,
        )
        return jsonify(payload), status

    @bp.post("/api/operations/<int:task_id>/delete")
    def api_operation_delete(task_id: int):
        """从任务中心隐藏单个非执行中的任务，但保留审计记录。"""
        payload, status = action_service.delete_operation(task_id)
        return jsonify(payload), status

    @bp.post("/api/operations/bulk")
    def api_operations_bulk():
        """受理选中的任务动作并返回逐项结果。"""
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "请求体必须是对象"}), 400
        action = str(data.get("action") or "").strip().lower()
        raw_ids = data.get("task_ids") or data.get("ids") or []
        if action not in {"retry", "cancel", "terminate", "delete"}:
            return jsonify({"ok": False, "error": "action 必须是 retry、cancel、terminate 或 delete"}), 400
        if not isinstance(raw_ids, list) or not raw_ids:
            return jsonify({"ok": False, "error": "task_ids 必须是非空数组"}), 400
        task_ids = []
        for raw_id in raw_ids:
            if isinstance(raw_id, bool) or not isinstance(raw_id, int):
                return jsonify({"ok": False, "error": "task_ids 必须都是整数"}), 400
            task_id = raw_id
            if not 0 < task_id <= 2**63 - 1:
                return jsonify({"ok": False, "error": "task_ids 必须是 64 位正整数"}), 400
            if task_id not in task_ids:
                task_ids.append(task_id)
        if len(task_ids) > 100:
            return jsonify({"ok": False, "error": "单次最多处理 100 个任务"}), 400

        if action == "terminate":
            from core.operations import bulk_terminate_command
            from core.operations.bulk_mutation_service import public_submission
            from webui.routes.bulk_mutations import submission_error
            from core.teams.errors import TeamError
            try:
                action_service.read_team_bulk_operation_request(
                    action, task_ids, request.headers.get("Idempotency-Key"),
                )
                result = bulk_terminate_command.submit(
                    task_ids, request_key=request.headers.get("Idempotency-Key"))
            except TeamError as exc:
                return jsonify({
                    "ok": False, "error_code": exc.code, "error": exc.message,
                }), exc.status
            except (ValueError, TypeError) as exc:
                return submission_error(exc)
            return jsonify(public_submission(result)), 202

        from core.teams.errors import TeamError
        try:
            result = action_service.accept_bulk_operation_action(
                action, task_ids, request_key=request.headers.get("Idempotency-Key"), operation_logger=logger,
            )
        except TeamError as exc:
            return jsonify({
                "ok": False, "error_code": exc.code, "error": exc.message,
                "field": exc.field, "retryable": exc.retryable, "details": exc.details,
            }), exc.status
        return jsonify(result)

    @bp.post("/api/operations/<int:task_id>/cancel")
    def api_operation_cancel(task_id: int):
        payload, status = action_service.perform_operation_action(task_id, "cancel", operation_logger=logger)
        return jsonify(payload), status

    @bp.post("/api/operations/<int:task_id>/terminate")
    def api_operation_terminate(task_id: int):
        """终止任务中心中的活动 durable operation；排队任务按取消收口。"""
        payload, status = action_service.perform_operation_action(task_id, "terminate", operation_logger=logger)
        return jsonify(payload), status

    return bp
