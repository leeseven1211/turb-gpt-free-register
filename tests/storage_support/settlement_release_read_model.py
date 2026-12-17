"""许可清理读模型的隔离事实、历史票据和调用线程 SQL 计量。"""
import json
from contextlib import contextmanager
from threading import get_ident
from unittest.mock import patch
from uuid import uuid4

from psycopg import Cursor
from sqlalchemy import func, insert, select, update

from core.operations.settlement_contracts import seal_intent
from core.storage.operations import settlements, store
from core.storage.operations.settlement_identity import _digest
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_runtime_entities import OperationResource as Resource
from core.storage.orm.settlement_entities import (
    SettlementCleanup as Cleanup, SettlementDisposition as Disposition,
    SettlementResourceConfirmation as Confirmation,
)
from tests.storage_support.isolation import require_isolated
from tests.storage_support.operations_recovery_facts import claim_dead


def receipt(domain):
    require_isolated()
    ticket = claim_dead(domain)
    intent = seal_intent(kind="terminal", origin={**ticket, "lease_requirement": "not_acquired"},
                         payload={"status": "success", "log_file": "release-read-model.log"})
    settlements.submit_intent(intent, domain=domain)
    # 读模型边界仍需真实 blocking 作业，兼容历史内置通知的已保存值。
    with store._connect() as conn:
        entities.change(conn, update(Cleanup).where(Cleanup.permit_id == ticket["permit_id"],
            Cleanup.action_kind == "dependency_ready").values(blocks_permit=True))
    cleanup_state(ticket, "done")
    return ticket


def cleanup_state(ticket, state, *, blocking_only=True):
    require_isolated()
    with store._connect() as conn:
        statement = update(Cleanup).where(Cleanup.permit_id == ticket["permit_id"])
        if blocking_only:
            statement = statement.where(Cleanup.blocks_permit)
        entities.change(conn, statement.values(state=state))


def resource(ticket, *, kind="proxy_lease", provider="synthetic", state="active", confirmed=False):
    require_isolated()
    row = store.register_resource(ticket["run_id"], resource_type=kind, provider=provider,
                                  external_id=uuid4().hex, detail={"execution_id": ticket["execution_id"]})
    with store._connect() as conn:
        entities.change(conn, update(Resource).where(Resource.id == row["id"]).values(
            state=state, released_at=func.now() if confirmed else None,
        ))
    return row["id"]


def metadata(ticket, domain, *, patch_ticket=None, as_string=False, absent=False):
    require_isolated()
    payload = {} if absent else {"settlement_ticket": {**ticket, **(patch_ticket or {})}}
    with store._connect() as conn:
        entities.change(conn, update(Permit).where(Permit.permit_id == ticket["permit_id"])
                        .values(metadata_payload=json.dumps(payload) if as_string else payload),
                        permit_schema=domain.permit_schema)


def disposition(domain, *, pending=False, bad_digest=False):
    require_isolated()
    ticket = claim_dead(domain)
    result = {"original_intent_committed": False,
              "resource_disposition": "cleanup_pending" if pending else "no_blocking_resources"}
    with store._connect() as conn:
        row = entities.first(conn, insert(Disposition).values(
            **{key: ticket[key] for key in ("domain_id", "run_id", "run_uuid", "execution_id", "permit_id", "ticket_id")},
            disposition_kind="orphan_recovery", original_intent_committed=False, result=result,
            result_digest="invalid" if bad_digest else _digest(result),
        ).returning(Disposition.id))
    return ticket, row["id"]


def confirmation(ticket, disposition_id, *, bad_digest=False):
    require_isolated()
    with store._connect() as conn:
        entities.change(conn, insert(Confirmation).values(
            disposition_id=disposition_id, **{key: ticket[key] for key in (
                "domain_id", "run_uuid", "execution_id", "permit_id", "ticket_id")},
            confirmation_uuid=uuid4().hex, resources=[], resources_digest="invalid" if bad_digest else _digest([]),
        ))


@contextmanager
def statements():
    require_isolated()
    owner, original = get_ident(), Cursor.execute
    result = {"count": 0}

    def observed(cursor, query, params=None, **kwargs):
        if get_ident() == owner:
            result["count"] += 1
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", observed):
        yield result
