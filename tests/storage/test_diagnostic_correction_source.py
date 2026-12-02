"""更正规则的证据输入只进入固定白名单与有界事件候选。"""
from unittest.mock import Mock

from core.storage.operations.diagnostic_correction_source import read_rule_events_cur


def test_rule_event_reader_keeps_direct_success_reference_and_checks_all_failures():
    cur = Mock()
    cur.fetchall.return_value = [{"id": 4, "event_type": "stage.success"}]
    run = {"id": 9, "task_id": 3, "data": {"failure_event_id": 4},
        "diagnostic": {"primary": {"location": {"evidence_ref": {
            "kind": "event", "event_uuid": "event-known"}}}}}
    assert read_rule_events_cur(cur, run) == cur.fetchall.return_value
    sql, params = cur.execute.call_args.args
    assert params == (9, 3)
    assert "e.run_id=r.id" in sql and "e.task_id=r.task_id" in sql
    assert "request.failed" in sql and "stage.failed" in sql and "remote.receipt_received" in sql
    assert "failure_event_id" in sql and "event_uuid" in sql
    from core.storage.operations.diagnostic_correction_source import rule_event_predicate_sql
    assert "LIMIT" not in rule_event_predicate_sql(run_alias="r", event_alias="e")
    assert "e.detail AS detail" not in sql


def test_rule_fingerprint_sql_rechecks_full_candidate_set_in_one_snapshot():
    from core.storage.operations.diagnostic_history_sources import history_input_fingerprint_sql
    sql = history_input_fingerprint_sql(run_alias="r")
    assert "md5(" in sql and "jsonb_agg" in sql and "ORDER BY" in sql
    assert 'history_event.run_id="r".id' in sql
    assert "request.failed" in sql and "remote.receipt_received" in sql
    assert "step_state" in sql and "state_after" in sql
    assert "failure_event_id" in sql and "event_uuid" in sql
    from core.storage.operations.diagnostic_correction_source import rule_event_predicate_sql
    assert "LIMIT" not in rule_event_predicate_sql(run_alias="r", event_alias="e")
