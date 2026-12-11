"""批量账号选择的持久化、分页及兼容入口。"""
from __future__ import annotations

import logging
import time as time

from core.bulk_operations.preflight_policy import PLAN_CHECK_POLICY as PLAN_CHECK_POLICY, effective_settings as effective_settings
from core.operations.presentation import public_result_status as public_result_status
from core.storage import records as records
from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import (
    BulkError, connect, digest, dumps, positive_ids, public_selection, receipt, request_guard, require_row, table, validate_key,
    guard as guard,
    plan_query_outcome_sql as plan_query_outcome_sql,
    public_reason_target_ids as public_reason_target_ids,
    source_summary_sql as source_summary_sql,
    target_status_sql as target_status_sql,
)
from core.storage.operations.bulk_selection_freeze import (
    _BASELINE as _BASELINE,
    _DISPLAY as _DISPLAY,
    _MATCH as _MATCH,
    _account_select as _account_select,
    _observe_freeze as _observe_freeze,
    freeze_selection as freeze_selection,
)
from core.storage.operations.bulk_selection_sources import (
    _RESULT_FILTERS as _RESULT_FILTERS,
    _source_target_filter as _source_target_filter,
    result_predicate as result_predicate,
    validate_member_scope as validate_member_scope,
)


logger = logging.getLogger(__name__)

_KIND = {
    "query": "account_query",
    "ids": "explicit_ids",
    "account_query": "account_query",
    "explicit_ids": "explicit_ids",
    "batch_targets": "batch_targets",
}


def create_selection(
    *,
    request_key: str,
    source: dict,
    operation_key: str,
    config_revision: str,
    operation_version: int = 1,
    parameters: dict | None = None,
    config_snapshot: dict | None = None,
    query_spec: dict | None = None,
    ttl_seconds: int = 1800,
) -> dict:
    bulk_schema.init()
    validate_key(request_key)
    kind = _KIND.get(source.get("kind"))
    if not kind:
        raise BulkError("invalid_selection_source", "不支持的账号选择来源", 422)
    source = dict(source)
    if kind == "explicit_ids":
        source["ids"] = positive_ids(source.get("ids", source.get("account_ids", [])))
    parameters = parameters or {}
    payload = dict(
        source=source,
        operation_key=operation_key,
        operation_version=operation_version,
        parameters=parameters,
        config_revision=str(config_revision),
        query_spec=query_spec or {},
    )
    hashed = digest(payload)
    with connect() as conn, conn.cursor() as cur:
        request_guard(cur, "selection", request_key)
        cur.execute(f"SELECT * FROM {table('operation_selections')} WHERE request_key=%s", (request_key,))
        previous = receipt(cur.fetchone(), hashed)
        if previous:
            return public_selection(previous)
        cur.execute(
            f"""INSERT INTO {table("operation_selections")}
            (selection_kind,request_key,request_hash,query_version,query_spec,action_key,action_version,
             parameters,parameters_hash,config_revision,config_snapshot,status,expires_at,basis_batch_id)
            VALUES (%s,%s,%s,1,%s::jsonb,%s,%s,%s::jsonb,%s,%s,%s::jsonb,'preparing',
                    now()+(%s * interval '1 second'),%s) RETURNING *""",
            (
                kind,
                request_key,
                hashed,
                dumps({"source": source, "query": query_spec or source.get("query", {})}),
                operation_key,
                operation_version,
                dumps(parameters),
                digest(parameters),
                str(config_revision),
                dumps(config_snapshot or {}),
                max(60, int(ttl_seconds)),
                source.get("batch_id") if kind == "batch_targets" else None,
            ),
        )
        return public_selection(dict(cur.fetchone(), reused=False))


def get_selection(selection_id: int, *, limit: int = 50, after_ordinal: int = 0) -> dict:
    bulk_schema.require_readable()
    with connect() as conn, conn.cursor() as cur:
        row = require_row(cur, f"SELECT * FROM {table('operation_selections')} WHERE id=%s", (selection_id,))
        page_size = max(1, min(100, int(limit)))
        cur.execute(
            f"""SELECT id,target_kind,target_id,ordinal,display_snapshot,match_evidence,baseline
          FROM {table("operation_selection_targets")} WHERE selection_id=%s AND ordinal>%s
          ORDER BY ordinal LIMIT %s""",
            (selection_id, after_ordinal, page_size + 1),
        )
        items = [dict(x) for x in cur.fetchall()]
        result = public_selection(row)
        result.update(
            targets=items[:page_size],
            items=items[:page_size],
            sample=items[:page_size],
            page={
                "has_more": len(items) > page_size,
                "next_cursor": items[page_size - 1]["ordinal"] if len(items) > page_size else None,
            },
        )
        return result


def find_selection_request(request_key: str) -> dict | None:
    """服务层先恢复已受理意图，重发不依赖此刻生效配置。"""
    bulk_schema.require_readable()
    with connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {table('operation_selections')} WHERE request_key=%s", (request_key,))
        row = cur.fetchone()
        return public_selection(dict(row)) if row else None


def fail_selection(
    selection_id: int, *, error_code: str, owner_id: str | None = None, fence: int | None = None
) -> bool:
    bulk_schema.init()
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""UPDATE {table("operation_selections")} SET status='failed',error_code=%s,
          owner_id=NULL,lease_until=NULL,updated_at=now() WHERE id=%s AND status='preparing'
          AND (%s::text IS NULL OR (owner_id=%s AND fence=%s))""",
            (error_code, selection_id, owner_id, owner_id, fence),
        )
        return bool(cur.rowcount)
