"""按注册任务隔离的网络抓包与失败现场保留。

大体积事件只写本地私有日志目录；PostgreSQL 任务行仅保存摘要和文件位置。
本地诊断是排障现场，按原始内容保存 URL、邮箱、页面文本、请求参数和响应正文；
``sanitize_*`` 仅作为旧调用方的兼容 API，不参与诊断产物写入。
"""
from __future__ import annotations

import base64
import contextvars
import gzip
import hashlib
import json
import logging
import queue
import re
import threading
import time
from collections import OrderedDict, defaultdict, deque
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from config import registration_debug as _cfg
from core.network.response_diagnostics import auth_error_from_body, auth_submission_endpoint, is_auth_session_diagnostic, otp_resend_success_from_body, safe_auth_error, safe_response_headers
from core.operations.stages import EVENT_TYPES, normalize_stage, normalize_wait_reason
from core.runtime.paths import legacy_log_roots, task_log_root
from core.storage.registration.debug_metadata import patch_job as patch_job


logger = logging.getLogger('core.registration_debug')

_PROJECT_ROOT = Path(__file__).resolve().parents[2]

_ARTIFACT_ROOT = task_log_root() / "debug"

_LEGACY_ARTIFACT_ROOT = _PROJECT_ROOT / "注册日志" / "debug"

_ADDITIONAL_LEGACY_ARTIFACT_ROOTS = tuple(root / "debug" for root in legacy_log_roots())

_CURRENT_SESSION: contextvars.ContextVar["RegistrationDebugSession | None"] = contextvars.ContextVar(
    "registration_debug_session",
    default=None,
)

_ACTIVE_LOCK = threading.RLock()

_ACTIVE: dict[int, "RegistrationDebugSession"] = {}

_BUDGET_LOCK = threading.Lock()

_BUDGET_CACHE_ROOT = ""

_BUDGET_CACHE_AT = 0.0

_BUDGET_CACHE_BYTES = 0

_SENTINEL = object()

_SECRET_KEYS = {
    "authorization", "proxy-authorization", "cookie", "set-cookie", "password", "passwd",
    "pass", "otp", "totp", "mfa_code", "verification_code", "code_verifier", "client_secret",
    "secret", "access_token", "refresh_token", "id_token", "session_token", "csrf_token",
    "sentinel_token", "openai-sentinel-token", "openai-sentinel-so-token", "state",
}

_SECRET_KEY_PARTS = (
    "password", "passwd", "authorization", "cookie", "token", "secret", "verifier", "otp", "email",
)

_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}(?:\.[A-Za-z0-9_-]{8,})?\b")

_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{12,}")

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

_JSON_SECRET_RE = re.compile(
    r'(?i)(["\'](?:password|passwd|otp|totp|verification_code|access_token|refresh_token|id_token|code_verifier|client_secret|secret|state)["\']\s*:\s*)'
    r'(["\'])(.*?)(\2)',
    re.DOTALL,
)

_FORM_SECRET_RE = re.compile(
    r"(?i)(password|passwd|otp|totp|verification_code|access_token|refresh_token|id_token|code_verifier|client_secret|secret|state)=([^&\s]+)"
)

_FAILURE_CATEGORY_LABELS = {
    "network_or_proxy": "网络或代理线路",
    "challenge_or_captcha": "验证挑战或验证码",
    "page_not_hydrated": "页面未完成渲染",
    "element_not_found": "页面元素缺失",
    "upstream_http_error": "上游 HTTP 错误",
    "kernel_failure": "内核进程失败",
    "otp_not_received": "验证码未到达",
    "unknown": "诊断证据不足",
}

# 子模块通过本入口读取动态替换的状态与函数，保持原测试和调用方契约。
from core.registration.debug_evidence import (
    _is_expected_data_saver_failure as _is_expected_data_saver_failure,
    _failure_network_evidence as _failure_network_evidence,
    _pending_auth_failure_cause as _pending_auth_failure_cause,
    _challenge_explains_error as _challenge_explains_error,
    _raw_url as _raw_url,
    _submission_endpoint_kind as _submission_endpoint_kind,
    _raw_headers as _raw_headers,
    _raw_body as _raw_body,
    _email_evidence_from_job as _email_evidence_from_job,
)
from core.registration.debug_sanitization import (
    _now_iso as _now_iso,
    _secret_key as _secret_key,
    _marker as _marker,
    sanitize_url as sanitize_url,
    sanitize_headers as sanitize_headers,
    _redact_value as _redact_value,
    _redact_text as _redact_text,
    sanitize_body as sanitize_body,
)
from core.registration.debug_artifact_reads import (
    _safe_artifact_dir as _safe_artifact_dir,
    _dir_size as _dir_size,
    _cached_artifact_size as _cached_artifact_size,
    _artifact_dir_for_job as _artifact_dir_for_job,
    read_events as read_events,
    read_timeline as read_timeline,
    read_page_state as read_page_state,
    screenshot_path as screenshot_path,
)
from core.registration.debug_artifact_management import (
    build_har as build_har,
    compare_jobs as compare_jobs,
    _comparison_item as _comparison_item,
    delete_job_artifacts as delete_job_artifacts,
    cleanup_expired_artifacts as cleanup_expired_artifacts,
)
from core.registration.debug_context import (
    activate_for_job as activate_for_job,
    deactivate_for_job as deactivate_for_job,
    current_session as current_session,
    update_current_stage as update_current_stage,
    update_current_stage_timing as update_current_stage_timing,
    update_current_context as update_current_context,
    record_email_evidence as record_email_evidence,
    attach_current_roxy as attach_current_roxy,
    pause_current_failure as pause_current_failure,
    capture_current_failure as capture_current_failure,
    release_job as release_job,
    active_summary as active_summary,
    record_protocol_exchange as record_protocol_exchange,
)
from core.registration.debug_session import RegistrationDebugSession as RegistrationDebugSession
from core.registration.debug_cdp_target import _RoxyTargetCollector as _RoxyTargetCollector
from core.registration.debug_cdp import RoxyCDPCollector as RoxyCDPCollector

RegistrationDebugSession.__module__ = __name__
_RoxyTargetCollector.__module__ = __name__
RoxyCDPCollector.__module__ = __name__
