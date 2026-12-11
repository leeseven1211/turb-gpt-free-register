"""账号接口装配与既有共享模块入口。"""
from __future__ import annotations

from core.storage.accounts import bulk_reads as account_bulk_reads
from core.storage.accounts import manual_import
from core.accounts import bulk_submission as account_bulk_submission
from core import db
from core.accounts.plans import service as plan_check_service
from core.storage import records as record_store
from core.operations import task_gateway
from webui.blueprint import LegacyEndpointBlueprint
from webui.runtime import WebUIContext
from webui.routes.account_routes.common import (
    _ACCOUNT_REQUEST_KEY_HEADER,
    _with_account_request_key,
    _load_bulk_operation_accounts,
    _strict_positive_account_id,
)
from webui.routes.account_routes.queries import register_queries_routes
from webui.routes.account_routes.credentials import register_credentials_routes
from webui.routes.account_routes.setup import register_setup_routes
from webui.routes.account_routes.email_operations import register_email_operations_routes
from webui.routes.account_routes.mutations import register_mutations_routes
from webui.routes.account_routes.checks import register_checks_routes
from webui.routes.account_routes.integrations import register_integrations_routes
from webui.routes.account_routes.cpa_export import register_cpa_export_routes


def create_accounts_blueprint(context: WebUIContext):
    bp = LegacyEndpointBlueprint("accounts", __name__)
    register_queries_routes(bp, context)
    register_credentials_routes(bp, context)
    register_setup_routes(bp, context)
    register_email_operations_routes(bp, context)
    register_mutations_routes(bp, context)
    register_checks_routes(bp, context)
    register_integrations_routes(bp, context)
    register_cpa_export_routes(bp, context)
    return bp
