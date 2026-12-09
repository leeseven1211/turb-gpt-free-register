"""改密的来源快照选择不能把历史资料冒充注册事实。"""
from unittest.mock import patch
from unittest.mock import Mock
from types import SimpleNamespace
from contextlib import ExitStack, contextmanager

import pytest

from core.accounts.password_setup import replay
from tests.accounts.test_device_replay import _source_vm_environment


def _native_source_vm():
    environment = _source_vm_environment()
    environment["navigator"]["deviceMemory"] = 8
    environment.update(
        observation_scope="sentinel_vm_device_allowlist", observation_status="partial",
        execution_status="challenge_executed", timezone_iana=None, timezone_status="unavailable",
        webgl_vendor=environment["webgl"]["vendor"], webgl_renderer=environment["webgl"]["renderer"],
    )
    return environment


ACCOUNT = {
    "id": 42, "email": "replay@example.test", "registration_driver": "sentinel_rs",
}
SNAPSHOT = {
    "id": 8, "digest": "a" * 64, "capture_kind": "registration", "operation": "registration",
    "registration_driver": "sentinel_rs", "profile_driver": "sentinel_rs",
    "profile_source": "native_registration", "device_id": "fixture-device",
    "emulation": "Chrome149", "raw_payload": {"emulation": "Chrome149"},
    "kernel_build": {"source_sha256": "fixture-build"},
    "vm_observation": _native_source_vm(), "generator_version": "fixture",
    "binding": {"account_id": 42, "normalized_email": ACCOUNT["email"]},
}


def test_auto_uses_registration_source_instead_of_configured_refresh_kernel():
    with patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=SNAPSHOT):
        selection = replay.select_replay_context(ACCOUNT, mode="auto")
    assert selection["driver"] == "sentinel_rs"
    assert selection["snapshot"] == SNAPSHOT
    assert selection["status"] == "source_bound"


def test_historical_missing_snapshot_keeps_ordinary_operation_available():
    with patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=None):
        selection = replay.select_replay_context(ACCOUNT, mode="auto")
    assert selection["snapshot"] is None
    assert selection["status"] == "unavailable"
    assert selection["reason"] == "registration_snapshot_missing"


def test_explicit_strict_request_rejects_missing_snapshot_before_network():
    with patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=None):
        with pytest.raises(replay.ReplaySelectionError) as caught:
            replay.select_replay_context(ACCOUNT, mode="strict")
    assert caught.value.code == "registration_snapshot_missing"


def test_strict_vm_rejection_reports_source_presence_without_dispatch_or_private_payload():
    recovery = Mock()
    recovery.checkpoint = None
    snapshot = {**SNAPSHOT, "vm_observation": {"observation_status": "unobserved"},
                "raw_payload": {"user_agent": "private-source-device-value"}}
    with (
        _reset_dependencies(recovery) as reset,
        patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=snapshot),
        patch("core.kernels.rust.sentinel_rs.run_native_password_reset") as native,
        patch.object(reset, "_network_preflight_with_retry") as ordinary,
    ):
        result = reset.run_protocol_password_reset(ACCOUNT["email"], replay_mode="strict")
    assert result["replay_status"] == "unavailable"
    assert result["replay_snapshot_id"] == 8
    assert result["mutation_submitted"] is False
    assert result["replay_evidence"]["registration_snapshot_present"] is True
    assert result["replay_evidence"]["source_kernel_bound"] is False
    assert result["replay_evidence"]["source_vm_unobserved"] == ["vm_observation.observation_status"]
    assert "private-source-device-value" not in repr(result)
    native.assert_not_called()
    ordinary.assert_not_called()


@pytest.mark.parametrize("changes", [
    {"capture_kind": "operation"},
    {"profile_driver": "protocol_oss_2"},
    {"binding": {"account_id": 43, "normalized_email": ACCOUNT["email"]}},
    {"kernel_build": None},
    {"vm_observation": None},
])
def test_strict_replay_rejects_source_binding_or_missing_environment(changes):
    with patch.object(replay.device_snapshots, "load_registration_snapshot",
                      return_value={**SNAPSHOT, **changes}):
        with pytest.raises(replay.ReplaySelectionError):
            replay.select_replay_context(ACCOUNT, mode="strict")


def test_compatible_mode_does_not_load_or_promote_historical_profile():
    with patch.object(replay.device_snapshots, "load_registration_snapshot") as load:
        selection = replay.select_replay_context(ACCOUNT, mode="compatible")
    assert selection["snapshot"] is None
    assert selection["status"] == "compatible"
    load.assert_not_called()


def test_native_reset_uses_original_kernel_and_existing_candidate_fence():
    from core.accounts.password_setup import reset

    recovery = Mock()
    recovery.checkpoint = SimpleNamespace(
        state="prepared", password="fixture-candidate", completion_pending=True,
        device_replay_provenance=replay.recovery_provenance({
            "mode": "strict", "driver": "sentinel_rs", "snapshot": SNAPSHOT,
        }),
    )
    recovery.prepare.return_value = "fixture-candidate"
    recovery.mark_started.side_effect = lambda: setattr(recovery.checkpoint, "state", "started")

    def confirm(*_args, **_kwargs):
        recovery.checkpoint.state = "confirmed"
        return "fixture-candidate"

    recovery.confirm.side_effect = confirm
    auth = {"ok": True, "password_auth_status": "verified", "auth_method": "password",
            "session_reused": False}

    def native(*_args, **kwargs):
        assert kwargs["snapshot"] == SNAPSHOT
        assert kwargs["prepare_candidate"]() == "fixture-candidate"
        kwargs["before_dispatch"]()
        return {"ok": True, "reset_accepted": True, "mutation_submitted": True}

    with (
        patch("core.db.get_account_by_email", return_value=ACCOUNT),
        patch.object(reset, "_manual_recovery_owner", return_value={"fixture": True}),
        patch("core.auth.browser.password_recovery.PasswordRecoverySession", return_value=recovery),
        patch("core.storage.accounts.protocol_sessions.load_session", return_value={}),
        patch("core.storage.accounts.device_profiles.load_profile", return_value={}),
        patch.object(replay, "select_replay_context", return_value={
            "mode": "strict", "status": "source_bound", "driver": "sentinel_rs",
            "snapshot": SNAPSHOT, "reason": "",
        }),
        patch.object(reset, "_check_reset_mailbox"),
        patch.object(reset, "_network_preflight_with_retry") as old_preflight,
        patch("core.kernels.rust.sentinel_rs.run_native_password_reset", side_effect=native) as run_native,
        patch.object(reset, "_run_password_verification", return_value=auth) as verify,
        patch.object(reset, "_validate_reset_auth"),
        patch.object(reset, "_complete_reset", return_value={"ok": True, "status": "success"}),
    ):
        result = reset.run_protocol_password_reset(
            ACCOUNT["email"], proxy="", execution_fence={"fixture": True}, replay_mode="strict",
        )

    assert result["ok"] is True
    assert result["replay_driver"] == "sentinel_rs"
    assert result["replay_status"] == "source_bound"
    run_native.assert_called_once()
    old_preflight.assert_not_called()
    assert verify.call_args.kwargs["refresh_driver"] == "rust"
    assert verify.call_args.kwargs["identity"]["device_snapshot"] == SNAPSHOT
    recovery.mark_started.assert_called_once()


def test_native_cooldown_failure_keeps_only_safe_retry_details():
    from core.accounts.password_setup import reset

    recovery = Mock()
    recovery.checkpoint = SimpleNamespace(
        state="prepared", password="fixture-candidate", completion_pending=True,
        device_replay_provenance=replay.recovery_provenance({
            "mode": "strict", "driver": "sentinel_rs", "snapshot": SNAPSHOT,
        }),
    )
    recovery.prepare.return_value = "fixture-candidate"
    recovery.mark_started.side_effect = lambda: setattr(recovery.checkpoint, "state", "started")
    native_result = {
        "ok": False,
        "reset_accepted": False,
        "error_code": "password_reset_cooldown",
        "cause_code": "sensitive_action_cooldown",
        "error_category": "auth",
        "stage": "reset",
        "retryable": True,
        "request_unknown": False,
        "http_status": 403,
        "detail": {
            "cooldownAction": "password_change",
            "retryAfter": "120",
            "unlockAt": "2026-11-27T12:00:00Z",
            "cooldown_until": "2026-11-27T12:02:00Z",
            "private_token": "must-not-copy",
            "cooldown_action": ["password_change"],
            "retry_after": 10 ** 10000,
            "nested": {"retry_after": float("nan")},
        },
    }
    with (
        _reset_dependencies(recovery) as reset,
        patch.object(replay, "select_replay_context", return_value={
            "mode": "strict", "status": "source_bound", "driver": "sentinel_rs",
            "snapshot": SNAPSHOT, "reason": "",
        }),
        patch("core.kernels.rust.sentinel_rs.run_native_password_reset", return_value=native_result),
    ):
        result = reset.run_protocol_password_reset(ACCOUNT["email"], replay_mode="strict")

    assert result["ok"] is False
    assert result["cause_diagnostics"] == {
        "endpoint": "password_reset",
        "operation": "password_reset",
        "source": "native_password_reset",
        "stage": "reset",
        "http_status": 403,
        "remote_error_code": "sensitive_action_cooldown",
        "cooldownAction": "password_change",
        "retryAfter": "120",
        "unlockAt": "2026-11-27T12:00:00Z",
        "cooldown_until": "2026-11-27T12:02:00Z",
    }
    assert "private_token" not in repr(result)
    assert "nan" not in repr(result)


@contextmanager
def _reset_dependencies(recovery, *, cached=None):
    from core.accounts.password_setup import reset

    with ExitStack() as stack:
        for target, value in (
            ("core.db.get_account_by_email", ACCOUNT),
            ("core.auth.browser.password_recovery.PasswordRecoverySession", recovery),
            ("core.storage.accounts.protocol_sessions.load_session", cached or {}),
            ("core.storage.accounts.device_profiles.load_profile", {}),
        ):
            stack.enter_context(patch(target, return_value=value))
        stack.enter_context(patch.object(reset, "_manual_recovery_owner", return_value={"fixture": True}))
        stack.enter_context(patch.object(reset, "_check_reset_mailbox"))
        stack.enter_context(patch.object(reset, "_validate_reset_auth"))
        yield reset


@pytest.mark.parametrize("requested_mode", ["auto", "strict", "compatible"])
def test_login_required_reset_uses_same_login_session_instead_of_registration_kernel(requested_mode):
    from tests.accounts.test_password_reset_protocol import _ResetSession, _Response

    recovery = Mock()
    recovery.checkpoint = None

    def prepare(*_args, **_kwargs):
        if recovery.checkpoint is None:
            recovery.checkpoint = SimpleNamespace(state="prepared", password="fixture-candidate")
        return recovery.checkpoint.password

    recovery.prepare.side_effect = prepare
    recovery.mark_started.side_effect = lambda: setattr(recovery.checkpoint, "state", "started")
    recovery.confirm.side_effect = lambda *_args, **_kwargs: (
        setattr(recovery.checkpoint, "state", "confirmed") or "fixture-candidate"
    )
    session = _ResetSession([
        _Response(401, {"error": {"code": "password_reset_required"}}),
        _Response(200, {"page": {"type": "email_otp_verification"}}),
        _Response(200, {"page": {"type": "new_password"}}),
        _Response(200),
    ])
    session.post = Mock(wraps=session.post)
    with (
        _reset_dependencies(recovery) as reset,
        patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=SNAPSHOT),
        patch("core.accounts.device_replay.preflight_replayed_session",
              side_effect=AssertionError("登录后重置不能进入注册内核重放")),
        patch.object(reset, "_network_preflight_with_retry", return_value=(
            session, "https://auth.openai.com/log-in/password",
        )),
        patch.object(reset, "_saved_password", return_value="saved-password"),
        patch.object(reset, "request_sentinel_token", return_value={}),
        patch.object(reset, "build_sentinel_header", return_value=("fixture-sentinel", "")),
        patch.object(reset, "_wait_reset_otp", return_value="123456"),
        patch.object(reset, "_run_password_verification", return_value={
            "ok": True, "password_auth_status": "verified", "auth_method": "password",
        }),
        patch.object(reset, "_complete_reset", return_value={"ok": True, "status": "success"}),
    ):
        result = reset.run_protocol_password_reset(
            ACCOUNT["email"], prime_login=True, refresh_before_reset=False,
            replay_mode=requested_mode,
        )

    assert result["ok"] is True, result
    assert result["replay_mode"] == "compatible"
    assert result["replay_evidence"]["source_kernel_bound"] is False
    assert recovery.checkpoint.state == "confirmed"
    assert [call.args[0] for call in session.post.call_args_list] == [
        "https://auth.openai.com/api/accounts/password/verify",
        "https://auth.openai.com/api/accounts/password/send-otp",
        "https://auth.openai.com/api/accounts/email-otp/validate",
        "https://auth.openai.com/api/accounts/password/reset",
    ]


@pytest.mark.parametrize("requested_mode", ["auto", "strict", "compatible"])
def test_completed_recheck_reports_no_new_replay_without_reclassifying_previous_execution(requested_mode):
    recovery = Mock()
    recovery.checkpoint = SimpleNamespace(state="confirmed", completion_pending=False)
    with (
        _reset_dependencies(recovery) as reset,
        patch.object(replay, "select_replay_context") as select,
        patch.object(reset, "_complete_reset", return_value={
            "ok": True, "completed_recheck": True, "mutation_submitted": False,
        }),
    ):
        result = reset.run_protocol_password_reset(ACCOUNT["email"], replay_mode=requested_mode)
    assert result["replay_mode"] == requested_mode
    assert result["replay_status"] == "completed_recheck"
    assert result["replay_driver"] == ""
    assert result["replay_evidence"]["source_kernel_bound"] is False
    select.assert_not_called()


@pytest.mark.parametrize("native_accepted", [False, True])
def test_reset_and_password_auth_evidence_are_saved_separately_even_if_candidate_login_fails(native_accepted):
    recovery = Mock()
    recovery.checkpoint = SimpleNamespace(
        state="prepared", password="fixture-candidate",
        device_replay_provenance=replay.recovery_provenance({
            "mode": "strict", "driver": "sentinel_rs", "snapshot": SNAPSHOT,
        }),
    )
    reset_evidence = {**SNAPSHOT, "capture_kind": "operation", "operation": "password_reset"}
    auth_evidence = {**SNAPSHOT, "capture_kind": "operation", "operation": "password_verify"}
    cached = {"cookies": [{"name": "historical-login", "value": "fixture-cookie"}]}
    order = []

    def native(*_args, **kwargs):
        # 严格改密只复用设备事实，认证 Cookie 必须来自本轮新会话。
        assert kwargs.get("cached_session") is None
        return {
            "ok": native_accepted, "reset_accepted": native_accepted,
            "mutation_submitted": True, "request_unknown": not native_accepted,
            "device_snapshot": reset_evidence,
        }

    def persist(_account_id, _email, evidence):
        order.append(evidence["operation"])
        return {"ok": True}

    def verify(*_args, **_kwargs):
        assert order == ["password_reset"]
        return {"ok": False, "error": "password_result_unknown", "_device_snapshot": auth_evidence}

    with (
        _reset_dependencies(recovery, cached=cached) as reset,
        patch.object(replay, "select_replay_context", return_value={
            "mode": "strict", "status": "source_bound", "driver": "sentinel_rs",
            "snapshot": SNAPSHOT, "reason": "",
        }),
        patch("core.kernels.rust.sentinel_rs.run_native_password_reset", side_effect=native),
        patch.object(reset, "_run_password_verification", side_effect=verify),
        patch("core.accounts.device_capture.persist_captured_snapshot", side_effect=persist),
    ):
        result = reset.run_protocol_password_reset(ACCOUNT["email"], replay_mode="strict")
    assert result["ok"] is False
    assert order == (["password_reset", "password_verify"] if native_accepted else ["password_reset"])


def test_python_reset_session_evidence_is_saved_when_network_flow_fails():
    recovery = Mock()
    recovery.checkpoint = SimpleNamespace(state="prepared", password="fixture-candidate")
    source = {**SNAPSHOT, "registration_driver": "protocol_oss_2", "profile_driver": "protocol_oss_2"}
    recovery.checkpoint.device_replay_provenance = replay.recovery_provenance({
        "mode": "strict", "driver": "protocol_oss_2", "snapshot": source,
    })
    active_session = Mock()
    active_session.get.side_effect = OSError("fixture network failure")
    active_session.device_capture.snapshot.return_value = {
        **source, "capture_kind": "operation", "operation": "password_reset",
    }
    active_session.device_id = "fixture-device"
    active_session.replay_emulation = "Chrome149"
    with (
        _reset_dependencies(recovery) as reset,
        patch.object(replay, "select_replay_context", return_value={
            "mode": "strict", "status": "source_bound", "driver": "protocol_oss_2",
            "snapshot": source, "reason": "",
        }),
        patch("core.accounts.device_replay.preflight_replayed_session",
              return_value=(active_session, "https://auth.openai.com/authorize")),
        patch.object(reset, "PasswordResetAuthPageSession", side_effect=lambda value: value),
        patch("core.accounts.device_capture.persist_captured_snapshot") as persist,
    ):
        result = reset.run_protocol_password_reset(ACCOUNT["email"], replay_mode="strict")
    assert result["ok"] is False
    assert persist.call_count == 1
    assert persist.call_args.args[2]["operation"] == "password_reset"


@pytest.mark.parametrize("requested_mode", ["auto", "compatible"])
def test_unknown_bound_candidate_cannot_switch_kernel_on_retry(requested_mode):
    prior = replay.recovery_provenance({
        "mode": "strict", "driver": "sentinel_rs", "snapshot": SNAPSHOT,
    })
    recovered = SimpleNamespace(state="unknown", device_replay_provenance=prior)
    with patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=SNAPSHOT):
        selection = replay.select_recovery_replay_context(ACCOUNT, recovered, mode=requested_mode)
    assert selection["driver"] == "sentinel_rs"
    assert selection["recovery_provenance"] == prior


@pytest.mark.parametrize("candidate_state", ["started", "unknown", "confirmed"])
def test_strict_missing_snapshot_retains_prior_unknown_or_confirmed_password_fact(candidate_state):
    prior = replay.recovery_provenance({
        "mode": "strict", "driver": "sentinel_rs", "snapshot": SNAPSHOT,
    })
    recovery = Mock()
    recovery.checkpoint = SimpleNamespace(
        state=candidate_state, completion_pending=True, password="fixture-candidate",
        device_replay_provenance=prior,
    )
    with (
        _reset_dependencies(recovery) as reset,
        patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=None),
        patch("core.kernels.rust.sentinel_rs.run_native_password_reset") as native,
    ):
        result = reset.run_protocol_password_reset(ACCOUNT["email"], replay_mode="strict")
    assert result["ok"] is False
    assert result["mutation_submitted"] is False
    if candidate_state == "confirmed":
        assert result["password_confirmed"] is True
        assert result["completion_pending"] is True
    else:
        assert result["request_unknown"] is True
        assert result["remote_receipt_state"] == "unknown"
    native.assert_not_called()


def test_new_strict_candidate_prepare_binds_and_rechecks_source_before_dispatch():
    recovery = Mock()
    recovery.checkpoint = None
    captured = []

    def prepare(_factory, **kwargs):
        source = kwargs.get("device_replay_provenance")
        assert source and source["snapshot_digest"] == SNAPSHOT["digest"]
        captured.append(source)
        recovery.checkpoint = SimpleNamespace(
            state="prepared", password="fixture-candidate", device_replay_provenance=source,
        )
        return "fixture-candidate"

    recovery.prepare.side_effect = prepare
    recovery.mark_started.side_effect = lambda: setattr(recovery.checkpoint, "state", "started")

    def native(*_args, **kwargs):
        assert kwargs["prepare_candidate"]() == "fixture-candidate"
        kwargs["before_dispatch"]()
        return {"ok": False, "mutation_submitted": True, "request_unknown": True}

    with (
        _reset_dependencies(recovery) as reset,
        patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=SNAPSHOT),
        patch("core.kernels.rust.sentinel_rs.run_native_password_reset", side_effect=native),
    ):
        result = reset.run_protocol_password_reset(ACCOUNT["email"], replay_mode="strict")
    assert result["request_unknown"] is True
    assert len(captured) == 2


def test_recovery_login_failure_keeps_prior_unknown_with_no_reset_dispatched_this_run():
    recovery = Mock()
    recovery.checkpoint = SimpleNamespace(
        state="unknown", completion_pending=True, password="fixture-candidate",
    )
    with (
        _reset_dependencies(recovery) as reset,
        patch.object(reset, "_run_password_verification", return_value={
            "ok": False, "error": "mfa_unavailable", "error_category": "auth",
        }),
    ):
        result = reset.run_protocol_password_reset(ACCOUNT["email"], replay_mode="auto")
    assert result["request_unknown"] is True
    assert result["mutation_submitted"] is False
    assert result["action_dispatched"] is False
