"""诊断证据的运行、请求和相关事件身份。"""

from __future__ import annotations

from collections.abc import Mapping

from .contracts import DiagnosticValidationError, _public_id
from .legacy import identifier, mapping


_SCOPE_IDS = ("task_id", "run_id", "run_uuid", "execution_id", "attempt_id")
_ACTION_IDS = ("request_id", "route_attempt_no")
_ID_FIELDS = (*_SCOPE_IDS, *_ACTION_IDS, "step_instance_id")
_RELATED_EVENT_KINDS = frozenset({"historical", "recovered", "child", "cleanup"})
_ATTEMPT_KEYS = (*_ACTION_IDS, "attempt_id", "step_instance_id")


def _identity(record: Mapping) -> dict:
    result = {}
    for field in _ID_FIELDS:
        value = record.get(field)
        if value is None:
            continue
        if field in {"task_id", "run_id", "attempt_id"}:
            value = _public_id(value, field)
        elif field == "route_attempt_no":
            if type(value) is not int or not 0 <= value <= 2**63 - 1:
                raise DiagnosticValidationError("线路尝试编号无效")
        else:
            value = identifier(value)
            if value is None:
                raise DiagnosticValidationError(f"{field} 关联标识无效")
        if value is not None:
            result[field] = value
    return result


def _compatible(left: Mapping, right: Mapping) -> bool:
    return all(key not in right or value == right[key] for key, value in left.items())


def _merge_identity(*records: Mapping) -> dict | None:
    merged = {}
    try:
        for record in records:
            current = _identity(record)
            if not _compatible(merged, current):
                return None
            merged.update(current)
    except DiagnosticValidationError:
        return None
    return merged


def _record_identity(*records: Mapping) -> dict | None:
    """逐层合并记录本身和 scope；任何明确冲突都使整条事实无效。"""
    if any(not isinstance(record, Mapping) for record in records):
        return None
    return _merge_identity(*(layer for record in records for layer in (record, mapping(record.get("scope")))))


def _record_relation(*records: Mapping) -> str | None:
    layers = [layer for record in records for layer in (record, mapping(record.get("scope")))]
    if any(layer.get(key) is not None for layer in layers
           for key in ("child_task_id", "child_run_id", "child_execution_id")):
        return "child"
    return next((relation for layer in layers
                 if (relation := identifier(layer.get("relation"))) in _RELATED_EVENT_KINDS), None)


def _current_record_identity(*records: Mapping) -> dict | None:
    """历史、恢复、子任务和清理记录不能重新作为当前执行的主因。"""
    return None if _record_relation(*records) else _record_identity(*records)


def _event_id(value: object) -> str | None:
    try:
        return _public_id(value, "event_id")
    except DiagnosticValidationError:
        return None


def _current_request(identity: Mapping, current: Mapping) -> bool:
    if not _compatible(identity, current):
        return False
    if not any(key in current for key in _ATTEMPT_KEYS):
        return True
    return all(identity.get(key) == value for key, value in current.items() if key not in {
        "task_id", "run_id", "run_uuid",
    })
