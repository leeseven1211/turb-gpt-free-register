from __future__ import annotations

import io
import json
import logging
import os
import threading
import time
import zipfile
from pathlib import Path
from urllib.parse import urlparse

import pyotp
from flask import Response, jsonify, make_response, redirect, render_template, request, send_file, url_for

from core.storage import admin_repository
from core.storage.task_query_context import task_query
from core.codex import operation_service as codex_operation_service, retry_service as codex_retry_service, token_refresh_service as codex_token_refresh_service
from core import db
from core.accounts.deactivation import mail_scan as deactivation_mail_service
from core.extract_link import service as extract_link_service
from core.accounts.liveness import service as live_check_service
from core import operation_task_store
from core.accounts.plans import service as plan_check_service
from core.registration import service as svc
from core.operations.errors import classify_task_error
from core.operations.presentation import public_progress_snapshot, public_result_status
from core.operations.stages import DIAGNOSTIC_CONTEXT_FIELDS, ERROR_FIELDS, EVENT_BASE_FIELDS, EVENT_TYPES, STAGE_EVENT_FIELDS, WAIT_REASONS
from config import codex as codex_config
from config.registration_drivers import get_registration_driver
from webui import config_editor
from webui.blueprint import LegacyEndpointBlueprint
from webui.runtime import WebUIContext
from webui.route_helpers import _compact_job_for_list, _current_progress_jobs, _job_attempts_summary, _job_error_info, _latest_progress_batch

logger = logging.getLogger(__name__)


def _diagnostic_event_contract() -> dict:
    return {
        "event_types": sorted(EVENT_TYPES),
        "base_fields": sorted(EVENT_BASE_FIELDS),
        "context_fields": sorted(DIAGNOSTIC_CONTEXT_FIELDS),
        "stage_fields": sorted(STAGE_EVENT_FIELDS),
        "wait_reasons": sorted(WAIT_REASONS),
        "error_fields": sorted(ERROR_FIELDS),
    }


def _attach_projection_status(result: dict) -> dict:
    """把统一批次的异步投影状态附到旧 jobs 进度响应。

    统一投影表不可用时保留旧响应形状，避免迁移期间阻断注册任务列表。
    """
    try:
        batches = operation_task_store.list_batches(limit=50)
    except Exception:
        logger.debug("读取统一批次投影状态失败", exc_info=True)
        return result
    by_source_id = {
        str(item.get("source_id")): item
        for item in batches
        if str(item.get("source_system") or "") == "registration_batches"
    }
    fields = (
        "projection_status", "projection_delayed", "projection_lag_ms",
        "projection_queue_error", "projection_queue_next_retry_at",
    )

    def merge(batch: dict | None) -> None:
        if not batch:
            return
        projected = by_source_id.get(str(batch.get("batch_id") or ""))
        if projected:
            batch.update({key: projected.get(key) for key in fields})

    merge(result.get("progress_batch"))
    for batch in result.get("progress_batches") or []:
        merge(batch)
    return result

def create_jobs_blueprint(context: WebUIContext):
    bp = LegacyEndpointBlueprint("jobs", __name__)
    logger = context.logger
    from core.runtime.capabilities import BrowserUnavailableError

    @bp.errorhandler(BrowserUnavailableError)
    def browser_unavailable_error(error):
        return jsonify({"ok": False, "error_code": error.error_code, "error": error.reason}), 503

    @bp.get("/api/remail/orders/reconciliation")
    def api_remail_order_reconciliation():
        """返回待核验的原 Remail 订单摘要；不返回邮箱凭据或 API Key。"""
        from core.storage.email import remail_orders
        try:
            return jsonify({"ok": True, "items": remail_orders.list_reconciliation(limit=request.args.get("limit", 100, type=int))})
        except Exception as exc:
            logger.exception("读取 Remail 原订单核验清单失败")
            return jsonify({"ok": False, "error": f"读取 Remail 核验清单失败：{type(exc).__name__}"}), 503

    @bp.post("/api/remail/orders/<acquisition_id>/verify")
    def api_remail_order_verify(acquisition_id: str):
        """核验原订单；该动作只 GET 原订单，绝不创建新邮箱。"""
        from core.email.remail.order_coordinator import RemailOrderCoordinator
        from core.storage.email import remail_orders
        try:
            account = RemailOrderCoordinator().verify_original_order(acquisition_id)
            intent = remail_orders.get_intent(acquisition_id, private=True)
            return jsonify({"ok": True, "status": "delivered", "order": remail_orders.public_summary(intent)})
        except Exception as exc:
            details = exc.safe_details() if hasattr(exc, "safe_details") else {"cause_code": type(exc).__name__}
            intent = remail_orders.get_intent(acquisition_id)
            return jsonify({"ok": False, "error": "原 Remail 订单仍待核验", "details": details, "order": remail_orders.public_summary(intent)}), 409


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

    @bp.get("/api/email-sources")
    def api_email_sources():
        """返回注册页可选择的邮箱来源、注册驱动和各自默认值。"""
        from config import email as _email_cfg
        from core.email.provider import EMAIL_SOURCE_LABELS, parse_email_sources
        from core.runtime.capabilities import email_source_readiness, registration_feature_status

        use_service = bool(getattr(_email_cfg, "USE_EMAIL_SERVICE", True))
        from core.email.inventory import TABLES
        sources = list(TABLES) if use_service else []
        try:
            availability = email_source_readiness() if use_service else {}
            register_feature = registration_feature_status(email_sources=availability)
        except Exception:
            logger.exception("读取本地邮箱实时资格失败")
            return jsonify({
                "ok": False,
                "error_code": "local_inventory_query_failed",
                "error": "读取本地邮箱库存失败，注册资格未确认，请稍后重试",
            }), 503
        return jsonify({
            "ok": True,
            "manual_mode": not use_service,
            "registration_drivers": svc.registration_driver_choices(),
            "default_registration_driver": svc.configured_registration_driver(),
            "sources": [
                {
                    "value": source,
                    "label": EMAIL_SOURCE_LABELS.get(source, source),
                    "enabled": bool(availability.get(source, {}).get("enabled")),
                    "reason": str(availability.get(source, {}).get("reason") or ""),
                }
                for source in sources
            ],
            "capabilities": {"features": {"register": register_feature}},
        })

    @bp.post("/api/jobs")
    def api_jobs_create():
        """启动批量注册：body {count, workers, email_source, registration_driver, debug_enabled}。"""
        data = request.get_json(silent=True) or {}
        debug_enabled = bool(data.get("debug_enabled", False))
        driver_was_explicit = "registration_driver" in data
        try:
            selected_driver = svc.validate_registration_driver(
                data.get("registration_driver")
                if driver_was_explicit
                else svc.configured_registration_driver()
            )
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        snapshot = svc.registration_config_snapshot()
        svc._apply_registration_driver_snapshot(snapshot, selected_driver)
        unavailable = svc.registration_deployment_unavailable(snapshot)
        if unavailable:
            return jsonify({"ok": False, **unavailable}), 503
        try:
            count = int(data.get("count", 1))
        except (TypeError, ValueError):
            return jsonify({"ok": False, "error": "count 非法"}), 400
        if count < 1:
            return jsonify({"ok": False, "error": "count 需至少为 1"}), 400

        # workers 是本批次的附加上限，实际启动还受部署全局和注册驱动额度约束。
        try:
            workers = svc.validate_registration_workers(data.get("workers", 3))
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        try:
            proxy_wait_timeout = int(data.get("proxy_wait_timeout", 600))
        except (TypeError, ValueError):
            return jsonify({"ok": False, "error": "proxy_wait_timeout 必须是 0-86400 的整数秒"}), 400
        if proxy_wait_timeout < 0 or proxy_wait_timeout > 86400:
            return jsonify({"ok": False, "error": "proxy_wait_timeout 必须是 0-86400 的整数秒"}), 400

        if debug_enabled and not get_registration_driver(selected_driver).debug_supported:
            return jsonify({
                "ok": False,
                "error": f"调试抓包当前不支持注册驱动 {selected_driver}",
            }), 400

        # 提交前先确认池里有足够可用邮箱，给前端一个温和提示（不阻断）
        from config import email as _email_cfg
        from config import register as _register_cfg
        from core.email.provider import parse_email_sources, validate_email_source
        if not bool(getattr(_email_cfg, "USE_EMAIL_SERVICE", True)):
            reg_email = str(getattr(_register_cfg, "REGISTER_EMAIL", "") or "").strip()
            if not reg_email:
                return jsonify({
                    "ok": False,
                    "error": "手动模式未配置 REGISTER_EMAIL。请到配置页填写「手动注册邮箱」，或开启自动取邮箱+收码。",
                }), 400
            if count > 1:
                return jsonify({
                    "ok": False,
                    "error": "手动模式建议每次只跑 1 个任务（同一 REGISTER_EMAIL）。请把数量设为 1。",
                }), 400
            submit_kwargs = {"count": count, "workers": workers}
            if "proxy_wait_timeout" in data:
                submit_kwargs["proxy_wait_timeout"] = proxy_wait_timeout
            if driver_was_explicit:
                submit_kwargs["registration_driver"] = selected_driver
            if debug_enabled:
                submit_kwargs["debug_enabled"] = True
            jobs = svc.submit_registration(**submit_kwargs)
            return jsonify({
                "ok": True,
                "submitted": len(jobs),
                "jobs": jobs,
                "warning": f"手动 OTP 模式：将使用 {reg_email}；验证码请在任务页提交",
                "workers": workers,
                "proxy_wait_timeout": proxy_wait_timeout,
                "registration_driver": selected_driver,
                "debug_enabled": debug_enabled,
            })
        try:
            selected_source = validate_email_source(data.get("email_source"))
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        from core.email import inventory as local_email_inventory
        if selected_source not in local_email_inventory.TABLES:
            return jsonify({'ok': False, 'error': '新注册只使用本地邮箱列表，请先导入邮箱后选择本地来源'}), 400
        pool = local_email_inventory.summary(selected_source)
        available = int(pool.get('available', 0) or 0)
        warning = ''
        if available < count:
            warning = f'本地可用邮箱仅 {available} 个，少于任务数 {count}；库存不足的任务会失败，请先手动导入邮箱'
        submit_kwargs = {"count": count, "email_source": selected_source, "workers": workers}
        if "proxy_wait_timeout" in data:
            submit_kwargs["proxy_wait_timeout"] = proxy_wait_timeout
        if driver_was_explicit:
            submit_kwargs["registration_driver"] = selected_driver
        if debug_enabled:
            submit_kwargs["debug_enabled"] = True
        jobs = svc.submit_registration(**submit_kwargs)
        return jsonify({
            "ok": True,
            "submitted": len(jobs),
            "jobs": jobs,
            "warning": warning,
            "workers": workers,
            "proxy_wait_timeout": proxy_wait_timeout,
            "email_source": selected_source,
            "registration_driver": selected_driver,
            "debug_enabled": debug_enabled,
        })

    @bp.get("/api/manual-otp/waiting")
    def api_manual_otp_waiting():
        """列出当前正在等待手动验证码的邮箱。"""
        from core.email.manual_otp import list_waiting
        return jsonify({"ok": True, "waiting": list_waiting()})

    @bp.post("/api/manual-otp")
    def api_manual_otp_submit():
        """提交手动邮箱验证码。Body: {email, code} 或 {job_id, code}。"""
        from core.email.manual_otp import submit_manual_otp
        data = request.get_json(silent=True) or {}
        code = (data.get("code") or data.get("otp") or "").strip()
        email = (data.get("email") or "").strip()
        job_id = data.get("job_id")
        if not email and job_id is not None:
            job = db.get_job(int(job_id))
            email = (job or {}).get("email") or ""
        if not email:
            return jsonify({"ok": False, "error": "email/job_id 缺失"}), 400
        try:
            result = submit_manual_otp(email, code)
            return jsonify(result)
        except Exception as exc:
            return jsonify({"ok": False, "error": f"{type(exc).__name__}: {exc}"}), 400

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

    return bp
