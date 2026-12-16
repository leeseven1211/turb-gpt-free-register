"""Candidate-password authentication on a new cookie jar and the original kernel."""
from __future__ import annotations

from copy import deepcopy

from .contracts import DeviceReplayError
from .session import attach_operation_snapshot, preflight_replayed_session


def _reraise_control(error: BaseException) -> None:
    """Compatibility password helpers can wrap an original cancellation signal."""
    from core.auth.state_machine import CancellationRequested, StageTimeout
    from core.operations.runtime import OperationAccountDeactivated, OperationCancelled
    from core.operations.task_gateway import OperationLeaseLost, SETTLEMENT_CONTROL_ERRORS

    pending, visited = [error], set()
    while pending:
        current = pending.pop()
        if id(current) in visited:
            continue
        visited.add(id(current))
        if isinstance(current, (CancellationRequested, OperationCancelled, OperationLeaseLost,
                                OperationAccountDeactivated, StageTimeout, *SETTLEMENT_CONTROL_ERRORS)):
            raise current
        pending.extend(item for item in (current.__cause__, current.__context__) if item is not None)


def _password_observation(session) -> dict:
    observation = session.device_capture.snapshot(
        device_id=session.device_id, emulation=session.replay_emulation,
    )
    observation["operation"] = "password_verify"
    return observation


def authenticate_replayed_password(email: str, password: str, *, account: dict,
                                   snapshot: dict, proxy: str, checkpoint=None) -> dict:
    """Authenticate the supplied password, with no email-only success substitution."""
    from core.accounts.credentials import get_account_totp_secret_candidate
    from core.accounts.liveness.protocol.refresh import _authenticate
    from core.auth.protocol.auth_steps import ProtocolV2AuthError
    from core.auth.protocol.session_state_steps import _cookie_payload, _verify_identity
    from core.accounts.password_setup.reset_support import PasswordResetAuthPageSession

    if not isinstance(password, str) or not password:
        raise DeviceReplayError("device_replay_password_missing", stage="password_authentication")
    try:
        session, authorize = preflight_replayed_session(
            email, proxy, snapshot, checkpoint=checkpoint, account=account,
        )
    except BaseException as error:
        observation = getattr(error, "_device_operation_snapshot", None)
        if isinstance(observation, dict):
            observation["operation"] = "password_verify"
        raise
    session = PasswordResetAuthPageSession(session)
    progress = {"methods": [], "attempted": ""}
    result_ready = False
    try:
        info, methods = _authenticate(
            session, authorize, email=email, target=account,
            password=password, secret=get_account_totp_secret_candidate(account), progress=progress,
            require_password=True,
        )
        if "password" not in methods:
            raise DeviceReplayError("device_replay_password_not_submitted",
                                    stage="password_authentication")
        if not isinstance(info, dict) or not str(info.get("accessToken") or "").strip():
            raise DeviceReplayError("device_replay_authenticated_session_missing",
                                    stage="password_authentication")
        _verify_identity(info, email, account)
        private_session = _cookie_payload(session, info)
        # Generic latest-profile projection excludes upstream-only device fields.
        # Keep this original raw structure for a later operation; it never replaces
        # the immutable registration snapshot.
        private_session["browser_profile"] = deepcopy(snapshot["raw_payload"])
        if snapshot.get("id") and snapshot.get("digest") and snapshot.get("binding"):
            # The storage consumer verifies this reference against its original
            # immutable row; it never trusts the marker as independent evidence.
            private_session["_registration_replay"] = {
                "profile_driver": snapshot["profile_driver"],
                "registration_snapshot_id": snapshot["id"],
                "snapshot_digest": snapshot["digest"],
                "kernel_build": deepcopy(snapshot["kernel_build"]),
                "device_id": snapshot["device_id"],
                "generator_version": snapshot["generator_version"],
                "emulation": snapshot["emulation"],
                "binding": deepcopy(snapshot["binding"]),
            }
        result = {
            "ok": True, "access_token": str(info["accessToken"]), "session": info,
            "auth_method": "password" if methods == ["password"] else "_".join(methods),
            "live_check_driver": "protocol_oss_2",
            "password_auth_status": "verified", "challenge_chain": list(methods),
            "email_otp_status": "success" if "email_otp" in methods else "skipped",
            "mfa_status": "success" if "mfa" in methods else "skipped",
            "_protocol_session": private_session,
            "device_replay": {
                "status": "executed", "profile_driver": "protocol_oss_2",
                "emulation": session.replay_emulation, "tls_verified": False,
            },
            "_device_operation_snapshot": _password_observation(session),
        }
        result_ready = True
        return result
    except ProtocolV2AuthError as error:
        try:
            _reraise_control(error)
        except BaseException as control:
            attach_operation_snapshot(control, session, operation="password_verify")
            raise
        methods = list(progress["methods"])
        result = {
            "ok": False, "status": "failed", "error": error.code,
            "error_category": error.category, "retryable": error.retryable,
            "request_unknown": error.code == "password_result_unknown",
            "auth_method": "_".join(methods) or "protocol_oss_2",
            "live_check_driver": "protocol_oss_2", "roxy_fallback_allowed": False,
            "challenge_chain": methods,
            "password_auth_status": (
                "rejected" if error.code == "password_rejected" else
                "verified" if "password" in methods else "unconfirmed"
            ),
            "auth_diagnostics": deepcopy(error.diagnostics),
            "remote_response_received": error.response_observed,
        }
        if getattr(session, "device_capture", None) is not None:
            result["_device_operation_snapshot"] = _password_observation(session)
        if error.mutation_submitted is not None:
            result["mutation_submitted"] = error.mutation_submitted
        if error.action_dispatched is not None:
            result["action_dispatched"] = error.action_dispatched
        result_ready = True
        return result
    except BaseException as error:
        attach_operation_snapshot(error, session, operation="password_verify")
        raise
    finally:
        try:
            session.close()
        except BaseException:
            # 清理必须尝试，但不能把正在上抛的取消或结算主因替换为关闭异常。
            if result_ready:
                raise
