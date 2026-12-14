"""Team 成员名单、角色调整、自退及母号移出接口。"""
from __future__ import annotations

from webui.routes.team_routes.common import (
    _endpoint,
    _json,
    _page,
    _payload,
    _query,
)
from webui.routes.team_routes.projection import (
    _ACTION,
    _MEMBER,
)


def register_member_routes(bp, get_service):
    @bp.get("/api/teams/<team_id>/members")
    @_endpoint
    def list_members(team_id):
        return _page(get_service().list_members(team_id, _query("members")), _MEMBER,
                     facets=("membership_state", "role", "linked"))

    @bp.post("/api/teams/<team_id>/members/roles")
    @_endpoint
    def change_member_roles(team_id):
        payload, key = _payload("member_roles")
        return _json(get_service().change_member_roles(team_id, payload, key), _ACTION, 202)

    @bp.post("/api/teams/<team_id>/members/leave")
    @_endpoint
    def leave_members(team_id):
        payload, key = _payload("member_leave")
        return _json(get_service().leave_members(team_id, payload, key), _ACTION, 202)

    @bp.post("/api/teams/<team_id>/members/remove")
    @_endpoint
    def remove_members(team_id):
        payload, key = _payload("member_remove")
        return _json(get_service().remove_members(team_id, payload, key), _ACTION, 202)
