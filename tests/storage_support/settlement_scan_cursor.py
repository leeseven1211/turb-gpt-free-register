"""清理扫描游标的隔离建数、真实竞争和独立数据库断言。"""
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import func, insert, select, update

from core.operations import run_log
from core.storage import postgres
from core.storage.orm import runtime_access as entities
from core.storage.orm.settlement_entities import SettlementCleanup as Cleanup, SettlementHandoff as Handoff
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt
from core.storage.operations import common, permits, settlement_cleanup_queue as queue
from tests.storage_support.isolation import require_isolated


def reset_cursor(domain):
    require_isolated()
    with queue._CLEANUP_SCAN_LOCK:
        queue._CLEANUP_SCAN_CURSORS.pop(str(domain.domain_id), None)


def cursor(domain):
    with queue._CLEANUP_SCAN_LOCK:
        return queue._CLEANUP_SCAN_CURSORS.get(str(domain.domain_id), 0)


def set_cursor(domain, identifier):
    require_isolated()
    with queue._CLEANUP_SCAN_LOCK:
        queue._CLEANUP_SCAN_CURSORS[str(domain.domain_id)] = identifier


def claim_once(domain):
    """固定原认领入口，用于确认注入异常前后的游标及真实回滚。"""
    require_isolated()
    return queue._claim_cleanup(domain=domain, deadline=monotonic() + 3)


def _handoff(receipt):
    return {"receipt_id": receipt["id"], **{key: receipt[key] for key in (
        "domain_id", "run_uuid", "execution_id", "permit_id", "ticket_id")},
        "owner": {}, "callback_exited": True, "actors_stopped": True, "handoff_uuid": uuid4().hex}


@contextmanager
def jobs(domain, count, *, unready=()):
    """每项有独立真实回执、清理行和日志文件，未移交项保留本进程活跃owner。"""
    require_isolated()
    with TemporaryDirectory(prefix="turb-cleanup-cursor-") as directory, patch.object(run_log, "_LOG_ROOT", Path(directory)):
        receipts, cleanups = [], []
        for position in range(count):
            identity = uuid4().hex
            origin = {"domain_id": domain.domain_id, "run_uuid": identity, "permit_id": identity,
                      "execution_id": identity, "ticket_id": identity, "owner": permits.current_owner()}
            receipts.append({"receipt_uuid": identity, "domain_id": domain.domain_id, "run_id": position + 1,
                "run_uuid": identity, "task_id": position + 1, "execution_id": identity, "permit_id": identity,
                "ticket_id": identity, "transition_id": identity, "transition_kind": "terminal",
                "request_digest": identity, "request_version": 1, "actual_result": {"status": "success"},
                "actual_digest": identity, "actual_version": 1, "transition_event_uuid": identity,
                "origin": origin, "lease_disposition": "not_acquired", "task_projection_applied": True})
        with common.settlement_scope(domain), postgres.connect() as connection:
            stored = entities.rows(connection, insert(Receipt).values(receipts).returning(*entities.columns(Receipt)))
            for receipt in stored:
                cleanups.append({"receipt_id": receipt["id"], **{key: receipt[key] for key in (
                    "domain_id", "run_id", "run_uuid", "execution_id", "permit_id")},
                    "action_kind": "run_log", "resource_identity": receipt["transition_event_uuid"],
                    "payload": {"log_file": str(Path(directory) / f"{receipt['run_uuid']}.jsonl"),
                        "level": "INFO", "message": "合成清理游标验收", "event_type": "run.success",
                        "event_uuid": receipt["transition_event_uuid"]}, "blocks_permit": False})
            rows = entities.rows(connection, insert(Cleanup).values(cleanups).returning(*entities.columns(Cleanup)))
            handoffs = [_handoff(receipt) for position, receipt in enumerate(stored) if position not in unready]
            if handoffs:
                entities.change(connection, insert(Handoff).values(handoffs))
        yield sorted(rows, key=lambda row: row["id"])


def handoff(domain, row):
    require_isolated()
    with common.settlement_scope(domain), postgres.connect() as connection:
        receipt = entities.first(connection, select(*entities.columns(Receipt)).where(Receipt.id == row["receipt_id"]))
        entities.change(connection, insert(Handoff).values(_handoff(receipt)))


def facts(domain):
    require_isolated()
    with common.settlement_scope(domain), postgres.connect() as connection:
        return entities.rows(connection, select(Cleanup.id, Cleanup.state, Cleanup.attempts,
            Cleanup.claim_token, Cleanup.completed_at).order_by(Cleanup.id))


@contextmanager
def observe_queries():
    counts = {"read": 0, "write": 0}
    originals = {name: getattr(entities, name) for name in ("rows", "first")}

    def observed(name):
        def invoke(connection, statement, **kwargs):
            counts["write" if getattr(statement, "is_update", False) else "read"] += 1
            return originals[name](connection, statement, **kwargs)
        return invoke

    with patch.object(entities, "rows", observed("rows")), patch.object(entities, "first", observed("first")):
        yield counts


@contextmanager
def competing_claim(domain, row):
    """候选快照已读后，另一真实连接抢先CAS原首项。"""
    require_isolated()
    original, competed = entities.first, []

    def observed(connection, statement, **kwargs):
        if not competed and getattr(statement, "is_update", False):
            competed.append(True)
            with common.settlement_scope(domain), postgres.connect() as other:
                entities.change(other, update(Cleanup).where(Cleanup.id == row["id"], Cleanup.state == "pending").values(
                    state="claimed", claim_token="competing", claim_until=func.now() + timedelta(seconds=30),
                    attempts=Cleanup.attempts + 1))
        return original(connection, statement, **kwargs)

    with patch.object(entities, "first", observed):
        yield competed


@contextmanager
def failed_claim_commit():
    """认领行已返回后在原连接上下文内失败，真实事务必须回滚。"""
    require_isolated()
    original, calls = common._connect, []

    @contextmanager
    def connection():
        calls.append(True)
        number = len(calls)
        with original() as current:
            yield current
            if number == 2:
                raise RuntimeError("模拟认领提交前断开")

    with patch.object(common, "_connect", connection):
        yield
