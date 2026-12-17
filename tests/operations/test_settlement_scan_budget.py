"""扫描器有界连续处理正常清理，不为每条日志重新等待一个轮询周期。"""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import settlement
from core.storage.operations import settlements
from tests.operations.settlement_coordinator_support import domain_for, registry


def prepare(monkeypatch):
    domain = domain_for("scan_budget")
    monkeypatch.setattr(settlement, "_DOMAINS", {domain.domain_id: domain})
    monkeypatch.setattr(settlement, "_owner_blocks_claiming", lambda: False)
    return domain


def test_successful_scan_drains_eight_items_under_one_deadline(registry, monkeypatch):
    domain = prepare(monkeypatch)
    run = Mock(return_value={"state": "done"})
    monkeypatch.setattr(settlements, "run_cleanup_once", run)
    settlement._scan_domains()
    assert run.call_count == 8
    deadlines = {call.kwargs["deadline"] for call in run.call_args_list}
    assert len(deadlines) == 1
    assert all(call.kwargs["domain"] == domain for call in run.call_args_list)
    assert settlement._SCAN_INFLIGHT == 0
    assert not settlement._OPERATION_DEADLINES
    assert settlement._SCAN_NEXT[domain.domain_id] > settlement.time.monotonic()


@pytest.mark.parametrize("outcome", [None, {"state": "pending"}, {"state": "claim_lost"},
                                     {"state": "done", "diagnostics": [{
                                         "error_code": "settlement_storage_unavailable",
                                         "blocks_permit": False}]}])
def test_no_work_wait_or_diagnostic_yields_immediately(registry, monkeypatch, outcome):
    prepare(monkeypatch)
    run = Mock(return_value=outcome)
    monkeypatch.setattr(settlements, "run_cleanup_once", run)
    settlement._scan_domains()
    assert run.call_count == 1
    assert settlement._SCAN_INFLIGHT == 0


@pytest.mark.parametrize("boundary", ["stop", "owner_lost", "expired", "shortened"])
def test_scan_stops_between_items_after_runtime_or_deadline_change(registry, monkeypatch, boundary):
    prepare(monkeypatch)
    now = [100.0]
    monkeypatch.setattr(settlement, "time", SimpleNamespace(monotonic=lambda: now[0]))

    def first(**kwargs):
        if boundary == "stop":
            settlement._STOP = True
        elif boundary == "owner_lost":
            monkeypatch.setattr(settlement, "_owner_blocks_claiming", lambda: True)
        elif boundary == "expired":
            now[0] = kwargs["deadline"]
        else:
            settlement.begin_shutdown(100.1)
        return {"state": "done"}

    run = Mock(side_effect=first)
    monkeypatch.setattr(settlements, "run_cleanup_once", run)
    settlement._scan_domains()
    assert run.call_count == 1
    assert settlement._SCAN_INFLIGHT == 0
    assert not settlement._OPERATION_DEADLINES


def test_final_normal_item_cannot_clear_an_earlier_diagnostic(registry, monkeypatch):
    domain = prepare(monkeypatch)
    diagnostic = {"state": "done", "diagnostics": [{
        "error_code": "settlement_storage_unavailable", "blocks_permit": False,
        "identity": {"permit_id": "earlier", "execution_id": "original"},
    }]}
    run = Mock(side_effect=[{"state": "done"}, diagnostic, {"state": "done"}])
    monkeypatch.setattr(settlements, "run_cleanup_once", run)
    settlement._scan_domains()
    assert run.call_count == 2
    assert settlement._SCAN_BLOCKED[domain.domain_id] == "settlement_storage_unavailable"
    assert not settlement._SCAN_DIAGNOSTICS[domain.domain_id]["blocks_permit"]


def test_soft_budget_yields_without_granting_new_item_deadlines(registry, monkeypatch):
    prepare(monkeypatch)
    now = [100.0]
    monkeypatch.setattr(settlement, "time", SimpleNamespace(monotonic=lambda: now[0]))

    def advance(**kwargs):
        now[0] += .06
        return {"state": "done"}

    run = Mock(side_effect=advance)
    monkeypatch.setattr(settlements, "run_cleanup_once", run)
    settlement._scan_domains()
    assert run.call_count == 2
    assert {call.kwargs["deadline"] for call in run.call_args_list} == {105.0}
