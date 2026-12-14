"""同事务读取和更新 Codex OAuth 刷新结算标记。"""
from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from psycopg.rows import dict_row

from core.operations.settlement_contracts import OperationSettlementConflict
from core.storage import postgres, records
from core.storage.operations import runtime


def read_settlement_marker(conn, filename: str, *, for_update: bool = False) -> dict | None:
    """从已初始化的凭证表读取原记录及版本。"""
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT *, xmin::text AS __record_version FROM {postgres.qualified('codex_credentials')} "
            "WHERE filename=%s" + (" FOR UPDATE" if for_update else ""),
            (filename,),
        )
        return records.merge_row(records.CODEX_CREDENTIALS, cur.fetchone())


def patch_settlement_marker(conn, row: Mapping[str, Any], changes: Mapping[str, Any]) -> bool:
    """按凭证行、文件名及记录版本条件更新原标记。"""
    with conn.cursor() as cur:
        updated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        cur.execute(
            f"UPDATE {postgres.qualified('codex_credentials')} "
            "SET data=data || %s::jsonb, updated_at=%s "
            "WHERE id=%s AND filename=%s AND xmin::text=%s",
            (json.dumps(dict(changes)), updated_at, int(row["id"]),
             str(row["filename"]), str(row["__record_version"])),
        )
        return cur.rowcount == 1


class MarkerGenerationChanged(RuntimeError):
    """原凭证或待结算标记已变化；业务层保留历史错误契约。"""


def capture_settlement_marker(
    filename: str, run_id: int, updated: Mapping[str, Any], *,
    execution_id: str, lease_token: str, marker_version: str, pending_marker: str,
) -> dict:
    """在原会话内验证 Run 围栏、锁定凭证并绑定结算版本，不执行初始化。"""
    with postgres.connect(row_factory=dict_row) as connection:
        with connection.cursor() as cursor:
            runtime.fence_execution(cursor, run_id, execution_id=execution_id, lease_token=lease_token)
        row = read_settlement_marker(connection, filename, for_update=True)
        content = (row or {}).get("content") or {}
        if not row or row.get("oauth_refresh_error") != pending_marker or any(
            str(content.get(name) or "") != str(updated.get(name) or "")
            for name in ("access_token", "refresh_token")
        ):
            raise MarkerGenerationChanged("refresh marker credential generation changed")
        if not patch_settlement_marker(connection, row, {
            "oauth_refresh_settlement_run_id": int(run_id),
            "oauth_refresh_settlement_version": marker_version,
            "oauth_refresh_settlement_state": "pending",
        }):
            raise MarkerGenerationChanged("refresh marker generation changed")
        stamped = read_settlement_marker(connection, filename)
        return {
            "filename": filename, "credential_id": int(row["id"]), "run_id": int(run_id),
            "marker_version": marker_version,
            "expected_record_version": str(stamped["__record_version"]),
            "expected_mtime": str(stamped.get("mtime") or ""),
        }


def apply_settlement_marker(
    payload: Mapping[str, Any], *, pending_marker: str, deadline: float | None = None,
) -> bool | dict:
    """同事务按原凭证代际和行版本清除标记，保留 captured domain 与截止时间。"""
    with postgres.connect(row_factory=dict_row, deadline=deadline) as connection:
        row = read_settlement_marker(connection, str(payload["filename"]), for_update=True)
        if not row:
            return {"state": "superseded", "original_resource_disposition": "superseded"}
        if (
            int(row["id"]) != int(payload["credential_id"])
            or int(row.get("oauth_refresh_settlement_run_id") or 0) != int(payload["run_id"])
            or str(row.get("oauth_refresh_settlement_version") or "") != str(payload["marker_version"])
        ):
            return {"state": "superseded", "original_resource_disposition": "superseded"}
        if row.get("oauth_refresh_settlement_state") == "cleared" and row.get("oauth_refresh_error") is None:
            return True
        if (
            str(row["__record_version"]) != str(payload["expected_record_version"])
            or str(row.get("mtime") or "") != str(payload["expected_mtime"])
            or row.get("oauth_refresh_error") != pending_marker
        ):
            raise OperationSettlementConflict("Codex original marker projection changed")
        return patch_settlement_marker(connection, row, {
            "oauth_refresh_error": None, "oauth_refresh_settlement_state": "cleared",
        })
