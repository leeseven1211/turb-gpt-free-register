"""批量命令结算时按固定回执聚合原因。"""
from types import SimpleNamespace

import pytest

from core.operations import bulk_mutation_worker as worker, bulk_terminate_command as terminate
from core.operations.diagnostics.catalog import REASONS


@pytest.mark.parametrize("handler", ["mutation", "terminate"])
def test_command_summary_retains_omitted_counts_and_paginated_detail(handler, monkeypatch):
    codes = sorted(k for k, v in REASONS.items() if v.category == "transport" and v.specificity == "identified")[:21]
    assert len(codes) == 21
    failures = [codes[0]] * 6 + codes[1:]
    items = [dict(key=key, status="failed", reason_code=code, reason="合成失败")
             for key, code in enumerate(failures, 1)]
    items.append(dict(key=30, status="skipped", reason_code="invalid_target", reason="目标无效"))
    keys = [item["key"] for item in items]
    ctx = SimpleNamespace(task_id=11, run_id=12, execution_id="exec", checkpoint=lambda: None,
                          run={"task_type": "bulk_mutation" if handler == "mutation" else "task_terminate_bulk",
                               "source_system": "native_operations", "data": {"command_id": 3}},
                          report=lambda **kwargs: None)
    operation = "test_command" if handler == "mutation" else terminate.OPERATION
    command = {"operation": operation, "targets": keys, "input_targets": keys, "chunk_size": len(keys),
               "request_key_hash": "test", "parameters": {}}
    monkeypatch.setattr(worker.commands, "init", lambda: None)
    monkeypatch.setattr(worker.commands, "get_command", lambda command_id: command)
    monkeypatch.setattr(worker.commands, "save_result", lambda *args, **kwargs: None)
    if handler == "mutation":
        monkeypatch.setattr(worker.commands, "execute_chunk", lambda *args, **kwargs: (items, True, "updated"))
        monkeypatch.setitem(worker._HANDLERS, operation, SimpleNamespace(callback=None, after_commit=None))
        result = worker._handle_claimed_bulk_mutation(ctx)
    else:
        monkeypatch.setattr(terminate.storage, "receipt_items", lambda command_id: dict(enumerate(items)))
        monkeypatch.setattr(terminate.storage, "targets", lambda command_id: [])
        monkeypatch.setattr(terminate, "_checkpoint", lambda *args: None)
        result = terminate._handle(ctx)
    assert result.status == "failed"
    assert result.summary["failed_count"] == 26
    assert "items" not in result.summary
    aggregate = (result.as_dict().get("diagnostic") or {}).get("aggregate") or {}
    assert aggregate.get("counts", {}).get("total") == 27
    assert aggregate["counts"]["skipped"] == 1
    groups = aggregate["reason_groups"]
    assert len(groups) == 20 and len(groups[0]["samples"]) == 5
    assert aggregate["omitted_group_count"] == 1 and aggregate["omitted_failed_count"] == 1
    assert sum(group["count"] for group in groups) + aggregate["omitted_failed_count"] == 26
    assert aggregate["detail_ref"] == {"kind": "bulk_items", "command_id": "3", "task_id": "11", "run_id": "12"}


@pytest.mark.parametrize(("state", "expected"), [("ready", "network_dns_failed"), ("stale", None), ("legacy", None)])
def test_management_projection_reads_only_selected_continuation_diagnostic(state, expected):
    from core.bulk_operations.results import project_one

    def run(run_id, relation, gen, reason, diagnostic_state):
        return {"id": run_id, "task_id": 11, "generation": gen, "relation": relation, "status": "failed",
                "error_code": "keep_old_reason", "diagnostic_revision": gen, "diagnostic_state": diagnostic_state,
                "diagnostic": {"scope": {"task_id": "11", "run_id": str(run_id)}, "primary": {"reason_code": reason}}}

    old = run(41, "owned_root", 1, "network_tls_failed", "ready")
    winner = run(42, "owned_continuation", 2, "network_dns_failed", state)
    other = run(43, "owned_child", 3, "timeout", "ready")
    projected = project_one({"runs": [old, winner, other]}, operation_key="token_refresh")
    assert projected["state"] == "failed" and projected["actions"]["retry"]["available"]
    if expected:
        assert ((projected.get("diagnostic") or {}).get("primary") or {}).get("reason_code") == expected
        assert projected["diagnostic"]["scope"]["run_id"] == "42"
        assert projected["diagnostic_revision"] == 2
    else:
        assert not projected.get("diagnostic")
        assert projected.get("diagnostic_state") == state


def test_historical_summary_requires_complete_consistent_observed_counts_and_groups():
    from core.operations.diagnostics.adapters import aggregates

    adapter = getattr(aggregates, "historical_observation", None)
    assert callable(adapter)
    exact = {"task_type": "bulk_mutation", "id": 12, "task_id": 11, "status": "failed",
             "result_summary": {"command_id": 8, "unique_count": 3, "requested_count": 3, "duplicate_count": 0,
                                "updated_count": 0, "failed_count": 3, "skipped_count": 0,
                                "reason_groups": [{"reason_code": "network_dns_failed", "count": 3}]}}
    observation = adapter(exact, [])
    assert observation["aggregate"]["observed_outcome"] == "all_failed"
    assert observation["aggregate"]["reason_groups"][0]["samples"] == []
    assert not observation.get("related_causes")
    for alteration in ({"failed_count": 4}, {"reason_groups": []}, {"reason_groups": None}, {"skipped_count": False}):
        assert adapter({**exact, "result_summary": {**exact["result_summary"], **alteration}}, []) is None
    assert adapter({"task_type": "account_completion", "result_summary": {"planned_steps": ["refresh_at"]}}, []) is None


def test_selected_native_validity_uses_run_and_evidence_without_optional_source_tables():
    from core.storage.operations import diagnostic_reads

    class NoSourceLookup:
        def execute(self, *args):
            pytest.fail("原生执行读取诊断不应探测可选旧表")

    sources = diagnostic_reads.selected_diagnostic_source_cur(
        NoSourceLookup(), run_alias="r", source_systems={"team_management", "native_operations"})
    query = diagnostic_reads.diagnostic_validity_sql(run_alias="r", sources=sources)
    assert "account_action_tasks" not in query and "diagnostic_registration_source" not in query
    assert "operation_events" in query and "operation_tasks" in query
    assert "source_token" in query and "run_uuid" in query


def test_registration_source_without_optional_account_table_keeps_available_job_facts(monkeypatch):
    from core.storage.operations import diagnostic_reads

    class IsolatedSources:
        def execute(self, *args):
            pass

        def fetchone(self):
            return {"has_jobs": True, "has_accounts": False}

    monkeypatch.setattr("core.storage.operations.diagnostics.registration_run_source_sql",
                        lambda cur: "SELECT NULL AS job_id")
    join, basis = diagnostic_reads.selected_diagnostic_source_cur(
        IsolatedSources(), run_alias="r", source_systems={"registration_jobs", "webui_runtime"})
    assert 'registration_job.id' in join and 'account_task.id' in join
    assert '"account_action_tasks"' not in join
    assert "registration_diagnostic_identity" in basis


def test_control_settlement_records_only_runs_that_reached_cancelled(monkeypatch):
    from contextlib import nullcontext
    from core.storage.operations import bulk_control_facts, diagnostic_bulk

    saved = {}
    monkeypatch.setattr(diagnostic_bulk, "write_terminal_run_diagnostics_cur",
                        lambda cur, *, observations, **kwargs: saved.update(observations))
    rows = iter([
        [{"target_round_id": 1, "id": 42, "account_id": None, "task_id": 11},
         {"target_round_id": 2, "id": 43, "account_id": None, "task_id": 12}],
        [{"id": 42, "status": "queued"}, {"id": 43, "status": "running"}],
        [{"id": 42, "status": "cancelled", "source_system": "webui_runtime", "data": {}},
         {"id": 43, "status": "cancelling", "source_system": "webui_runtime", "data": {}}],
    ])
    cur = SimpleNamespace(execute=lambda *args: None, fetchall=lambda: next(rows))
    conn = SimpleNamespace(cursor=lambda: nullcontext(cur))
    assert bulk_control_facts.cancel_owned_runs_many(conn, [1, 2], reason="操作员取消") == {1, 2}
    assert list(saved) == [42]
    assert saved[42]["primary"]["reason_code"] == "user.interrupted"
