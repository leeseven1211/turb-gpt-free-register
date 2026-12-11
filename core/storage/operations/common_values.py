"""任务仓储共享的时间、序列化和脱敏工具。"""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any

from core.accounts.password_setup.transport_diagnostics import safe_password_reset_request_diagnostics
from core.operations import task_gateway as account_task_store
from core.operations.errors import classify_task_error


_SECRET_PARTS = ("password", "otp", "secret", "authorization", "cookie", "token")


_SAFE_PASSWORD_RECEIPT_KEYS = frozenset({
    "password_reset",
    "password_confirmed",
    "remote_password_confirmed",
    "completion_pending",
    "completed_recheck",
    "credentials_saved",
    "business_verified",
})


_SAFE_REPLAY_KEYS = frozenset({
    "replay_mode", "replay_status", "replay_driver", "replay_snapshot_id",
    "replay_evidence",
})


_SAFE_REPLAY_EVIDENCE_KEYS = frozenset({
    "available", "capture_kind", "compared_fields", "coverage", "driver",
    "matched", "mismatched_fields", "missing_fields", "reason", "snapshot_id",
    "status", "strict", "compatible", "registration_snapshot_present",
    "source_kernel_bound", "full_tls_equivalence_verified",
    "source_vm_observed", "source_vm_unobserved",
    "source_http_explicit_headers_observed",
    "source_vm_match_verified", "source_http_match_verified",
})


def _scrub_password_reset_request_diagnostics(value: Any) -> dict | None:
    return safe_password_reset_request_diagnostics(value)


_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}\b")


_PROXY_RE = re.compile(r"(?P<scheme>https?://)[^/@\s]+@", re.IGNORECASE)


def _legacy_timestamp(value: Any) -> datetime | None:
    """Normalize legacy local-wall-clock text before writing or returning UTC.

    Older compatibility rows were written with ``datetime.now().isoformat()``
    and therefore contain local wall-clock time without an offset.  PostgreSQL
    interprets those strings in its UTC session timezone, while the browser
    converts the result to local time and adds the offset a second time.
    """
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.now().astimezone().tzinfo)
    return parsed.astimezone(timezone.utc)


def _legacy_account_timestamp(value: Any) -> datetime | None:
    return _legacy_timestamp(value)


def _legacy_registration_timestamp(value: Any) -> datetime | None:
    return _legacy_timestamp(value)


def _uuid(kind: str, source: object) -> str:
    return uuid.uuid5(uuid.NAMESPACE_URL, f"turb-console:{kind}:{source}").hex


def _text(value: Any, limit: int = 1200) -> str:
    text = _JWT_RE.sub("[REDACTED_TOKEN]", str(value or ""))
    text = _PROXY_RE.sub(r"\g<scheme>***@", text)
    return text[:limit]


def _scrub(value: Any, depth: int = 0) -> Any:
    if depth > 5:
        return "[truncated]"
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for raw_key, raw_value in list(value.items())[:120]:
            key = str(raw_key)[:100]
            lowered = key.lower()
            if lowered == "cause_diagnostics":
                scrubbed = _scrub_password_reset_request_diagnostics(raw_value)
                if scrubbed is not None:
                    raw_value = scrubbed
            if lowered in _SAFE_REPLAY_KEYS:
                if lowered == "replay_evidence":
                    def scrub_evidence(item, depth=0):
                        if depth > 4:
                            return "[truncated]"
                        if isinstance(item, dict):
                            return {
                                str(child_key): (
                                    [
                                        path[:300] for path in list(child_value)[:80]
                                        if isinstance(path, str)
                                        and re.fullmatch(r"[A-Za-z0-9_.\[\]-]{1,300}", path)
                                    ]
                                    if str(child_key).lower() == "source_vm_unobserved"
                                    and isinstance(child_value, (list, tuple))
                                    else scrub_evidence(child_value, depth + 1)
                                )
                                for child_key, child_value in list(item.items())[:80]
                                if str(child_key).lower() in _SAFE_REPLAY_EVIDENCE_KEYS
                            }
                        if isinstance(item, (list, tuple)):
                            return [scrub_evidence(child, depth + 1) for child in list(item)[:80]]
                        if item is None or isinstance(item, (bool, int, float)):
                            return item
                        return str(item)[:300]
                    raw_value = scrub_evidence(raw_value)
                elif lowered == "replay_mode":
                    raw_value = str(raw_value or "").strip().lower()
                    if raw_value not in {"auto", "strict", "compatible"}:
                        continue
                elif not isinstance(raw_value, (str, int, bool)):
                    continue
            elif lowered in _SAFE_PASSWORD_RECEIPT_KEYS:
                if lowered == "password_reset":
                    if str(raw_value).strip().lower() != "confirmed":
                        continue
                    raw_value = "confirmed"
                elif not isinstance(raw_value, bool):
                    continue
            elif any(part in lowered for part in _SECRET_PARTS):
                if key in account_task_store._SAFE_PASSWORD_POLICY_KEYS:
                    valid_driver = lowered.endswith("driver") and isinstance(raw_value, str) and raw_value in {"protocol", "roxy", "roxybrowser", "browser"}
                    valid_mode = lowered.endswith("proxy_mode") and isinstance(raw_value, str) and raw_value in {"direct", "registration", "pool"}
                    if not (isinstance(raw_value, bool) or valid_driver or valid_mode):
                        continue
                elif lowered == "password_setup" and isinstance(raw_value, dict):
                    diagnostics = _scrub_password_reset_request_diagnostics(
                        raw_value.get("cause_diagnostics"),
                    )
                    raw_value = {k: v for k, v in raw_value.items() if k in {
                        "ok", "status", "message", "error", "error_code", "cause_code", "failure_stage",
                        "remote_receipt_state", "mutation_submitted", "action_dispatched", "reconcile_required",
                        "browser_opened", "password_driver", *_SAFE_PASSWORD_RECEIPT_KEYS,
                    }}
                    if diagnostics is not None:
                        raw_value["cause_diagnostics"] = diagnostics
                elif lowered != "password" or not isinstance(raw_value, bool):
                    continue
            out[key] = _scrub(raw_value, depth + 1)
        return out
    if isinstance(value, (list, tuple)):
        return [_scrub(item, depth + 1) for item in list(value)[:120]]
    if isinstance(value, (str, bytes)):
        return _text(value, 2000)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return _text(value, 500)


def _json(value: Any) -> str:
    return json.dumps(_scrub(value), ensure_ascii=False, separators=(",", ":"))


def _decode(value: Any) -> Any:
    if value is None or isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return value


_INTERNAL_GENERATED_COLUMNS = (
    "task_deleted_by_user",
    "run_source_bigint",
    "run_requested_status",
)


def _row(row: dict | None) -> dict | None:
    if row is None:
        return None
    result = dict(row)
    result.pop("private_context", None)
    for key in _INTERNAL_GENERATED_COLUMNS:
        result.pop(key, None)
    for key in ("next_actions", "progress_steps", "result_summary", "diagnostic", "detail", "data"):
        if key in result:
            result[key] = _decode(result[key])
    for key, value in list(result.items()):
        if isinstance(value, datetime):
            result[key] = value.isoformat()
    return result


def _task_is_user_deleted(row: dict | None) -> bool:
    """判断任务是否被用户从任务中心隐藏，保留审计数据。"""
    if not row:
        return False
    data = _decode(row.get("data"))
    return isinstance(data, dict) and str(data.get("deleted_by_user") or "").lower() == "true"


def _error_fields(
    message: Any, *, stage: str = "", task_type: str = "",
    result_summary: dict | None = None, task_status: str = "",
) -> tuple[str | None, str | None, str | None]:
    raw = _text(message, 1600).strip()
    info = classify_task_error(
        raw, stage=stage, task_type=task_type,
        result_summary=result_summary, task_status=task_status,
    ) if raw else None
    return (
        str((info or {}).get("source") or "") or None,
        str((info or {}).get("code") or "") or None,
        raw or None,
    )


def _duration(started: Any, completed: Any, explicit: Any = None) -> int | None:
    if explicit not in (None, ""):
        try:
            return max(0, int(explicit))
        except (TypeError, ValueError):
            pass
    if not started or not completed:
        return None
    try:
        left = datetime.fromisoformat(str(started).replace("Z", "+00:00"))
        right = datetime.fromisoformat(str(completed).replace("Z", "+00:00"))
        return max(0, int((right - left).total_seconds() * 1000))
    except (TypeError, ValueError):
        return None
