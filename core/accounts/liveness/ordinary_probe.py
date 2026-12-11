"""普通查活通过保存的 AT 探测在线状态。"""
from __future__ import annotations

from collections.abc import Callable
from types import ModuleType


def _probe_saved_access_token(
    entry: ModuleType,
    *,
    saved_access_token: str,
    saved_claims: dict,
    proxy: str | None,
    email: str,
    selected_live_check_driver: str | None,
    operation_context,
    auth_context_recorder,
    reporter,
    acquire_retry_route: Callable[[int], str],
    acquire_explicit_route: Callable[[], str],
    current_route: Callable[[], dict],
    publish_result: Callable[[dict], None],
) -> tuple[dict, dict]:
    """返回探测结果和原诊断，当前线路的所有权由执行方维护。"""
    result = None
    last_probe_error = ""
    last_probe_error_category = None
    last_probe_http_status = None
    probe_diagnostic = None
    if saved_access_token:
        probe_attempts = 4 if proxy is None else 1
        entry._append_log(email, "[查活] 优先验证现有 accessToken；有效则无需重复发送邮箱验证码")
        for attempt in range(1, probe_attempts + 1):
            entry._checkpoint(operation_context)
            selected_proxy = acquire_retry_route(attempt) if proxy is None else acquire_explicit_route()
            reporter.stage(
                "access_token",
                "running",
                message="优先在线验证现有 AT；有效则不发送邮箱验证码",
                detail={
                    "attempt_no": attempt,
                    "token_expires_at": saved_claims.get("token_expires_at"),
                },
            )
            probe = entry.run_probe(
                driver=selected_live_check_driver,
                probe=entry.check_account_plan,
                token=saved_access_token,
                proxy=selected_proxy,
                email=email,
                max_attempts=1,
                browser_probe=entry._browser_live_check_probe,
                context_recorder=auth_context_recorder,
                route_context=current_route(),
            )
            try:
                last_probe_http_status = int(probe.get("http_status"))
            except (TypeError, ValueError):
                last_probe_http_status = None
            last_probe_error_category = probe.get("error_category")
            probe_diagnostic = probe
            if probe.get("ok"):
                result = {
                    "ok": True,
                    "status": "live",
                    "checked_at": entry.datetime.now().isoformat(timespec="seconds"),
                    "http_status": last_probe_http_status or 200,
                    "access_token": saved_access_token,
                    "session": {
                        "account": {"planType": probe.get("current_plan_type")},
                    },
                    "proxy_used": selected_proxy or None,
                    "validation_method": "access_token",
                    "live_check_driver": probe.get("live_check_driver") or selected_live_check_driver,
                }
                publish_result(result)
                entry._append_log(
                    email,
                    f"[查活] accessToken 验证成功：HTTP {probe.get('http_status') or 200} "
                    f"plan={probe.get('current_plan_type') or 'unknown'}",
                )
                reporter.stage(
                    "access_token",
                    "success",
                    message="AT 在线验证成功",
                    detail={
                        "http_status": probe.get("http_status") or 200,
                        "plan": probe.get("current_plan_type") or "unknown",
                    },
                )
                break

            unusable_code = entry.detect_account_unusable_text(
                f"{probe.get('error') or ''} {probe.get('response_preview') or ''}"
            )
            if unusable_code:
                result = {
                    "ok": False,
                    "status": "deactivated",
                    "checked_at": entry.datetime.now().isoformat(timespec="seconds"),
                    "error": unusable_code,
                    "http_status": last_probe_http_status,
                    "validation_method": "access_token",
                    "error_category": probe.get("error_category"),
                    "live_check_driver": probe.get("live_check_driver") or selected_live_check_driver,
                }
                break

            entry._append_log(
                email,
                f"[查活] accessToken 验证未通过（{attempt}/{probe_attempts}）："
                f"{str(probe.get('error') or '未知错误')[:220]}",
            )
            last_probe_error = str(probe.get("error") or "现有 accessToken 无法验证")[:220]
            reporter.note(
                stage="access_token",
                level="WARNING",
                message=f"AT 在线验证未通过（{attempt}/{probe_attempts}）",
                detail={
                    "http_status": probe.get("http_status"),
                    "error_category": probe.get("error_category"),
                    "error": probe.get("error"),
                },
            )
            if not entry._token_probe_retryable(probe) or attempt >= probe_attempts:
                entry._append_log(email, "[查活] 现有 Token 无法确认状态；不会自动登录，请单独点击“刷新AT”")
                break

        if result is None:
            probe_driver = probe.get("live_check_driver") or selected_live_check_driver
            reporter.stage(
                "access_token", "failed", "AT 在线验证未通过",
                level="ERROR",
                detail={
                    "http_status": last_probe_http_status,
                    "error_category": last_probe_error_category,
                    "error": last_probe_error,
                },
            )
            result = {
                "ok": False,
                "status": "failed",
                "checked_at": entry.datetime.now().isoformat(timespec="seconds"),
                "error": "现有 accessToken 已过期或失效，请点击“刷新AT”",
                "http_status": last_probe_http_status,
                "validation_method": "access_token",
                "probe_error": last_probe_error,
                "error_category": probe.get("error_category"),
                "live_check_driver": probe_driver,
                "token_expired": bool(
                    probe.get("token_expired") is True
                    or probe.get("needs_live_check") is True
                    or saved_claims.get("token_expired") is True
                ),
                "needs_live_check": bool(probe.get("needs_live_check")),
            }
    else:
        result = {
            "ok": False,
            "status": "failed",
            "checked_at": entry.datetime.now().isoformat(timespec="seconds"),
            "error": "账号没有 accessToken，请点击“刷新AT”后再查活",
            "validation_method": "access_token",
        }
        publish_result(result)
        probe_diagnostic = {"error": "access_token_missing"}
        reporter.stage("access_token", "failed", result["error"], level="ERROR", detail={"validation_method": "access_token"})

    return result, probe_diagnostic


def _browser_live_check_probe(
    *,
    token: str,
    proxy: str | None,
    email: str | None = None,
    context_recorder=None,
    route_context: dict | None = None,
) -> dict:
    """延迟加载 Roxy AT probe，避免 current 路径提前初始化浏览器依赖。"""
    from core.accounts.liveness.roxy.probe import run_probe

    return run_probe(
        token=token,
        proxy=proxy,
        email=email,
        context_recorder=context_recorder,
        route_context=route_context,
    )
