"""ChatGPT 凭据保存与指定代次的在线核验证据仓储。"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import re

from psycopg.pq import TransactionStatus

from core.storage import postgres as pg, records


@dataclass(frozen=True)
class CredentialReference:
    """只在本次执行内传递；完整 Token 不进入 repr 或公开诊断。"""
    account_id: int
    revision: int
    observation_id: int
    expected_token: str = field(repr=False)


@contextmanager
def _transaction(conn=None):
    if conn is not None:
        yield conn
    else:
        with records.transaction() as own:
            yield own


@contextmanager
def _credential_write(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT current_setting('turb.credential_write', TRUE) AS value")
        row = cur.fetchone()
        previous = row.get("value") if isinstance(row, dict) else row[0]
        cur.execute("SELECT set_config('turb.credential_write', 'on', TRUE)")
    try:
        yield
    finally:
        if conn.info.transaction_status != TransactionStatus.INERROR:
            with conn.cursor() as cur:
                cur.execute("SELECT set_config('turb.credential_write', %s, TRUE)", (previous or '',))


def _patch(conn, account_id: int, changes: dict) -> None:
    with _credential_write(conn):
        if not records.patch_row(records.ACCOUNTS, account_id, changes, conn=conn):
            raise RuntimeError("credential_account_write_failed")


def _metadata(token: str, revision: int) -> dict:
    from core.accounts.plans.client import token_claims
    claims = token_claims(token)
    return {"token_metadata_revision": revision, "token_expires_at": claims.get("token_expires_at"),
            "token_expired": claims.get("token_expired")}


def save_session(account_id: int, access_token: str, *, session_info: dict | None = None,
                 expires_at: str | None = None, previous_email: str | None = None, conn=None) -> dict:
    """在原事务换代并补本版元数据；previous_email仅用于换绑后待刷新的过渡AT。"""
    token = str(access_token or '').strip()
    if session_info is not None and (not isinstance(session_info, dict)
            or str(session_info.get("accessToken") or '').strip() != token):
        raise ValueError("credential_session_token_mismatch")
    records.init()
    with _transaction(conn) as own:
        account = records.get_row(records.ACCOUNTS, int(account_id), conn=own, for_update=True)
        if account is None:
            return {}
        from core.accounts.plans.client import token_claims
        from core.storage.accounts.credential_identity import validate_identity
        validate_identity(account, token_claims(token), session_info, previous_email=previous_email)
        changes = {"access_token": token}
        if expires_at is not None:
            changes["expires_at"] = expires_at
        _patch(own, int(account_id), changes)
        saved = records.get_row(records.ACCOUNTS, int(account_id), conn=own)
        metadata = _metadata(token, int(saved["token_revision"]))
        if session_info is not None:
            metadata["chatgpt_session"] = json.dumps(session_info, ensure_ascii=False)
        metadata["updated_at"] = datetime.now(timezone.utc).isoformat()
        _patch(own, int(account_id), metadata)
        return records.get_row(records.ACCOUNTS, int(account_id), conn=own)


def sync_metadata(account_id: int, expected_token: str, *, conn=None) -> bool:
    """只同步仍持有指定 Token 的当前凭据，不把旧巡检结果换回账号。"""
    token = str(expected_token or '').strip()
    records.init()
    with _transaction(conn) as own:
        account = records.get_row(records.ACCOUNTS, int(account_id), conn=own)
        if account is None or str(account.get("access_token") or '').strip() != token:
            return False
        revision = int(account["token_revision"])
        from core.storage.accounts.credential_guard import raw_credential_row
        locked = raw_credential_row(own, int(account_id))
        if not locked or locked["token_revision"] != revision or str(locked.get("access_token") or '').strip() != token:
            return False
        _patch(own, int(account_id), _metadata(token, revision))
        return True


def current_reference(account_id: int, *, expected_token: str | None = None, conn=None) -> CredentialReference | None:
    """发起请求前记录目标凭据和数据库观察序号，不能用响应后的新 Token 代替。"""
    records.init()
    with _transaction(conn) as own:
        account = records.get_row(records.ACCOUNTS, int(account_id), conn=own)
        if account is None:
            return None
        token = str(account.get("access_token") or '').strip()
        if expected_token is not None and str(expected_token or '').strip() != token:
            return None
        with own.cursor() as cur:
            cur.execute(f"SELECT nextval('{pg.qualified('account_token_observation_seq')}') AS observation_id")
            row = cur.fetchone()
            sequence = row.get("observation_id") if isinstance(row, dict) else row[0]
        return CredentialReference(int(account_id), int(account["token_revision"]), int(sequence), token)


def record_verification(reference: CredentialReference | None, *, outcome: str, http_status: int | None = None,
                        cause_code: str | None = None, source: str = '', conn=None) -> bool:
    """只提交本版和更新观察的明确结论；网络不确定结果保留既有结论。"""
    if outcome not in {"verified", "rejected", "inconclusive"}:
        raise ValueError("credential_verification_outcome_invalid")
    if reference is None:
        return False
    cause = str(cause_code or '')
    if not re.fullmatch(r'[A-Za-z0-9_.:-]{0,120}', cause):
        cause = "verification_rejected" if outcome == "rejected" else ''
    safe_source = str(source or '')
    if not re.fullmatch(r'[A-Za-z0-9_.:-]{0,80}', safe_source):
        safe_source = "account_operation"
    status = http_status if type(http_status) is int and 100 <= http_status <= 599 else None
    with _transaction(conn) as own:
        account = records.get_row(records.ACCOUNTS, reference.account_id, conn=own, for_update=True)
        if (account is None or int(account["token_revision"]) != reference.revision
                or str(account.get("access_token") or '').strip() != reference.expected_token
                or int(account.get("token_last_observation_id") or 0) > reference.observation_id):
            return False
        if int(account.get("token_last_observation_id") or 0) == reference.observation_id:
            return outcome == "inconclusive" or (
                account.get("token_verification_observation_id") == reference.observation_id
                and account.get("token_verification_state") == outcome
                and account.get("token_verification_http_status") == status
                and str(account.get("token_verification_cause_code") or '') == cause
                and str(account.get("token_verification_source") or '') == safe_source
            )
        if outcome == "inconclusive":
            _patch(own, reference.account_id, {"token_last_observation_id": reference.observation_id})
            return True
        if not reference.expected_token:
            return False
        _patch(own, reference.account_id, {
            "token_last_observation_id": reference.observation_id,
            "token_verification_revision": reference.revision, "token_verification_state": outcome,
            "token_verification_observation_id": reference.observation_id,
            "token_verification_checked_at": datetime.now(timezone.utc).isoformat(),
            "token_verification_http_status": status, "token_verification_cause_code": cause,
            "token_verification_source": safe_source,
        })
        return True
