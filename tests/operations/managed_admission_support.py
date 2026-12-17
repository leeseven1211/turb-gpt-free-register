"""集合准入编排的离线有限替身，不连接业务数据库。"""
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import concurrency_admission_batch as batch, managed_admission_recovery as recovery
from core.operations import permit_lifecycle, settlement
from core.runtime.context import AdmissionGate
from core.storage.operations import admission_work, permits


def arguments(count=3):
    return [{"execution_key": f"operation_run:{index}", "task_type": "plan_check", "run_id": index,
             "batch_key": "operation:12", "extra_scopes": []} for index in range(1, count + 1)]


def result(request):
    return {"permit_id": f"permit-{request['run_id']}", "execution_id": request["execution_id"],
            "policy_revision": 1, "claimed_run": {"id": request["run_id"]}, "blocked_by": [],
            "settlement_ticket": {"ticket_id": f"ticket-{request['run_id']}"},
            "settlement_domain": SimpleNamespace(domain_id="domain")}


def context(raw, request, scopes):
    return SimpleNamespace(permit_id=raw["permit_id"], execution_id=raw["execution_id"],
                           execution_key=request["execution_key"], task_type=request["task_type"],
                           policy_revision=raw["policy_revision"], claimed_run=raw["claimed_run"],
                           settlement_ticket=raw["settlement_ticket"],
                           settlement_domain=raw["settlement_domain"], admission_scopes=scopes)


@pytest.fixture
def environment(monkeypatch):
    gate = AdmissionGate()
    gate.unblock("startup")
    monkeypatch.setattr(recovery, "_PENDING", {})
    monkeypatch.setattr(recovery, "_INFLIGHT", 0)
    monkeypatch.setattr(recovery, "get_runtime_context", lambda: SimpleNamespace(admission=gate))
    monkeypatch.setattr(permit_lifecycle, "admission_in_progress", lambda: nullcontext())
    monkeypatch.setattr(permit_lifecycle, "admission_registration_failed", lambda: False)
    monkeypatch.setattr(permits, "current_owner", lambda: {"pid": 1})
    monkeypatch.setattr(batch, "scoped_claim_allowed", lambda: gate.is_open())
    monkeypatch.setattr(settlement, "reserve_admissions", lambda count: nullcontext(True))
    monkeypatch.setattr(settlement, "register_execution", Mock())
    monkeypatch.setattr(settlement, "responsibility", lambda execution: None)
    monkeypatch.setattr(batch, "_make_context", context)
    monkeypatch.setattr(batch.concurrency_policy, "_policy", lambda work: (
        {"GLOBAL_TASK_WORKERS": 100, "ACCOUNT_PLAN_CHECK_WORKERS": 50}, 1, False))
    work = SimpleNamespace(managed_batch_limits=lambda ids: {
        run_id: {"batch_id": 12, "desired_workers": 50} for run_id in ids})

    def storage(requests, **kwargs):
        kwargs["prepare_policies"](work, tuple(range(len(requests))))
        return [result(request) for request in requests]

    monkeypatch.setattr(admission_work, "try_admit_managed_many", storage)
    return SimpleNamespace(gate=gate, work=work, storage=storage)
