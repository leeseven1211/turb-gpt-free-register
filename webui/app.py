# -*- coding: utf-8 -*-
"""Flask application assembly for the local WebUI.

Domain route handlers live in `webui/routes/`; this module keeps the public
application factory and a few compatibility imports used by existing tests and
integrations.
"""
from __future__ import annotations

import logging
import re
import threading
import time
import uuid
from datetime import datetime
from urllib.parse import urlparse

import pyotp
from flask import Flask, request
from flask.json.provider import DefaultJSONProvider

from core.runtime.request_timing import current_request_timing
from core.storage import admin_repository
from core.codex import operation_service as codex_operation_service, retry_service as codex_retry_service, token_refresh_service as codex_token_refresh_service
from core import db
from core.accounts.deactivation import mail_scan as deactivation_mail_service
from core.extract_link import service as extract_link_service
from core.accounts.liveness import service as live_check_service
from core import operation_task_store
from core.accounts.plans import service as plan_check_service
from core.sms import provider as sms_provider
from core.registration import service as svc
from core.operations.errors import classify_task_error
from core.operations.bulk_mutation_registry import register_commands
from config import codex as codex_config
from webui import config_editor
from webui.auth import init_auth, register_auth_routes
from webui.route_helpers import _compact_job_for_list, _latest_progress_batch
from webui.runtime import WebUIContext
from webui.routes.accounts import create_accounts_blueprint
from webui.routes.codex import create_codex_blueprint
from webui.routes.config import create_config_blueprint
from webui.routes.dashboard import create_dashboard_blueprint
from webui.routes.email_pool import create_email_pool_blueprint
from webui.routes.extract_workbench import create_extract_workbench_blueprint
from webui.routes.integrations import create_integrations_blueprint
from webui.routes.jobs import create_jobs_blueprint
from webui.routes.operations import create_operations_blueprint
from webui.routes.proxy_traffic import create_proxy_traffic_blueprint
from webui.routes.health import create_health_blueprint
from webui.routes.bulk import create_bulk_blueprint
from webui.routes.bulk_mutations import create_bulk_mutations_blueprint
from webui.routes.teams import create_teams_blueprint
from webui.routes.sales import create_sales_blueprint

logger = logging.getLogger(__name__)
_VERSIONED_HASH_ASSET_RE = re.compile(r"-[A-Za-z0-9_-]{8}\.(?:js|css)$")


class TimedJSONProvider(DefaultJSONProvider):
    def dumps(self, obj, **kwargs) -> str:
        timing = current_request_timing.get()
        if timing is None:
            return super().dumps(obj, **kwargs)
        started = time.monotonic()
        try:
            return super().dumps(obj, **kwargs)
        finally:
            timing.json_seconds += time.monotonic() - started


def create_app(auth_code: str | None = None) -> Flask:
    app = Flask(__name__, template_folder="templates")
    app.json = TimedJSONProvider(app)
    # Keep static bundles in the browser cache for a short, explicit window so
    # switching/reopening the console does not re-download several hundred KB
    # of CSS/JS on every visit.
    app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 300

    @app.after_request
    def _static_asset_cache_headers(response):
        # 对带版本号查询参数（?v=）或 Vite 哈希命名的静态资源启用长期不可变缓存
        if response.status_code == 200 and request.path.startswith("/static/"):
            if request.args.get("v") or _VERSIONED_HASH_ASSET_RE.search(request.path):
                response.headers["Cache-Control"] = "public, max-age=604800, immutable"
        return response

    init_auth(app, auth_code=auth_code)
    register_auth_routes(app)
    register_commands()

    context = WebUIContext(app=app, logger=logger)
    for factory in (
        create_dashboard_blueprint,
        create_config_blueprint,
        create_email_pool_blueprint,
        create_accounts_blueprint,
        create_sales_blueprint,
        create_jobs_blueprint,
        create_operations_blueprint,
        create_bulk_blueprint,
        create_bulk_mutations_blueprint,
        create_teams_blueprint,
        create_proxy_traffic_blueprint,
        create_codex_blueprint,
        create_integrations_blueprint,
        create_extract_workbench_blueprint,
        create_health_blueprint,
    ):
        app.register_blueprint(factory(context))
    return app
