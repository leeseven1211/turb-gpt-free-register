"""Explicit strict registration replay; no ordinary-operation fallback gates."""
from .contracts import DeviceReplayError, ReplayValidation, validate_registration_snapshot
from .session import ReplayedSession, open_replayed_session, preflight, preflight_replayed_session
from .probe import probe_snapshot
from .authentication import authenticate_replayed_password

__all__ = [
    "DeviceReplayError", "ReplayValidation", "ReplayedSession",
    "validate_registration_snapshot", "open_replayed_session",
    "preflight", "preflight_replayed_session",
    "probe_snapshot",
    "authenticate_replayed_password",
]
