"""受管集合准入的隔离建数、提交回执丢失和独立数据库断言。"""
from contextlib import contextmanager
from time import monotonic
from unittest.mock import patch

from core.storage.operations import admission_work, common, permits, store
from tests.storage_support.isolation import require_isolated


def snapshots(runs):
    require_isolated()
    ids = [int(run["id"]) for run in runs]
    with store._connect() as conn:
        rows = conn.execute(f"SELECT id,status,execution_id FROM {store._table('operation_runs')} "
                            "WHERE id=ANY(%s) ORDER BY id", (ids,)).fetchall()
        active = conn.execute(f"SELECT count(*) AS n FROM {permits._permit_table()} "
                              "WHERE run_id=ANY(%s) AND released_at IS NULL", (ids,)).fetchone()["n"]
    return {"runs": [dict(row) for row in rows], "active": active}


@contextmanager
def block_target(run):
    require_isolated()
    with store._connect() as conn:
        conn.execute(f"SELECT id FROM {store._table('operation_batch_target_rounds')} WHERE id=%s FOR UPDATE",
                     (run["data"]["bulk_target_round_id"],))
        yield


@contextmanager
def lost_commit_ack(*, committed):
    require_isolated()
    from core.storage import postgres_connections
    original = postgres_connections._DeadlineConnection.__getattr__
    fired = False

    def getattr_with_commit(connection, name):
        method = original(connection, name)
        if name != "commit":
            return method

        def commit():
            nonlocal fired
            if fired:
                return method()
            fired = True
            if committed:
                method()
            else:
                connection._connection.rollback()
            raise RuntimeError("合成准入提交回执丢失")
        return commit

    with patch.object(postgres_connections._DeadlineConnection, "__getattr__", getattr_with_commit):
        yield


def resolved(results, *, domain=None):
    require_isolated()
    return admission_work.resolve_managed_admission_outcome(results, domain=domain, deadline=monotonic() + 2)


def drain_pending():
    require_isolated()
    from threading import Event
    from core.operations import managed_admission_recovery
    deadline = monotonic() + 5
    while managed_admission_recovery.status_pending() and monotonic() < deadline:
        managed_admission_recovery.resolve_pending(deadline)
        Event().wait(.02)
    return managed_admission_recovery.status_pending()


def eight_accounts(account_ids):
    require_isolated()
    from tests.storage_support.bulk_record_facts import seed_accounts
    extra = seed_accounts([{"email": f"managed-batch-extra-{index}@example.test"}
                           for index in range(8 - len(account_ids))])
    return [*account_ids, *extra]


@contextmanager
def complete_group_budget():
    """容量语义用例允许完成八项，不将产品的软调度时限当成容量结果。"""
    require_isolated()
    import os
    from cryptography.fernet import Fernet
    from config.concurrency import policy_values
    from core.storage import runtime_config
    actual = admission_work.try_admit_managed_many

    def admit(requests, **kwargs):
        return actual(requests, **{**kwargs, "soft_seconds": 4})

    with patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()}), \
            patch.object(admission_work, "try_admit_managed_many", admit):
        values = policy_values({})
        values.update(GLOBAL_TASK_WORKERS=50, ACCOUNT_PLAN_CHECK_WORKERS=50)
        runtime_config.write_values({key: str(value) for key, value in values.items()}, activate=True, source="test")
        yield


@contextmanager
def stale_account_policy():
    require_isolated()
    from core.operations import concurrency_admission_batch
    original = concurrency_admission_batch.admit_managed_many

    def admit(arguments, **kwargs):
        changed = [dict(item) for item in arguments]
        changed[0]["extra_scopes"] = [{"kind": "account", "key": "999999:openai_interactive", "limit": 1}]
        return original(changed, **kwargs)

    with patch.object(concurrency_admission_batch, "admit_managed_many", admit):
        yield


@contextmanager
def reject_first_after_claim(run_id):
    require_isolated()
    from core.operations import settlement, settlement_claim
    actual = settlement.claim_allowed
    actual_group = settlement_claim.claim_group_allowed

    def verify(key, scopes, **kwargs):
        if key == f"operation_run:{run_id}" and kwargs.get("claimed") is not None:
            return False
        return actual(key, scopes, **kwargs)

    def verify_group(owner, candidates, *, phase, **kwargs):
        if phase == "memory" and any(item["execution_key"] == f"operation_run:{run_id}"
                                     and item["claimed"] is not None for item in candidates):
            return False
        return actual_group(owner, candidates, phase=phase, **kwargs)

    with patch.object(settlement, "claim_allowed", verify), \
            patch.object(settlement_claim, "claim_group_allowed", verify_group):
        yield


def retired_tampered_outcome(results, scenario):
    """在新隔离连接内改证据并回滚，同连接跑真实 resolver 不留下篡改。"""
    require_isolated()
    from contextlib import nullcontext
    from psycopg.types.json import Jsonb
    from core.storage.operations.settlement_identity import _digest
    raw = next(row for row in results if row.get("permit_id"))
    with store._connect() as conn:
        try:
            if scenario == "kind":
                conn.execute(f"UPDATE {store._table('operation_settlement_receipts')} SET transition_kind='terminal' "
                             "WHERE permit_id=%s", (raw["permit_id"],))
            elif scenario == "status":
                row = conn.execute(f"SELECT actual_result FROM {store._table('operation_settlement_receipts')} "
                                   "WHERE permit_id=%s", (raw["permit_id"],)).fetchone()
                actual = {**row["actual_result"], "status": "running"}
                conn.execute(f"UPDATE {store._table('operation_settlement_receipts')} SET actual_result=%s,actual_digest=%s "
                             "WHERE permit_id=%s", (Jsonb(actual), _digest(actual), raw["permit_id"]))
            elif scenario == "number":
                row = conn.execute(f"SELECT metadata FROM {permits._permit_table()} WHERE permit_id=%s",
                                   (raw["permit_id"],)).fetchone()
                metadata = row["metadata"]
                metadata["settlement_ticket"]["version"] = 1.0
                conn.execute(f"UPDATE {permits._permit_table()} SET metadata=%s WHERE permit_id=%s",
                             (Jsonb(metadata), raw["permit_id"]))
            else:
                raise ValueError(scenario)
            with patch.object(permits.postgres, "connect", return_value=nullcontext(conn)):
                return resolved(results)
        finally:
            conn.rollback()


@contextmanager
def group_proof(*, final=True, mutate=None):
    """替换有限组证明回调，保留真实准入、保存点和事务写入。"""
    require_isolated()
    actual = admission_work.try_admit_managed_many
    phases = []

    def verify(work, candidates, *, phase, deadline):
        phases.append((phase, tuple(item["claimed"] for item in candidates)))
        if phase == "pre" and mutate is not None:
            mutate()
        return final if phase == "final" else True

    def admit(requests, **kwargs):
        return actual(requests, **{**kwargs, "verify_group": verify, "soft_seconds": 4})

    with patch.object(admission_work, "try_admit_managed_many", admit):
        yield phases


@contextmanager
def change_tail_before_final(execution):
    """独立连接改变旧许可事实，不触发进程内资源代次；final仍须重新发现。"""
    require_isolated()
    actual = admission_work.try_admit_managed_many
    changed = []

    def state(value):
        with store._connect() as conn:
            conn.execute(f"UPDATE {permits._permit_table()} SET verification_state=%s WHERE permit_id=%s",
                         (value, execution.permit_id))

    def admit(requests, **kwargs):
        group = kwargs["verify_group"]

        def verify(work, candidates, *, phase, deadline):
            if phase == "final":
                state("unverified")
                changed.append(True)
            return group(work, candidates, phase=phase, deadline=deadline)

        return actual(requests, **{**kwargs, "verify_group": verify, "soft_seconds": 4})

    try:
        with patch.object(admission_work, "try_admit_managed_many", admit):
            yield changed
    finally:
        state("alive")
