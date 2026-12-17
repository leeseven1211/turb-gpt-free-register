"""协议与 Rust 注册共用的核心落库、停止收口和后处理编排。"""
from __future__ import annotations

import logging

from config import openai_protocol as _upstream_config  # noqa: F401
from core.auth.challenge import AuthCancelledError, auth_result_for_registration
from core.registration.postprocess_session import (
    RegistrationRunContext, extract_clean_registration_extra_device, prepare_postprocess_session,
)
from core.registration.profile_utils import generate_random_birthday
from .lifecycle_failure import (
    ProtocolOssManualReconcile as ProtocolOssManualReconcile,
    ProtocolOssRequestUnknown as ProtocolOssRequestUnknown,
    registration_failure,
)
from .lifecycle_postprocess import _run_local_postprocessing

logger = logging.getLogger(__name__)


def run_protocol_oss_2_lifecycle(
    email: str,
    name: str,
    birthday: str | None = None,
    proxy: str | None = None,
    otp_code: str | None = None,
    existing_password: str | None = None,
    existing_totp_secret: str | None = None,
    profile_id: str | None = None,
    registration_options: dict | None = None,
    email_source: str | None = None,
    *,
    _flow_runner=None,
    _driver_name: str = "protocol_oss_2",
    _label: str = "开源protocol-2",
    _session_factory=None,
) -> dict:
    """运行固定上游注册流程，并把结果交给本地任务和存储体系。"""
    if not str(proxy or "").strip():
        raise RuntimeError("开源protocol-2 注册必须使用统一代理池已领取线路，禁止无代理或直连")

    from core.email.provider import resolve_email_source, validate_email_source
    from core.registration.service import StopRequested, persist_registration_core, report_job_progress
    from core.operations.task_gateway import OperationLeaseLost

    options = dict(registration_options or {})
    selected_source = validate_email_source(email_source) if email_source else resolve_email_source(email)
    injected_session = _session_factory(proxy=proxy) if _session_factory is not None else None
    reg_ctx = injected_session if injected_session is not None else RegistrationRunContext(proxy=proxy)
    postprocess_session = injected_session
    account_id = None
    core_persistence_started = False
    flow_result = None
    capture_persist_attempted = False

    def adopt_exception_capture(error):
        capture_checkpoint_account = getattr(error, "registration_capture_account_id", None)
        if isinstance(capture_checkpoint_account, int):
            reg_ctx._registration_capture_account_id = capture_checkpoint_account
        failed_snapshot = getattr(error, "device_snapshot", None)
        if isinstance(failed_snapshot, dict):
            reg_ctx._registration_device_snapshot = failed_snapshot

    def persist_device_capture(explicit_snapshot=None):
        nonlocal capture_persist_attempted
        if capture_persist_attempted:
            return
        capture_account_id = account_id or getattr(reg_ctx, "_registration_capture_account_id", None)
        snapshot = (explicit_snapshot
                    or (flow_result.get("device_snapshot") if isinstance(flow_result, dict) else None)
                    or getattr(reg_ctx, "_registration_device_snapshot", None))
        if not isinstance(capture_account_id, int) or not isinstance(snapshot, dict):
            return
        capture_persist_attempted = True
        from .lifecycle_capture import persist_registration_capture

        persist_registration_capture(reg_ctx, email, capture_account_id, snapshot, _driver_name)

    saved_token = None

    def save_core(result):
        nonlocal core_persistence_started, account_id, saved_token
        report_job_progress("token", "running", f"{_label} 正在写入账号与登录态")
        access_token = str(result["access_token"])
        session_info = dict(result["session_info"])
        registration_password = result.get("registration_password")
        from core.accounts.password_evidence import registration_password_extra

        post_snapshot = (
            (result.get("device_snapshot") if isinstance(result, dict) else None)
            or getattr(reg_ctx, "_registration_device_snapshot", None)
        )
        session_target = postprocess_session or reg_ctx
        extra_device_id, extra_browser_profile = extract_clean_registration_extra_device(
            post_snapshot, result, session_target, driver_name=_driver_name,
        )
        password_confirmed = result.get("password_validated") is True
        core_persistence_started = True
        account_id = persist_registration_core(
            email=email,
            access_token=access_token,
            chatgpt_session=session_info,
            email_source=selected_source,
            proxy_used=getattr(session_target, "proxy", None) or proxy,
            extra={
                "user": session_info.get("user"),
                "account": session_info.get("account"),
                "expires": session_info.get("expires"),
                "device_id": extra_device_id,
                "sentinel_sid": getattr(session_target, "sentinel_sid", None),
                "browser_profile": extra_browser_profile,
                **registration_password_extra(registration_password, confirmed=password_confirmed),
                "registration_checkpoint": "core_persisted",
                "registration_driver": _driver_name,
            },
        )
        saved_token = access_token
        if _driver_name == "sentinel_rs":
            reg_ctx._core_saved = True
        from .lifecycle_capture import cache_native_registration_session

        persist_device_capture(post_snapshot)
        cache_native_registration_session(account_id, email, result, reg_ctx, _driver_name)
        report_job_progress("token", "success", f"{_label}核心账号已写入 PostgreSQL")
        return account_id

    def recover_native_core(error):
        if _driver_name != "sentinel_rs":
            return None
        if account_id is not None:
            return saved_token
        candidate = getattr(error, "kernel_account", None)
        if core_persistence_started or not str(getattr(candidate, "access_token", "") or "").strip():
            return None
        from core.kernels.rust.sentinel_rs.registration import project_registration

        reg_ctx._salvaged_registration = True
        try:
            result = project_registration(reg_ctx, candidate, email, error=error)
            save_core(result)
        except OperationLeaseLost:
            raise
        except Exception as save_error:
            logger.error("保存内核已写回的账号失败：type=%s", type(save_error).__name__)
        return saved_token

    if _driver_name == "sentinel_rs":
        reg_ctx._persist_registration_core = save_core

    try:
        initial_stage = "authenticate" if _driver_name == "sentinel_rs" else "browser"
        initial_detail = f"正在运行{_label}注册" if _driver_name == "sentinel_rs" else f"正在启动{_label}注册"
        report_job_progress(initial_stage, "running", initial_detail)
        flow_result = _flow_runner(
            reg_ctx,
            email=email,
            name=name,
            birthday=birthday or generate_random_birthday(),
            otp_code=otp_code,
            email_source=selected_source,
            existing_password=existing_password,
            existing_totp_secret=existing_totp_secret,
            options=options,
        )
        if isinstance(flow_result, dict) and flow_result.get("postprocess_session") is not None:
            postprocess_session = flow_result["postprocess_session"]
        if existing_password and flow_result.get("password_validated") is not True:
            # 续跑场景：密码在本轮之前已被 user/register 接受并持久化为 confirmed，
            # 本轮 OTP 通过后不应再把同一密码降级成“未确认”。
            try:
                from core.registration.service import registration_fact_context
                from core.storage import registration as registration_store

                attempt_id = registration_fact_context().get("attempt_id")
                if attempt_id:
                    private = registration_store.get_private_resume_context(
                        int(attempt_id), email=email,
                    )
                    if (str(private.get("password") or "") == str(existing_password)
                            and str(private.get("password_state") or "") == "confirmed"):
                        flow_result["password_validated"] = True
            except Exception:
                logger.exception("[Job] 续跑密码确认状态读取失败")

        access_token = str(flow_result["access_token"])
        session_info = dict(flow_result["session_info"])
        post_snapshot = (
            (flow_result.get("device_snapshot") if isinstance(flow_result, dict) else None)
            or getattr(reg_ctx, "_registration_device_snapshot", None)
        )
        registration_password = flow_result.get("registration_password")
        password_confirmed = flow_result.get("password_validated") is True
        if account_id is None:
            save_core(flow_result)
        else:
            from .lifecycle_capture import cache_native_registration_session

            persist_device_capture(post_snapshot)
            cache_native_registration_session(account_id, email, flow_result, reg_ctx, _driver_name)
        if not bool(options.get("plan_check_enabled", True)):
            try:
                from core import db as _db

                _db.mark_account_plan_check_skipped(int(account_id))
            except Exception:
                logger.exception("[Job] 标记套餐步骤跳过失败")
        kernel_totp_secret = str(flow_result.get("totp_secret") or "").strip()
        if kernel_totp_secret and not existing_totp_secret:
            # 内核在注册流程内完成 enroll+activate；落库后才能算账号完整。
            from core.registration.checkpoints import save_protocol_totp_checkpoint

            save_protocol_totp_checkpoint(email=email, secret=kernel_totp_secret, confirmed=True)
        if _driver_name == "sentinel_rs":
            postprocess_session = postprocess_session or reg_ctx
        else:
            postprocess_session = prepare_postprocess_session(
                reg_ctx, proxy=proxy, snapshot=post_snapshot, flow_result=flow_result,
                injected_session=injected_session, sync_injected=True,
                fallback_to_base=True,
            )
        local_result = _run_local_postprocessing(
            session=postprocess_session,
            email=email,
            access_token=access_token,
            account_id=int(account_id),
            session_info=session_info,
            registration_password=registration_password,
            email_source=selected_source,
            options=options,
            password_confirmed=password_confirmed,
            password_diagnostics=flow_result.get("password_diagnostics"),
            driver_name=_driver_name,
            native_postprocess=flow_result.get("native_postprocess"),
            **({"existing_totp_secret": existing_totp_secret or flow_result.get("totp_secret")}
               if (existing_totp_secret or flow_result.get("totp_secret")) else {}),
        )
        postprocess_success = bool(local_result.get("postprocess_success"))
        return {
            "success": True,
            "registration_success": True,
            "core_persisted": True,
            "postprocess_success": postprocess_success,
            "partial_success": not postprocess_success,
            "email": email,
            "account_id": int(account_id),
            "access_token": access_token,
            "totp_secret": local_result.get("totp_secret"),
            "flow": local_result.get("flow"),
            "codex": local_result.get("codex"),
            "plan_check": local_result.get("plan_check"),
            "postprocess_warnings": local_result.get("warnings") or [],
            "next_actions": local_result.get("next_actions") or [],
            "account_readiness": local_result.get("account_readiness"),
            **({"twofa_route_recovery": local_result["twofa_route_recovery"]} if local_result.get("twofa_route_recovery") else {}),
            "remote_identity": flow_result.get("remote_identity") or "new",
            "remote_identity_state": "confirmed",
            "registration_intent": "reconcile" if flow_result.get("remote_identity") == "existing" else "new",
            "auth": auth_result_for_registration(
                {"success": True},
                auth_method=_driver_name,
                remote_identity=flow_result.get("remote_identity") or "new",
                challenge_chain=flow_result.get("challenge_chain") or [],
            ).as_dict(),
            "error": local_result.get("error"),
            **({"cause_code": local_result["cause_code"], "error_code": local_result["cause_code"]}
               if local_result.get("cause_code") else {}),
        }
    except OperationLeaseLost:
        # 执行实例已被接管，禁止旧实例继续补写账号和设备事实。
        capture_persist_attempted = True
        raise
    except (StopRequested, AuthCancelledError) as exc:
        adopt_exception_capture(exc)
        recover_native_core(exc)
        if isinstance(exc, StopRequested):
            raise
        raise StopRequested(f"用户停止{_label}注册") from exc
    except Exception as exc:
        adopt_exception_capture(exc)
        if core_persistence_started and account_id is None:
            logger.exception("[Job] 核心账号持久化失败：%s", type(exc).__name__)
        saved = recover_native_core(exc)
        return registration_failure(
            exc, email=email, selected_source=selected_source, account_id=account_id,
            core_persistence_started=core_persistence_started, flow_result=flow_result, _label=_label,
            salvaged_core=bool(saved), saved_access_token=saved,
        )
    finally:
        from .lifecycle_capture import close_registration_contexts

        persist_device_capture()
        close_registration_contexts(postprocess_session, reg_ctx)
