"""按当前认证结果和请求回执协调 Roxy 兜底。"""
from __future__ import annotations

from types import ModuleType


def execute_browser_fallback(
    entry: ModuleType, result, *, force_refresh, selected_refresh_driver, refresh_boundary,
    saved_access_token, completion_auth, config_snapshot, activate_debug, reporter, email,
    routes, auth_context_recorder, refresh_authenticated_hook, invoke_refresh,
):
    no_mail_roxy_fallback = (
        force_refresh and selected_refresh_driver in {"protocol", "protocol_v2", "protocol_v3"}
        and entry._refresh_result_is_no_mail(result)
    )
    mailbox_roxy_fallback = (
        force_refresh and selected_refresh_driver in {"protocol", "protocol_v2", "protocol_v3"}
        and entry._refresh_result_is_temporary_mailbox_failure(result)
    )
    if (
        not result.get("ok")
        and result.get("status") != "deactivated"
        and (
            no_mail_roxy_fallback
            or mailbox_roxy_fallback
            or (
                not entry._refresh_result_is_unknown(result)
                and (refresh_boundary is None or refresh_boundary.get("receipt_outcome") == "rejected")
                and result.get("roxy_fallback_allowed", True)
            )
        )
        and (bool(saved_access_token) or completion_auth)
        and force_refresh
        and selected_refresh_driver != "browser_roxy"
        and entry._roxy_fallback_enabled(config_snapshot)
    ):
        from core.accounts.liveness.roxy.flow import available as roxy_available
        refresh_access_token = entry._refresh_execution_runner("browser_roxy")
        if roxy_available():
            activate_debug()
            reporter.note(
                stage="roxy_fallback",
                level="WARNING",
                message=("协议取码等待无邮件，按已启用的开关尝试 Roxy 浏览器兜底"
                         if no_mail_roxy_fallback else
                         "验证码收件请求发生临时网络故障，按已启用的开关尝试 Roxy 浏览器兜底"
                         if mailbox_roxy_fallback else "协议登录未通过，启用 Roxy 浏览器 NextAuth 兜底"),
                detail={"protocol_error": result.get("error"),
                        **({"no_mail_fallback": True, "previous_receipt_preserved": True} if no_mail_roxy_fallback else {}),
                        **({"mailbox_failure_fallback": True, "previous_receipt_preserved": True}
                           if mailbox_roxy_fallback else {})},
            )
            entry._append_log(email, "[查活] 协议登录未通过，启用 Roxy 浏览器 NextAuth 兜底")
            routes.rotate_for_browser_fallback(result)

            def run_roxy_refresh(on_remote_request_started):
                selected_roxy_proxy = routes.acquire_browser_fallback()
                if on_remote_request_started:
                    on_remote_request_started()
                refresh_kwargs = {"proxy": selected_roxy_proxy}
                if auth_context_recorder is not None:
                    refresh_kwargs["context_recorder"] = auth_context_recorder
                if callable(refresh_authenticated_hook):
                    refresh_kwargs["on_authenticated"] = refresh_authenticated_hook
                reporter.stage("browser", "running", "正在启动 Roxy 浏览器", detail={"child_step_id": "browser"})
                return refresh_access_token(email, **refresh_kwargs)

            roxy_result = invoke_refresh(
                run_roxy_refresh,
                driver_name="roxy_browser",
            )
            if isinstance(roxy_result, dict):
                # 任务中心按实际兜底驱动展示结果。
                roxy_result.setdefault("fallback_used", True)
                roxy_result.setdefault("auth_method", "roxy_browser")
                roxy_result.setdefault("live_check_driver", "browser_roxy")
            result = roxy_result
    return result
