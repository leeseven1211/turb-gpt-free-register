"""会话初始化回归的离线网络阻断与无状态预检替身。"""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.auth.protocol import login_steps
from tests.storage_support.protocol_shared_steps import assert_no_database_io


EMAIL = "session-order@example.test"
ROUTE = "http://synthetic-route.invalid:8080"


@pytest.fixture(autouse=True)
def no_external_io(monkeypatch):
    import socket
    import subprocess
    import requests
    from core.network import wreq_transport

    attempts = []

    def forbidden(*_args, **_kwargs):
        attempts.append(True)
        raise AssertionError("会话初始化回归禁止外部 I/O")

    for owner, name in (
        (socket, "create_connection"), (socket.socket, "connect"),
        (subprocess, "run"), (subprocess, "Popen"),
        (requests.sessions.Session, "request"), (wreq_transport.WreqHttpSession, "request"),
    ):
        monkeypatch.setattr(owner, name, forbidden)
    with assert_no_database_io():
        yield
    assert attempts == []


def fake_session():
    return SimpleNamespace(proxy=ROUTE, session=SimpleNamespace(close=Mock()))


def configure_preflight(monkeypatch, sessions, events):
    create = Mock(side_effect=sessions)
    monkeypatch.setattr(login_steps, "BrowserSession", create)
    monkeypatch.setattr(login_steps, "_warm_protocol_login_context", lambda session: events.append((session, "warm")))
    monkeypatch.setattr(login_steps, "get_csrf_token", lambda session: events.append((session, "csrf")) or "csrf")
    monkeypatch.setattr(login_steps, "human_delay", Mock())
    monkeypatch.setattr(login_steps, "probe_auth_session", lambda session: events.append((session, "probe")))
    monkeypatch.setattr(login_steps, "signin_openai", lambda session, *_a: events.append((session, "signin")) or "authorize")
    monkeypatch.setattr(login_steps, "time", SimpleNamespace(sleep=Mock()))
    return create


def control_signal(kind):
    from core.auth.state_machine import CancellationRequested
    from core.operations import task_gateway
    from core.operations.runtime import OperationCancelled

    if kind == "cleanup":
        return task_gateway.OperationResourceCleanupPending(cleanup=object(), resource_identity="fixture-route")
    classes = {
        "cancelled": OperationCancelled,
        "cancellation": CancellationRequested,
        "lease_lost": task_gateway.OperationLeaseLost,
        "pending": task_gateway.OperationSettlementPending,
        "conflict": task_gateway.OperationSettlementConflict,
        "fenced": task_gateway.OperationSettlementFenced,
    }
    return classes[kind]("synthetic reset initialization stopped")
