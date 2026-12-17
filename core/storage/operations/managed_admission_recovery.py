"""原准入事务结束后精确确认整组结果，绝不推断仍存活事务已回滚。"""
from collections.abc import Mapping
from sqlalchemy import select
from core.operations.managed_admission_contracts import GROUP_LIMIT
from core.storage.operations import common, permits
from core.storage.operations.settlement_identity import _digest, _thaw, _verify_domain_identity
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_entities import OperationRun as Run
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt


def _confirmed_transition(conn, ticket):
    receipt = entities.first(conn, select(Receipt.id, Receipt.transition_kind, Receipt.transition_subtype,
        Receipt.actual_result, Receipt.actual_digest, Receipt.request_version, Receipt.actual_version,
        Receipt.receipt_version).where(*(getattr(Receipt, key) == ticket[key] for key in
        ("domain_id", "permit_id", "execution_id", "run_uuid", "ticket_id", "run_id", "task_id"))))
    if receipt:
        actual = common._decode(receipt["actual_result"])
        return bool(receipt["transition_kind"] == "defer" and receipt["transition_subtype"] == "unstarted_rollback"
            and all(type(receipt[key]) is int and receipt[key] == 1
                    for key in ("request_version", "actual_version", "receipt_version"))
            and isinstance(actual, dict) and _digest(actual) == receipt["actual_digest"]
            and actual.get("status") == "queued" and actual.get("execution_id") is None
            and actual.get("defer_subtype") == "unstarted_rollback"
            and all(type(actual.get(key)) is int and actual[key] == ticket[field]
                    for key, field in (("id", "run_id"), ("task_id", "task_id")))
            and type(actual.get("run_uuid")) is str and actual["run_uuid"] == ticket["run_uuid"])
    return False


def _read(conn, generated, domain):
    ids = [row["permit_id"] for row in generated]
    rows = entities.rows(conn, select(Permit.permit_id, Permit.execution_id, Permit.execution_key,
        Permit.metadata_payload.label("metadata"), Permit.run_id, Permit.released_at)
        .where(entities.any_values(Permit.permit_id, ids)), permit_schema=domain.permit_schema)
    found = {row["permit_id"]: row for row in rows}
    if not found:
        return {"state": "aborted"}
    if len(found) != len(generated):
        return {"state": "pending", "reason": "identity_conflict"}
    runs = entities.rows(conn, select(Run.id, Run.run_uuid, Run.task_id, Run.execution_id)
        .where(entities.any_values(Run.id, [row["claimed_run"]["id"] for row in generated])))
    runs = {row["id"]: row for row in runs}
    compensated = []
    for expected in generated:
        ticket = _thaw(expected["settlement_ticket"])
        permit, run = found[expected["permit_id"]], runs.get(ticket["run_id"])
        actual_ticket = (common._decode(permit["metadata"]) or {}).get("settlement_ticket")
        if (_digest(actual_ticket) != _digest(ticket) or permit["execution_id"] != ticket["execution_id"]
                or permit["execution_key"] != ticket["execution_key"] or permit["run_id"] != ticket["run_id"]
                or not run or run["run_uuid"] != ticket["run_uuid"] or run["task_id"] != ticket["task_id"]):
            return {"state": "pending", "reason": "identity_conflict"}
        transitioned = _confirmed_transition(conn, ticket) if permit["released_at"] or run["execution_id"] != ticket["execution_id"] else False
        if (run["execution_id"] != ticket["execution_id"] or permit["released_at"]) and not transitioned:
            return {"state": "pending", "reason": "identity_conflict"}
        if transitioned and permit["released_at"]:
            compensated.append(permit["permit_id"])
    return {"state": "committed", "compensated_permit_ids": tuple(compensated)}


def _resolve(results, *, deadline, domain=None):
    if (not isinstance(results, (list, tuple)) or not 1 <= len(results) <= GROUP_LIMIT
            or any(not isinstance(row, Mapping) for row in results)):
        return {"state": "pending", "reason": "invalid_results"}
    generated = [row for row in results if row.get("permit_id")]
    if (any(not isinstance(row.get("settlement_ticket"), Mapping)
            or not row["settlement_ticket"].get("execution_key") for row in generated)
            or len({row["permit_id"] for row in generated}) != len(generated)
            or len({row["settlement_ticket"]["execution_key"] for row in generated}) != len(generated)):
        return {"state": "pending", "reason": "invalid_results"}
    domain = domain or (generated[0]["settlement_domain"] if generated else permits._settlement_domain())
    try:
        _verify_domain_identity(domain)
        if any(row.get("settlement_domain") != domain for row in generated):
            return {"state": "pending", "reason": "identity_conflict"}
        with common.settlement_scope(domain, deadline=deadline):
            with permits.postgres.connect(domain.database_url, deadline=deadline) as conn:
                # 原批次写入前持同一把事务锁，重获即证明原事务已提交或回滚。
                permits.admission_lock(conn, schema=domain.permit_schema)
                return _read(conn, generated, domain) if generated else {"state": "aborted"}
    except Exception:
        return {"state": "pending", "reason": "store_unavailable"}
