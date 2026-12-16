"""Team 聚合沿用已核验子 Run 的共同失败位置，证据身份留在父子引用中。"""
from collections.abc import Mapping

from core.operations.diagnostics.adapters.aggregates import (
    aggregate_observation as _aggregate_observation,
    child_cause,
    known_code,
)

_FAILED_STATUSES = frozenset({
    "failed", "deactivated", "interrupted", "partial_success", "unsupported", "blocked",
    "attention_required", "request_unknown", "cancelled", "stopped",
})
_LOCATION_FIELDS = ("stage", "step_id", "operation")


def item_for_child(run):
    """调用方已核对固定任务和 Run，过期诊断不得提供位置。"""
    diagnostic = run.get("diagnostic") if run.get("diagnostic_state") == "ready" else None
    item = {"status": run.get("status"), "child_cause": child_cause(run)}
    if isinstance(diagnostic, Mapping):
        item["child_primary"] = diagnostic.get("primary")
        item["child_issues"] = [issue for issue in diagnostic.get("issues") or [] if isinstance(issue, Mapping)]
    return item


def aggregate_observation(items, *, detail_ref, component, stage=None):
    """同一原因且每个失败子项位置一致时，父链保留共同阶段与动作。"""
    rows = list(items)
    result = _aggregate_observation(rows, detail_ref=detail_ref, component=component, stage=stage)
    primary = result.get("primary")
    if not primary:
        return result
    locations = []
    for row in rows:
        cause = row.get("child_cause") or {}
        code = known_code(cause.get("reason_code"), row.get("reason_code"), row.get("error_code"))
        if row.get("status") not in _FAILED_STATUSES or code != primary["reason_code"]:
            continue
        child = row.get("child_primary") or {}
        location = child.get("location") if child.get("reason_code") == primary["reason_code"] else None
        if not location or not any(location.get(key) for key in ("stage", "step_id")):
            return result
        locations.append({key: location.get(key) for key in _LOCATION_FIELDS})
    if locations and all(location == locations[0] for location in locations):
        # 子请求编号和证据不能冒充父请求；精确 Run 引用由 related_causes 和样本保留。
        primary["location"] = {**locations[0], "request_id": None, "route_attempt_no": None, "evidence_ref": None}
    return result
