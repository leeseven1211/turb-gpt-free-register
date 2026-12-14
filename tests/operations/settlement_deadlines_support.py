"""测试共用替身与夹具；保留原隔离和断言语义。"""
from __future__ import annotations
import pytest
from core.operations import settlement
from tests.operations.test_settlement_coordinator import domain_for, execution


def overdue():
    with settlement._LOCK:
        return settlement._overdue_operation()


@pytest.fixture
def account_tail(registry):
    job = execution("scope")
    job.settlement_domain = domain_for("scope")
    job.claimed_run = {"id": 7, "account_id": 11, "resource_family": "test_family"}
    ticket = {"domain_id": job.settlement_domain.domain_id, "execution_key": "operation_run:7",
              "run_id": 7, "permit_id": job.permit_id, "execution_id": job.execution_id}
    return settlement.register_execution(job, ticket)


def submit_receipt(intent, deadline):
    return {"transition_id": intent.transition_id}
