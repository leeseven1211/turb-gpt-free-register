"""A separate, opt-in replay session using the registration kernel's wreq and VM."""
from __future__ import annotations

import importlib.metadata
from copy import deepcopy
from datetime import datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from core.auth.protocol.session import BrowserSession
from core.accounts.device_capture import CaptureCollector, kernel_build_manifest
from core.kernels.protocol.protocol_oss_2.upstream.http_client_wreq import WreqSession

from .contracts import DeviceReplayError, validate_registration_snapshot


def current_kernel_build() -> dict:
    return kernel_build_manifest("protocol_oss_2")


def attach_operation_snapshot(error: BaseException, session, *, operation="password_reset") -> None:
    """Carry already captured private facts through failure without changing control type."""
    try:
        collector = getattr(session, "device_capture", None)
        if collector is not None:
            observation = collector.snapshot(
                device_id=session.device_id, emulation=session.replay_emulation,
            )
            observation["operation"] = operation
            error._device_operation_snapshot = observation
    except Exception:
        # Evidence collection never replaces a lease/cancellation or auth error.
        pass


def _resolve_exact_emulation(value: str) -> str:
    """Map spelling only; unlike upstream's convenience resolver, never fall back."""
    try:
        import wreq
        version = importlib.metadata.version("wreq")
    except ImportError:
        raise DeviceReplayError("device_replay_transport_unavailable",
                                detail={"dependency": "wreq", "required_version": "0.13.0"}) from None
    if version != "0.13.0":
        raise DeviceReplayError("device_replay_transport_version_unsupported",
                                detail={"dependency": "wreq", "required_version": "0.13.0",
                                        "installed_version": version})
    requested = str(value)
    name = requested.removeprefix("Profile.").removeprefix("Emulation.")
    # Native enum names are authoritative. Case changes only preserve exact digits.
    choices = {candidate.lower(): candidate for candidate in dir(wreq.Emulation)
               if candidate and candidate[0].isupper()}
    resolved = choices.get(name.lower())
    if resolved is None:
        raise DeviceReplayError("device_replay_emulation_unsupported",
                                detail={"requested_emulation": requested, "wreq_version": version})
    return resolved


class ReplayedSession(BrowserSession):
    """Reuse account request controls while keeping the immutable registration device."""

    def __init__(self, account: dict, snapshot: dict, proxy: str, *, checkpoint=None):
        validation = validate_registration_snapshot(account, snapshot, current_kernel_build()).require()
        emulation = _resolve_exact_emulation(snapshot["emulation"])
        self.registration_snapshot = deepcopy(snapshot)
        self.replay_mappings = deepcopy(validation.mappings)
        self.replay_checkpoint = checkpoint
        self._replay_control_error = None
        self.device_capture = CaptureCollector(
            registration_driver=snapshot["registration_driver"],
            profile_driver="protocol_oss_2", profile_source="registration_replay",
            raw_payload=snapshot["raw_payload"], capture_kind="operation", operation="password_reset",
            kernel_build=current_kernel_build(), generator_version=snapshot["generator_version"],
        )

        def transport_factory(**_kwargs):
            transport = WreqSession(proxy=proxy, impersonate=emulation,
                                    user_agent=validation.profile["user_agent"], retries=0)
            transport.device_capture = self.device_capture
            return transport

        super().__init__(
            proxy=proxy, detect_exit_geo=False, preserve_identity=True,
            identity={"device_id": snapshot["device_id"], "browser_profile": validation.profile,
                      "chrome_identity": {"impersonate": emulation}},
            transport_factory=transport_factory,
        )
        self.replay_emulation = emulation

    def _get_common_headers(self) -> dict:
        raw = self.registration_snapshot["raw_payload"]
        headers = {"user-agent": raw["user_agent"], "accept-language": raw["lang_full"]}
        for field in (
            "sec_ch_ua", "sec_ch_ua_mobile", "sec_ch_ua_platform",
            "sec_ch_ua_full_version_list", "sec_ch_ua_arch", "sec_ch_ua_bitness",
            "sec_ch_ua_model", "sec_ch_ua_platform_version",
        ):
            if field in raw and raw[field] != "" and raw[field] is not None:
                headers[field.replace("_", "-")] = raw[field]
        return headers

    def reset_transport(self) -> None:
        # BrowserSession's compatibility reset constructs curl. Strict callers must
        # retain the original transport or explicitly reopen a strict session.
        raise DeviceReplayError("device_replay_transport_reset_requires_reopen")

    def js_timezone_offset_min(self) -> int:
        """Use the saved IANA zone at request time, as the upstream JS VM does."""
        try:
            offset = datetime.now(ZoneInfo(self.browser_profile["timezone"])).utcoffset()
        except (ValueError, TypeError, ZoneInfoNotFoundError):
            raise DeviceReplayError("device_replay_timezone_unsupported") from None
        return -int(offset.total_seconds() / 60)

    def _check(self) -> None:
        try:
            if callable(self.replay_checkpoint):
                self.replay_checkpoint()
            self._verify_device_cookie(phase="before_request")
        except BaseException as error:
            # The upstream QuickJS compatibility layer catches ordinary
            # exceptions. Keep the original strict boundary failure for the
            # caller even when that compatibility layer returns None.
            self._replay_control_error = error
            raise

    def _verify_device_cookie(self, *, phase: str, method="GET") -> None:
        """Read native domain-aware cookies, never the flattened compatibility mirror."""
        expected = self.registration_snapshot["device_id"]
        trusted = {"chatgpt.com", "auth.openai.com", "sentinel.openai.com", "openai.com"}
        error = None
        if self.device_id != expected:
            error = DeviceReplayError("device_replay_device_id_mismatch", detail={"phase": phase})
        else:
            try:
                cookies = self.session._jar().get_all()
            except Exception:
                cookies = None
            if cookies is None:
                error = DeviceReplayError("device_replay_device_cookie_unobserved", detail={"phase": phase})
            else:
                observed = []
                for cookie in cookies:
                    domain = str(getattr(cookie, "domain", "") or "").lower().lstrip(".")
                    if getattr(cookie, "name", "") != "oai-did" or domain not in trusted:
                        continue
                    observed.append(domain)
                    if getattr(cookie, "value", None) != expected:
                        error = DeviceReplayError(
                            "device_replay_device_cookie_mismatch",
                            detail={"phase": phase, "domain": domain},
                        )
                        break
                if error is None and not all(
                    host in observed or (host.endswith(".openai.com") and "openai.com" in observed)
                    for host in ("chatgpt.com", "auth.openai.com", "sentinel.openai.com")
                ):
                    error = DeviceReplayError("device_replay_device_cookie_missing", detail={"phase": phase})
        if error is not None:
            dispatched = phase == "response" and method.upper() == "POST"
            error.mutation_submitted = dispatched
            error.action_dispatched = dispatched
            error.request_unknown = dispatched
            raise error

    def _check_response_device(self, response, url, *, method) -> None:
        host = urlsplit(str(getattr(response, "url", None) or url)).hostname
        if host in {"auth.openai.com", "chatgpt.com", "sentinel.openai.com"}:
            try:
                self._verify_device_cookie(phase="response", method=method)
            except DeviceReplayError as error:
                self._replay_control_error = error
                raise

    def get(self, url: str, headers=None, **kwargs):
        self._check()
        response = super().get(url, headers=headers, **kwargs)
        self._check_response_device(response, url, method="GET")
        return response

    def post(self, url: str, headers=None, **kwargs):
        self._check()
        response = super().post(url, headers=headers, **kwargs)
        self._check_response_device(response, url, method="POST")
        return response

    def sentinel_kwargs(self) -> dict:
        profile = self.browser_profile
        return {
            "user_agent": profile["user_agent"],
            "screen": profile.get("screen") or f"{profile['screen_width']}x{profile['screen_height']}",
            "lang": profile["lang"], "lang_full": profile["lang_full"],
            "browser_type": profile["browser_type"], "platform": profile["platform"],
            "vendor": profile["vendor"], "hardware_concurrency": profile["hardware_concurrency"],
            "device_memory": profile.get("device_memory"),
            "max_touch_points": profile["max_touch_points"],
            "device_pixel_ratio": profile["device_pixel_ratio"], "timezone": profile["timezone"],
            **{name: profile[name] for name in (
                "sec_ch_ua_full_version_list", "sec_ch_ua_arch", "sec_ch_ua_bitness",
                "sec_ch_ua_model", "sec_ch_ua_platform_version",
            ) if name in profile},
        }

    def request_reset_sentinel(self, flow: str) -> tuple[str, str]:
        from core.kernels.protocol.protocol_oss_2.upstream.sentinel_quickjs import get_sentinel_token_via_quickjs

        self._check()
        result = get_sentinel_token_via_quickjs(
            self, self.device_id, flow=flow, **self.sentinel_kwargs(),
        )
        if self._replay_control_error is not None:
            raise self._replay_control_error
        if not isinstance(result, tuple) or len(result) != 2 or not result[0]:
            raise DeviceReplayError("device_replay_sentinel_failed",
                                    detail={"flow": flow, "kernel": "protocol_oss_2"})
        return result


def open_replayed_session(account: dict, snapshot: dict, proxy: str, *, checkpoint=None) -> ReplayedSession:
    return ReplayedSession(account, snapshot, proxy, checkpoint=checkpoint)


def preflight_replayed_session(email: str, proxy: str, snapshot: dict, checkpoint=None, *,
                              account: dict | None = None) -> tuple[ReplayedSession, str]:
    """Run the existing login warmup on this strict session, with no transport fallback."""
    from core.auth.protocol.login_steps import _warm_protocol_login_context
    from core.auth.protocol.chatgpt_auth import get_csrf_token, probe_auth_session, signin_openai

    if account is None:
        from core import db

        # Inspect the real account; deriving registration_driver from the snapshot
        # would make the provenance check compare the snapshot to itself.
        account = db.get_account_by_email(email) or {}
    elif str(account.get("email") or "").strip().lower() != str(email).strip().lower():
        raise DeviceReplayError("device_replay_account_binding_mismatch")
    session = open_replayed_session(account, snapshot, proxy, checkpoint=checkpoint)
    try:
        session._check()
        _warm_protocol_login_context(session)
        csrf = get_csrf_token(session)
        session._check()
        probe_auth_session(session)
        authorize = signin_openai(session, csrf, email)
        session._check()
        return session, authorize
    except BaseException as error:
        attach_operation_snapshot(error, session)
        try:
            session.close()
        except BaseException:
            # 关闭失败不能替换本次预检的取消、租约或结算主因。
            pass
        raise


preflight = preflight_replayed_session
