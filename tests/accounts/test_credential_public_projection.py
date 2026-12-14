"""当前 Token 的公开摘要只采用本版凭据事实。"""
from __future__ import annotations

from core.storage.accounts.credential_presentation import public_token_projection


def verified_row(**changes):
    return {
        "has_access_token": True,
        "token_revision": 3,
        "token_metadata_revision": 3,
        "token_expires_at": "2099-01-01T00:00:00Z",
        "token_expired": False,
        "token_verification_revision": 3,
        "token_verification_state": "verified",
        "token_verification_checked_at": "2026-12-14T08:00:00+00:00",
        "token_verification_http_status": 200,
        "token_verification_cause_code": "authenticated",
        "token_verification_source": "plan_check",
        "access_token": "private-token",
        "live_check_status": "failed",
        "live_check_error": "private-legacy-error",
        **changes,
    }


def test_public_projection_uses_verified_current_token_and_excludes_private_fields():
    result = public_token_projection(verified_row())

    assert result["token_state"] == "has"
    assert result["token_expires_at"] == "2099-01-01T00:00:00Z"
    assert result["token_verification_http_status"] == 200
    assert result["token_verification_source"] == "plan_check"
    assert "token_revision" not in result
    assert "access_token" not in result
    assert "private" not in str(result)


def test_stale_verification_and_metadata_are_explicitly_cleared_for_polling():
    result = public_token_projection(verified_row(
        token_metadata_revision=2, token_verification_revision=2,
        token_expires_at="2000-01-01T00:00:00Z", token_expired=True,
    ))

    assert result["token_state"] == "unverified"
    assert result["token_expires_at"] is None
    assert result["token_expired"] is None
    assert result["token_verification_http_status"] is None
    assert result["token_verification_source"] is None
    assert result["token_verification_cause_code"] is None
    assert result["token_verification_checked_at"] is None


def test_token_state_cannot_be_persisted_from_flat_or_nested_snapshot():
    from core.storage.record_rows.codec import _split
    from core.storage.record_tables import ACCOUNTS

    promoted, data = _split(ACCOUNTS, {
        "token_state": "has", "data": {"token_state": "invalid_401", "note": "保留备注"},
    }, partial=True)

    assert "token_state" not in promoted
    assert data == {"note": "保留备注"}


def test_unknown_legacy_token_is_unverified_and_arbitrary_diagnostics_are_omitted():
    legacy = public_token_projection({
        "has_access_token": True,
        "token_expired": False,
        "live_check_status": "live",
    })
    assert legacy["token_state"] == "unverified"

    result = public_token_projection(verified_row(
        token_verification_source="https://private.example/secret",
        token_verification_cause_code="Bearer private-token",
        token_verification_checked_at="private-token",
        token_verification_http_status="private-token",
    ))
    assert result["token_state"] == "has"
    assert all(result[key] is None for key in (
        "token_verification_source", "token_verification_cause_code",
        "token_verification_checked_at", "token_verification_http_status",
    ))


def test_compact_api_always_returns_authoritative_token_state_without_private_reference():
    from webui.presentation.account_list import _compact_account_for_list

    result = _compact_account_for_list({"id": 1, "email": "account@example.test", **verified_row()})

    assert result["token_state"] == "has"
    assert result["token_verification_http_status"] == 200
    assert result["token_verification_source"] == "plan_check"
    assert "token_revision" not in result
    assert "token_verification_revision" not in result
    assert "access_token" not in result
    assert "private-token" not in str(result)
