"""凭据回归的隔离数据准备与独立读回，只暴露固定账号事实。"""
from contextlib import contextmanager
import json
from unittest.mock import patch

from core.storage import postgres as pg, records
from core.storage.accounts import credentials
from core.storage.accounts.credential_state import token_state_sql
from tests.storage_support.isolation import require_isolated


def replace_raw_account_token(account_id, token):
    require_isolated()
    with pg.connect() as conn:
        conn.execute(
            f"UPDATE {pg.qualified('registered_accounts')} SET data=data || %s::jsonb WHERE id=%s",
            (json.dumps({"access_token": token}), account_id),
        )


def seed_projection_evidence(account_id, revision, expiry, state, http_status):
    require_isolated()
    with records.transaction() as conn, credentials._credential_write(conn):
        records.patch_row(records.ACCOUNTS, account_id, {
            "token_expires_at": expiry, "token_expired": False,
            "token_metadata_revision": revision,
            "token_verification_revision": revision,
            "token_verification_state": state,
            "token_verification_http_status": http_status,
        }, conn=conn)


def projected_token_state(account_id):
    require_isolated()
    with pg.connect() as conn:
        row = conn.execute(
            f"SELECT {token_state_sql()} FROM {pg.qualified('registered_accounts')} a WHERE id=%s",
            (account_id,),
        ).fetchone()
        return row[0]


@contextmanager
def fail_metadata_write():
    require_isolated()
    original = records.patch_row

    def fail_metadata(table, row_id, changes, **kwargs):
        if "token_metadata_revision" in changes:
            raise RuntimeError("fixture_metadata_failure")
        return original(table, row_id, changes, **kwargs)

    with patch.object(records, "patch_row", side_effect=fail_metadata):
        yield


@contextmanager
def reject_registration_checkpoint():
    require_isolated()
    original = records.patch_row

    def reject_checkpoint(table, account_id, changes, **kwargs):
        if "extra_json" in changes:
            return False
        return original(table, account_id, changes, **kwargs)

    with patch.object(records, "patch_row", side_effect=reject_checkpoint):
        yield


def imported_account_by_email(email):
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", email)


def imported_generic_mailbox_by_email(email):
    require_isolated()
    return records.get_row_by(records.GENERIC_API_POOL, "email", email)


def generic_mailbox_count():
    require_isolated()
    return records.count_rows(records.GENERIC_API_POOL)


def split_account_snapshot(payload):
    from core.storage.record_rows.codec import _split
    return _split(records.ACCOUNTS, payload, partial=True)


def upsert_account_token(email, token):
    require_isolated()
    return records.upsert_row_by(records.ACCOUNTS, "email", {"email": email, "access_token": token})


def seed_token_verification(account_id, *, outcome, http_status=None):
    require_isolated()
    return credentials.record_verification(
        credentials.current_reference(account_id), outcome=outcome,
        http_status=http_status, source="fixture",
    )


def seed_account_session(account_id, token):
    require_isolated()
    return credentials.save_session(account_id, token)


@contextmanager
def rotate_session_after_account_read(account_id, token, claims):
    """账号快照读出后插入竞争性凭据写入，内部暂停观测以避免递归。"""
    require_isolated()
    original = records.get_row

    def read_then_rotate(*args, **kwargs):
        snapshot = original(*args, **kwargs)
        with patch.object(records, "get_row", original), patch(
            "core.accounts.plans.client.token_claims", return_value=claims,
        ):
            credentials.save_session(account_id, token)
        return snapshot

    with patch.object(records, "get_row", side_effect=read_then_rotate):
        yield
