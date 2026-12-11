"""单次 Codex 授权的阶段状态、进度和终态回执。"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from core.codex.route_cleanup import _RouteCleanup
from core.operations import run_log as task_run_log, task_gateway
from core.operations.diagnostics.adapters import codex as diagnostics
from core.operations.runtime import CancellationToken
from core.storage.operations import runtime as operation_task_store


@dataclass
class OAuthExecution:
    run_id: int
    execution_id: str
    current: dict[str, Any]
    email: str
    account_id: int
    task_trigger: str
    token: CancellationToken
    settlement_context: task_gateway.OperationHandlerContext
    lease_guard: task_gateway.OperationLease | None = None
    lease_token: str = ""
    route_cleanup: _RouteCleanup | None = None
    preflight_open: bool = True
    network_open: bool = False
    browser_open: bool = False
    remote_intent_started: bool = False
    remote_receipt_state: str | None = None
    workspace_target: dict[str, Any] | None = None
    snapshot: dict[str, Any] = field(default_factory=dict)
    driver: str = ""
    diagnostic_mode: bool = False
    result: dict[str, Any] = field(default_factory=lambda: {
        "status": "failed", "ok": False, "message": "OAuth 未返回结果",
    })
    oauth_observer: diagnostics.OAuthObservation = field(default_factory=lambda: diagnostics.OAuthObservation())
    observed_writeback: bool | None = None
    observed_readback: bool | None = None

    def report(self, **event):
        stage = str(event.get("stage") or "event")
        task_run_log.set_current_stage(
            stage,
            task_id=int(self.current.get("task_id")) if self.current.get("task_id") else None,
            run_id=self.run_id,
        )
        persisted = operation_task_store.append_runtime_event(self.run_id, **event)
        if isinstance(persisted, dict):
            task_run_log.set_current_stage(
                stage,
                event_id=persisted.get("event_id", persisted.get("id")),
                event_uuid=persisted.get("event_uuid"),
                source_event_id=persisted.get("source_event_id"),
                source_system=persisted.get("source_system"),
                main_step_id=persisted.get("main_step_id"),
            )
        return persisted

    def finish(
        self,
        status: str,
        *,
        message: str = "",
        error: str | None = None,
        summary: Mapping[str, Any] | None = None,
        diagnostic_control: str | None = None,
    ) -> bool:
        values = dict(summary or {})
        values.setdefault("execution_id", self.execution_id)
        values.setdefault("lease_owner", self.execution_id)
        diagnostic = self.oauth_observer.finish(self.result, status=status, summary=values, writeback=self.observed_writeback,
                                           readback=self.observed_readback, control=diagnostic_control)
        self.settlement_context.finish(status=status, message=message, error=error, result_summary=values,
                                  diagnostic=diagnostic)
        return True
