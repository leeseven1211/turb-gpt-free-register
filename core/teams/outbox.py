"""Team 出站事件投递、启动恢复和历史排队任务收尾。"""
from __future__ import annotations

import logging
from collections.abc import Mapping
from contextvars import ContextVar

from core.operations import task_gateway as gateway
from core.operations.runtime import OperationCancelled
from core.operations.phase_reporting import report_phase
from core.teams import diagnostics
from core.teams.errors import TeamError
from core.teams import execution_common, execution_recovery, submission

logger = logging.getLogger("core.teams.execution")
_OUTBOX_KINDS = (
    "team_probe", "team_sync", "team_reverify", "team_permission_verify",
    "team_join_request", "team_join_target",
)
_OUTBOX_ROUND = ContextVar("team_outbox_round_diagnostic", default=None)


def _attach_outbox_result(kind: str, payload: Mapping, submitted: Mapping, *, conn):
    store = execution_common._store()
    task_id, run_id = int(submitted["task_id"]), int(submitted["run_id"])
    if kind == "team_probe":
        probe = store.get_probe(int(payload["probe_id"]), conn=conn)
        if probe and not probe.get("task_id"):
            store.update_probe(probe["id"], status="queued", task_id=task_id, run_id=run_id, conn=conn)
    elif kind == "team_join_request":
        request_id = payload.get("request_id") or payload.get("join_request_id")
        if request_id:
            store.update_join_request(int(payload["team_id"]), int(request_id),
                                      changes={"task_id": task_id, "run_id": run_id}, conn=conn)
    elif kind == "team_join_target" and payload.get("invitation_id"):
        invitation = store.get_invitation(int(payload["team_id"]), int(payload["invitation_id"]), conn=conn)
        if invitation and not invitation.get("last_run_id"):
            store.update_invitation(int(payload["team_id"]), int(payload["invitation_id"]),
                                    changes={"last_task_id": task_id, "last_run_id": run_id,
                                             "execution_status": "queued"}, conn=conn)


def process_pending_outbox(*, limit: int = 100, admitted=None) -> int:
    """按准确租约消费，重复投递只复用原 Task/Run，不另建调度线程。"""
    store = execution_common._store()
    processed = 0
    observation = _OUTBOX_ROUND.get()
    if observation is not None:
        observation["observed"] = True
    for event in store.claim_outbox(limit=limit, kinds=list(_OUTBOX_KINDS)):
        if admitted is not None and not admitted():
            # 未处理的已领取事件由原租约超时后接管，不在失去执行权后继续写入。
            break
        if observation is not None:
            observation["claimed_count"] += 1
        try:
            payload = dict(event.get("payload") or {})
            payload.setdefault("dedupe_key", event["dedupe_key"])
            with store.transaction() as conn:
                submitted = submission.enqueue_operation(conn, str(event["kind"]), payload)
                _attach_outbox_result(str(event["kind"]), payload, submitted, conn=conn)
                if not store.complete_outbox(event["id"], event["lease_token"],
                                              result={"task_id": submitted["task_id"],
                                                      "run_id": submitted["run_id"]}, conn=conn):
                    raise TeamError("team_execution_lost", "出站任务租约已变化", retryable=True)
            processed += 1
        except OperationCancelled:
            if store.complete_outbox(event["id"], event["lease_token"], result={"cancelled": True}):
                processed += 1
            elif observation is not None:
                observation["failed_count"] += 1
        except Exception as exc:
            if observation is not None:
                observation["failed_count"] += 1
            code = str(getattr(exc, "code", "team_outbox_store_failed"))
            store.release_outbox(event["id"], event["lease_token"],
                                 error={"code": code, "type": type(exc).__name__}, delay_seconds=5)
            logger.warning("Team 出站任务稍后重试：outbox_id=%s code=%s", event["id"], code)
    if processed:
        gateway.notify_dispatch()
    if observation is not None:
        observation["processed_count"] = processed
    return processed


def wake_outbox() -> None:
    """兼容已有调用方，显式唤醒也不创建业务任务。"""
    from core.storage.teams.notifications import signal_change
    with execution_common._store().transaction() as conn:
        signal_change(conn)


def ensure_outbox_drain() -> dict:
    """兼容旧入口。旧任务只由原调度器接管一次。"""
    wake_outbox()
    return {"accepted": True, "reused": True}


def recover_pending(runtime_logger=None) -> int:
    store = execution_common._store()
    store.init()
    execution_recovery.reconcile_execution_projections(recover=True)
    processed = process_pending_outbox()
    if runtime_logger is not None:
        runtime_logger.info("Team 持久任务恢复完成：outbox=%s", processed)
    return processed


def _drain(context):
    context.checkpoint()
    report_phase(context.report, stage="dispatch", state="running", message="正在恢复任务投影并投递待处理 Team 事件")
    observation = {"observed": False, "claimed_count": 0, "failed_count": 0, "processed_count": 0}
    observation_scope = _OUTBOX_ROUND.set(observation)
    try:
        execution_recovery.reconcile_execution_projections(recover=True)
        process_pending_outbox()
    except (OperationCancelled, gateway.OperationLeaseLost, gateway.OperationLeaseUnavailable,
            *gateway.SETTLEMENT_CONTROL_ERRORS):
        raise
    except Exception as exc:
        report_phase(context.report, stage="dispatch", state="failed", message="本轮 Team 事件投递未完成")
        exc.operation_diagnostic = diagnostics.failure(execution_common._error_info(exc, "dispatch"), "dispatch", exception=exc)
        raise
    finally:
        _OUTBOX_ROUND.reset(observation_scope)
    if observation["failed_count"]:
        report_phase(context.report, stage="dispatch", state="failed", message="本轮部分 Team 出站事件尚未投递，已保留原重试", detail=observation)
    elif observation["observed"]:
        report_phase(context.report, stage="dispatch", state="success" if observation["claimed_count"] else "skipped",
                     message="本轮 Team 出站事件已处理完成" if observation["claimed_count"] else "本轮没有待投递 Team 事件，任务投影恢复已完成", detail=observation)
    else:
        report_phase(context.report, stage="dispatch", message="本轮投递未提供可确认的过程观察")
    # 历史常驻 Run 在升级后只收尾一次。未完成事件仍留在持久队列。
    if observation["failed_count"]:
        return gateway.OperationResult("partial_success", observation, "未投递的事件已交给后台重试")
    return gateway.OperationResult.success(observation, message="Team 出站维护已交接")
