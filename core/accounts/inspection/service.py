"""账号巡检：本地 JWT 检查、按需刷新及同会话套餐查询。"""
from __future__ import annotations

import math
import time
from config.schema import get_config_snapshot
from core.operations import executor as account_operation_executor
from core.accounts.liveness import service as live_check_service
from core.accounts.plans import service as plan_check_service
from core.operations import run_log as task_run_log
from core.storage import accounts
from core.storage.accounts import inspections as store
from core.storage.operations import bulk_facts
from core.operations import task_gateway
from core.operations.diagnostics.adapters import accounts_health
from core.accounts.plans.client import normalize_token, decode_jwt_payload_unverified
from core.operations.runtime import OperationCancelled
from core.operations.phase_reporting import report_phase

CONFIG_ALLOWLIST={**live_check_service.LIVE_CONFIG_ALLOWLIST,**plan_check_service.PLAN_CONFIG_ALLOWLIST}


def token_needs_refresh(token, now=None):
    """只读 JWT exp；格式错误、缺失、过期均需要刷新。"""
    if not isinstance(token,str):
        return True
    parts=normalize_token(token).split('.')
    if len(parts) != 3 or not all(parts):
        return True
    payload=decode_jwt_payload_unverified(normalize_token(token))
    exp=payload.get('exp') if isinstance(payload,dict) else None
    return isinstance(exp,bool) or not isinstance(exp,(int,float)) or not math.isfinite(exp) or exp <= (time.time() if now is None else now)


def _handle(context):
    if not store.reserve_pipeline(context):
        raise task_gateway.OperationLeaseUnavailable("本轮巡检并发已满，稍后继续")
    context.checkpoint()
    report_phase(context.report, stage="preflight", state="running", message="正在读取账号并检查本地 AT 有效期")
    account=accounts.get_account(context.account_id)
    if account is None:
        report_phase(context.report, stage="preflight", state="skipped", message="账号已删除，本次巡检未执行")
        for stage in ("network", "authenticate", "token"):
            report_phase(context.report, stage=stage, state="skipped", message="账号已删除，无需网络认证或 AT 刷新")
        report_phase(context.report, stage="plan_check", state="skipped", message="账号已删除，未执行套餐查询")
        return task_gateway.OperationResult.success({"inspection_outcome":"deleted_skipped","checked":False},message="账号已删除，本次跳过")
    if accounts.account_is_deactivated(account) or str(account.get("live_check_status") or "").strip().lower() == "deactivated":
        report_phase(context.report, stage="preflight", state="skipped", message="账号已标记为已废，本次巡检未执行")
        for stage in ("network", "authenticate", "token"):
            report_phase(context.report, stage=stage, state="skipped", message="账号已废，未申请网络、登录或刷新 AT")
        report_phase(context.report, stage="plan_check", state="skipped", message="账号已标记为已废，未执行套餐查询")
        return task_gateway.OperationResult.success({"inspection_outcome":"deactivated_skipped","checked":False,"error":"账号已标记为已废，本次跳过"},message="已废账号跳过")
    invalid=token_needs_refresh(account.get("access_token"))
    report_phase(context.report, stage="preflight", state="success", message="本地 AT 已检查，需刷新" if invalid else "本地 AT 有效期检查通过")
    if not invalid:
        report_phase(context.report, stage="network", state="skipped", message="本地 AT 未过期，本次无需网络请求")
        report_phase(context.report, stage="authenticate", state="skipped", message="本地 AT 未过期，本次无需重新认证")
        report_phase(context.report, stage="token", state="success", message="本地 JWT 有效期检查通过，未核验远端状态")
        report_phase(context.report, stage="plan_check", state="skipped", message="AT 本地有效，本次巡检无需刷新或查询套餐")
        return task_gateway.OperationResult.success({"inspection_outcome":"valid","checked":True,"invalid":False},message="AT 本地有效，无需网络请求")
    summary={"checked":True,"invalid":True}
    with context.lease(resource_family=context.resource_family, scope_kind="final"):
        snapshot={"email":account["email"],"token":str(account.get("access_token") or "")}
        plan_issues = []
        token_saved = False

        def write_result(result):
            nonlocal token_saved
            saved=store.save_liveness(context.account_id,result,fence=context.execution_fence,
                expected_email=snapshot["email"],expected_token=snapshot["token"])
            if not saved:
                raise task_gateway.OperationLeaseLost("新 AT 未确认持久化，停止后续套餐查询")
            if saved and result.get("ok") and result.get("access_token"):
                snapshot["token"]=str(result["access_token"])
                token_saved = True
            return saved

        def authenticated(result,session):
            context.checkpoint()
            write_result(result)
            plan_exception = None
            try:
                context.report(stage="plan_check",state="running",message="复用本次登录会话查询套餐")
                plan=plan_check_service._query_account_plan(email=snapshot["email"],access_token=snapshot["token"],
                    trigger="inspection",proxy=getattr(session,"proxy",None),timezone_offset_min="-",session=session,
                    config_snapshot=context.config_snapshot)
                context.checkpoint()
            except (task_gateway.OperationLeaseLost,OperationCancelled):
                raise
            except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
                raise
            except Exception as exc:
                plan_exception = exc
                plan={"ok":False,"error":task_run_log.redact_text(str(exc),500)}
            if plan.get("ok") is not True:
                plan_issues.append(accounts_health.plan_issue(plan, exception=plan_exception))
            write_failure = None
            try:
                if not store.save_plan(context.account_id,plan,fence=context.execution_fence,
                    expected_email=snapshot["email"],expected_token=snapshot["token"]):
                    write_failure = accounts_health.issue(
                        "plan_local_commit_failed", stage="plan_check", operation="plan_writeback", component="postgres",
                    )
                    plan={"ok":False,"error":"账号套餐结果未能保存"}
            except (task_gateway.OperationLeaseLost,OperationCancelled):
                raise
            except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
                raise
            except Exception as exc:
                # AT 已确认落库，套餐写回保留独立原因。
                write_failure = accounts_health.issue(
                    "plan_local_commit_failed", stage="plan_check", operation="plan_writeback",
                    component="postgres", exception=exc,
                )
                plan={"ok":False,"error":"套餐结果保存失败："+task_run_log.redact_text(str(exc),500)}
            if write_failure:
                plan_issues.append(write_failure)
            report_phase(context.report, stage="plan_check", state="success" if plan.get("ok") is True else "failed",
                         message="套餐结果已查询并保存" if plan.get("ok") is True else "套餐查询或结果保存未完成")
            result["plan_result"]={"ok":bool(plan.get("ok")),"error":task_run_log.redact_text(plan.get("error") or "",500)}
            return result

        queued=live_check_service.run_account_live_check_inline(account_id=context.account_id,email=account["email"],
            trigger="inspection",force_refresh=True,operation_context=context,config_snapshot=context.config_snapshot,
            on_authenticated=authenticated,result_writer=write_result,allow_missing_token=True)
        result=queued.get("result") or {"ok":False,"status":"rejected","error":queued.get("error") or "查活未能入队"}
        diagnostic = queued.get("diagnostic") or accounts_health.liveness_observation(
            queued.get("result") or queued, status="success" if result.get("ok") else "failed",
            refresh=True, diagnostics=live_check_service._safe_refresh_auth_diagnostics(result.get("auth_diagnostics")),
            writeback_ok=token_saved,
        )
        summary.update(live_ok=bool(result.get("ok")),inspection_outcome="refreshed" if result.get("ok") else result.get("status") or "failed")
        if result.get("ok"):
            plan = result.get("plan_result")
            if not plan:
                report_phase(context.report, stage="plan_check", state="skipped", message="当前登录驱动未提供可复用会话，未执行套餐查询")
                plan = {"ok":False,"error":"当前登录驱动未提供可复用的协议会话"}
                plan_issues.append(accounts_health.issue(
                    "inspection_no_reusable_session", stage="plan_check", operation="plan_check", component="openai",
                ))
            diagnostic = {**diagnostic, "issues": [*diagnostic.get("issues", []), *plan_issues]}
            if token_saved:
                diagnostic.setdefault("last_success", accounts_health.location("token", "token_refresh"))
            if result.get("plan_result"):
                diagnostic["last_observed_stage"] = "plan_check"
            summary["plan_ok"]=bool(plan.get("ok"))
            if not plan.get("ok"):
                summary["plan_error"]=task_run_log.redact_text(plan.get("error") or "套餐查询失败",1000)
        else:
            summary["error"]=task_run_log.redact_text(result.get("error") or "查活失败",2000)
        if result.get("reconcile_required"):
            return task_gateway.OperationResult.request_unknown(summary["error"],summary,diagnostic=diagnostic)
        if result.get("cancelled"):
            return task_gateway.OperationResult("cancelled",summary,"巡检已取消",summary.get("error"),diagnostic=diagnostic)
        return task_gateway.OperationResult("success" if result.get("ok") else "failed",summary,
            "AT 刷新完成" if result.get("ok") else "AT 刷新失败",summary.get("error"),diagnostic=diagnostic)


def cancel_inspection(inspection_id):
    from core.storage.operations import cancellation, common

    children=store.active_child_runs(int(inspection_id))
    reason="用户停止本次账号巡检"
    pending={run_id:status for run_id,status in children}
    while pending:
        with common._connect() as conn:
            cancelled=cancellation.cancel_runs_many(conn,[
                {"id":run_id,"expected_status":status,"reason":reason}
                for run_id,status in pending.items()
            ])
        changed={run_id for run_id,result in cancelled.items()
                 if result and result.get("cancel_skipped") and result["status"] in store.ACTIVE}
        if not changed:
            break
        # 排队到运行等竞争整批重读；只补原范围中的 CAS 漏项，不扩张后续 Run。
        pending={run_id:status for run_id,status in store.active_child_runs(int(inspection_id))
                 if run_id in changed}
    task_gateway._operation().reconcile_parent_task(int(inspection_id))
    task_gateway.notify_dispatch()
    return {"ok":True,"task_id":int(inspection_id)}


def _cancel_item(task):
    result=task_gateway.default_operation_cancel(task)
    if result.get("ok") and task.get("parent_task_id"):
        task_gateway._operation().reconcile_parent_task(int(task["parent_task_id"]))
    return result


def _retry_parent(task):
    data=task.get("data") or {}
    return start_inspection(workers=int(data.get("workers",3)),archived=data.get("archived","0"),
                            plus_scope=data.get("plus_scope", "all"), team_scope=data.get("team_scope", "all"))


def _cancel_parent(task):
    return cancel_inspection(task["id"])


def register_actions():
    task_gateway.register_operation_actions(store.ITEM_TYPE,
        retry_handler=task_gateway.default_operation_retry, cancel_handler=_cancel_item,
        terminate_handler=task_gateway.default_operation_terminate)
    task_gateway.register_operation_actions(store.PARENT_TYPE,retry_handler=_retry_parent,
        cancel_handler=_cancel_parent,terminate_handler=_cancel_parent)


def register_operation_handlers():
    task_gateway.register_operation_handler(store.ITEM_TYPE,_handle,config_allowlist=CONFIG_ALLOWLIST,
        cancel_handler=_cancel_item)
    register_actions()
    return True


def start_inspection(*,workers=None,archived="0",plus_scope="all",team_scope="all",idempotency_key=None):
    workers=min(16, account_operation_executor.configured_workers()) if workers is None else workers
    if type(workers) is not int or not 1 <= workers <= 16:
        raise ValueError("巡检并发必须为 1–16 的整数，实际并发同时受账号操作共享预算限制")
    config=task_gateway.normalize_config_snapshot(get_config_snapshot(),allowlist=CONFIG_ALLOWLIST)
    task_id,created=store.create_inspection(archived=archived, plus_scope=plus_scope, team_scope=team_scope,
                                          workers=workers, config_snapshot=config, idempotency_key=idempotency_key)
    if created:
        task_gateway.notify_dispatch()
    return {"id":task_id,"task_id":task_id,"created":created}


register_actions()
