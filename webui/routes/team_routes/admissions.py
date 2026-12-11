"""Team 候选筛选、加入申请及请求结果接口。"""
from __future__ import annotations

from webui.routes.team_routes.common import (
    _endpoint,
    _json,
    _page,
    _payload,
    _query,
)
from webui.routes.team_routes.projection import (
    _CANDIDATE,
    _JOIN,
    _JOIN_ITEM,
    _PREVIEW,
    _RESOLVE,
    _fields,
)


def register_admission_routes(bp, get_service):
    @bp.get("/api/teams/<team_id>/candidates")
    @_endpoint
    def list_candidates(team_id):
        return _page(get_service().list_candidates(team_id, _query("candidates")), _CANDIDATE)

    @bp.post("/api/teams/<team_id>/candidates/resolve")
    @_endpoint
    def resolve_candidates(team_id):
        return _json(get_service().resolve_candidates(team_id, _payload("resolve", write=False)), _RESOLVE)

    @bp.post("/api/teams/<team_id>/join-preview")
    @_endpoint
    def preview_join(team_id):
        return _json(get_service().preview_join(team_id, _payload("preview", write=False)), _PREVIEW)

    @bp.post("/api/teams/<team_id>/join")
    @_endpoint
    def submit_join(team_id):
        payload, key = _payload("join")
        return _json(get_service().submit_join(team_id, payload, key), _JOIN, 202)

    @bp.get("/api/teams/<team_id>/join-requests/<join_request_id>")
    @_endpoint
    def get_join_request(team_id, join_request_id):
        query = _query("join_items")
        data = get_service().get_join_request(team_id, join_request_id, query)
        if data.get("revision") is not None:
            data = {**data, "revision": str(data["revision"])}
        if query["include_facets"]:
            data = {**data, "facets": {}}
        return _json(data, {
            "request": _JOIN, "items": [_JOIN_ITEM], **_fields("total page page_size revision"),
            **({"facets": {}} if query["include_facets"] else {}),
        })
