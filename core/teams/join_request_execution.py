"""Team 批量加入请求的结果聚合与固定名单执行。"""
from __future__ import annotations

import logging

from core.operations import task_gateway as gateway
from core.operations.runtime import OperationCancelled
from core.operations.phase_reporting import report_phase
from core.storage.teams import execution_tasks as task_storage
from core.teams import diagnostics
from core.teams import execution_common, submission

logger = logging.getLogger("core.teams.execution")


def _join_result_items(context, team_id, request_id):
    from core.storage.teams import repository

    with repository.transaction() as conn:
        rows = task_storage.join_result_rows(conn, team_id, request_id, context.task_id, context.run_id)
    selected = diagnostics.selected_runs(row.get("run_id") for row in rows)
    items = []
    for row in rows:
        accepted = row["acceptance_status"] in {"accepted", "reused"}
        status = row["execution_status"] if accepted else row["acceptance_status"]
        run = selected.get(row.get("run_id"))
        if (accepted and run and run["task_id"] == row["task_id"] and run["team_id"] == team_id
                and run["task_type"] == "team_join"
                and str(run["data"].get("invitation_id")) == str(row["invitation_id"])
                and (row["acceptance_status"] == "reused" or (
                    run["parent_task_id"] == context.task_id
                    and str(run["data"].get("parent_run_id")) == str(context.run_id)))):
            items.append(diagnostics.item_for_child(run))
        else:
            items.append({"status": status, "reason_code": row.get("reason_code")})
    return items


def _join_request(context):
    data = execution_common._data(context)
    request_id = int(data.get("request_id") or data["join_request_id"])
    team_id = int(data["team_id"])
    store = execution_common._store()
    try:
        context.checkpoint()
        report_phase(context.report, stage="state_check", state="running", message="正在核对固定的加入请求目标")
        store.update_join_request(team_id, request_id, changes={
            "status": "running", "task_id": context.task_id, "run_id": context.run_id,
        })
        pending = store.get_pending_join_items(request_id, limit=100)
        if pending:
            report_phase(context.report, stage="dispatch", state="running", message="正在持久受理本轮加入目标及子任务")
        for item in pending:
            context.checkpoint()
            with store.transaction() as conn:
                execution_common._validate_gateway_fence(context, conn)
                store.accept_join_item(team_id, request_id, int(item["ordinal"]),
                                       task_factory=submission.enqueue_operation, conn=conn)
        request = store.get_join_request(team_id, request_id)
        counts = request.get("counts") or {}
        if int(counts.get("pending_count") or 0):
            return context.defer(delay_seconds=0, reason="waiting_child", stage="state_check")
        report_phase(context.report, stage="state_check", state="success", message="固定加入请求目标均已完成本地受理核对")
        dispatch_counts = {key: int(counts.get(key) or 0) for key in ("accepted_count", "reused_count", "skipped_count", "failed_count")}
        if dispatch_counts["failed_count"]:
            report_phase(context.report, stage="dispatch", state="failed", message="部分加入目标未能完成本地受理，具体原因见固定名单", detail=dispatch_counts)
        elif dispatch_counts["accepted_count"] or dispatch_counts["reused_count"]:
            report_phase(context.report, stage="dispatch", state="success", message="加入目标已受理或复用，具体业务结果由各子任务确认", detail=dispatch_counts)
        else:
            report_phase(context.report, stage="dispatch", state="skipped", message="本轮没有可执行加入目标，未创建或复用加入子任务", detail=dispatch_counts)
        # 逐账号执行由各自父任务协调，集合父任务只汇总当前固定回执。
        summary = store.summarize_join_execution(team_id, request_id)
        if summary["active_count"]:
            store.update_join_request(team_id, request_id, changes={
                "status": "waiting", "waiting_reason_code": "waiting_child",
            })
            return context.defer(delay_seconds=execution_common._WAIT_SECONDS, reason="waiting_child", stage="dispatch")
        failed = int(counts.get("failed_count") or 0) + int(summary["failed_count"])
        status = "partial_success" if failed else "success"
        store.update_join_request(team_id, request_id, changes={
            "status": status, "waiting_reason_code": None,
        })
        try:
            items = _join_result_items(context, team_id, request_id)
            detail = diagnostics.detail_reference("child_runs", context.task_id, context.run_id,
                                                  team_id=team_id, join_request_id=request_id)
            observation = diagnostics.aggregate_observation(items, detail_ref=detail, component="team")
        except Exception as exc:
            logger.warning("Team 加入请求明细诊断读取失败：异常类型=%s", type(exc).__name__)
            observation = {"issues": [diagnostics.problem(diagnostics.GAP, component="diagnostics")]}
        return gateway.OperationResult(status, {"team_id": team_id, "join_request_id": request_id},
                                       "Team 加入请求处理完成", diagnostic=observation)
    except OperationCancelled:
        store.update_join_request(team_id, request_id, changes={"status": "cancelled"})
        raise
    except gateway.SETTLEMENT_CONTROL_ERRORS:
        raise
    except Exception as exc:
        store.update_join_request(team_id, request_id, changes={"status": "failed"})
        return execution_common._failure(context, exc, "state_check")
