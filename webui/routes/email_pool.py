"""接口装配与既有名称的兼容入口。"""
from __future__ import annotations

from core.storage import admin_repository
from core import db
from core.storage.email import local_imports as local_email_imports
from core.email.resource_lifetime import normalize_expiry
from webui.blueprint import LegacyEndpointBlueprint
from webui.runtime import WebUIContext
from webui.routes.email_pool_routes.common import (
    _derivation_managed_by_butler,
    _pool_row_for_source,
    _public_email_sync,
    _email_sync_status,
    _pool_import_pending,
    _parse_email_pool_import,
    _public_butler_import_batch,
    logger,
    _EMAIL_SYNC_SOURCES,
    _EMAIL_SYNC_STATES,
)
from webui.routes.email_pool_routes.queries import register_queries_routes
from webui.routes.email_pool_routes.imports import register_imports_routes
from webui.routes.email_pool_routes.mutations import register_mutations_routes


def create_email_pool_blueprint(context: WebUIContext):
    bp = LegacyEndpointBlueprint("email_pool", __name__)
    register_queries_routes(bp, context)
    register_imports_routes(bp, context)
    register_mutations_routes(bp, context)
    return bp
