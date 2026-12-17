"""持续并发验收的隔离建数及独立数据库断言，仅保存合成数据和聚合值。"""
from collections import Counter
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import func, select

from core.storage import postgres, runtime_config
from core.storage.operations import bulk
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
from core.storage.orm import runtime_access as orm
from core.storage.orm.execution_entities import ExecutionPermit as Permit, ExecutionScope as Scope
from core.storage.orm.operation_entities import OperationEvent as Event, OperationRun as Run
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease, OperationResource as Resource
from core.storage.orm.settlement_entities import SettlementCleanup as Cleanup, SettlementReceipt as Receipt
from tests.storage_support.bulk_record_facts import seed_accounts
from tests.storage_support.isolation import require_isolated


def prepare_batch(total):
    require_isolated()
    from config.concurrency import policy_values

    values = policy_values({})
    values.update(GLOBAL_TASK_WORKERS=50, ACCOUNT_PLAN_CHECK_WORKERS=50)
    runtime_config.write_values({key: str(value) for key, value in values.items()}, activate=True, source="test")
    accounts = seed_accounts([
        {"email": f"saturation-{index}@example.test", "access_token": "synthetic-isolated-value", "status": "success"}
        for index in range(total)
    ])
    settings = {"config_revision": "saturation-v1", "effective_settings": {}}
    with patch("core.bulk_operations.catalog.capture_settings", return_value=settings):
        selection = bulk.create_selection(
            request_key=uuid4().hex, source={"kind": "ids", "ids": accounts}, operation_key="plan_check",
            parameters={}, config_revision="saturation-v1",
            config_snapshot={"auto_refresh_at_enabled": False, "config_snapshot_revision": 1},
        )
        freeze_account_selection(selection["id"])
        batch = bulk.create_batch(
            request_key=uuid4().hex, selection_id=selection["id"], selection_revision=1,
            operation_key="plan_check", parameters={}, config_revision="saturation-v1", max_concurrency=50,
        )
    return batch["id"], accounts


def read_batch_facts(batch_id):
    require_isolated()
    with postgres.connect() as db:
        runs = orm.rows(db, select(Run.id, Run.status, Run.completed_at).where(Run.batch_id == batch_id))
        run_ids = [row["id"] for row in runs]
        permits = orm.rows(db, select(Permit.permit_id, Permit.run_id, Permit.acquired_at, Permit.released_at)
                           .where(Permit.run_id.in_(run_ids)))
        permit_ids = [row["permit_id"] for row in permits]
        caps = orm.rows(db, select(Scope.scope_kind, Scope.limit_snapshot).distinct()
                        .where(Scope.permit_id.in_(permit_ids), Scope.scope_kind.in_(["batch", "type", "global"])))
        receipts = orm.rows(db, select(Receipt.permit_id, Receipt.committed_at, Receipt.transition_kind)
                            .where(Receipt.permit_id.in_(permit_ids)))
        jobs = orm.rows(db, select(Cleanup.action_kind, Cleanup.state, Cleanup.attempts)
                        .where(Cleanup.permit_id.in_(permit_ids)))
        leases = orm.first(db, select(func.count().label("n")).select_from(Lease).where(Lease.run_id.in_(run_ids)))
        resources = orm.rows(db, select(Resource.state).where(Resource.run_id.in_(run_ids)))
        requeues = orm.first(db, select(func.count().label("n")).select_from(Event).where(
            Event.run_id.in_(run_ids), Event.event_type == "run.requeued"))
    by_permit = {row["permit_id"]: row for row in permits}
    release = [(by_permit[row["permit_id"]]["released_at"] - row["committed_at"]).total_seconds()
               for row in receipts if row["transition_kind"] == "terminal"
               and by_permit[row["permit_id"]]["released_at"]]
    from tests.operations.settlement_saturation_metrics import distribution

    changes = Counter()
    for row in permits:
        changes[row["acquired_at"]] += 1
        if row["released_at"]:
            changes[row["released_at"]] -= 1
    used = peak = 0
    for _stamp, delta in sorted(changes.items()):
        used += delta
        peak = max(peak, used)
    return {
        "runs": len(runs), "run_states": dict(Counter(row["status"] for row in runs)),
        "receipts": len(receipts),
        "permits": len(permits), "active_permits": sum(row["released_at"] is None for row in permits),
        "peak_permits": peak,
        "grant_transaction_sizes": dict(Counter(Counter(row["acquired_at"] for row in permits).values())),
        "terminal_transaction_sizes": dict(Counter(Counter(row["committed_at"] for row in receipts
            if row["transition_kind"] == "terminal").values())),
        "scope_limits": sorted(caps, key=lambda row: row["scope_kind"]),
        "requeues": requeues["n"], "active_leases": leases["n"],
        "resources": len(resources), "unreleased_resources": sum(row["state"] != "released" for row in resources),
        "cleanup_states": dict(Counter(row["state"] for row in jobs)),
        "cleanup_retries": sum(row["attempts"] > 1 for row in jobs),
        "terminal_to_release_seconds": distribution(release),
    }


def read_queue_size(batch_id):
    require_isolated()
    with postgres.connect() as db:
        result = orm.first(db, select(func.count().label("n")).select_from(Run).where(
            Run.batch_id == batch_id, Run.status == "queued"))
    return result["n"]
