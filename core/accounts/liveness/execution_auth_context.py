"""准备本轮查活使用的账号证据、认证画像和成功回调。"""
from __future__ import annotations

from dataclasses import dataclass
from types import ModuleType


@dataclass
class AuthExecutionContext:
    selected_refresh_driver: str | None
    protocol_identity: object
    auth_context_recorder: object
    saved_access_token: str
    saved_claims: dict
    credential_reference: object = None


def prepare_auth_context(
    entry: ModuleType, *, account_id, task_id, force_refresh, selected_refresh_driver,
    selected_live_check_driver, config_snapshot, operation_context, reporter, routes,
):
    # 查活和刷新 AT 是两个不同动作：
    # - 查活只验证数据库里的现有 AT，不发送邮箱 OTP，也不偷偷刷新 AT。
    # - 刷新 AT（force_refresh=True）才跳过旧 AT，按账号可用凭据重新登录。
    account = entry.db.get_account(account_id) or {}
    if force_refresh and account.get("email_invalid") is True and selected_refresh_driver not in {"browser_roxy", "protocol_v3", "rust"}:
        selected_refresh_driver = "protocol_v2"
        reporter.note(
            stage="preflight",
            message="邮箱已失效，优先使用保存的密码及 2FA 登录",
            detail={"protocol_version": "v2", "token_refresh_driver": selected_refresh_driver},
        )
    routes.refresh_driver = selected_refresh_driver
    protocol_identity = entry._resolve_protocol_identity(
        account_id, selected_refresh_driver, config_snapshot,
    )
    auth_context_recorder = None
    if selected_refresh_driver in {"protocol_v2", "protocol_v3", "browser_roxy"} or selected_live_check_driver in {"protocol_current", "browser_roxy"}:
        from config import account as account_config

        if bool(entry._snapshot_value(
            config_snapshot,
            "auth_raw_context_enabled",
            getattr(account_config, "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED", False),
        )):
            from core.storage.accounts.auth import AuthContextRecorder

            recorder_kwargs = {
                "account_id": account_id,
                "protocol_identity": protocol_identity,
                "action": "token_refresh" if force_refresh else "live_check",
                "driver": selected_refresh_driver or selected_live_check_driver or "unknown",
            }
            if operation_context is not None:
                # 原生任务的认证上下文直接关联持久 Run。
                auth_context_recorder = AuthContextRecorder(
                    operation_run_id=int(operation_context.run_id), **recorder_kwargs,
                )
            else:
                auth_context_recorder = AuthContextRecorder.from_account_action_task(
                    task_id, **recorder_kwargs,
                )
    saved_access_token = str(account.get("access_token") or "").strip()
    saved_claims = entry.token_claims(saved_access_token) if saved_access_token else {}
    from core.storage.accounts.credential_results import capture_reference

    reference = capture_reference(account, account_id=account_id, expected_token=saved_access_token)
    return AuthExecutionContext(
        selected_refresh_driver, protocol_identity, auth_context_recorder, saved_access_token, saved_claims, reference,
    )


def authenticated_hook(entry: ModuleType, *, force_refresh, on_authenticated, operation_context):
    refresh_authenticated_hook = on_authenticated
    if force_refresh and callable(on_authenticated):
        def refresh_authenticated_hook(*args, **kwargs):
            from core.network.at_transport_recovery import current_scope

            scope = current_scope()
            if scope is None:
                return on_authenticated(*args, **kwargs)
            authenticated = args[0] if args else kwargs.get("result")
            if (isinstance(authenticated, dict) and authenticated.get("ok")
                    and str(authenticated.get("access_token") or "").strip()):
                entry._checkpoint(operation_context, "AT 已取得，成功回调前检查任务状态")
            else:
                scope.check()
            # AT 已取得后的套餐/业务写回使用自身预算，不延伸认证恢复作用域。
            with scope.suspend():
                value = on_authenticated(*args, **kwargs)
            entry._checkpoint(operation_context, "AT 成功回调完成后检查任务状态")
            return value
    return refresh_authenticated_hook


def resolve_protocol_identity(
    entry: ModuleType,
    account_id: int,
    refresh_driver: str | None,
    config_snapshot: dict | None = None,
):
    """仅为显式 v2/v3 刷新加载可选的账号长期或稳定画像。"""
    if refresh_driver not in {"protocol_v2", "protocol_v3"}:
        return None
    if config_snapshot is None:
        from config import account as account_config

        value = account_config.ACCOUNT_AUTH_PROFILE_MODE
    else:
        # 旧任务即使冻结的是空字典，也应沿用当时的默认值。
        value = config_snapshot.get("auth_profile_mode", "current")
    mode = value.strip().lower() if isinstance(value, str) else ""
    if mode == "current":
        return None
    if mode == "device_profile":
        try:
            account = (entry.db.get_account(int(account_id)) or {}) if account_id else {}
            email = str(account.get("email") or "").strip().lower()
            if not email:
                return None
            from core.accounts.device_profile_service import resolve_account_device_identity

            identity = resolve_account_device_identity(
                int(account_id), email, target_kernel="protocol", allow_backfill=True, touch=True,
            )
            if identity is not None:
                entry.logger.info(
                    "[查活][%s] 使用账号长期设备档案 profile_tier=%s",
                    refresh_driver,
                    identity.get("profile_tier") or "unknown",
                )
            return identity
        except Exception as exc:
            from core.accounts.liveness.protocol.v2 import _reraise_control

            _reraise_control(exc)
            entry.logger.warning(
                "[查活][%s] 读取长期设备档案失败，回退默认画像（type=%s）",
                refresh_driver,
                type(exc).__name__,
            )
            return None
    if mode != "account_stable":
        raise ValueError("认证画像模式无效")
    from core.storage.accounts.auth import ensure_account_protocol_identity

    identity = ensure_account_protocol_identity(account_id)
    entry.logger.info(
        "[查活][%s] 使用账号稳定设备画像 profile_ref=%s version=%s",
        refresh_driver,
        identity.profile_ref,
        identity.profile_version,
    )
    return identity
