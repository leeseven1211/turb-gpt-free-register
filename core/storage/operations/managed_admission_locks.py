"""有界受管准入的分层集合锁和锁后身份复验。"""
from dataclasses import dataclass
from sqlalchemy import func, select
from core.storage.operations import common
from core.storage.operations.managed_claim import _ClaimContext
from core.storage.operations.managed_admission_lock_chain import _lock_layers
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_bulk_models import (
    OperationBatchRound as Round,
    OperationRunLink as Link, OperationTargetRound as Target,
)
from core.storage.orm.operation_entities import OperationRun as Run


@dataclass(frozen=True)
class _LockedRun:
    context: _ClaimContext
    run: dict
    isolation: str


def _identity(row):
    return tuple(row.get(key) for key in ("run_uuid", "task_id", "account_id", "resource_family"))


def _unique(rows):
    result = {}
    for row in rows:
        key = int(row["id"])
        if key in result:
            raise ValueError("同一 Run 存在多个受管归属")
        result[key] = row
    return result


def _located(conn, run_ids):
    from core.storage.operations.bulk_common import OWNED
    rows = entities.rows(conn, select(*entities.columns(Run),
        func.current_setting("transaction_isolation").label("_isolation"),
        Link.target_round_id.label("_target_id"), Link.task_id.label("_link_task"),
        Link.run_id_snapshot.label("_run_snapshot"), Target.batch_id.label("_batch_id"),
        Target.round_id.label("_round_id"), Target.canonical_target_id.label("_canonical_id"))
        .outerjoin(Link, (Link.run_id == Run.id) & Link.relation.in_(OWNED))
        .outerjoin(Target, Target.id == Link.target_round_id)
        .where(entities.any_values(Run.id, run_ids)))
    return _unique(rows)


def _revalidated(conn, run_ids):
    from core.storage.operations import bulk_runtime
    return _unique(entities.rows(conn, select(
        Run.id, Run.run_uuid, Run.task_id, Run.account_id, Run.resource_family, Run.data,
        Link.target_round_id.label("_target_id"), Link.task_id.label("_link_task"),
        Link.run_id_snapshot.label("_run_snapshot"), Target.batch_id.label("_batch_id"),
        Target.round_id.label("_round_id"), Target.canonical_target_id.label("_canonical_id"),
        Round.control_action.label("_action"), bulk_runtime._earlier_chain_exists().label("_earlier"),
        (Run.next_attempt_at.is_(None) | (Run.next_attempt_at <= func.now())).label("_ready"))
        .join(Link, (Link.run_id == Run.id) & Link.relation.in_(bulk_runtime.OWNED))
        .join(Target, Target.id == Link.target_round_id).join(Round, Round.id == Target.round_id)
        .where(entities.any_values(Run.id, run_ids))))


def _prepare(conn, requests, results):
    """每层只锁单表，候选集合只减不补；已取得锁保留到外事务结束。"""
    located = _located(conn, [int(item["run_id"]) for item in requests])
    pending, seen = {}, {"target": set(), "task": set(), "account": set()}
    for index, request in enumerate(requests):
        row = located.get(int(request["run_id"]))
        if row is None or not row.get("_target_id"):
            results[index] = {"attempted": True, "blocked_by": ["not_claimable"]}
            continue
        target = (row.get("data") or {}).get("bulk_target_round_id")
        if (str(target) != str(row["_target_id"]) or row["_link_task"] != row["task_id"]
                or row["_run_snapshot"] != row["id"]):
            results[index] = {"attempted": True, "blocked_by": ["not_claimable"]}
            continue
        keys = {"target": row["_target_id"], "task": row["task_id"], "account": row["account_id"]}
        if any(value and value in seen[kind] for kind, value in keys.items()):
            results[index] = {"attempted": True, "blocked_by": ["account_busy"]}
            continue
        for kind, value in keys.items():
            if value:
                seen[kind].add(value)
        pending[index] = row

    def retain(field, found, *, fallback=False):
        for index, row in tuple(pending.items()):
            if row.get(field) and int(row[field]) not in found:
                results[index] = ({"attempted": False, "fallback": True, "blocked_by": []} if fallback
                                  else {"attempted": True, "blocked_by": ["not_claimable"]})
                del pending[index]

    controls, targets, accounts, tasks, runs = _lock_layers(conn, pending)
    retain("_batch_id", controls, fallback=True)
    retain("_target_id", targets)
    retain("account_id", accounts)
    retain("task_id", tasks)
    retain("id", runs)
    verified = _revalidated(conn, [row["id"] for row in pending.values()]) if pending else {}
    prepared, limits = {}, {}
    for index, original in pending.items():
        run_id = int(original["id"])
        row, run = verified.get(run_id), runs[run_id]
        if (row is None or _identity(row) != _identity(original)
                or any(row[key] != original[key] for key in (
                    "_target_id", "_link_task", "_run_snapshot", "_batch_id", "_round_id", "_canonical_id"))
                or str((row.get("data") or {}).get("bulk_target_round_id")) != str(row["_target_id"])
                or run["status"] != "queued" or run["cancel_requested_at"] is not None or not row["_ready"]):
            results[index] = {"attempted": True, "blocked_by": ["not_claimable"]}
            continue
        target, task = targets[int(row["_target_id"])], tasks[int(run["task_id"])]
        control, account = controls[int(row["_batch_id"])], accounts.get(run.get("account_id"))
        if (row["_action"] == "request_stop" or target["chain_state"] == "closed" or row["_earlier"]
                or (row["_action"] == "cancel_not_started" and target["chain_started_at"] is None)):
            results[index] = {"attempted": True, "blocked_by": ["not_claimable"]}
            continue
        if control["is_paused"] and target["chain_started_at"] is None:
            results[index] = {"attempted": True, "blocked_by": ["batch_paused"]}
            continue
        if (common._account_is_deactivated(account)
                or target["admission_state"] in ("not_executed", "cancelled")):
            results[index] = {"attempted": False, "fallback": True, "blocked_by": []}
            continue
        metadata = {key: task[key] for key in ("task_uuid", "task_type", "email_snapshot", "trigger", "parent_task_id")}
        prepared[index] = _LockedRun(_ClaimContext(target, account, metadata), run, original["_isolation"])
        limits[run_id] = {"batch_id": control["batch_id"], "desired_workers": control["desired_workers"]}
    if len({item.context.target["batch_id"] for item in prepared.values()}) > 1:
        raise ValueError("批量准入只能包含同一受管批次")
    return prepared, limits
