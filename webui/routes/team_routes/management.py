"""Team 读取、绑定、维护及同步接口。"""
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
    _BULK_SYNC,
    _PROBE,
    _TEAM,
    _TEAM_DETAIL,
    _fields,
)


def register_management_routes(bp, get_service):
    @bp.get("/api/teams")
    @_endpoint
    def list_teams():
        return _page(get_service().list_teams(_query("teams")), _TEAM, facets=("role", "last_sync_status"))

    @bp.get("/api/teams/<team_id>")
    @_endpoint
    def get_team(team_id):
        _query("empty")
        return _json(get_service().get_team(team_id), _TEAM_DETAIL)

    @bp.post("/api/teams/binding-probes")
    @_endpoint
    def start_probe():
        payload, key = _payload("probe")
        return _json(get_service().start_probe(payload, key), _fields("probe_id status task_id run_id"), 202)

    @bp.get("/api/teams/binding-probes/<probe_id>")
    @_endpoint
    def get_probe(probe_id):
        _query("empty")
        return _json(get_service().get_probe(probe_id), _PROBE)

    @bp.post("/api/teams")
    @_endpoint
    def create_team():
        payload, key = _payload("create")
        return _json(get_service().create_team(payload, key), {"team": _TEAM, "sync": _ACTION}, 201)

    @bp.patch("/api/teams/<team_id>")
    @_endpoint
    def update_team(team_id):
        payload, key = _payload("update")
        return _json(get_service().update_team(team_id, payload, key), {"team": _TEAM})

    @bp.delete("/api/teams/<team_id>")
    @_endpoint
    def delete_team(team_id):
        payload, key = _payload("delete")
        return _json(get_service().delete_team(team_id, payload, key), _fields("team_id deleted"))

    @bp.post("/api/teams/<team_id>/sync")
    @_endpoint
    def sync_team(team_id):
        payload, key = _payload("sync")
        return _json(get_service().sync_team(team_id, payload, key), _ACTION, 202)

    @bp.post("/api/teams/sync-bulk")
    @_endpoint
    def sync_bulk():
        payload, key = _payload("sync_bulk")
        return _json(get_service().sync_bulk(payload, key), _BULK_SYNC, 202)

    @bp.post("/api/teams/<team_id>/reverify")
    @_endpoint
    def reverify(team_id):
        payload, key = _payload("reverify")
        return _json(get_service().reverify(team_id, payload, key), _ACTION, 202)
