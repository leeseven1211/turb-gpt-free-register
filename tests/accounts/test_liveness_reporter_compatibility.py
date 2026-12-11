"""查活报告继续使用兼容入口注入，不触达存储或远端。"""
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from core.accounts.liveness import service


def test_legacy_reporter_uses_the_current_service_factory():
    with patch.object(service, "TaskReporter") as constructor:
        adapter = service._reporter(901)
        adapter.start("开始查活")
        adapter.stage("access_token", "running", "验证 AT")
        adapter.note("记录证据")
        adapter.resource("proxy_ready", "线路就绪")
        adapter.finish(status="success", message="查活完成", validation_method="access_token")

    constructor.assert_called_once_with(901)
    assert constructor.return_value.mock_calls == [
        call.start("开始查活"),
        call.stage("access_token", "running", "验证 AT"),
        call.note("记录证据", stage="event"),
        call.resource("proxy_ready", "线路就绪", stage="network"),
        call.finish(status="success", message="查活完成", validation_method="access_token"),
    ]


def test_native_reporter_orders_stage_context_and_never_builds_legacy_reporter():
    events = Mock()
    context = SimpleNamespace(task_id=901, run_id=902, report=events.report, finish=events.finish)
    events.report.return_value = {
        "id": 903, "event_uuid": "event-fixture", "source_event_id": 904,
        "source_system": "native_operations", "main_step_id": "refresh_token",
    }
    with (
        patch.object(service, "TaskReporter", side_effect=AssertionError("原生路径构建旧 Reporter")),
        patch.object(service, "task_run_log", events),
    ):
        adapter = service._ReporterAdapter(901, context, parent_step_id="refresh_token")
        adapter.stage("token", "success", "保存 AT", detail={"kept": True})
        adapter.finish(status="success", message="查活完成", result_summary={"ok": True})

    assert events.mock_calls == [
        call.set_current_stage("token", task_id=901, run_id=902, identifier_namespace="operation"),
        call.report(stage="token", state="success", message="保存 AT", detail={
            "kept": True, "main_step_id": "refresh_token", "child_step_id": "token", "raw_stage": "token",
        }),
        call.set_current_stage("token", event_id=903, event_uuid="event-fixture", source_event_id=904,
                               source_system="native_operations", main_step_id="refresh_token"),
        call.finish(status="success", message="查活完成", error=None, result_summary={"ok": True}, diagnostic=None),
    ]
