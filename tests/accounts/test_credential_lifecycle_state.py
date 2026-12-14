"""当前 Token 状态必须采用本版凭据的元数据与验证证据。"""
from __future__ import annotations

import pytest


def current(**changes):
    return {"access_token": "fixture-token", "token_revision": 2, **changes}


@pytest.mark.parametrize(("row", "expected"), [
    ({"token_revision": 2, "token_verification_revision": 2, "token_verification_state": "verified"}, "none"),
    (current(live_check_status="live", live_check_ok=True), "unverified"),
    (current(live_check_status="failed", live_check_http_status=401), "unverified"),
    (current(token_verification_revision=1, token_verification_state="verified"), "unverified"),
    (current(token_verification_revision=1, token_verification_state="rejected", token_verification_http_status=401), "unverified"),
    (current(token_verification_revision=2, token_verification_state="verified"), "has"),
    (current(token_verification_revision=2, token_verification_state="rejected", token_verification_http_status=401), "invalid_401"),
    (current(token_verification_revision=2, token_verification_state="rejected", token_verification_http_status="403"), "invalid_403"),
    (current(token_verification_revision=2, token_verification_state="rejected", token_verification_http_status=429), "invalid_other"),
    (current(token_metadata_revision=2, token_expired=True), "expired"),
    (current(token_metadata_revision=2, token_expired="yes"), "expired"),
    (current(token_metadata_revision=1, token_expired=True, token_expires_at="2000-01-01T00:00:00Z"), "unverified"),
    (current(token_metadata_revision=2, token_expires_at="2000-01-01T00:00:00Z"), "expired"),
    (current(token_metadata_revision=2, token_expires_at="2000-01-01 08:00:00+08:00"), "expired"),
    (current(token_metadata_revision=2, token_expires_at="2000-01-01"), "expired"),
    (current(token_metadata_revision=2, token_expires_at="2099-01-01T00:00:00Z"), "unverified"),
    (current(token_metadata_revision=2, token_expired=True, token_verification_revision=2, token_verification_state="verified"), "expired"),
    ({"has_access_token": True, "token_revision": 0, "token_verification_revision": 0, "token_verification_state": "verified"}, "has"),
    ({"account_has_access_token": True, "token_revision": 2}, "unverified"),
    ({"access_token": "  ", "token_revision": 0}, "none"),
])
def test_current_token_state_uses_only_matching_credential_evidence(row, expected):
    from core.storage.accounts.credential_state import token_state

    assert token_state(row) == expected


@pytest.mark.parametrize("bad_revision", [None, True, -1, "", "2 OR 1=1", "02", "2.0", {}, []])
def test_invalid_or_unbound_revision_cannot_claim_verification(bad_revision):
    from core.storage.accounts.credential_state import token_state

    row = current(token_verification_revision=bad_revision, token_verification_state="verified")
    assert token_state(row) == "unverified"
    row.update(token_revision=bad_revision, token_verification_revision=bad_revision)
    assert token_state(row) == "unverified"


@pytest.mark.parametrize("expiry", ["", None, "tomorrow", "2000-13-01", "2000-02-31", "2000-01-01T99:00:00Z", {}, []])
def test_bad_expiry_cannot_break_status_projection(expiry):
    from core.storage.accounts.credential_state import token_state

    assert token_state(current(token_metadata_revision=2, token_expires_at=expiry)) == "unverified"


def test_sql_projection_rejects_untrusted_alias():
    from core.storage.accounts.credential_state import token_state_sql

    with pytest.raises(ValueError):
        token_state_sql("a; DROP TABLE registered_accounts")
