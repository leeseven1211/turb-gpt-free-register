"""Codex 刷新凭据阶段只消费原有请求、写入和读回确认。"""
from contextlib import ExitStack
from unittest.mock import patch

import pytest

from core.codex import token_refresh_service as service


@pytest.mark.parametrize("persisted", [True, False])
def test_refresh_credential_phase_waits_for_its_own_persisted_receipt(persisted):
    events, trace = [], []

    def request(value, **kwargs):
        trace.append(("refresh", value))
        return {"access_token": "fresh-access", "refresh_token": "fresh-refresh", "expires_in": 3600}

    def persist(filename, updated, **kwargs):
        trace.append(("persist", filename))
        if not persisted:
            raise service.TokenRefreshRequestUnknownError("模拟凭据读回未确认")

    def receipt(**kwargs):
        trace.append(("receipt", kwargs["outcome"]))

    with ExitStack() as stack:
        stack.enter_context(patch.object(service, "_load_credential", return_value=({"email": "fixture@example.test"}, "fixture.json", "old-refresh")))
        stack.enter_context(patch.object(service, "_request_refresh", side_effect=request))
        stack.enter_context(patch.object(service, "_persist_refreshed_credential", side_effect=persist))
        if persisted:
            result = service._perform_refresh("fixture.json", report=lambda **event: events.append(event),
                persist_pending=False, sync_sub2api=False, on_remote_receipt=receipt)
            assert result["ok"] is True
        else:
            with pytest.raises(service.TokenRefreshRequestUnknownError):
                service._perform_refresh("fixture.json", report=lambda **event: events.append(event),
                    persist_pending=False, sync_sub2api=False, on_remote_receipt=receipt)
    assert trace == [("refresh", "old-refresh"), ("persist", "fixture.json"), ("receipt", "confirmed" if persisted else "unknown")]
    states = lambda stage: [event.get("state") for event in events if event.get("stage") == stage]
    assert states("credential_persist") == ["running", "success" if persisted else "failed"]
    assert states("credential_confirm") == (["running", "success"] if persisted else [])


def test_added_credential_report_failure_keeps_single_refresh_and_success():
    trace = []

    def report(**event):
        if event.get("stage") in {"credential_persist", "credential_confirm"}:
            trace.append(event["stage"])
            raise RuntimeError("模拟阶段记录失败")

    with patch.object(service, "_load_credential", return_value=({}, "fixture.json", "old-refresh")), patch.object(
        service, "_request_refresh", return_value={"access_token": "fresh", "refresh_token": "rotated", "expires_in": 3600}
    ) as request, patch.object(service, "_persist_refreshed_credential") as persist:
        result = service._perform_refresh("fixture.json", report=report, persist_pending=False, sync_sub2api=False)
    assert result["ok"] is True
    assert request.call_count == 1 and persist.call_count == 1
    assert trace == ["credential_persist", "credential_persist", "credential_confirm", "credential_confirm"]


@pytest.mark.parametrize(("stage", "state"), [
    ("credential_persist", "running"), ("credential_persist", "success"),
    ("credential_confirm", "running"), ("credential_confirm", "success"),
])
def test_post_response_diagnostic_cancellation_cannot_interrupt_rotated_credential_settlement(stage, state):
    trace = []

    def report(**event):
        if event.get("stage") == stage and event.get("state") == state:
            raise service.OperationCancelled("诊断回调已收到取消，必须先保存旋转凭据")

    with patch.object(service, "_load_credential", return_value=({}, "fixture.json", "old-refresh")), patch.object(
        service, "_request_refresh", side_effect=lambda *a, **k: trace.append("request") or {
            "access_token": "fresh", "refresh_token": "rotated", "expires_in": 3600,
        }
    ), patch.object(service, "_persist_refreshed_credential", side_effect=lambda *a, **k: trace.append("persist")):
        result = service._perform_refresh("fixture.json", report=report, persist_pending=False, sync_sub2api=False,
            post_response_fence=lambda: trace.append("fence"),
            on_remote_receipt=lambda **event: trace.append(event["outcome"]))
    assert result["ok"] is True
    assert trace == ["request", "fence", "persist", "confirmed"]
