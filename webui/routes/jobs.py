"""注册批次、单任务与操作接口装配。"""
from __future__ import annotations

from flask import jsonify

from webui.blueprint import LegacyEndpointBlueprint
from webui.runtime import WebUIContext
from webui.routes.job_routes.queries import register_queries_routes
from webui.routes.job_routes.submission import register_submission_routes
from webui.routes.job_routes.mutations import register_mutations_routes
from webui.routes.job_routes.debug import register_debug_routes
from webui.routes.job_routes.diagnostics import register_diagnostics_routes
from webui.routes.job_routes.remail import register_remail_routes


def create_jobs_blueprint(context: WebUIContext):
    bp = LegacyEndpointBlueprint("jobs", __name__)
    from core.runtime.capabilities import BrowserUnavailableError

    @bp.errorhandler(BrowserUnavailableError)
    def browser_unavailable_error(error):
        return jsonify({"ok": False, "error_code": error.error_code, "error": error.reason}), 503

    register_queries_routes(bp, context)
    register_submission_routes(bp, context)
    register_mutations_routes(bp, context)
    register_debug_routes(bp, context)
    register_diagnostics_routes(bp, context)
    register_remail_routes(bp, context)
    return bp
