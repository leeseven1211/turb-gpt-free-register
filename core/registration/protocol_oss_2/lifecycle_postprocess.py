"""注册账号保存后的可选步骤及完成度计算。"""
from __future__ import annotations

import logging
import re
from typing import Any

from config import openai_protocol as _upstream_config
from core.auth.challenge import AuthCancelledError

logger = logging.getLogger(__name__)


def _safe_twofa_failure_detail(exc: BaseException) -> str:
    """后置失败只保留操作、异常类型和 HTTP 状态，不复制远端正文。"""
    from core.accounts.export import TwofaProtocolHTTPError, TwofaProtocolTransportError

    type_name = type(exc).__name__
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,79}", type_name):
        type_name = "Exception"
    route = getattr(exc, "route_failure", None)
    if route is not None:
        if getattr(exc, "cause_code", "") == "registration_route_close_failed":
            return "旧连接关闭失败，未交还当前线路"
        detail = f"{route.operation} HTTP {route.http_status}" if route.http_status else f"{route.operation} 传输失败"
        state = getattr(exc, "twofa_recovery", {}).get("state")
        if state == "enabled_candidate_unverified":
            detail += "，远端已启用 MFA，候选密钥尚未核验"
        elif state == "not_enabled":
            detail += "，远端尚未启用 MFA，原提交结果仍待确认"
        else:
            detail += "，原提交结果与远端状态仍待确认"
        return detail
    operation = getattr(exc, "operation", "")
    operation = operation if isinstance(operation, str) and operation in {"enroll", "activate", "reauth"} else "mfa"
    if isinstance(exc, TwofaProtocolTransportError):
        cause_type = str(getattr(exc, "cause_type", "") or "")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,79}", cause_type):
            cause_type = "TransportError"
        return f"{type_name}: {operation} 传输失败，异常类型={cause_type}"
    if isinstance(exc, TwofaProtocolHTTPError):
        return f"{type_name}: {operation} HTTP {exc.status_code}"
    return f"{type_name}: {operation} 步骤未完成"


def _run_local_postprocessing(
    *,
    session,
    email: str,
    access_token: str,
    account_id: int,
    session_info: dict,
    registration_password: str | None,
    email_source: str | None,
    options: dict[str, Any],
    existing_totp_secret: str | None = None,
    password_confirmed: bool = False,
    password_diagnostics: dict | None = None,
    driver_name: str = "protocol_oss_2",
    native_postprocess: dict[str, Any] | None = None,
) -> dict[str, Any]:
    from config import codex as codex_cfg
    from config import twofa as twofa_cfg
    from core import db
    from core.email.provider import wait_for_otp
    from core.registration.checkpoints import save_protocol_totp_checkpoint
    from core.registration.service import StopRequested, report_job_progress
    from core.registration.postprocess import summarize_postprocess

    password_required = bool(options.get("password_enabled", False))
    twofa_enabled = bool(options.get("twofa_enabled", twofa_cfg.ENABLE_2FA))
    codex_enabled = bool(options.get("codex_enabled", codex_cfg.ENABLE_CODEX_AUTO))
    plan_check_enabled = bool(options.get("plan_check_enabled", True))
    from core.registration.service import codex_driver_for_registration

    codex_driver = codex_driver_for_registration(options)
    bootstrap_error = None

    if bool(options.get("bootstrap_enabled", getattr(_upstream_config, "CHATGPT_AUTH_BOOTSTRAP_ENABLED", True))):
        strict_boot = bool(options.get("bootstrap_strict", getattr(_upstream_config, "CHATGPT_BOOTSTRAP_STRICT", False)))
        if driver_name == "sentinel_rs":
            from core.kernels.rust.sentinel_rs.registration_postprocess import apply_native_bootstrap_result

            bootstrap_error = apply_native_bootstrap_result(native_postprocess, strict=strict_boot)
        else:
            from core.auth.protocol.chatgpt_bootstrap import authenticated_bootstrap

            try:
                authenticated_bootstrap(
                    session,
                    access_token,
                    strict=strict_boot,
                )
            except (AuthCancelledError, StopRequested):
                raise
            except Exception as exc:
                logger.warning("登录态预热失败，核心账号已保存：%s", type(exc).__name__)
                if strict_boot:
                    bootstrap_error = f"登录态预热未完成：{type(exc).__name__}"

    reported_stages = (
        set((native_postprocess or {}).get("progress_reported") or ())
        if driver_name == "sentinel_rs" else set()
    )
    plan_result = {"status": "skipped", "ok": True, "message": "未启用注册后自动查套餐"}
    if plan_check_enabled:
        try:
            if driver_name == "sentinel_rs" and "saved_plan" in (native_postprocess or {}):
                plan_result = dict(native_postprocess["saved_plan"])
            elif driver_name == "sentinel_rs":
                from core.accounts.plans.registration_execution import persist_native_registration_plan_check

                report_job_progress("plan_check", "running", "正在保存 Rust 内核查询的套餐结果")
                plan_result = dict(persist_native_registration_plan_check(
                    account_id=account_id,
                    email=email,
                    access_token=access_token,
                    proxy=session.proxy or "",
                    native_plan=(native_postprocess or {}).get("plan_check"),
                ) or {})
            else:
                from core.accounts.plans.service import check_registration_account_plan

                report_job_progress("plan_check", "running", "正在复用注册会话与代理查询套餐")
                plan_result = dict(check_registration_account_plan(
                    account_id=account_id,
                    email=email,
                    access_token=access_token,
                    proxy=session.proxy or "",
                    session=session,
                ) or {})
            plan_result["ok"] = bool(plan_result.get("ok"))
            plan_result["status"] = "success" if plan_result["ok"] else "failed"
            plan_result["message"] = "套餐查询完成" if plan_result["ok"] else str(plan_result.get("error") or "套餐查询失败")
            native_plan_ok = bool(((native_postprocess or {}).get("plan_check") or {}).get("ok"))
            if "plan_check" not in reported_stages or plan_result["ok"] != native_plan_ok:
                report_job_progress(
                    "plan_check",
                    "success" if plan_result["ok"] else "failed",
                    plan_result["message"][:300],
                )
        except (AuthCancelledError, StopRequested):
            raise
        except Exception as exc:
            plan_result = {"status": "failed", "ok": False, "message": f"{type(exc).__name__}: {str(exc)[:180]}"}
            report_job_progress("plan_check", "failed", plan_result["message"])

    totp_secret = existing_totp_secret or None
    twofa_error = None
    native_twofa_cause = None
    twofa_route_recovery = None
    if twofa_enabled and totp_secret:
        if "twofa" not in reported_stages:
            report_job_progress("twofa", "success", "已复用内核确认的 Authenticator 2FA")
    elif twofa_enabled and driver_name == "sentinel_rs":
        from core.kernels.rust.sentinel_rs.registration_postprocess import apply_native_twofa_failure

        twofa_error = apply_native_twofa_failure(native_postprocess)
        native_twofa_cause = "sentinel_rs_twofa_failed"
        logger.error("Rust sentinel-rs %s", twofa_error)
        if "twofa" not in reported_stages:
            report_job_progress("twofa", "failed", twofa_error)
    elif twofa_enabled:
        report_job_progress("twofa", "running", "正在设置 Authenticator 2FA")
        try:
            if twofa_cfg.get_twofa_driver_for_options(options) != "protocol":
                raise RuntimeError("开源协议注册只支持 protocol 2FA；browser 模式请切换到 RoxyBrowser")
            from core.accounts.export import setup_2fa_protocol
            from core.registration.protocol_oss_2.runtime import registration_twofa_route_recovery

            with registration_twofa_route_recovery(session, access_token=access_token):
                candidate_secret = setup_2fa_protocol(
                    session,
                    access_token,
                    on_secret=lambda secret: save_protocol_totp_checkpoint(
                        email=email,
                        secret=secret,
                        confirmed=False,
                    ),
                )
            save_protocol_totp_checkpoint(email=email, secret=candidate_secret, confirmed=True)
            totp_secret = candidate_secret
            report_job_progress("twofa", "success", "协议 2FA 已启用")
        except (AuthCancelledError, StopRequested):
            raise
        except Exception as exc:
            twofa_route_recovery = getattr(exc, "twofa_recovery", None)
            twofa_error = f"2FA 未完成：{_safe_twofa_failure_detail(exc)}"
            logger.error("开源 Protocol %s", twofa_error)
            report_job_progress("twofa", "failed", twofa_error)
    else:
        report_job_progress("twofa", "skipped", "未启用 Authenticator 2FA")

    codex_result = {"status": "skipped", "ok": True, "message": "ENABLE_CODEX_AUTO=False，跳过 Codex"}
    if codex_enabled:
        try:
            from core.codex.oauth import run_codex_oauth

            report_job_progress("codex", "running", "正在执行 Codex OAuth")
            codex_kwargs = {"proxy": session.proxy, "driver_override": codex_driver}
            if email_source:
                codex_kwargs["otp_provider"] = lambda address, **kwargs: wait_for_otp(
                    address,
                    email_source=email_source,
                    **kwargs,
                )
            codex_result = run_codex_oauth(
                email,
                login_password=registration_password if password_confirmed else None,
                login_totp_secret=totp_secret,
                **codex_kwargs,
            )
            report_job_progress(
                "codex",
                "success" if codex_result.get("ok") else "skipped" if codex_result.get("status") == "skipped" else "failed",
                str(codex_result.get("message") or "Codex OAuth 已完成")[:300],
            )
        except (AuthCancelledError, StopRequested):
            raise
        except Exception as exc:
            codex_result = {"status": "failed", "ok": False, "message": f"{type(exc).__name__}: {str(exc)[:180]}"}
            report_job_progress("codex", "failed", codex_result["message"])

    if codex_result.get("status") in {"success", "failed", "skipped", "attention_required"}:
        status = "success" if codex_result.get("ok") and codex_result.get("status") != "skipped" else codex_result.get("status")
        db.update_account_codex_status(
            email,
            status,
            None if status in {"success", "skipped"} else str(codex_result.get("message") or "")[:500],
        )

    flow_result = {"status": "skipped", "ok": False, "message": "未触发"}
    try:
        from core.integrations.flow_trigger import trigger_flow

        flow_result = trigger_flow(access_token)
    except Exception as exc:
        flow_result = {"status": "failed", "ok": False, "message": f"{type(exc).__name__}: {exc}"}

    codex_ok = bool(codex_result.get("ok") or codex_result.get("status") == "skipped")
    twofa_ok = (not twofa_enabled) or bool(totp_secret)
    password_ok = not password_required or password_confirmed
    password_error = "原密码尚未确认生效"
    password_cause = None if password_ok else "registration_password_unconfirmed"
    if not password_ok and password_diagnostics:
        from core.network.response_diagnostics import safe_auth_error

        status = password_diagnostics.get("http_status")
        if type(status) is int and 400 <= status <= 599:
            password_error = f"密码创建请求被拒绝：HTTP {status}"
            code = safe_auth_error(password_diagnostics.get("auth_error")).get("code")
            if code:
                password_error += f"，原因={code}"
            password_cause = "registration_password_create_rejected"
    postprocess_success = bool(
        codex_ok and twofa_ok and plan_result.get("ok") and password_ok and not bootstrap_error
    )
    plan_error = "套餐查询待重试"
    if driver_name == "sentinel_rs" and not plan_result.get("ok"):
        from core.kernels.rust.sentinel_rs.remote_error import http_failure

        reason = http_failure(plan_result.get("error"), expected_status=plan_result.get("http_status"))
        if reason:
            plan_error += f"，{reason}"
    error_parts = [
        None if codex_ok else f"Codex 未完成：{codex_result.get('message') or '未知'}",
        None if twofa_ok else twofa_error or "2FA 未完成",
        None if plan_result.get("ok") else plan_error,
        None if password_ok else password_error,
        bootstrap_error,
    ]
    readiness = summarize_postprocess(
        core_success=True,
        password_present=password_confirmed,
        password_required=password_required,
        outcomes={
            "twofa": {"status": "success" if twofa_ok else "failed", "ok": twofa_ok},
            "codex": codex_result,
            "plan_check": plan_result,
        },
        twofa_required=twofa_enabled,
        codex_enabled=codex_enabled,
        plan_check_required=plan_check_enabled,
    )
    return {
        "postprocess_success": postprocess_success,
        "totp_secret": totp_secret,
        "flow": flow_result,
        "codex": codex_result,
        "plan_check": plan_result,
        "next_actions": [action.as_dict() for action in readiness.next_actions],
        "account_readiness": readiness.account_readiness,
        "warnings": [bootstrap_error] if bootstrap_error else [],
        "error": "; ".join(item for item in error_parts if item) or None,
        "cause_code": password_cause or native_twofa_cause or ("twofa_setup_failed" if twofa_route_recovery else None),
        **({"twofa_route_recovery": twofa_route_recovery} if twofa_route_recovery else {}),
    }
