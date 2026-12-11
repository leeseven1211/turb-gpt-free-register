"""诊断观察持久化与既有任务进度的边界。"""
import json
from unittest.mock import MagicMock, patch

import pytest

from core.operations import run_log, runtime
from core.operations.progress import build_progress_snapshot
from tests.operations.diagnostic_gateway_fixture import context, observation, offline_storage_guard


def test_diagnostic_observation_cannot_influence_the_legacy_progress_snapshot():
    stage_event = {"id": 11, "run_id": 7, "event_type": "stage.running", "stage": "password",
                   "created_at": "2026-12-02T00:00:00+00:00", "message": "原阶段"}
    diagnostic_event = {
        "id": 12, "run_id": 7, "event_type": "diagnostic.observation", "stage": "twofa",
        "created_at": "2026-12-02T00:00:01+00:00", "message": "观察阶段",
        "detail": {"step_state": "failed", "raw_stage": "twofa", "diagnostic": observation()},
    }
    for status in ("running", "failed"):
        run = {"status": status, "progress_stage": "password", "error_message": "旧错误"}
        baseline = build_progress_snapshot(8, 7, "account_setup", run, [stage_event])
        actual = build_progress_snapshot(8, 7, "account_setup", run, [stage_event, diagnostic_event])
        assert actual == baseline


def test_observation_only_uses_bound_writer_without_cancellation_or_stage_changes():
    wanted = observation()
    writes = []

    def write(**values):
        writes.append(values)
        return {"id": 14}

    with run_log.stage_context("password", task_id=8, run_id=7), \
         patch.object(runtime, "check_cancelled") as cancellation, \
         runtime.operation_context(runtime.CancellationToken(7, "fixture", lambda *_: False), observer=write):
        before = run_log.current_context()
        event = runtime.record_account_setup_observation(task_id=0, stage="twofa",
                                                         message="检查已有激活状态", diagnostic=wanted)
        assert run_log.current_context() == before
    assert event == {"id": 14}
    assert writes == [{"stage": "twofa", "message": "检查已有激活状态", "diagnostic": wanted}]
    cancellation.assert_not_called()


def test_observation_failure_leaves_original_business_result_and_exception_unchanged(caplog):
    def write(**_):
        raise OSError("模拟观察写入失败")

    def business(error=None):
        calls.append("请求")
        runtime.record_account_setup_observation(task_id=0, stage="twofa", message="观察", diagnostic=observation())
        if error:
            raise error
        calls.append("保存")
        return "原结果"

    calls = []
    with runtime.operation_context(runtime.CancellationToken(7, "fixture", lambda *_: False), observer=write):
        assert business() == "原结果"
        original = LookupError("原业务异常")
        with pytest.raises(LookupError) as caught:
            business(original)
    assert caught.value is original
    assert calls == ["请求", "保存", "请求"]
    assert "task_diagnostic_observation_write_failed" in caplog.text


@pytest.mark.parametrize("entry", ["context", "legacy"])
@pytest.mark.parametrize("bad", [
    {"未经登记": {"content": "未授权字段"}},
    {"primary": {"evidence": {"refs": [{"kind": "event", "summary": "诊" * 200}] * 110}}},
])
def test_direct_observation_writers_insert_only_validated_diagnostic(entry, bad):
    from core.storage.operations import common, observations

    connection = MagicMock()
    connection.__enter__.return_value = connection
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchone.side_effect = [
        {"id": 14, "run_id": 7, "task_id": 8, "log_file": None},
        {"id": 7, "task_id": 8, "status": "running"},
    ]
    with patch.object(common, "_connect", return_value=connection):
        if entry == "context":
            event = context().record_observation(stage="twofa", message="观察", diagnostic=bad)
        else:
            event = observations.record_legacy_observation(8, stage="twofa", message="观察", diagnostic=bad)
    assert event["id"] == 14
    insert, read_run = cursor.execute.call_args_list
    assert "INSERT INTO" in insert.args[0]
    assert read_run.args[1] == (7,)
    detail_json = insert.args[1][-1]
    assert len(detail_json.encode("utf-8")) < 1024
    diagnostic = json.loads(detail_json)["diagnostic"]
    assert diagnostic["primary"]["reason_code"] == "task_failure_diagnostics_missing"
    assert "未经登记" not in diagnostic


def test_native_observation_without_bound_writer_reports_diagnostic_gap(caplog):
    token = runtime.CancellationToken(7, "fixture", lambda *_: False)
    with runtime.operation_context(token), patch.object(runtime, "check_cancelled") as cancellation:
        result = runtime.record_account_setup_observation(task_id=0, stage="twofa", message="观察",
                                                          diagnostic=observation())
    assert result is None
    cancellation.assert_not_called()
    assert "task_diagnostic_observation_writer_missing" in caplog.text
