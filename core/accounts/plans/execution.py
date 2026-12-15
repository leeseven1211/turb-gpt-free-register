"""编排套餐查询预检、请求、结果写回及失败收尾。"""
from __future__ import annotations

from . import route_cleanup


def run_plan_check(
    owner,
    *,
    account_id: int,
    email: str,
    access_token: str,
    trigger: str,
    proxy: str | None,
    timezone_offset_min: str,
    task_id: int | None = None,
    operation_context=None,
    release_queue_slot: bool = False,
    config_snapshot: dict | None = None,
    proxy_source: str | None = None,
    countries: list[str] | None = None,
    finish_operation: bool = True,
    diagnostic_result: dict | None = None,
    at_recovery=None,
) -> dict:
    account_route = None
    result = None
    reporter = owner._ReporterAdapter(task_id, operation_context, finish_operation=finish_operation,
                                diagnostic_result=diagnostic_result)

    writeback_diagnostic = {}

    def observe(value, summary, status, *, stage=None, exception=None):
        if writeback_diagnostic:
            value = writeback_diagnostic["result"]
            summary = owner._plan_result_summary(value)
        return owner.accounts_health.plan_observation(
            value, summary=summary, status=status, stage=stage, exception=exception,
            recovery=getattr(at_recovery, "diagnostic", None), run_id=getattr(operation_context, "run_id", None),
            writeback=writeback_diagnostic,
        )
    preflight_open = True
    failure_stage = "preflight"
    multi_country = bool(countries) and not str(trigger).startswith("registration")
    fence = None
    if multi_country:
        from core.storage.accounts import plan_countries
    try:
        if multi_country:
            fence = getattr(operation_context, "execution_fence", None)
        owner._checkpoint(operation_context)
        if multi_country:
            marked = plan_countries.mark_country_task_running(account_id, fence=fence)
        else:
            marked = owner.db.mark_account_plan_check_running(account_id)
        if not marked:
            reporter.finish(
                status="cancelled",
                message="账号已删除或套餐查询状态已被重置",
                diagnostic=owner.accounts_health.stopped("preflight", "plan_check"),
            )
            return {"ok": False, "error": "账号已删除或套餐查询状态已被重置"}
        reporter.start(message="开始查询账号套餐")
        # 预检只覆盖本地任务/账号状态和冻结的选路配置；网络租约单独计入
        # network，避免线路申请异常被错误归到 plan_check。
        reporter.stage("preflight", "success", "套餐查询预检通过")
        preflight_open = False

        if multi_country:
            return owner._run_country_plan_checks(
                account_id=account_id, email=email, access_token=access_token, trigger=trigger,
                proxy=proxy, timezone_offset_min=timezone_offset_min, countries=countries,
                reporter=reporter, operation_context=operation_context,
                config_snapshot=config_snapshot, proxy_source=proxy_source, fence=fence,
                at_recovery=at_recovery, writeback_diagnostic=writeback_diagnostic,
            )

        if at_recovery is not None and at_recovery.needs_refresh(access_token):
            refreshed = at_recovery.refresh(access_token, reason="token_missing" if not access_token else "token_local_expired")
            if refreshed:
                access_token = refreshed
            else:
                result = {"ok": False, "error": "自动刷新 AT 失败：" + at_recovery.summary.get("error", "认证未完成"),
                          "auto_refresh_at": at_recovery.summary, "checked_at": owner.datetime.now().isoformat(timespec="seconds")}
                owner._observe_plan_writeback(lambda: owner.db.update_account_plan_check(acc_id=account_id, result=result),
                                        result=result, diagnostic=writeback_diagnostic)
                summary = owner._plan_result_summary(result)
                reporter.finish(status="failed", message="套餐自动刷新 AT 失败", error=result["error"], result_summary=summary,
                                diagnostic=observe(result, summary, "failed", stage="refresh_token"))
                return result

        from core.proxy.account_routes import acquire_account_proxy
        owner._checkpoint(operation_context, "套餐查询申请线路前检查取消状态")
        route_kwargs = {
            "account_id": account_id,
            "email": email,
            "purpose": "plan-check",
            "explicit_proxy": proxy,
            "progress_callback": lambda message: reporter.note(message, stage="network"),
        }
        if operation_context is not None:
            route_kwargs["cancel"] = lambda: owner._checkpoint(operation_context, "套餐查询等待线路时检查取消状态")
        if isinstance(config_snapshot, dict) and "proxy_allow_reuse" in config_snapshot:
            route_kwargs["allow_reuse"] = bool(config_snapshot["proxy_allow_reuse"])
        if isinstance(config_snapshot, dict):
            route_kwargs["reuse_limit"] = int(config_snapshot.get("proxy_reuse_limit", 3))
        selected_source = proxy_source or owner._snapshot_value(config_snapshot, "route_source")
        if selected_source:
            route_kwargs["source"] = selected_source
        failure_stage = "network"
        reporter.stage("network", "running", "正在申请套餐查询线路")
        account_route = acquire_account_proxy(**route_kwargs)
        from core.accounts.operation_results import own_account_route
        account_route = own_account_route(
            operation_context, account_route, purpose="plan-check", actor_scope="owner_process",
        )
        reporter.resource(
            "resource.acquired",
            message="已选择套餐查询线路",
            stage="network",
            detail=account_route.public_dict(),
        )
        reporter.stage("network", "success", "套餐查询线路已就绪")

        failure_stage = "plan_check"
        reporter.stage("plan_check", "running", "请求 ChatGPT 套餐接口")
        owner._checkpoint(operation_context, "请求套餐接口前检查取消状态")
        from core.accounts.plans.query_execution import query_plan_with_account_session

        result = query_plan_with_account_session(
            owner,
            route=account_route,
            account_id=account_id, email=email,
            access_token=access_token,
            trigger=trigger,
            proxy=account_route.proxy_url,
            timezone_offset_min=timezone_offset_min,
            config_snapshot=config_snapshot,
            include_checkout=(not str(trigger).startswith("registration")
                              and owner._payment_methods_enabled(config_snapshot)),
            checkout_country=account_route.public_dict().get("proxy_region") or getattr(account_route, "region", None),
            checkout_checkpoint=lambda message: owner._checkpoint(operation_context, message),
        )
        if countries == [] and not str(trigger).startswith("registration"):
            result.update(plan_check_countries=[], plan_check_partial=False)
        result.update({
            key: value
            for key, value in account_route.public_dict().items()
            if key not in {"proxy_mode", "network_route", "proxy_used"} or not result.get(key)
        })
        owner._record_promotion_queries(reporter, result)
        if (at_recovery is not None and result.get("http_status") == 401
                and not at_recovery.summary.get("attempted")):
            route_cleanup.release_before_at_refresh(account_route, result, account_id)
            account_route = None
            refreshed = at_recovery.refresh(access_token, reason="token_http_401")
            if refreshed:
                owner._checkpoint(operation_context)
                reporter.stage("network", "running", "AT 已刷新，重新申请套餐查询线路")
                account_route = acquire_account_proxy(**route_kwargs)
                account_route = own_account_route(
                    operation_context, account_route, purpose="plan-check", actor_scope="owner_process",
                )
                reporter.resource("resource.acquired", message="已领取 AT 刷新后的套餐查询线路", detail=account_route.public_dict())
                reporter.stage("network", "success", "套餐补查线路已就绪")
                reporter.stage("plan_check", "running", "使用新 AT 补查套餐")
                previous_history = result.get("promotion_query_history", [])
                result = query_plan_with_account_session(
                    owner, route=account_route,
                    account_id=account_id, email=email, access_token=refreshed, trigger=trigger, proxy=account_route.proxy_url,
                    timezone_offset_min=timezone_offset_min, config_snapshot=config_snapshot,
                    include_checkout=owner._payment_methods_enabled(config_snapshot),
                    checkout_country=account_route.public_dict().get("proxy_region") or getattr(account_route, "region", None),
                    checkout_checkpoint=lambda message: owner._checkpoint(operation_context, message),
                )
                owner._record_promotion_queries(reporter, result)
                result["promotion_query_history"] = previous_history + result.get("promotion_query_history", [])
                result.update({key: value for key, value in account_route.public_dict().items() if key != "proxy_url"})
        if at_recovery is not None and at_recovery.summary:
            result["auto_refresh_at"] = at_recovery.summary
        if countries == [] and not str(trigger).startswith("registration"):
            result.update(plan_check_countries=[], plan_check_partial=False)
        from core.storage.accounts.credential_results import bind_fence

        bind_fence(result, getattr(operation_context, "execution_fence", None))
        owner._observe_plan_writeback(lambda: owner.db.update_account_plan_check(acc_id=account_id, result=result),
                                result=result, diagnostic=writeback_diagnostic)
        owner._log_plan_result(email, trigger, result)
        task_status = (
            "partial_success" if result.get("ok") and owner._checkout_summary(result)["checkout_failed_count"]
            else "success" if result.get("ok") else "failed"
        )
        reporter.stage(
            "plan_check", "success" if result.get("ok") else "failed",
            f"套餐查询成功：{owner._plan_promotion_log_summary(result)}" if result.get("ok") else "套餐查询失败",
            level="INFO" if result.get("ok") else "ERROR",
            detail={
                "http_status": result.get("http_status"),
                "current_plan_type": result.get("current_plan_type"),
                "plus_promo_kind": result.get("plus_promo_kind"),
                "account_promotions": result.get("account_promotions"),
                **({"partial_success": True} if task_status == "partial_success" else {}),
            },
        )
        summary = owner._plan_result_summary(result)
        reporter.finish(
            status=task_status,
            message=(f"套餐查询成功：{owner._plan_promotion_log_summary(result)}" + owner._checkout_message(result))
            if result.get("ok") else "套餐查询失败",
            error=result.get("error") if not result.get("ok") else None,
            result_summary=summary,
            diagnostic=observe(result, summary, task_status),
            route=account_route.public_dict() if account_route is not None else None,
            validation_method="access_token",
        )
        return result
    except owner.account_task_store.OperationLeaseLost:
        # Native lease loss must be fenced by the gateway as request_unknown.
        raise
    except owner.OperationCancelled as exc:
        result = {
            "ok": False,
            "status": "cancelled",
            "checked_at": owner.datetime.now().isoformat(timespec="seconds"),
            "error": str(exc) or "套餐查询任务已取消",
            "cancelled": True,
        }
        if at_recovery is not None and at_recovery.summary:
            result["auto_refresh_at"] = at_recovery.summary
        if multi_country:
            result = owner._interrupted_country_result(account_id, result, fence=fence)
        try:
            if multi_country:
                plan_countries.save_country_summary(account_id, result, fence=fence)
            else:
                owner.db.update_account_plan_check(acc_id=account_id, result=result)
        except owner.account_task_store.OperationLeaseLost:
            raise
        except (owner.account_task_store.OperationSettlementPending, owner.account_task_store.OperationSettlementConflict, owner.account_task_store.OperationSettlementFenced):
            raise
        except Exception:
            owner.logger.exception("[Plan] 取消状态写回失败: account_id=%s", account_id)
        if preflight_open:
            reporter.note("套餐查询在预检完成前取消", stage="preflight", level="WARNING", detail={"cancelled": True})
        summary = owner._plan_result_summary(result)
        reporter.finish(status="cancelled", message="套餐查询任务已取消", error=result["error"], result_summary=summary,
                        diagnostic=observe(result, summary, "cancelled", stage=failure_stage))
        return result
    except (owner.account_task_store.OperationSettlementPending, owner.account_task_store.OperationSettlementConflict, owner.account_task_store.OperationSettlementFenced):
        raise
    except Exception as exc:
        result = {
            "ok": False,
            "checked_at": owner.datetime.now().isoformat(timespec="seconds"),
            "error": f"{type(exc).__name__}: {str(exc)[:180]}",
        }
        from core.storage.accounts.credential_results import bind_exception, bind_fence

        result = bind_fence(bind_exception(result, exc), getattr(operation_context, "execution_fence", None))
        if at_recovery is not None and at_recovery.summary:
            result["auto_refresh_at"] = at_recovery.summary
        if multi_country:
            result = owner._interrupted_country_result(account_id, result, fence=fence)
        try:
            if multi_country:
                plan_countries.save_country_summary(account_id, result, fence=fence)
            else:
                owner.db.update_account_plan_check(acc_id=account_id, result=result)
        except owner.account_task_store.OperationLeaseLost:
            raise
        except (owner.account_task_store.OperationSettlementPending, owner.account_task_store.OperationSettlementConflict, owner.account_task_store.OperationSettlementFenced):
            raise
        except Exception:
            owner.logger.exception("[Plan] 写入后台查询异常状态失败: account_id=%s", account_id)
        owner.logger.exception("[Plan] 后台查询异常: %s", email)
        reporter.stage(
            failure_stage, "failed",
            "套餐查询预检失败" if preflight_open else "套餐查询线路申请失败" if failure_stage == "network" else "套餐查询后台执行异常",
            level="ERROR", detail={"error": result["error"]},
        )
        summary = owner._plan_result_summary(result)
        reporter.finish(
            status="failed",
            message="套餐查询后台执行异常",
            error=result["error"],
            route=account_route.public_dict() if account_route is not None else None,
            validation_method="access_token",
            result_summary=summary,
            diagnostic=observe(result, summary, "failed", stage=failure_stage, exception=exc),
        )
        return result
    finally:
        if account_route is not None:
            route_cleanup.release_after_plan_check(account_route, result, account_id)
        if release_queue_slot:
            owner._QUEUE_SLOTS.release()
