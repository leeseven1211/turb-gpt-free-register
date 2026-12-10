from __future__ import annotations

import io
import json
import logging
import os
import threading
import time
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import pyotp
from flask import Response, jsonify, make_response, redirect, render_template, request, url_for

from core.storage import admin_repository
from core.codex import operation_service as codex_operation_service, retry_service as codex_retry_service, token_refresh_service as codex_token_refresh_service
from core import db
from core.accounts.deactivation import mail_scan as deactivation_mail_service
from core.accounts.liveness import service as live_check_service
from core import operation_task_store
from core.accounts.plans import service as plan_check_service
from core.registration import service as svc
from core.operations.errors import classify_task_error
from config import codex as codex_config
from webui import config_editor
from webui.blueprint import LegacyEndpointBlueprint
from webui.runtime import WebUIContext

logger = logging.getLogger(__name__)

def create_integrations_blueprint(context: WebUIContext):
    bp = LegacyEndpointBlueprint("integrations", __name__)
    logger = context.logger

    @bp.get("/api/sub2api/groups")
    def api_sub2api_groups():
        """使用已保存的连接配置查询 OpenAI 分组，供巡检选择范围。"""
        from core.integrations.sub2api import client

        try:
            return jsonify({"ok": True, "groups": client.list_configured_groups()})
        except client.Sub2ApiSyncError as exc:
            logger.warning("查询 Sub2API 分组失败：%s", exc.code)
            return jsonify({"ok": False, "error_code": exc.code, "error": exc.message}), 503
        except Exception as exc:
            logger.warning("查询 Sub2API 分组失败：%s", type(exc).__name__)
            return jsonify({"ok": False, "error_code": "sub2api_groups_query_failed",
                            "error": "查询 Sub2API 分组失败，请检查连接配置后重试"}), 503

    @bp.get("/api/sub2api/automation")
    def api_sub2api_automation():
        """只返回同步和巡检计数，不返回账号凭据或管理员配置。"""
        from core.integrations.sub2api import jobs, monitor
        try:
            return jsonify({"ok": True, "sync": jobs.status(), "monitor": monitor.status()})
        except Exception:
            logger.exception("读取 sub2api 自动化状态失败")
            return jsonify({"ok": False, "error_code": "sub2api_status_unavailable", "error": "暂时无法读取同步状态"}), 503

    @bp.post("/api/sub2api/automation/check")
    def api_sub2api_automation_check():
        """手动检查仅使用已保存配置，不接受草稿密钥或目标覆盖。"""
        if request.args or request.get_json(silent=True):
            return jsonify({"ok": False, "error": "请先保存配置，再检查已配置的 sub2api"}), 400
        from core.integrations.sub2api import monitor
        try:
            result = monitor.run_once(force=True)
            if result.get("accepted"):
                return jsonify({"ok": True, "accepted": True, "status": result.get("status") or "queued",
                                "task_id": result.get("task_id"), "run_id": result.get("run_id"),
                                "message": "Sub2API 异常巡检已入队"}), 202
            reasons = result.get("reasons") or {}
            for code, message in (
                ("backend_not_configured", "尚未配置 sub2api，请先保存服务地址和鉴权配置"),
                ("local_state_unavailable", "本地同步状态暂不可用，请稍后重试"),
                ("remote_scan_failed", "远端异常列表读取失败，请检查已保存的 sub2api 地址、鉴权和连接；已入队修复仍保留"),
            ):
                if reasons.get(code):
                    return jsonify({"ok": False, "error_code": code, "error": message, "result": result}), 503
            return jsonify({"ok": True, "result": result})
        except Exception:
            logger.exception("手动巡检 sub2api 失败")
            return jsonify({"ok": False, "error_code": "sub2api_check_failed", "error": "巡检未完成，请查看任务状态后重试"}), 503


    @bp.get("/api/c2a/automation")
    def api_c2a_automation():
        """读取已保存的巡检配置和修复状态。"""
        from core.integrations.c2a import monitor

        try:
            return jsonify({"ok": True, "monitor": monitor.status()})
        except Exception as exc:
            logger.warning("读取 C2A 巡检状态失败：%s", type(exc).__name__)
            return jsonify({"ok": False, "error_code": "c2a_status_unavailable",
                            "error": "暂时无法读取 C2A 巡检状态，请稍后重试"}), 503

    @bp.post("/api/c2a/automation/check")
    def api_c2a_automation_check():
        """使用已保存的 C2A 连接提交巡检任务。"""
        if request.query_string or request.get_json(silent=True) != {}:
            return jsonify({"ok": False, "error_code": "config_invalid",
                            "error": "立即巡检仅使用已保存配置，请提交空 JSON 对象"}), 400
        from core.integrations.c2a import monitor

        try:
            result = monitor.run_once(force=True)
            if result.get("accepted"):
                return jsonify({"ok": True, "accepted": True, "task_id": result["task_id"],
                                "run_id": result["run_id"], "status": result["status"],
                                "message": "C2A 异常巡检已入队"}), 202
            if result.get("error_code") == "c2a_config_invalid":
                return jsonify({"ok": False, "error_code": "c2a_config_invalid",
                                "error": "C2A 连接配置无效，请检查并保存 API 基址和管理员 Key"}), 503
        except Exception as exc:
            logger.warning("提交 C2A 巡检失败：%s", type(exc).__name__)
        return jsonify({"ok": False, "error_code": "c2a_scan_queue_failed",
                        "error": "C2A 巡检暂时无法入队，请稍后重试"}), 503

    @bp.get("/api/roxy/workspaces")
    def api_roxy_workspaces():
        from core.runtime.capabilities import browser_operation_unavailable

        unavailable = browser_operation_unavailable("roxy")
        if unavailable:
            return jsonify({"ok": False, **unavailable}), 503
        try:
            from core.browser.roxy.client import RoxyBrowserClient
            result = RoxyBrowserClient().list_workspaces()
            return jsonify(result)
        except Exception as exc:
            logger.exception("获取 Roxy 团队/工作区失败")
            return jsonify({"ok": False, "error": f"{type(exc).__name__}: {exc}"}), 500

    @bp.get("/api/icloud-hme/accounts")
    def api_icloud_hme_accounts():
        return jsonify({"ok": False, "reason_code": "email_management_managed_by_service",
                        "error": "邮箱账号和库存请在邮箱服务中管理；Turb 仅导入并使用邮箱。"}), 410

    @bp.post("/api/proxy-provider/test")
    def api_proxy_provider_test():
        """通过同一供给适配器提取、检测并释放一条测试线路。"""
        data = request.get_json(silent=True) or {}
        lease = None
        try:
            from contextlib import closing
            from core.proxy.provider import release_proxy
            from core.proxy.sources import get_source
            from core.proxy.supply import fetch_candidates

            source = get_source(str(data.get("provider") or "1024proxy"))
            options = source.options(
                api_url=str(data.get("api_url") or "").strip() or None,
                protocol=str(data.get("protocol") or "").strip() or None,
                # 空字符串沿用提取 URL 的 region，不回退历史供应商国家。
                region=str(data.get("region") or "").strip(),
                session_minutes=data.get("session_minutes"),
            )
            with closing(fetch_candidates(options, count=1, source=source.name)) as candidates:
                lease = next(candidates, None)
            if lease is None:
                raise RuntimeError("本轮没有通过出口检测的代理线路")
            result = lease.public_dict()
            release_proxy(lease, reason="webui_test")
            lease = None
            return jsonify({
                "ok": True,
                "lease": result,
                "message": f"已成功提取并检测 1 个 {source.label} IP；测试租约已在本地释放",
            })
        except Exception as exc:
            logger.warning("代理供应商本地测试失败：%s", type(exc).__name__)
            # 网络异常可能携带提取 URL、白名单 IP 或凭据，不向浏览器回传正文。
            return jsonify({"ok": False, "error": f"代理测试失败（{type(exc).__name__}），请检查当前来源的提取 API、白名单、额度和目标国家"}), 400
        finally:
            if lease is not None:
                try:
                    from core.proxy.provider import release_proxy
                    release_proxy(lease, reason="webui_test_failed")
                except Exception:
                    pass

    @bp.post("/api/icloud-hme/test")
    def api_icloud_hme_test():
        return jsonify({"ok": False, "reason_code": "email_management_managed_by_service",
                        "error": "邮箱同步和创建请在邮箱服务中完成，再将已有邮箱导入 Turb。"}), 410

    @bp.post("/api/email-butler/test-connection")
    def api_email_butler_test_connection():
        """验证 Email Butler URL、Key、策略与必要能力，不回显 Key。"""
        data = request.get_json(silent=True) or {}
        try:
            from core.email.email_butler.client import test_connection

            result = test_connection(
                api_base=str(data.get("api_base") or "").strip() or None,
                api_key=str(data.get("api_key") or "").strip() or None,
            )
            return jsonify(result)
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)[:260],
                            "error_code": getattr(exc, "error_code", "butler_connection_failed"),
                            "upstream_status": getattr(exc, "status_code", None)}), 400

    @bp.get("/api/email-butler/leases")
    def api_email_butler_leases():
        """列出当前 WebUI 进程持有的 Email Butler 租约。"""
        from core.email.email_butler.client import active_mailbox_leases
        return jsonify({"ok": True, "items": active_mailbox_leases()})

    @bp.post("/api/email-butler/leases")
    def api_email_butler_lease_create():
        """手动领取一个已导入的本地 Butler 邮箱。"""
        data = request.get_json(silent=True)
        request_id = data.get("request_id") if isinstance(data, dict) else None
        try:
            valid_request_id = isinstance(request_id, str) and str(uuid.UUID(request_id)) == request_id
        except (ValueError, AttributeError):
            valid_request_id = False
        if not valid_request_id:
            return jsonify({"ok": False, "code": "invalid_request_id", "request_unknown": False,
                            "error": "request_id 必须是浏览器保存的有效 UUID"}), 400
        try:
            from core.email.email_butler.client import active_mailbox_leases, pick_local_account
            account = pick_local_account(owner_kind="manual", owner_id=request_id, acquisition_id="manual:" + request_id)
            item = next(
                (row for row in active_mailbox_leases() if row.get("email") == account.email),
                {"email": account.email, "mailbox_id": account.mailbox_id},
            )
            return jsonify({"ok": True, "item": item, "request_id": request_id, "request_unknown": False})
        except Exception as exc:
            unknown = bool(getattr(exc, "request_unknown", False))
            return jsonify({"ok": False, "request_id": request_id, "request_unknown": unknown,
                            "code": "request_unknown" if unknown else getattr(exc, "error_code", "") or "email_butler_claim_failed",
                            "error": f"{type(exc).__name__}: {str(exc)[:260]}"}), 409 if unknown else 400

    @bp.post("/api/email-butler/leases/release")
    def api_email_butler_lease_release():
        """释放一个由当前 WebUI 进程持有的 Email Butler 租约。"""
        data = request.get_json(silent=True) or {}
        email = str(data.get("email") or "").strip().lower()
        if not email or "@" not in email:
            return jsonify({"ok": False, "error": "email 参数无效"}), 400
        try:
            from core.email.email_butler.client import get_account_context, release_account
            if get_account_context(email) is None:
                return jsonify({"ok": False, "error": "当前进程未持有该邮箱租约"}), 404
            release_account(email, status=str(data.get("status") or "available"), note="WebUI 手动释放")
            return jsonify({"ok": True, "email": email})
        except Exception as exc:
            return jsonify({"ok": False, "error": f"{type(exc).__name__}: {str(exc)[:260]}"}), 400

    return bp
