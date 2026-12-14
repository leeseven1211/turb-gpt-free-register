"""依赖修订使用固定合成游标，返回领域诊断供原测试独立断言。"""
from unittest.mock import Mock
from tests.storage_support.offline_orm_statements import bind_cursor, compiled_boundary
from core.operations.diagnostics.adapters.aggregates import completion_observation
from core.storage.operations import completion_diagnostics, diagnostic_revisions


def observe_revision(monkeypatch, summary, *, child_status="failed", child_result=None, prior=None):
    dep = {"id": 7, "payload": {"parent_run_id": 17}, "child_status": child_status,
           "child_result": child_result or {"run_id": 32}}
    cur = Mock()
    cur.fetchone.side_effect = [dep, None]
    cause = {"relation": "child", "task_id": "19", "run_id": "32", "reason_code": "network_dns_failed",
             "resolution": "identified", "evidence_ref": {"kind": "run_result", "task_id": "19", "run_id": "32"}}
    monkeypatch.setattr(completion_diagnostics, "dependency_item_cur", lambda *a, **k: {"status": child_status, "child_cause": cause})
    captured = []
    monkeypatch.setattr(diagnostic_revisions, "prepare_diagnostic_proposal_cur", lambda *a, **k: captured.append(k) or k)
    monkeypatch.setattr(diagnostic_revisions, "apply_diagnostic_correction_cur", lambda *a, **k: None)
    bind_cursor(cur)
    with compiled_boundary():
        completion_diagnostics.write_dependency_diagnostic_cur(cur, dependency_id=7, parent={"id": 9},
        parent_run={"id": 17, "status": "partial_success", "result_summary": summary,
                    "diagnostic": prior or completion_observation(summary, status="partial_success")})
    return captured[0]["observation"]
