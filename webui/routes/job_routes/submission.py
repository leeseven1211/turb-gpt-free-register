"""任务来源、创建与手工验证码接口。"""
from __future__ import annotations

from flask import jsonify, request
from core import db
from core.registration import service as svc
from config.registration_drivers import get_registration_driver
from webui.runtime import WebUIContext
from webui.routes.job_routes.common import logger


def register_submission_routes(bp, context: WebUIContext):
    logger = context.logger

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
