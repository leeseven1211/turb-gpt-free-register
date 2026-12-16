"""查活结果投影、写回前的线路证据与终态报告。"""
from __future__ import annotations

from types import ModuleType


def attach_execution_result(entry: ModuleType, result, *, force_refresh, selected_refresh_driver, routes) -> None:
    if isinstance(result, dict):
        entry._attach_auth_projection(
            result,
            auth_method=str(
                result.get("auth_method")
                or result.get("live_check_driver")
                or ((selected_refresh_driver or "protocol") if force_refresh else "access_token")
            ),
        )
    if force_refresh and entry._refresh_result_is_unknown(result):
        result.update(entry._mark_refresh_reconcile_required(result))
    if selected_refresh_driver:
        result.setdefault("token_refresh_driver", selected_refresh_driver)
    result.update({
        "proxy_provider": routes.view.get("proxy_provider"),
        "proxy_region": routes.view.get("proxy_region"),
        "network_route": routes.view.get("network_route"),
        "proxy_used": routes.view.get("proxy_used"),
    })


def report_execution_finished(
    entry: ModuleType, result, *, email, reporter, routes, selected_refresh_driver,
    force_refresh, writeback_ok, probe_diagnostic, observe,
) -> None:
    if force_refresh:
        entry._report_refresh_finished(
            reporter, result, selected_refresh_driver, report_roxy_password=entry._report_roxy_password_evidence,
            report_protocol_refresh=entry._report_protocol_v2_refresh, cause_code_for=entry._safe_refresh_cause_code,
        )
    if result.get("ok"):
        if result.get("validation_method") == "access_token":
            entry._append_log(email, "[查活] 完成：账号正常，现有 accessToken 已通过在线验证")
        elif result.get("session_reused") or result.get("auth_method") == "session_cookie":
            entry._append_log(email, "[查活] 完成：账号正常，已通过登录会话获取有效 accessToken")
        else:
            entry._append_log(email, "[查活] 完成：账号正常，已重新登录刷新 accessToken")
    elif result.get("status") == "deactivated":
        entry._append_log(email, f"[查活] 完成：账号已废 {result.get('error') or ''}")
    else:
        entry._append_log(email, f"[查活] 完成：失败 {result.get('error') or ''}")
    final_status = "success" if result.get("ok") else (
        "deactivated" if result.get("status") == "deactivated"
        else "failed"
    )
    reporter.finish(
        status=final_status,
        message=(
            "账号正常，AT 在线验证成功"
            if result.get("ok") and result.get("validation_method") == "access_token"
            else "账号正常，已通过登录会话获取有效 AT"
            if result.get("ok") and (result.get("session_reused") or result.get("auth_method") == "session_cookie")
            else "账号正常，已重新登录刷新 AT"
            if result.get("ok")
            else "账号已确认停用"
            if final_status == "deactivated"
            else f"查活失败：{entry._safe_refresh_cause_code(result) or '认证未完成'}"
        ),
        error=result.get("error") if not result.get("ok") else None,
        result_summary=entry._live_terminal_summary(
            result, selected_refresh_driver, cause_code_for=entry._safe_refresh_cause_code,
            protocol_version_for=entry._refresh_protocol_version, diagnostics_for=entry._safe_refresh_auth_diagnostics,
        ),
        route={**routes.view, **{key: result.get(key) for key in ("network_route", "proxy_provider", "proxy_region", "proxy_used")}},
        validation_method=result.get("validation_method"),
        diagnostic=observe(result, final_status, stage="authenticate" if force_refresh else "access_token",
                           writeback_ok=writeback_ok, probe=probe_diagnostic),
    )


def append_legacy_log(entry: ModuleType, email: str, line: str, *, clear: bool = False) -> None:
    p = entry.log_path(email)
    p.parent.mkdir(parents=True, exist_ok=True)
    stamp = entry.datetime.now().strftime("%H:%M:%S")
    mode = "w" if clear else "a"
    with p.open(mode, encoding="utf-8") as f:
        f.write(f"{stamp} [INFO] {line}\n")
