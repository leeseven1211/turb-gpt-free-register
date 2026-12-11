# -*- coding: utf-8 -*-
"""WebUI 请求辅助函数和响应投影的兼容入口。"""
from __future__ import annotations

from flask import jsonify, request

from webui.presentation.account_list import _compact_account_for_list, _compact_fingerprint_summary
from webui.presentation.account_values import _account_password, _account_registration_password, _account_secret_value
from webui.presentation.job_batches import (
    _current_progress_jobs,
    _current_slot_attempt,
    _job_attempts_summary,
    _job_status_counts,
    _latest_progress_batch,
    _progress_batch_slots,
)
from webui.presentation.job_diagnostics import _job_error_info, _refined_job_error_info, _refine_stored_diagnostic
from webui.presentation.job_rows import _compact_job_for_list


def _feature_unavailable(name: str, *, driver: str | None = None):
    """配置不完整时返回统一 503；页面禁用之外再做后端兜底。"""
    from core.runtime.capabilities import require_feature
    enabled, reason = require_feature(name, driver=driver) if driver is not None else require_feature(name)
    if enabled:
        return None
    from config.deployment import BROWSER_UNAVAILABLE_CODE, browser_unavailable_reason

    deployment_reason = browser_unavailable_reason()
    code = {"error_code": BROWSER_UNAVAILABLE_CODE} if deployment_reason and reason.startswith(deployment_reason) else {}
    return jsonify({"ok": False, "feature": name, "error": reason, **code}), 503


def _pool_source_arg(default: str = "outlook") -> str:
    src = (request.args.get("source") or "").strip()
    if not src and request.method == "POST":
        data = request.get_json(silent=True) or {}
        src = (data.get("source") or data.get("type") or "").strip()
    return src if src in ("all", "outlook", "generic_api", "cloudflare_domain", "icloud_hide", "email_butler") else default
