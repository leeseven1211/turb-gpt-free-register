"""真实适配器请求序列的写前、写入及写后响应事实。"""
import pytest

from core.teams import diagnostics
from core.teams.remote import TeamRemoteAdapter, TeamRemoteError
from tests.teams.test_remote_adapter import AuthBoundary, HttpBoundary, Response, discovery, member_page, owner_member


@pytest.mark.parametrize("kind", ["invite", "accept", "role"])
@pytest.mark.parametrize("phase", ["before", "write", "after"])
def test_actual_adapter_keeps_read_failures_separate_from_write_response(kind, phase):
    before = member_page(owner_member(), {"id": "user-two", "role": "standard-user"}) if kind == "role" else member_page()
    responses = [Response(discovery()), Response({}, 502)] if phase == "before" else [
        Response(discovery()), Response(before), Response({}, 502) if phase == "write" else Response({})]
    if phase == "after":
        responses.append(Response({}, 502))
    http = HttpBoundary(responses)
    adapter = TeamRemoteAdapter(auth=AuthBoundary(http))
    with pytest.raises(TeamRemoteError) as caught:
        if kind == "invite":
            adapter.invite(7, "team-a", "member@example.test")
        elif kind == "accept":
            adapter.accept(7, "team-a", {"email_snapshot": "member@example.test"})
        else:
            adapter.change_member_role(7, "team-a", "user-two", "admin")
    error = caught.value
    fact = diagnostics.failed_action("team_" + kind, "request", error, started=True)
    assert fact["submission"] == ("not_submitted" if phase == "before" else "submitted")
    assert fact["response"] == ("not_applicable" if phase == "before" else "received")
    assert fact["business_result"] == ("not_applicable" if phase == "before" else "unconfirmed")
    assert [method for method, *_ in http.requests] == (
        ["GET", "GET"] if phase == "before" else
        ["GET", "GET", "PATCH" if kind == "role" else "POST"] + (["GET"] if phase == "after" else []))
    assert error.details["request_method"] == ("GET" if phase != "write" else "PATCH" if kind == "role" else "POST")
    assert error.details["response_observed"] is True


def test_invalid_json_still_records_received_http_response():
    class InvalidResponse(Response):
        def json(self):
            raise ValueError("invalid json")

    http = HttpBoundary([InvalidResponse({})])
    adapter = TeamRemoteAdapter(auth=AuthBoundary(http))
    with adapter.auth.open(7, "team-a") as authentication, pytest.raises(TeamRemoteError) as caught:
        adapter._request(authentication, "/backend-api/accounts/team-a/invites?private=query", method="POST")
    assert caught.value.code == "team_remote_response_invalid"
    assert str(caught.value) == "Team 远端响应不是 JSON"
    assert caught.value.http_status is None  # 原控制属性不改写。
    assert caught.value.details == {"request_method": "POST", "request_path": "/backend-api/accounts/team-a/invites",
                                    "http_status": 200, "response_observed": True}
    assert diagnostics.failed_action("team_invite", "request", caught.value, started=True)["response"] == "received"
