"""Team 邀请读取、外部邀请及继续与重试接口。"""
from __future__ import annotations

from webui.routes.team_routes.common import (
    _endpoint,
    _json,
    _page,
    _payload,
    _query,
)
from webui.routes.team_routes.projection import (
    _INVITATION,
    _JOIN,
)


def register_invitation_routes(bp, get_service):
    @bp.get("/api/teams/<team_id>/invitations")
    @_endpoint
    def list_invitations(team_id):
        return _page(get_service().list_invitations(team_id, _query("invitations")), _INVITATION,
                     facets=("invitation_state", "membership_state", "execution_status", "stage"))

    @bp.get("/api/teams/<team_id>/invitations/<invitation_id>")
    @_endpoint
    def get_invitation(team_id, invitation_id):
        _query("empty")
        return _json(get_service().get_invitation(team_id, invitation_id), {"invitation": _INVITATION})

    @bp.post("/api/teams/<team_id>/invitations/external")
    @_endpoint
    def invite_external(team_id):
        payload, key = _payload("external_invitation")
        return _json(get_service().invite_external(team_id, payload, key), _JOIN, 202)


def register_invitation_action_routes(bp, get_service):
    @bp.post("/api/teams/<team_id>/invitations/<invitation_id>/continue")
    @_endpoint
    def continue_invitation(team_id, invitation_id):
        payload, key = _payload("invitation")
        return _json(get_service().invitation_action(team_id, "continue", payload, key, invitation_id=invitation_id), _JOIN, 202)

    @bp.post("/api/teams/<team_id>/invitations/<invitation_id>/retry")
    @_endpoint
    def retry_invitation(team_id, invitation_id):
        payload, key = _payload("invitation")
        return _json(get_service().invitation_action(team_id, "retry", payload, key, invitation_id=invitation_id), _JOIN, 202)

    @bp.post("/api/teams/<team_id>/invitations/continue-bulk")
    @_endpoint
    def continue_bulk(team_id):
        payload, key = _payload("invitation_bulk")
        return _json(get_service().invitation_action(team_id, "continue", payload, key), _JOIN, 202)

    @bp.post("/api/teams/<team_id>/invitations/retry-bulk")
    @_endpoint
    def retry_bulk(team_id):
        payload, key = _payload("invitation_bulk")
        return _json(get_service().invitation_action(team_id, "retry", payload, key), _JOIN, 202)
