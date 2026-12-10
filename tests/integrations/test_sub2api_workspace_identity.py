"""覆盖 Sub2API 导入和指定账号更新的空间与成员身份。"""

import base64
import json
from unittest.mock import Mock

import pytest

from config import sub2api as cfg
from core.integrations.sub2api import client


EMAIL = "member@example.test"
ACCOUNTS = "https://sub2.example/api/v1/admin/accounts"


def credential(workspace="free-space", user="member-one", **fields):
    return {
        "email": EMAIL, "access_token": "synthetic-access", "refresh_token": "synthetic-refresh",
        "account_id": workspace, "chatgpt_user_id": user, **fields,
    }


def jwt(workspace, user):
    claims = {
        "email": EMAIL,
        "https://api.openai.com/auth": {
            "chatgpt_account_id": workspace,
            "chatgpt_user_id": user,
        },
    }
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"synthetic.{payload}.signature"


def account(remote_id, workspace, user="member-one"):
    return {
        "id": remote_id, "platform": "openai", "type": "oauth", "name": "自定义名称",
        "credentials": {
            "email": EMAIL, "chatgpt_account_id": workspace, "chatgpt_user_id": user,
        },
    }


def response(data):
    return Mock(status_code=200, json=Mock(return_value={"code": 0, "data": data}))


@pytest.fixture
def backend(monkeypatch):
    for key, value in {
        "API_BASE": "https://sub2.example", "API_URL": "", "API_KEY": "synthetic-key",
        "API_TIMEOUT": 12, "UPLOAD_GROUP_IDS": "", "UPLOAD_PROXY_ID": "",
        "UPLOAD_CONCURRENCY": "", "UPLOAD_PRIORITY": "", "UPLOAD_LOAD_FACTOR": "",
        "UPLOAD_MODELS": "",
    }.items():
        monkeypatch.setattr(cfg, f"SUB2API_{key}", value)

    listed = []
    details = {}
    writes = []
    reads = []

    def get(url, **kwargs):
        reads.append(url)
        if url == ACCOUNTS:
            return response({"items": listed, "pages": 1})
        return response(details.get(int(url.rsplit("/", 1)[1]), {}))

    def post(url, *, json, **kwargs):
        writes.append(("post", url, json))
        return response({})

    def put(url, *, json, **kwargs):
        writes.append(("put", url, json))
        return response({})

    monkeypatch.setattr(client.requests, "get", get)
    monkeypatch.setattr(client.requests, "post", post)
    monkeypatch.setattr(client.requests, "put", put)
    return listed, details, writes, reads


def import_result(monkeypatch, writes, new_id, action="created"):
    def post(url, *, json, **kwargs):
        writes.append(("post", url, json))
        return response({
            "total": 1, "created": int(action == "created"), "updated": int(action == "updated"),
            "failed": 0, "skipped": 0,
            "items": [{"index": 1, "action": action, "account_id": new_id}],
        })
    monkeypatch.setattr(client.requests, "post", post)


@pytest.mark.parametrize("workspace,user", [
    ("team-space", "member-one"),
    ("free-space", "member-two"),
])
def test_different_workspace_or_member_imports_create_only(monkeypatch, backend, workspace, user):
    listed, details, writes, reads = backend
    details[41] = account(41, workspace, user)
    listed.append(details[41])
    details[42] = account(42, "free-space")
    import_result(monkeypatch, writes, 42)

    result = client.upload_configured_codex_oauth_credential(credential())

    assert result["sub2api_account_id"] == 42
    assert [(method, url) for method, url, _ in writes] == [
        ("post", f"{ACCOUNTS}/import/codex-session"),
    ]
    assert writes[0][2]["update_existing"] is False
    assert reads[-1] == f"{ACCOUNTS}/42"


def test_jwt_only_identity_updates_unique_matching_workspace_member(backend):
    listed, details, writes, _ = backend
    details[41] = account(41, "team-space")
    details[42] = account(42, "free-space")
    details[43] = account(43, "free-space", "member-two")
    listed.extend((details[41], {
        **details[42], "credentials": {"chatgpt_account_id": "free-space", "chatgpt_user_id": "member-one"},
    }, details[43]))
    auth = credential(None, None, email=" MEMBER@EXAMPLE.TEST ", id_token=jwt("free-space", "member-one"))

    result = client.upload_configured_codex_oauth_credential(auth)

    assert result["sub2api_account_id"] == 42
    assert [(method, url) for method, url, _ in writes] == [("put", f"{ACCOUNTS}/42")]
    assert writes[0][2]["credentials"]["chatgpt_account_id"] == "free-space"
    assert writes[0][2]["credentials"]["chatgpt_user_id"] == "member-one"


@pytest.mark.parametrize("workspace,user,local_user", [
    ("team-space", "member-one", "member-one"),
    ("free-space", "member-two", "member-one"),
    ("free-space", None, "member-one"),
    ("free-space", None, None),
    (None, "member-one", "member-one"),
])
def test_fixed_id_rejects_mismatched_or_incomplete_identity(backend, workspace, user, local_user):
    _, details, writes, _ = backend
    details[41] = account(41, workspace, user)

    with pytest.raises(client.Sub2ApiSyncError) as failure:
        client.update_and_enable_configured_account(credential(user=local_user), 41)

    assert failure.value.stage == "resolve_account"
    assert writes == []


@pytest.mark.parametrize("local_workspace,workspace,user", [
    ("free-space", None, "member-one"),
    ("free-space", "free-space", None),
    (None, None, "member-two"),
])
def test_general_upload_does_not_guess_incomplete_remote_identity(backend, local_workspace, workspace, user):
    listed, details, writes, _ = backend
    details[41] = account(41, workspace, user)
    listed.append(account(41, workspace, user))
    del listed[0]["credentials"]["email"]

    with pytest.raises(client.Sub2ApiSyncError):
        client.upload_configured_codex_oauth_credential(credential(local_workspace))

    assert writes == []


def test_legacy_local_credential_never_overwrites_known_workspace(backend):
    listed, details, writes, _ = backend
    details[41] = account(41, "team-space")
    listed.append(details[41])

    with pytest.raises(client.Sub2ApiSyncError):
        client.upload_configured_codex_oauth_credential(credential(None, None))

    assert writes == []


def test_known_workspace_requires_email_evidence_beyond_account_name(backend):
    _, details, writes, _ = backend
    details[41] = account(41, "free-space")
    details[41]["name"] = f"oauth---{EMAIL}"
    del details[41]["credentials"]["email"]

    with pytest.raises(client.Sub2ApiSyncError):
        client.update_and_enable_configured_account(credential(), 41)

    assert writes == []


@pytest.mark.parametrize("fields", [
    {"id_token": jwt("team-space", "member-one")},
    {"id_token": jwt("free-space", "member-two")},
    {"chatgpt_account_id": "team-space"},
    {"access_token": jwt("free-space", "member-one"), "id_token": jwt("team-space", "member-one")},
])
def test_conflicting_local_identity_stops_before_requests(backend, fields):
    _, _, writes, reads = backend

    with pytest.raises(client.Sub2ApiSyncError) as failure:
        client.upload_configured_codex_oauth_credential(credential(**fields))

    assert failure.value.stage == "resolve_account"
    assert reads == []
    assert writes == []


def test_conflicting_remote_identity_never_writes(backend):
    listed, details, writes, _ = backend
    details[41] = account(41, "free-space")
    details[41]["credentials"]["id_token"] = jwt("team-space", "member-one")
    listed.append(details[41])

    with pytest.raises(client.Sub2ApiSyncError):
        client.upload_configured_codex_oauth_credential(credential())

    assert writes == []


def test_multiple_exact_remote_matches_fail_without_a_write(backend):
    listed, details, writes, _ = backend
    details[41] = account(41, "free-space")
    details[42] = account(42, "free-space")
    listed.extend(details.values())

    with pytest.raises(client.Sub2ApiSyncError) as failure:
        client.upload_configured_codex_oauth_credential(credential())

    assert failure.value.code == "sub2api_account_ambiguous"
    assert writes == []


def test_passive_reconciliation_never_confirms_another_workspace_member(backend):
    listed, details, writes, _ = backend
    details[41] = account(41, "free-space", "member-two")
    details[41].update(status="active", schedulable=True)
    details[41]["credentials_status"] = {"has_access_token": True, "has_refresh_token": True}
    listed.append(details[41])

    result = client.find_confirmed_replacement(credential(), 40)

    assert result is None
    assert writes == []


@pytest.mark.parametrize("new_id,action,final_workspace", [
    (40, "updated", "team-space"),
    (41, "created", "free-space"),
    (42, "updated", "free-space"),
    (42, "created", "team-space"),
    (42, "created", None),
])
def test_unproven_import_never_enables_or_exposes_association(
    monkeypatch, backend, new_id, action, final_workspace,
):
    listed, details, writes, _ = backend
    listed.append(account(41, "team-space"))
    details[41] = listed[0]
    if new_id == 40:
        listed.clear()
    details[42] = account(42, final_workspace)
    import_result(monkeypatch, writes, new_id, action)
    auth = credential(None, None) if new_id == 40 else credential()

    with pytest.raises(client.Sub2ApiSyncError) as failure:
        client.upload_and_enable_configured_codex_oauth_credential(auth)

    assert failure.value.stage == "resolve_account"
    assert failure.value.sub2api_account_id is None
    assert [(method, url) for method, url, _ in writes] == [
        ("post", f"{ACCOUNTS}/import/codex-session"),
    ]
    assert writes[0][2]["update_existing"] is False


def test_import_readback_failure_keeps_unverified_remote_id_out_of_retry(monkeypatch, backend):
    _, _, writes, reads = backend
    import_result(monkeypatch, writes, 42)
    original_get = client.requests.get

    def get(url, **kwargs):
        if url.endswith("/42"):
            return Mock(status_code=404, json=Mock(return_value={"code": "ACCOUNT_NOT_FOUND"}))
        return original_get(url, **kwargs)

    monkeypatch.setattr(client.requests, "get", get)

    with pytest.raises(client.Sub2ApiSyncError) as failure:
        client.upload_configured_codex_oauth_credential(credential())

    assert failure.value.code == "sub2api_account_missing"
    assert failure.value.sub2api_account_id is None
    assert reads == [ACCOUNTS]
    assert len(writes) == 1
