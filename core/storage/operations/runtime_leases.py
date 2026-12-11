"""账号租约的领取、续期与释放。"""
from __future__ import annotations

import uuid
from typing import Any
from core.storage import records as record_store
from core.bulk_operations import execution as bulk_execution
from core.operations.runtime import OperationAccountDeactivated
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema


def heartbeat_run(run_id: int, lease_token: str = "", *, ttl_seconds: int = 600) -> bool:
    _schema.init_operation_schema()
    ttl = max(60, min(24 * 60 * 60, int(ttl_seconds or 600)))
    with _common._connect() as conn, conn.cursor() as cur, bulk_execution.fact_update(conn, int(run_id), emit=False):
        token = str(lease_token or "").strip()
        if token:
            cur.execute(
                f"""
                UPDATE {_common._table('operation_runs')} AS run
                SET heartbeat_at=now()
                WHERE run.id=%s AND run.status IN ('running','cancelling','settling')
                  AND EXISTS (
                      SELECT 1 FROM {_common._table('account_operation_leases')} lease
                      WHERE lease.run_id=run.id AND lease.lease_token=%s
                        AND lease.expires_at > now()
                  )
                """,
                (int(run_id), token),
            )
            changed = cur.rowcount > 0
            if changed:
                cur.execute(
                    f"""
                    UPDATE {_common._table('account_operation_leases')}
                    SET heartbeat_at=now(), expires_at=now() + (%s * interval '1 second')
                    WHERE run_id=%s AND lease_token=%s AND expires_at > now()
                    """,
                    (ttl, int(run_id), token),
                )
                changed = cur.rowcount > 0
            return changed
        cur.execute(
            f"""
            UPDATE {_common._table('operation_runs')}
            SET heartbeat_at=now()
            WHERE id=%s AND account_id IS NULL
              AND status IN ('running','cancelling','settling')
            """,
            (int(run_id),),
        )
        return cur.rowcount > 0


def _acquire_account_lease(
    *, account_id: int, run_id: int, resource_family: str = "openai_interactive",
    ttl_seconds: int = 600,
) -> str | None:
    _schema.init_operation_schema()
    lease_token = uuid.uuid4().hex
    with _common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT status, account_id, resource_family, data
            FROM {_common._table('operation_runs')}
            WHERE id=%s
            FOR UPDATE
            """,
            (int(run_id),),
        )
        run = cur.fetchone()
        if not run or str(run.get("status") or "") not in {"running", "cancelling", "settling"}:
            return None
        if int(run.get("account_id") or 0) != int(account_id):
            return None
        family = str(run.get("resource_family") or "openai_interactive")
        data = _common._decode(run.get("data")) or {}
        completion_lease = (
            family == "registration_completion" and resource_family == "openai_interactive"
            and data.get("registration_completion") is True and data.get("steps") == ["password"]
        )
        if family != str(resource_family) and not completion_lease:
            return None
        account = (
            _common._settlement_account(cur, int(account_id), for_update=True)
            if _common.current_settlement_domain() is not None
            else record_store.get_row(
                record_store.ACCOUNTS, int(account_id), conn=conn, for_update=True,
            )
        )
        if _common._account_is_deactivated(account):
            raise OperationAccountDeactivated("账号已确认停用，禁止申请任务 lease")
        cur.execute(
            f"""DELETE FROM {_common._table('account_operation_leases')} lease WHERE expires_at < now()
                AND NOT EXISTS (SELECT 1 FROM {_common._permit_table()} p
                    WHERE p.run_id=lease.run_id AND p.released_at IS NULL)""",
        )
        cur.execute(
            f"""
            INSERT INTO {_common._table('account_operation_leases')} (
                account_id, resource_family, run_id, lease_token, expires_at
            ) VALUES (%s, %s, %s, %s, now() + (%s * interval '1 second'))
            ON CONFLICT (account_id, resource_family) DO NOTHING
            RETURNING lease_token
            """,
            (int(account_id), str(resource_family), int(run_id), lease_token, max(60, int(ttl_seconds))),
        )
        row = cur.fetchone()
        return str(row["lease_token"]) if row else None


def release_account_lease(run_id: int, lease_token: str = "") -> bool:
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        if lease_token:
            cur.execute(
                f"DELETE FROM {_common._table('account_operation_leases')} WHERE run_id=%s AND lease_token=%s",
                (int(run_id), str(lease_token)),
            )
        else:
            cur.execute(
                f"DELETE FROM {_common._table('account_operation_leases')} WHERE run_id=%s",
                (int(run_id),),
            )
        return cur.rowcount > 0


def acquire_account_lease(account_id: int, run_id: int, **kwargs: Any) -> str | None:
    return _acquire_account_lease(account_id=account_id, run_id=run_id, **kwargs)
