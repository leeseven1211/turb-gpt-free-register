"""合成任务调度与重启恢复采样。"""
from __future__ import annotations

import threading
import time
import uuid
from typing import Any


def _run_dispatch_benchmark(
    *,
    operation: Any,
    task_gateway: Any,
    executor: Any,
    account_ids: list[int],
    workers: int,
    queue_tasks: int,
) -> dict[str, Any]:
    """Exercise congestion and dispatcher restart with real durable rows."""
    from tools.benchmarks.performance_wait import _create_native_runs, _wait_for_success, _wait_until
    from core.operations.task_gateway import OperationResult
    from tools.benchmarks.performance_metrics import phase_metrics

    task_type = f"performance.synthetic.{uuid.uuid4().hex}"
    token = uuid.uuid4().hex
    main_batch = operation.create_runtime_batch(
        batch_type="performance_synthetic",
        title="Synthetic no-network dispatcher benchmark",
        requested_count=queue_tasks,
        trigger="performance_check",
        data={"synthetic": True, "network": "none"},
    )
    recovery_count = max(4, min(queue_tasks, workers * 2))
    recovery_batch = operation.create_runtime_batch(
        batch_type="performance_synthetic_recovery",
        title="Synthetic dispatcher restart recovery",
        requested_count=recovery_count,
        trigger="performance_check_restart",
        data={"synthetic": True, "network": "none", "restart": True},
    )

    enqueue_times: dict[int, float] = {}
    handler_entered: dict[int, float] = {}
    completion_times: dict[int, float] = {}
    phase_by_run: dict[int, str] = {}
    errors: list[str] = []
    main_ids = _create_native_runs(
        task_gateway=task_gateway,
        batch_id=int(main_batch["id"]),
        account_ids=account_ids,
        task_type=task_type,
        phase="main",
        count=queue_tasks,
        token=token,
        enqueue_times=enqueue_times,
        phase_by_run=phase_by_run,
    )
    main_set = set(main_ids)
    recovery_ids: list[int] = []
    release_gate = threading.Event()
    state_lock = threading.RLock()
    main_done = threading.Event()
    recovery_done = threading.Event()
    active = 0
    max_active = 0
    phase_completed = {"main": 0, "recovery": 0}
    phase_targets = {"main": len(main_ids), "recovery": 0}

    def synthetic_operation_handler(context: Any) -> OperationResult:
        """Run a no-network body after the durable helper claims the run."""
        nonlocal active, max_active
        run_id = int(context.run_id)
        # register_operation_handler invokes this callback only after its
        # shared executor wrapper and atomic PostgreSQL claim have succeeded.
        entered_at = time.perf_counter()
        phase = phase_by_run.get(run_id, "unknown")
        with state_lock:
            handler_entered[run_id] = entered_at
            active += 1
            max_active = max(max_active, active)
        try:
            context.report(
                stage="preflight",
                message="synthetic no-network handler started",
                detail={"synthetic": True, "network": "none", "phase": phase},
            )
            if not release_gate.wait(timeout=30.0):
                raise TimeoutError("synthetic congestion gate timed out")
            # Keep several real executor handlers overlapped long enough for
            # the observed maximum concurrency to be meaningful.
            time.sleep(0.05)
            result = OperationResult.success(
                {"synthetic": True, "network": "none", "phase": phase},
                message="synthetic no-network handler complete",
            )
        except Exception as exc:
            with state_lock:
                errors.append(f"run {run_id}: {type(exc).__name__}: {exc}")
            result = OperationResult.failed(
                "synthetic no-network handler failed",
                {"synthetic": True, "network": "none", "phase": phase},
            )

        # Finish inside the handler so completion_times is recorded only after
        # the durable terminal write has committed, not merely when the body
        # returns to the dispatcher wrapper.
        try:
            context.finish(result)
            with state_lock:
                completion_times[run_id] = time.perf_counter()
                phase_completed[phase] = phase_completed.get(phase, 0) + 1
                if phase == "main" and phase_completed[phase] >= phase_targets[phase]:
                    main_done.set()
                if phase == "recovery" and phase_completed[phase] >= phase_targets[phase]:
                    recovery_done.set()
            return result
        finally:
            with state_lock:
                active -= 1

    if task_gateway.dispatcher_status().get("alive"):
        raise RuntimeError("性能检查发现已有 durable dispatcher；拒绝接管运行中 worker")
    if int(executor.status().get("accepted") or 0) != 0:
        raise RuntimeError("性能检查发现 shared executor 已有未完成任务")

    dispatcher_started = False
    handler_registered = False
    try:
        task_gateway.register_operation_handler(
            task_type,
            synthetic_operation_handler,
            source_systems=("native_operations",),
        )
        handler_registered = True
        dispatcher_started = bool(
            task_gateway.start_dispatcher(
                interval_seconds=0.01,
                batch_size=max(queue_tasks, workers),
            )
        )
        if not dispatcher_started:
            raise RuntimeError("性能检查未能启动独占 durable dispatcher")
        task_gateway.notify_dispatch()

        expected_active = min(workers, len(main_ids))
        congestion_snapshot: dict[str, Any] = {}

        def observe_congestion() -> bool:
            queued = operation.list_queued_runs(limit=max(100, queue_tasks * 2))
            queued_ids = {int(row["id"]) for row in queued if row.get("id") is not None}
            with state_lock:
                active_now = active
                entered_now = len(set(handler_entered) & main_set)
            if active_now >= expected_active and bool(queued_ids & main_set):
                congestion_snapshot.update(
                    {
                        "observed": True,
                        "active_handlers": active_now,
                        "handler_entries_after_durable_claim": entered_now,
                        "queued_backlog": len(queued_ids & main_set),
                        "executor": executor.status(),
                    }
                )
                return True
            return False

        if not _wait_until(observe_congestion, timeout=15.0, interval=0.02):
            queued = operation.list_queued_runs(limit=max(100, queue_tasks * 2))
            with state_lock:
                congestion_snapshot = {
                    "observed": False,
                    "active_handlers": active,
                    "handler_entries_after_durable_claim": len(set(handler_entered) & main_set),
                    "queued_backlog": len(
                        {int(row["id"]) for row in queued if row.get("id") is not None} & main_set
                    ),
                    "executor": executor.status(),
                }
            raise RuntimeError(f"没有观察到真实 durable 队列拥堵: {congestion_snapshot}")

        # Release only after all available executor slots and a durable queued
        # backlog were observed. The wait values below therefore include the
        # actual congestion interval rather than a deterministic sample list.
        release_gate.set()
        if not main_done.wait(timeout=30.0):
            raise RuntimeError("synthetic main dispatcher runs 未在期限内完成")
        main_statuses = _wait_for_success(operation, main_ids, timeout=10.0)
        if errors:
            raise RuntimeError(f"synthetic main handler errors: {errors}")

        if not _wait_until(
            lambda: int(executor.status().get("accepted") or 0) == 0,
            timeout=10.0,
            interval=0.02,
        ):
            raise RuntimeError(f"shared executor 未在主负载后归零: {executor.status()}")
        task_gateway.unregister_operation_handler(task_type)
        handler_registered = False
        if not task_gateway.stop_dispatcher(timeout=5.0):
            raise RuntimeError("主负载后的 durable dispatcher 未停止")
        dispatcher_started = False

        # Queue the recovery rows while the scanner is stopped. They are
        # durable PostgreSQL rows, so restart recovery is verified by observing
        # those same IDs transition to success after a new scanner thread.
        recovery_ids = _create_native_runs(
            task_gateway=task_gateway,
            batch_id=int(recovery_batch["id"]),
            account_ids=account_ids,
            task_type=task_type,
            phase="recovery",
            count=recovery_count,
            token=token,
            enqueue_times=enqueue_times,
            phase_by_run=phase_by_run,
        )
        phase_targets["recovery"] = len(recovery_ids)
        recovery_set = set(recovery_ids)
        queued_while_stopped = {
            int(row["id"])
            for row in operation.list_queued_runs(limit=max(100, recovery_count * 2))
            if row.get("id") is not None
        } & recovery_set
        if queued_while_stopped != recovery_set:
            raise RuntimeError(
                "dispatcher 停止期间 durable recovery rows 不完整: "
                f"{len(queued_while_stopped)}/{len(recovery_set)}"
            )

        task_gateway.register_operation_handler(
            task_type,
            synthetic_operation_handler,
            source_systems=("native_operations",),
        )
        handler_registered = True
        restarted = bool(
            task_gateway.start_dispatcher(
                interval_seconds=0.01,
                batch_size=max(recovery_count, workers),
            )
        )
        if not restarted:
            raise RuntimeError("durable dispatcher recovery restart 未启动新 scanner")
        dispatcher_started = True
        task_gateway.notify_dispatch()
        if not recovery_done.wait(timeout=30.0):
            raise RuntimeError("synthetic recovery runs 未在期限内完成")
        recovery_statuses = _wait_for_success(operation, recovery_ids, timeout=10.0)
        if errors:
            raise RuntimeError(f"synthetic recovery handler errors: {errors}")

        if not task_gateway.stop_dispatcher(timeout=5.0):
            raise RuntimeError("recovery 后的 durable dispatcher 未停止")
        dispatcher_started = False
        task_gateway.unregister_operation_handler(task_type)
        handler_registered = False

        main_metrics = phase_metrics(main_ids, completion_times, handler_entered, enqueue_times)
        recovery_metrics = phase_metrics(recovery_ids, completion_times, handler_entered, enqueue_times)
        with state_lock:
            observed_max_active = max_active
            observed_errors = list(errors)
        return {
            "load_type": "synthetic_no_network",
            "handler": "shared_executor + durable task_gateway",
            "network_calls": 0,
            "workers": workers,
            "concurrency": {
                "configured_limit": workers,
                "max_active_observed": observed_max_active,
                "within_limit": observed_max_active <= workers,
            },
            "congestion": congestion_snapshot,
            "main": {"statuses": main_statuses, **main_metrics},
            "restart_recovery": {
                "queued_while_dispatcher_stopped": len(queued_while_stopped),
                "queued_expected": len(recovery_set),
                "dispatcher_restarted": True,
                "all_completed": all(status == "success" for status in recovery_statuses.values()),
                "statuses": recovery_statuses,
                **recovery_metrics,
            },
            "errors": observed_errors,
        }
    finally:
        release_gate.set()
        if handler_registered:
            task_gateway.unregister_operation_handler(task_type)
        if dispatcher_started:
            task_gateway.stop_dispatcher(timeout=5.0)
