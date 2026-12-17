"""普通宽组准入的独立事实、真实证明观察和兼容重试注入。"""
from contextlib import contextmanager
from time import monotonic
from unittest.mock import patch

from core.storage.operations import admission_work, managed_admission, permits, store
from tests.storage_support import managed_admission as admission_facts
from tests.storage_support.isolation import require_isolated


def exact_sinks(runs):
    """按输入 Run 独立核对全部必需 sink，不把 ORM 或查询结果交给测试。"""
    require_isolated()
    ids = [int(run["id"]) for run in runs]
    target_ids = [int(run["data"]["bulk_target_round_id"]) for run in runs]
    with store._connect() as conn:
        run_rows = conn.execute(f"SELECT id,status,execution_id FROM {store._table('operation_runs')} "
                                "WHERE id=ANY(%s)", (ids,)).fetchall()
        task_rows = conn.execute(f"SELECT id,status FROM {store._table('operation_tasks')} "
                                 "WHERE last_run_id=ANY(%s)", (ids,)).fetchall()
        event_rows = conn.execute(f"SELECT run_id,count(*) AS n FROM {store._table('operation_events')} "
            "WHERE run_id=ANY(%s) AND event_type='run.running' GROUP BY run_id", (ids,)).fetchall()
        target_rows = conn.execute(f"SELECT id,source_revision,chain_state FROM "
            f"{store._table('operation_batch_target_rounds')} WHERE id=ANY(%s)", (target_ids,)).fetchall()
        outbox_rows = conn.execute(f"SELECT target_round_id,count(*) AS n FROM "
            f"{store._table('operation_projection_outbox')} WHERE target_round_id=ANY(%s) "
            "AND source_kind='target_round' AND event_kind='fact_changed' "
            "GROUP BY target_round_id", (target_ids,)).fetchall()
        permit_rows = conn.execute(f"SELECT run_id,permit_id,execution_id FROM {permits._permit_table()} "
            "WHERE run_id=ANY(%s) AND released_at IS NULL", (ids,)).fetchall()
        scope_rows = conn.execute(f"SELECT p.run_id,count(s.permit_id) AS n FROM {permits._permit_table()} p "
            f"LEFT JOIN {store._table('operation_execution_permit_scopes')} s ON s.permit_id=p.permit_id "
            "WHERE p.run_id=ANY(%s) AND p.released_at IS NULL GROUP BY p.run_id", (ids,)).fetchall()
    return {
        "runs": {int(row["id"]): row["status"] for row in run_rows},
        "tasks": {int(row["id"]): row["status"] for row in task_rows},
        "events": {int(row["run_id"]): int(row["n"]) for row in event_rows},
        "target_revisions": {int(row["id"]): int(row["source_revision"]) for row in target_rows},
        "target_states": {int(row["id"]): row["chain_state"] for row in target_rows},
        "outboxes": {int(row["target_round_id"]): int(row["n"]) for row in outbox_rows},
        "permits": {int(row["run_id"]): (row["permit_id"], row["execution_id"]) for row in permit_rows},
        "scopes": {int(row["run_id"]): int(row["n"]) for row in scope_rows},
    }


@contextmanager
def proof_sizes():
    """真实组前/组末取证仍执行，仅记录调用规模。"""
    require_isolated()
    from core.operations import settlement_claim
    actual, sizes = settlement_claim.claim_group_allowed, []

    def verify(owner, candidates, *, phase, **kwargs):
        candidates = tuple(candidates)
        sizes.append((phase, len(candidates)))
        return actual(owner, candidates, phase=phase, **kwargs)

    with patch.object(settlement_claim, "claim_group_allowed", verify):
        yield sizes


@contextmanager
def admission_sizes():
    """记录真实存储事务入口大小，不代替其结果或异常。"""
    require_isolated()
    actual, sizes = admission_work.try_admit_managed_many, []

    def admit(requests, **kwargs):
        sizes.append(len(requests))
        return actual(requests, **kwargs)

    with patch.object(admission_work, "try_admit_managed_many", admit):
        yield sizes


@contextmanager
def block_targets(runs):
    require_isolated()
    ids = [int(run["data"]["bulk_target_round_id"]) for run in runs]
    with store._connect() as conn:
        conn.execute(f"SELECT id FROM {store._table('operation_batch_target_rounds')} "
                     "WHERE id=ANY(%s) ORDER BY id FOR UPDATE", (ids,))
        yield


@contextmanager
def block_control(batch):
    require_isolated()
    with store._connect() as conn:
        conn.execute(f"SELECT batch_id FROM {store._table('operation_batch_controls')} "
                     "WHERE batch_id=%s FOR UPDATE", (batch,))
        yield


@contextmanager
def reject_first_wide_after_preparation(runs):
    """真实宽组锁后资格拒绝，返回标记时独立连接验证整笔回滚。"""
    require_isolated()
    eligible, admit = managed_admission._eligible, admission_work.try_admit_managed_many
    observed = {"sizes": [], "rolled_back_before_small": False}
    rejected = False

    def eligibility(prepared, policies, **kwargs):
        nonlocal rejected
        if len(prepared) > 8 and not rejected:
            rejected = True
            return False
        return eligible(prepared, policies, **kwargs)

    def admission(requests, **kwargs):
        observed["sizes"].append(len(requests))
        result = admit(requests, **kwargs)
        if len(requests) > 8:
            snapshot = admission_facts.snapshots(runs)
            observed["rolled_back_before_small"] = (
                len(result) == len(requests) and all(row.get("retry_small") for row in result)
                and snapshot["active"] == 0 and all(row["status"] == "queued" for row in snapshot["runs"]))
        return result

    with patch.object(managed_admission, "_eligible", eligibility), \
            patch.object(admission_work, "try_admit_managed_many", admission):
        yield observed


def drain_wide_pending():
    """宽组逐票补偿可分多轮，不把单轮软期限误认为责任丢失。"""
    require_isolated()
    from threading import Event
    from core.operations import managed_admission_recovery
    deadline = monotonic() + 20
    while managed_admission_recovery.status_pending() and monotonic() < deadline:
        managed_admission_recovery.resolve_pending(deadline)
        Event().wait(.02)
    return managed_admission_recovery.status_pending()
