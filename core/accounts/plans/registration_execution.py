"""复用注册任务线路同步查询套餐并报告原执行结果。"""
from __future__ import annotations


def check_registration_account_plan(
    owner,
    *,
    account_id: int,
    email: str,
    access_token: str,
    proxy: str,
    session=None,
    timezone_offset_min: str = "-",
    trigger: str = "registration_auto",
    config_snapshot: dict | None = None,
) -> dict:
    """用注册任务的同一代理同步查询套餐，返回后调用方才可释放代理租约。"""
    account_id = int(account_id)
    trigger = str(trigger or "registration_auto")
    if not owner.db.claim_account_plan_check(acc_id=account_id, trigger=trigger):
        return {"ok": False, "busy": True, "error": "该账号正在查询套餐"}
    task_id = owner.account_task_store.create_task(
        task_type="plan_check",
        account_id=account_id,
        email=str(email or "").strip(),
        trigger=trigger,
    )
    reporter = owner.TaskReporter(task_id)
    preflight_open = True
    writeback_diagnostic = {}
    try:
        if not owner.db.mark_account_plan_check_running(account_id):
            reporter.finish(
                status="cancelled",
                message="账号已删除或套餐查询状态已被重置",
                diagnostic=owner.accounts_health.stopped("preflight", "plan_check"),
            )
            return {"ok": False, "error": "账号已删除或套餐查询状态已被重置"}
        reporter.start(message="注册完成，开始自动查询套餐")
        reporter.stage("preflight", "success", "注册后套餐查询预检通过")
        preflight_open = False
        reporter.stage("network", "success", "复用注册任务网络线路")
        reporter.stage("plan_check", "running", "复用注册线路请求套餐接口")
        query_kwargs = {
            "account_id": account_id,
            "email": str(email or "").strip(),
            "access_token": str(access_token or "").strip(),
            "trigger": trigger,
            "proxy": str(proxy or "").strip(),
            "timezone_offset_min": str(timezone_offset_min or "-"),
        }
        if session is not None:
            query_kwargs["session"] = session
        if config_snapshot is not None:
            query_kwargs["config_snapshot"] = config_snapshot
        result = owner._query_account_plan(
            **query_kwargs,
        )
        owner._record_promotion_queries(reporter, result)
        owner._observe_plan_writeback(lambda: owner.db.update_account_plan_check(acc_id=account_id, result=result),
                                result=result, diagnostic=writeback_diagnostic)
        owner._log_plan_result(str(email or "").strip(), trigger, result)
        reporter.stage(
            "plan_check", "success" if result.get("ok") else "failed",
            "注册后套餐查询成功" if result.get("ok") else "注册后套餐查询失败",
            level="INFO" if result.get("ok") else "ERROR",
            detail={
                "http_status": result.get("http_status"),
                "current_plan_type": result.get("current_plan_type"),
                "plus_promo_kind": result.get("plus_promo_kind"),
                "account_promotions": result.get("account_promotions"),
            },
        )
        summary = owner._plan_result_summary(result)
        status = "success" if result.get("ok") else "failed"
        reporter.finish(
            status=status,
            message="注册后套餐查询成功" if result.get("ok") else "注册后套餐查询失败",
            error=result.get("error") if not result.get("ok") else None,
            result_summary=summary,
            diagnostic=owner.accounts_health.plan_observation(
                result, summary=summary, status=status, writeback=writeback_diagnostic,
            ),
            route={"network_route": "registration_proxy", "proxy_used": proxy},
            validation_method="access_token",
        )
        return result
    except Exception as exc:
        result = {
            "ok": False,
            "checked_at": owner.datetime.now().isoformat(timespec="seconds"),
            "error": f"{type(exc).__name__}: {str(exc)[:180]}",
        }
        from core.storage.accounts.credential_results import bind_exception

        result = bind_exception(result, exc)
        try:
            owner.db.update_account_plan_check(acc_id=account_id, result=result)
        except Exception:
            owner.logger.exception("[Plan] 写入同步查询异常状态失败: account_id=%s", account_id)
        owner.logger.exception("[Plan] 注册代理同步查询异常: %s", email)
        reporter.stage(
            "preflight" if preflight_open else "plan_check", "failed",
            "注册后套餐查询预检失败" if preflight_open else "注册后套餐查询异常",
            level="ERROR", detail={"error": result["error"]},
        )
        reporter.finish(
            status="failed",
            message="注册后套餐查询异常",
            error=result["error"],
            diagnostic=owner.accounts_health.plan_observation(
                writeback_diagnostic.get("result", result), summary={}, status="failed",
                stage="preflight" if preflight_open else "plan_check", exception=exc, writeback=writeback_diagnostic,
            ),
            route={"network_route": "registration_proxy", "proxy_used": proxy},
            validation_method="access_token",
        )
        return result
