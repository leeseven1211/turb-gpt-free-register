"""批量账号受理回执，历史重放保留原冻结刷新选择。"""
from __future__ import annotations

from collections.abc import Mapping

from contracts.operation_drivers import REFRESH_AT_HISTORICAL_VERSIONS


def receipt_details(operation, data):
    snapshot = data.get("config_snapshot") or {}
    result = {"config_snapshot_revision": snapshot.get("config_snapshot_revision")} if snapshot else {}
    if operation == "live":
        result["live_check_driver"] = data.get("driver")
    if operation != "token":
        return result
    from core.accounts.liveness.settings import normalize_refresh_request

    raw_driver = str(data.get("refresh_driver") or snapshot.get("refresh_driver") or "protocol").strip().lower()
    canonical = normalize_refresh_request(raw_driver)
    version = REFRESH_AT_HISTORICAL_VERSIONS.get(raw_driver)
    if canonical == "protocol" and version is None and isinstance(snapshot, Mapping):
        version = REFRESH_AT_HISTORICAL_VERSIONS.get(str(snapshot.get("refresh_protocol_version") or "").lower())
    driver = {"v1": "legacy", "v2": "protocol_v2", "v3": "protocol_v3"}.get(version, canonical)
    result.update(token_refresh_driver=driver, refresh_driver=driver)
    if version:
        result["protocol_version"] = version
    return result
