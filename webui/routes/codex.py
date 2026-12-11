"""接口装配与既有名称的兼容入口。"""
from __future__ import annotations

from core.storage import admin_repository
from core.storage.codex import bulk_mutations as codex_bulk_mutations
from core.storage.codex import bulk_reads as codex_bulk_reads
from core.codex import bulk_submission as codex_bulk_submission
from core.operations import bulk_mutation_worker
from core.codex import operation_service as codex_operation_service, retry_service as codex_retry_service, token_refresh_service as codex_token_refresh_service
from core import db
from config import codex as codex_config
from webui import config_editor
from webui.blueprint import LegacyEndpointBlueprint
from webui.runtime import WebUIContext
from webui.route_helpers import _feature_unavailable
from webui.routes.codex_routes.common import (
    _codex_mutation_item,
    _mark_exported,
    _submit_codex_mutation,
    _bulk_request_data,
    logger,
)
from webui.routes.codex_routes.queries import register_queries_routes
from webui.routes.codex_routes.mutations import register_mutations_routes
from webui.routes.codex_routes.exports import register_exports_routes
from webui.routes.codex_routes.operations import register_operations_routes


def create_codex_blueprint(context: WebUIContext):
    bp = LegacyEndpointBlueprint("codex", __name__)
    register_queries_routes(bp, context)
    register_mutations_routes(bp, context)
    register_exports_routes(bp, context)
    register_operations_routes(bp, context)
    return bp
