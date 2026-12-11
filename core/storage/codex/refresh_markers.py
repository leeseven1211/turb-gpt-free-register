"""同事务读取和更新 Codex OAuth 刷新结算标记。"""
from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from core.storage import postgres, records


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
