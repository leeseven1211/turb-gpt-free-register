"""批量账号选择的持久化、分页及兼容入口。"""

from __future__ import annotations

from sqlalchemy import select, update, insert, func, and_, or_, Text, literal
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationSelection as Selection,
    OperationSelectionTarget as Member,
)

import logging
import time as time

from core.bulk_operations.preflight_policy import (
    PLAN_CHECK_POLICY as PLAN_CHECK_POLICY,
    effective_settings as effective_settings,
)
from core.operations.presentation import public_result_status as public_result_status
from core.storage import records as records
from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import (
    BulkError,
    connect,
    digest,
    positive_ids,
    public_selection,
    receipt,
    request_guard,
    validate_key,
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
        orm_result = orm.execute(cur, orm.all_columns(Selection).where(Selection.request_key == request_key))
        previous = receipt(orm_result.fetchone(), hashed)
        if previous:
            return public_selection(previous)
        orm_result = orm.execute(
            cur,
            insert(Selection)
            .values(
                selection_kind=kind,
                request_key=request_key,
                request_hash=hashed,
                query_version=1,
                query_spec=orm.payload({"source": source, "query": query_spec or source.get("query", {})}),
                action_key=operation_key,
                action_version=operation_version,
                parameters=orm.payload(parameters),
                parameters_hash=digest(parameters),
                config_revision=str(config_revision),
                config_snapshot=orm.payload(config_snapshot or {}),
                status="preparing",
                expires_at=func.now() + func.make_interval(0, 0, 0, 0, 0, 0, max(60, int(ttl_seconds))),
                basis_batch_id=source.get("batch_id") if kind == "batch_targets" else None,
            )
            .returning(*orm.columns(Selection)),
        )
        return public_selection(dict(orm_result.fetchone(), reused=False))


def get_selection(selection_id: int, *, limit: int = 50, after_ordinal: int = 0) -> dict:
    bulk_schema.require_readable()
    with connect() as conn, conn.cursor() as cur:
        row = orm.required(cur, orm.all_columns(Selection).where(Selection.id == selection_id))
        page_size = max(1, min(100, int(limit)))
        orm_result = orm.execute(
            cur,
            select(
                Member.id,
                Member.target_kind,
                Member.target_id,
                Member.ordinal,
                Member.display_snapshot,
                Member.match_evidence,
                Member.baseline,
            )
            .where(Member.selection_id == selection_id, Member.ordinal > after_ordinal)
            .order_by(Member.ordinal)
            .limit(page_size + 1),
        )
        items = [dict(x) for x in orm_result.fetchall()]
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
        orm_result = orm.execute(cur, orm.all_columns(Selection).where(Selection.request_key == request_key))
        row = orm_result.fetchone()
        return public_selection(dict(row)) if row else None


def fail_selection(
    selection_id: int, *, error_code: str, owner_id: str | None = None, fence: int | None = None
) -> bool:
    bulk_schema.init()
    with connect() as conn, conn.cursor() as cur:
        orm_result = orm.execute(
            cur,
            update(Selection)
            .values(
                status="failed", error_code=error_code, owner_id=None, lease_until=None, updated_at=func.now()
            )
            .where(
                Selection.id == selection_id,
                Selection.status == "preparing",
                or_(
                    literal(owner_id, Text).is_(None),
                    and_(Selection.owner_id == owner_id, Selection.fence == fence),
                ),
            ),
        )
        return bool(orm_result.rowcount)
