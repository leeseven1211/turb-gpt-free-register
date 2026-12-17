"""套餐查询单次请求、注册复查与账号会话适配。"""
from __future__ import annotations


def _query_account_plan(
    owner,
    *,
    email: str,
    access_token: str,
    trigger: str,
    proxy: str | None,
    timezone_offset_min: str,
    session=None,
    config_snapshot: dict | None = None,
    include_checkout: bool = False,
    checkout_country: str | None = None,
    checkout_checkpoint=None,
    account_id: int | None = None,
) -> dict:
    """执行套餐查询和新注册账号复查，不负责队列/数据库状态流转。"""
    from core.storage.accounts.credential_results import bind_result, capture_reference, request_result

    reference = None
    if account_id is not None:
        reference = capture_reference(owner.db.get_account(account_id), account_id=account_id,
                                      expected_token=access_token)
    is_registration = str(trigger or "").startswith("registration")
    if not is_registration:
        owner._wait_for_rate_slot(config_snapshot)
    query_kwargs = {
        "proxy": proxy,
        "timezone_offset_min": timezone_offset_min,
    }
    if config_snapshot is not None:
        try:
            timeout = max(
                1.0,
                min(60.0, float(owner._snapshot_value(config_snapshot, "plan_check_timeout", 15.0) or 15.0)),
            )
        except (TypeError, ValueError):
            timeout = 15.0
        try:
            max_attempts = max(
                1,
                min(4, int(owner._snapshot_value(config_snapshot, "plan_check_max_attempts", 2) or 1)),
            )
        except (TypeError, ValueError):
            max_attempts = 2
        try:
            retry_delay = max(
                0.0,
                min(30.0, float(owner._snapshot_value(config_snapshot, "plan_check_retry_delay", 1.5) or 0.0)),
            )
        except (TypeError, ValueError):
            retry_delay = 1.5
        query_kwargs.update({
            "timeout": timeout,
            "max_attempts": max_attempts,
            "retry_delay": retry_delay,
        })
    if session is not None:
        query_kwargs["session"] = session
    if include_checkout and not str(trigger).startswith("registration"):
        query_kwargs.update(include_checkout=True, checkout_country=checkout_country,
                            checkout_checkpoint=checkout_checkpoint)
    result = request_result(lambda: owner.check_account_plan(access_token, **query_kwargs), reference)
    observations = [(reference, result)]
    query_history = [owner._plan_query_record(result, phase="initial")]

    recheck_delay = owner._registration_recheck_delay(config_snapshot)
    should_recheck = (
        trigger == "registration_auto"
        and recheck_delay > 0
        and bool(result.get("ok"))
        and str(result.get("current_plan_type") or "").lower() == "free"
        and not bool(result.get("plus_promo_eligible", result.get("plus_trial_eligible")))
    )
    if should_recheck:
        owner.logger.info("[Plan] 新账号暂未发现 Plus 优惠，%.1fs 后复查一次: %s", recheck_delay, email)
        owner.time.sleep(recheck_delay)
        recheck_kwargs = {
            "proxy": proxy,
            "timezone_offset_min": timezone_offset_min,
            "max_attempts": 1,
        }
        if config_snapshot is not None:
            try:
                recheck_kwargs["timeout"] = max(
                    1.0,
                    min(60.0, float(owner._snapshot_value(config_snapshot, "plan_check_timeout", 15.0) or 15.0)),
                )
                recheck_kwargs["retry_delay"] = max(
                    0.0,
                    min(30.0, float(owner._snapshot_value(config_snapshot, "plan_check_retry_delay", 1.5) or 0.0)),
                )
            except (TypeError, ValueError):
                recheck_kwargs.update({"timeout": 15.0, "retry_delay": 1.5})
        if session is not None:
            recheck_kwargs["session"] = session
        recheck_reference = None
        if account_id is not None:
            recheck_reference = capture_reference(owner.db.get_account(account_id), account_id=account_id,
                                                  expected_token=access_token)
        recheck_result = request_result(lambda: owner.check_account_plan(access_token, **recheck_kwargs),
                                        recheck_reference, observations=observations)
        observations.append((recheck_reference, recheck_result))
        reference = recheck_reference
        query_history.append(owner._plan_query_record(recheck_result, phase="registration_recheck"))
        if recheck_result.get("ok"):
            result = recheck_result
        else:
            owner.logger.warning(
                "[Plan] 新账号资格复查失败，保留首次成功结果: %s, %s",
                email,
                recheck_result.get("error") or "未知错误",
            )
    result["promotion_query_history"] = query_history
    return bind_result(result, reference, observations=observations)


def _plan_check_session(owner, route, account_id: int, email: str):
    """仅只读复用完整长期设备档案，缺失或不可用时沿用默认查询路径。"""
    if owner.os.getenv("TURB_PLAN_REUSE_REGISTRATION_PROFILE", "1") != "1":
        return None
    try:
        from core.accounts.device_profile_service import resolve_account_device_identity
        from core.auth.protocol.session import BrowserSession

        identity = resolve_account_device_identity(
            int(account_id),
            str(email or ""),
            target_kernel="protocol",
            allow_backfill=False,
            touch=False,
        )
        if identity is None:
            return None
        return BrowserSession(
            proxy=route.proxy_url,
            detect_exit_geo=False,
            identity=identity,
            preserve_identity=True,
        )
    except Exception:
        owner.logger.warning("[Plan] 账号档案不可用，沿用默认查询路径")
        return None


def query_plan_with_account_session(
    owner,
    *,
    route,
    account_id: int,
    email: str,
    **query_kwargs,
) -> dict:
    """单国查套餐与 401 刷新补查共用的账号设备会话包装，并在结束后安全关闭。"""
    plan_session = None
    session_factory = getattr(owner, "_plan_check_session", None)
    if route is not None and callable(session_factory):
        try:
            plan_session = session_factory(route, account_id, email)
        except Exception:
            plan_session = None
    if plan_session is not None:
        query_kwargs["session"] = plan_session
    try:
        return owner._query_account_plan(
            account_id=account_id,
            email=email,
            **query_kwargs,
        )
    finally:
        if plan_session is not None:
            close_fn = (
                getattr(plan_session, "close", None)
                or getattr(getattr(plan_session, "session", None), "close", None)
            )
            if callable(close_fn):
                try:
                    close_fn()
                except Exception:
                    pass
