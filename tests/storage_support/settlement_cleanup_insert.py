"""清理义务组批量写入的离线观测与隔离数据库独立断言。"""
from contextlib import nullcontext
from threading import get_ident
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import psycopg

from core.storage import postgres
from core.storage.orm import runtime_access as entities
from core.storage.orm.settlement_entities import SettlementCleanup as Cleanup, SettlementReceipt as Receipt
from core.storage.operations import common, settlement_receipts as receipts
from tests.storage_support.isolation import require_isolated


def observe_group(receipt, obligations):
    statements = []
    with patch.object(entities, "change", side_effect=lambda _, query: statements.append(query)):
        result = receipts._insert_cleanup(SimpleNamespace(connection=None), receipt, obligations)
    kinds = []
    identities = []
    for statement in statements:
        parameters = statement.compile(dialect=psycopg.dialect()).params
        suffixes = [""] if "action_kind" in parameters else [
            key[len("action_kind"):] for key in parameters if key.startswith("action_kind_m")]
        kinds.extend(parameters["action_kind" + suffix] for suffix in suffixes)
        identities.extend(parameters["resource_identity" + suffix] for suffix in suffixes)
    return {"inserts": len(statements), "kinds": kinds, "identities": identities, "result": result}


def remove_generated_log(ticket, domain):
    require_isolated()
    with common.settlement_scope(domain), postgres.connect() as connection:
        entities.change(connection, delete(Cleanup).where(
            Cleanup.permit_id == ticket["permit_id"], Cleanup.action_kind == "run_log"))


def write_groups(ticket, domain, groups, *, captures=None, expect_failure=False):
    require_isolated()
    changes = 0
    thread = get_ident()
    actual = entities.change
    error = None
    identities = [item[1] for obligations, _ in groups for item in obligations]

    def changed(connection, statement, **kwargs):
        nonlocal changes
        if get_ident() == thread and getattr(getattr(statement, "table", None), "name", None) == Cleanup.__tablename__:
            changes += 1
        return actual(connection, statement, **kwargs)

    capture = patch.object(receipts, "capture_team_log", side_effect=captures) if captures is not None else nullcontext()
    try:
        with common.settlement_scope(domain), postgres.connect() as connection, connection.cursor() as cursor:
            receipt = entities.first(connection, select(*entities.columns(Receipt)).where(
                Receipt.permit_id == ticket["permit_id"]))
            with capture as captured, patch.object(entities, "change", changed):
                for obligations, task_type in groups:
                    receipts._insert_cleanup(cursor, receipt, obligations, builtin_task_type=task_type)
                capture_count = captured.call_count if captures is not None else None
    except Exception as exc:
        if not expect_failure:
            raise
        error = getattr(exc, "sqlstate", None) or getattr(getattr(exc, "orig", None), "sqlstate", None) or type(exc).__name__
        capture_count = None
    with common.settlement_scope(domain), postgres.connect() as connection:
        rows = entities.rows(connection, select(Cleanup.action_kind, Cleanup.resource_identity,
            Cleanup.payload, Cleanup.blocks_permit, Cleanup.disposition).where(
            Cleanup.permit_id == ticket["permit_id"], Cleanup.resource_identity.in_(identities)).order_by(Cleanup.id))
    return {"inserts": changes, "rows": rows, "error": error, "captures": capture_count}
