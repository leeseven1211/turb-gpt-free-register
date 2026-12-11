"""Team 管理的 Flask Blueprint 装配和兼容入口。"""
from __future__ import annotations

from flask import Blueprint

from core.teams import service
from core.teams.errors import TeamError as TeamError
from core.teams.validation import (
    idempotency_key as idempotency_key,
    local_id as local_id,
    validate_payload as validate_payload,
    validate_query as validate_query,
)
from webui.routes.team_routes.admissions import register_admission_routes
from webui.routes.team_routes.common import (
    _DETAIL_FIELDS as _DETAIL_FIELDS,
    _request_id as _request_id,
    _json as _json,
    _error as _error,
    _endpoint as _endpoint,
    _query as _query,
    _payload as _payload,
    _page as _page,
    logger as logger,
    register_auth_error_normalization,
)
from webui.routes.team_routes.invitations import register_invitation_action_routes, register_invitation_routes
from webui.routes.team_routes.management import register_management_routes
from webui.routes.team_routes.members import register_member_routes
from webui.routes.team_routes.projection import (
    _LOCAL_IDS as _LOCAL_IDS,
    _ACCOUNT as _ACCOUNT,
    _TEAM_REF as _TEAM_REF,
    _TASK as _TASK,
    _ERROR_INFO as _ERROR_INFO,
    _ALLOWED as _ALLOWED,
    _TEAM as _TEAM,
    _ACTION as _ACTION,
    _MEMBER as _MEMBER,
    _INVITATION as _INVITATION,
    _CANDIDATE as _CANDIDATE,
    _CAPACITY as _CAPACITY,
    _JOIN_COUNTS as _JOIN_COUNTS,
    _JOIN as _JOIN,
    _JOIN_ITEM as _JOIN_ITEM,
    _PROBE as _PROBE,
    _PREVIEW as _PREVIEW,
    _BULK_SYNC as _BULK_SYNC,
    _RESOLVE as _RESOLVE,
    _TEAM_DETAIL as _TEAM_DETAIL,
    _fields as _fields,
    _project as _project,
)


def _get_service():
    return service


def create_teams_blueprint(_context):
    bp = Blueprint("teams", __name__)
    register_auth_error_normalization(bp)
    register_management_routes(bp, _get_service)
    register_member_routes(bp, _get_service)
    register_invitation_routes(bp, _get_service)
    register_admission_routes(bp, _get_service)
    register_invitation_action_routes(bp, _get_service)
    return bp
