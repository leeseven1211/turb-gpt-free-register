"""账号补全单次执行的计划、结果和父任务租约。"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class CompletionExecutionState:
    def __init__(
        self, entry, *, email, account_id, task_id, task_trigger, planned_steps, settings,
        initial_result_summary, context, reservation_held, step_labels, completion_plan,
    ):
        self.entry = entry
        self.email = email
        self.account_id = account_id
        self.task_id = task_id
        self.task_trigger = task_trigger
        self.planned_steps = planned_steps
        self.settings = settings
        self.context = context
        self.step_labels = step_labels
        self.completion_plan = completion_plan
        result_summary: dict[str, Any] = dict(initial_result_summary or {})
        result_summary["planned_steps"] = list(planned_steps)
        configured = result_summary.setdefault("configured_steps", [
            step for step in step_labels if bool(settings.get(f"{step}_enabled", step in planned_steps))
        ])
        result_summary.setdefault("required_steps", list(dict.fromkeys([*configured, *planned_steps])))
        result_summary.setdefault("blocked", [])
        self.task_store = (
            entry.operation_results.NativeTaskLifecycle(context)
            if context is not None else entry.account_task_store
        )
        self.reservation_held = (context is None) if reservation_held is None else bool(reservation_held)
        self.setup_observation: dict[str, Any] = {}

        self.boundary_code = None
        self.boundary_exception = None
        self.result_summary = result_summary

    def finish(self, current_task_id, **values):
        values["diagnostic"] = self.entry.completion_observation(
            self.result_summary, status=values["status"], setup=values.get("diagnostic") or self.setup_observation.get("diagnostic"),
            cause=self.boundary_code, exception=self.boundary_exception,
        )
        values["diagnostic"] = self.entry.marking_diagnostic(values["diagnostic"], self.result_summary)
        return self.task_store.finish_task(current_task_id, **values)

    def child_config(self, step: str) -> dict:
        context = self.context
        if context is None or not self.entry.operation_results.native_task_data(context).get("bulk_target_round_id"):
            return {}
        children = (context.config_snapshot or {}).get("child_execution") or {}
        frozen = children.get(step) if isinstance(children, Mapping) else None
        return {"config_snapshot": dict(frozen)} if isinstance(frozen, Mapping) else {}

    def refresh_completion_state(self) -> None:
        """终态按完整原始要求读回，续接剩余步骤不能丢掉已阻塞的缺项。"""
        result_summary = self.result_summary
        account = self.entry.db.get_account(int(self.account_id)) or {}
        current = self.completion_plan(account, self.settings)
        required = list(result_summary.get("required_steps") or [])
        current_blocked = [dict(item) for item in current.get("blocked") or [] if isinstance(item, Mapping)]
        missing = set(current.get("missing_steps") or []) | {item.get("step") for item in current_blocked}
        retained = [dict(item) for item in result_summary.get("blocked") or []
                    if isinstance(item, Mapping) and item.get("step") in missing]
        blocked = {str(item.get("step")): item for item in [*retained, *current_blocked]}
        result_summary["blocked"] = list(blocked.values())
        result_summary["pending_steps"] = [step for step in required if step in missing]
        result_summary["completed_steps"] = [step for step in required if step not in missing]
        result_summary["ready"] = not result_summary["pending_steps"] and not blocked

    def release_parent_reservation(self) -> None:
        if self.reservation_held:
            # 兼容调用可能仍持有进程内预留，原生调用受理时不占用该预留。
            self.entry.codex_retry_service.release(self.email)
            self.reservation_held = False
        if self.context is not None:
            # 使用 openai_interactive 的子任务续接前，父任务先释放数据库租约。
            self.context.release_lease()
