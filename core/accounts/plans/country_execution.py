"""按原执行范围逐国查询套餐与优惠。"""
from __future__ import annotations


def run_country_plan_checks(
    owner, *, account_id: int, email: str, access_token: str, trigger: str, proxy: str | None,
    timezone_offset_min: str, countries: list[str], reporter, operation_context,
    config_snapshot: dict | None, proxy_source: str | None, fence: dict | None = None,
    at_recovery=None, writeback_diagnostic: dict | None = None,
) -> dict:
    """逐国查询并立即保存结果，单国缺货或请求失败不会跳过后续国家。"""
    from core.proxy.account_routes import acquire_account_proxy
    from core.accounts.plans.countries import aggregate_country_results, now_iso
    from core.storage.accounts import plan_countries

    from config.countries import normalize_plan_check_countries
    countries = normalize_plan_check_countries(countries)
    include_checkout = owner._payment_methods_enabled(config_snapshot) and not str(trigger).startswith("registration")
    timeout = max(1, min(60, float(owner._snapshot_value(config_snapshot, "plan_check_timeout", 15))))
    attempts = max(1, min(4, int(owner._snapshot_value(config_snapshot, "plan_check_max_attempts", 2))))
    wait_timeout = float(owner._snapshot_value(
        config_snapshot, "country_wait_timeout", getattr(owner.proxy_cfg, "PLAN_CHECK_COUNTRY_WAIT_TIMEOUT", 60),
    ))
    rate_budget = (
        float(owner._snapshot_value(config_snapshot, "min_interval", .4))
        + float(owner._snapshot_value(config_snapshot, "jitter", .3))
    ) * (owner.configured_workers() + 1)
    budget = len(countries) * (wait_timeout + timeout * (attempts + 1) + 30 * (attempts - 1) + rate_budget + 35)
    if at_recovery is not None:
        budget += at_recovery.budget_seconds
    rows, progress = plan_countries.initialize_country_checks(
        account_id, countries, fence=fence, budget_seconds=budget,
        wait_seconds=wait_timeout, max_attempts=attempts,
    )
    countries = list(progress["countries"])
    attempts = progress["max_attempts"]
    any_plan_queried = False
    if at_recovery is not None and at_recovery.needs_refresh(access_token):
        refreshed = at_recovery.refresh(access_token, reason="token_missing" if not access_token else "token_local_expired")
        if refreshed:
            access_token = refreshed
        else:
            for country in countries:
                if progress["countries"][country]["pending"]:
                    rows, progress = plan_countries.update_country_progress(
                        account_id, country, progress, action="result", fence=fence,
                        result={"ok": False, "error": "自动刷新 AT 失败：" + at_recovery.summary.get("error", "认证未完成"), "checked_at": now_iso()},
                    )
    while any(state["pending"] for state in progress["countries"].values()):
        made_progress = False
        for country in countries:
            state = progress["countries"][country]
            if not state["pending"]:
                continue
            owner._checkpoint(operation_context, "逐国查询前检查取消状态")
            now = owner.time.time()
            expired = progress["deadline_at"] - now < 2
            exhausted = state["http_attempts"] >= attempts + state.get("auth_retry_allowance", 0)
            no_supply_budget = state["wait_used"] >= progress["wait_limit"]
            if expired or exhausted or no_supply_budget:
                error = "国家查询总期限已到" if expired else "该国家请求次数已耗尽" if exhausted else "该国库存暂缺，累计等待预算已耗尽"
                rows, progress = plan_countries.update_country_progress(
                    account_id, country, progress, action="result", fence=fence,
                    result={"ok": False, "error": error, "checked_at": now_iso()},
                )
                made_progress = True
                continue
            if state.get("retry_not_before", 0) > now:
                continue
            made_progress = True
            route = None
            answer = None
            plan_session = None
            reference = None
            rows, progress = plan_countries.update_country_progress(
                account_id, country, progress, action="wait_start", fence=fence, slice_seconds=5,
            )
            state = progress["countries"][country]
            try:
                reporter.stage("network", "running", f"正在申请 {country} 套餐查询线路")
                def report_wait(message, selected=country):
                    owner._checkpoint(operation_context, "等待国家代理时检查取消状态")
                    reporter.note(f"{selected} · {message}", stage="network")
                try:
                    # 切片持久化与进度上报已消耗的时间不能再次交给线路领取。
                    slice_timeout = min(state["wait_slice_deadline_at"], progress["deadline_at"]) - owner.time.time()
                    if slice_timeout <= 0:
                        raise TimeoutError("国家线路等待切片期限已到")
                    route = acquire_account_proxy(
                        account_id=account_id, email=email, purpose="plan-check", region=country,
                        source=proxy_source or owner._snapshot_value(config_snapshot, "route_source") or None,
                        allow_reuse=bool(owner._snapshot_value(
                            config_snapshot, "proxy_allow_reuse", getattr(owner.proxy_cfg, "PLAN_CHECK_PROXY_ALLOW_REUSE", True),
                        )),
                        reuse_limit=int(owner._snapshot_value(
                            config_snapshot, "proxy_reuse_limit", getattr(owner.proxy_cfg, "PLAN_CHECK_PROXY_REUSE_LIMIT", 3),
                        )),
                        timeout=slice_timeout,
                        cancel=lambda: owner._checkpoint(operation_context, "等待国家代理时检查取消状态"),
                        progress_callback=report_wait,
                    )
                    from core.accounts.operation_results import own_account_route
                    route = own_account_route(
                        operation_context, route, purpose="plan-check", actor_scope="owner_process",
                    )
                except TimeoutError:
                    rows, progress = plan_countries.update_country_progress(
                        account_id, country, progress, action="wait_timeout", fence=fence,
                    )
                    reporter.note(f"{country} 库存暂缺，继续其他国家后补试", stage="network")
                    continue
                rows, progress = plan_countries.update_country_progress(
                    account_id, country, progress, action="wait_end", fence=fence,
                )
                route_info = route.public_dict()
                actual_country = str(route_info.get("proxy_region") or getattr(route, "region", "") or "").upper()
                if actual_country != country:
                    raise ValueError(f"请求 {country} 出口，实际检测为 {actual_country or '未知'}，未执行该国查询；请使用支持指定国家的代理来源")
                reporter.resource("resource.acquired", message=f"已领取 {country} 查询线路", detail={**route_info, "country": country})
                reporter.stage("network", "success", f"{country} 查询线路已就绪")
                any_plan_queried = True
                reporter.stage("plan_check", "running", f"正在查询 {country} 套餐优惠")
                owner._checkpoint(operation_context)
                if not str(trigger or "").startswith(("registration", "manual_bulk")):
                    owner._wait_for_rate_slot(config_snapshot, deadline_at=progress["deadline_at"],
                                              operation_context=operation_context)
                owner._checkpoint(operation_context)
                remaining = progress["deadline_at"] - owner.time.time()
                if remaining < 2:
                    raise TimeoutError("国家查询总期限已到")
                rows, progress = plan_countries.update_country_progress(
                    account_id, country, progress, action="http_start", fence=fence,
                )
                remaining = progress["deadline_at"] - owner.time.time()
                if remaining < 2:
                    raise TimeoutError("国家查询总期限已到")
                # 一轮套餐请求仍可能附带一次额度请求，两次共用剩余期限。
                # 换线也共用 Run 中已冻结的套餐请求总次数。
                plan_session = owner._plan_check_session(route, account_id, email)
                plan_kwargs = ({"session": plan_session} if plan_session is not None
                               else {"proxy": route.proxy_url})
                from core.storage.accounts.credential_results import bind_result, capture_reference

                reference = capture_reference(owner.db.get_account(account_id), account_id=account_id,
                                              expected_token=access_token)
                answer = owner.check_account_plan(
                    access_token, **plan_kwargs, timezone_offset_min=timezone_offset_min,
                    timeout=min(timeout, remaining / 2), max_attempts=1, retry_delay=0,
                    deadline_at=progress["deadline_at"],
                    include_checkout=include_checkout, checkout_country=country,
                    checkout_checkpoint=lambda message: owner._checkpoint(operation_context, message),
                )
                answer = bind_result(answer, reference)
                answer.update({key: value for key, value in route_info.items() if key not in {"proxy_used", "proxy_url"}})
            except (owner.account_task_store.OperationLeaseLost, owner.OperationCancelled):
                raise
            except (
                owner.account_task_store.OperationSettlementPending,
                owner.account_task_store.OperationSettlementConflict,
                owner.account_task_store.OperationSettlementFenced,
            ):
                raise
            except Exception as exc:
                from core.storage.accounts.credential_results import bind_result

                answer = bind_result({"ok": False, "checked_at": now_iso(),
                                      "error": owner.sanitize_promotion_text(f"{type(exc).__name__}: {exc}")}, reference)
            finally:
                if plan_session is not None:
                    try:
                        plan_session.close()
                    except Exception:
                        pass
                if route is not None:
                    from core.accounts.operation_results import AccountRouteCleanup
                    if isinstance(route, AccountRouteCleanup):
                        route.record_cleanup_facts({
                            "operation_stage": "plan_country",
                            "completed_steps": [
                                code for code, state in progress["countries"].items() if not state["pending"]
                            ],
                            "observed_steps": [{
                                "country": country, "ok": bool(answer.get("ok")),
                                "http_status": answer.get("http_status"),
                                "local_business_writeback_confirmed": False,
                            }] if isinstance(answer, dict) else [],
                            "unexecuted_steps": [
                                code for code, state in progress["countries"].items()
                                if state["pending"] and (code != country or answer is None)
                            ],
                        })
                    route.release(reason=f"plan-check-{account_id}-{country}", **(
                        {"fault": True} if answer and answer.get("proxy_transport_failure") is True else {}
                    ))
            owner._checkpoint(operation_context, "保存国家查询结果前检查取消状态")
            state = progress["countries"][country]
            retry = (not answer.get("ok") and bool(answer.get("retryable"))
                     and answer.get("http_status") not in {401, 403, 429}
                     and state["http_attempts"] < attempts)
            delay = max(0, min(30, float(owner._snapshot_value(config_snapshot, "plan_check_retry_delay", 1.5)))) * state["http_attempts"] if retry else 0
            rows, progress = plan_countries.update_country_progress(
                account_id, country, progress, action="result", fence=fence,
                result=answer, retry=retry, retry_delay=min(30, delay),
            )
            records = [{**owner._plan_query_record(answer, phase="initial"), "country": country}]
            owner._record_promotion_queries(reporter, {**answer, "promotion_query_history": records})
            if (at_recovery is not None and answer.get("http_status") == 401
                    and not at_recovery.summary.get("attempted")):
                refreshed = at_recovery.refresh(access_token, reason="token_http_401")
                if refreshed:
                    access_token = refreshed
                    rows, progress = plan_countries.update_country_progress(
                        account_id, country, progress, action="auth_retry", fence=fence,
                    )
            query_detail = owner.result_presentation.country_query_detail(records[0])
            reporter.note(
                (f"{country} 套餐查询成功：{owner._plan_promotion_log_summary(answer)}"
                 if answer.get("ok") else f"{country} 套餐查询失败，继续其他国家"),
                stage="plan_check", level="INFO" if answer.get("ok") else "WARNING",
                detail={**query_detail, "error": owner.sanitize_promotion_text(answer.get("error"))},
            )
        if not made_progress:
            pending = [state for state in progress["countries"].values() if state["pending"]]
            if pending:
                # 领取立即超时也尊重原切片截止，轮转期间保持取消响应且不忙循环。
                wake_at = min(progress["deadline_at"], *(state["retry_not_before"] for state in pending))
                owner._checkpoint(operation_context, "国家补试等待时检查取消状态")
                owner.time.sleep(max(.01, min(.25, wake_at - owner.time.time())))
    history = [record for state in progress["countries"].values() for record in state["history"]]
    result = aggregate_country_results(rows)
    result["promotion_query_history"] = history
    if at_recovery is not None and at_recovery.summary:
        result["auto_refresh_at"] = at_recovery.summary
    if writeback_diagnostic is None:
        writeback_diagnostic = {}
    owner._observe_plan_writeback(
        lambda: plan_countries.save_country_summary(account_id, result, fence=fence),
        result=result, diagnostic=writeback_diagnostic,
    )
    message = owner.result_presentation.country_completion_message(owner._REPORTING_OWNER, result, countries, rows)
    task_status = ("partial_success" if result["ok"] and (result["plan_check_partial"] or owner._checkout_summary(result)["checkout_failed_count"])
                   else "success" if result["ok"] else "failed")
    if any_plan_queried:
        reporter.stage(
            "plan_check",
            "success" if result["ok"] else "failed",
            message,
            detail=owner.result_presentation.country_completion_detail(result, rows, task_status),
        )
    summary = owner._plan_result_summary(result)
    reporter.finish(status=task_status, message=message,
                    error=result.get("error"), result_summary=summary, validation_method="access_token",
                    diagnostic=owner.accounts_health.plan_observation(
                        result, summary=summary, status=task_status,
                        recovery=getattr(at_recovery, "diagnostic", None),
                        run_id=getattr(operation_context, "run_id", None), writeback=writeback_diagnostic,
                    ))
    return result


def _interrupted_country_result(account_id: int, error_result: dict, *, fence: dict | None) -> dict:
    from core.storage.accounts.plan_countries import finish_unfinished_countries
    from core.accounts.plans.countries import aggregate_country_results
    rows = finish_unfinished_countries(account_id, status=error_result.get("status") or "failed", error=error_result["error"], fence=fence)
    result = aggregate_country_results(rows)
    result.update(error_result)
    result["promotion_query_history"] = [
        {"phase": "initial", "country": row["country"], "ok": row.get("status") == "success",
         "http_status": row.get("http_status"), "checked_at": row.get("checked_at")}
        for row in rows
    ]
    return result
