"""路由共享上下文和账号操作入口。"""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from flask import Flask

from core.codex import operation_service as codex_operation_service
from core.operations import action_service


@dataclass
class WebUIContext:
    """Explicit dependencies shared by route groups."""

    app: Flask
    logger: logging.Logger
    prepared_downloads: dict[str, dict[str, Any]] = field(default_factory=dict)

    def put_prepared_download(
        self,
        content: bytes,
        filename: str,
        mimetype: str = "application/zip",
    ) -> str:
        now = time.time()
        # Prune short-lived downloads before adding the next one.
        for key, value in list(self.prepared_downloads.items()):
            if now - float(value.get("created_at") or 0) > 600:
                self.prepared_downloads.pop(key, None)
        download_id = uuid.uuid4().hex
        self.prepared_downloads[download_id] = {
            "content": bytes(content),
            "filename": filename,
            "mimetype": mimetype,
            "created_at": now,
        }
        return download_id

    def enqueue_codex_retry(self, email: str, *, trigger: str = "manual") -> dict:
        """Compatibility name for the unified Codex operation coordinator."""
        return codex_operation_service.submit(email, trigger=trigger)

    def enqueue_account_setup(
        self,
        account_id: int,
        *,
        trigger: str = "manual_account_setup",
        steps: set[str] | tuple[str, ...] | list[str] | None = None,
        task_type: str | None = None,
        operation: str | None = None,
        replay_mode: str | None = None,
    ) -> dict:
        """委托共享账号协调器，保留现有入口与配置捕获。"""
        from config.account import completion_settings
        from core.accounts import operation_coordinator
        from webui import runtime
        kwargs = {
            "trigger": trigger,
            "steps": steps,
            "task_type": task_type,
            "operation": operation,
            "snapshot_bundle": runtime._runtime_execution_settings(completion_settings()),
            "register_handlers": runtime._register_runtime_handlers,
            "operation_logger": self.logger,
        }
        normalized_replay_mode = str(replay_mode or "").strip().lower()
        if normalized_replay_mode in {"strict", "compatible"}:
            kwargs["replay_mode"] = normalized_replay_mode
        return operation_coordinator.enqueue_account_setup(
            account_id, **kwargs,
        )

    def enqueue_account_completion(
        self,
        account_id: int,
        *,
        trigger: str = "manual_account_completion",
    ) -> dict:
        """委托共享账号协调器，保留现有入口与配置捕获。"""
        from config.account import completion_settings
        from core.accounts import operation_coordinator
        from webui import runtime
        return operation_coordinator.enqueue_account_completion(
            account_id, trigger=trigger,
            snapshot_bundle=runtime._runtime_execution_settings(completion_settings()),
            register_handlers=runtime._register_runtime_handlers, operation_logger=self.logger,
        )

    def retry_account_task_result(self, task_id: int) -> tuple[dict, int]:
        """兼容旧入口，历史任务重跑由动作应用层持有。"""
        return action_service.retry_legacy_account_task(task_id, operation_logger=self.logger)
