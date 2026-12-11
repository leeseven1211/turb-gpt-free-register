"""当前 Run 的事件事实、证据归属和引用核验。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from core.operations.stages import is_task_lifecycle_stage, normalize_stage, normalize_step_state, resolve_step

from .legacy import can_refine, identifier, issue_from_code, issue_operations, mapping, operation_name, request_observation
from .normalization_identity import (
    _ACTION_IDS, _SCOPE_IDS, _compatible, _current_record_identity, _current_request, _event_id,
    _merge_identity, _record_identity, _record_relation,
)


_NON_BUSINESS_STAGES = frozenset({"event", "result", "queued", "complete", "interrupted"})
_MAX_PRIMARY_REFS = 4


def _reference(identity: Mapping, *, event_id: str | None, event_uuid: str | None, scope: Mapping) -> dict | None:
    if not event_id and not event_uuid:
        return None
    # Run UUID 来自已经核验同一 run_id 的上下文。未记录的 execution/request 不回填。
    return {
        "kind": "event", "event_id": event_id,
        **({"event_uuid": event_uuid} if event_uuid else {}),
        **({"run_uuid": scope["run_uuid"]} if scope.get("run_uuid") else {}),
        **{key: identity[key] for key in (*_SCOPE_IDS, "request_id") if key in identity},
    }


def _location(record: Mapping | None) -> dict | None:
    if not record or not any(value is not None for value in record.values()):
        return None
    return {key: record.get(key) for key in (
        "step_id", "stage", "operation", "request_id", "route_attempt_no", "evidence_ref",
    )}


def _unique_refs(refs) -> list[dict]:
    result = []
    seen = set()
    for ref in refs:
        if not ref:
            continue
        if ref.get("event_id") is not None:
            key = ("event_id", ref["event_id"])
        elif ref.get("event_uuid") is not None:
            key = ("event_uuid", ref["event_uuid"])
        else:
            key = tuple(sorted((field, value) for field, value in ref.items() if field != "summary"))
        if key not in seen:
            seen.add(key)
            result.append(ref)
    return result


@dataclass
class _Event:
    identity: dict
    raw_type: str
    state: str | None
    stage: str | None
    location: dict | None
    ref: dict | None
    issue: dict | None
    relation: str | None
    child_scope: dict
    plan_country: str | None = None


def _event_state(event_type: str, detail: Mapping) -> str | None:
    type_state = normalize_step_state(event_type.removeprefix("stage.")) if event_type.startswith("stage.") else None
    detail_state = normalize_step_state(detail.get("step_state") or detail.get("state_after"))
    if type_state and detail_state and type_state != detail_state:
        return None
    if type_state:
        return type_state
    if event_type == "remote.receipt_received" and detail.get("outcome") == "rejected":
        return "failed"
    if event_type == "request.failed":
        return "failed"
    if event_type in {"diagnostic.observation", "legacy.progress"} or event_type.startswith("run."):
        return None
    return detail_state


def _event_fact(event: Mapping, *, scope: Mapping, scope_ids: Mapping) -> _Event | None:
    detail = mapping(event.get("detail"))
    identity = _record_identity(event, detail)
    if identity is None or not _compatible(identity, scope_ids):
        return None
    # 存储提供同 Run 的原始事件。无 Run 或只有 task_id 不能证明归属。
    if not scope_ids.get("run_id") or identity.get("run_id") != scope_ids["run_id"]:
        return None
    raw_type = identifier(event.get("event_type")) or ""
    state = _event_state(raw_type, detail)
    stage = identifier(detail.get("raw_stage") or event.get("raw_stage") or event.get("stage"))
    plan_country = None
    if scope["task_type"] == "plan_check" and raw_type in {"promotion.query.recorded", "note.warning"}:
        from core.accounts.plans.errors import country_plan_event

        country_fact = country_plan_event({**event, "detail": dict(detail)})
        if country_fact:
            country, succeeded = country_fact
            expected_state = "success" if succeeded else "failed"
            if state in (None, expected_state):
                plan_country, state, stage = country, expected_state, "plan_check"
    if raw_type == "diagnostic.observation" or raw_type.startswith("run.") or stage in _NON_BUSINESS_STAGES:
        stage = None
    if is_task_lifecycle_stage(scope["task_type"], stage):
        stage = None
    operation = "plan_check" if plan_country else operation_name(detail) or operation_name(event)
    code = identifier(detail.get("reason_code") or detail.get("cause_code") or detail.get("error_code")
                      or event.get("reason_code") or event.get("cause_code"))
    fields = detail
    source = "failure_event"
    if state == "failed":
        for record in (detail, *(mapping(detail.get(key)) for key in (
            "request_diagnostics", "auth_diagnostics", "cause_diagnostics",
        ))):
            request_code, request_operation, request_fields = request_observation(record)
            if request_code is None:
                continue
            declared = _current_record_identity(record)
            if declared is None:
                continue
            request_identity = _merge_identity(identity, declared)
            if request_identity is None or not _compatible(request_identity, scope_ids):
                continue
            if operation and operation != request_operation:
                continue
            if code:
                saved = issue_from_code(code, source=source)
                if saved["resolution"] == "identified" or (
                    saved["resolution"] == "coarse"
                    and not can_refine(saved, operation=request_operation)
                ):
                    continue
            operation, code, fields, identity = request_operation, request_code, request_fields, request_identity
            source = "failure_request"
            break
        if code is None:
            # 普通事件的顶层 error_code 可由旧分类器写入，保留其来源。
            fallback = identifier(event.get("error_code"))
            if fallback:
                code, source = fallback, "legacy_event"
    ref = _reference(identity, event_id=_event_id(event.get("id") or event.get("event_id")),
                     event_uuid=identifier(event.get("event_uuid")), scope=scope)
    location = None
    if stage or operation:
        location = _location({
            "step_id": resolve_step(scope["task_type"], stage, dict(detail)) if stage else None,
            "stage": stage, "operation": operation, "request_id": identity.get("request_id"),
            "route_attempt_no": identity.get("route_attempt_no"), "evidence_ref": ref,
        })
    issue = None
    if state == "failed" and code:
        issue = issue_from_code(code, source=source, location=location, refs=[ref] if ref else [], fields=fields,
                                provider=identifier(detail.get("provider") or event.get("provider")))
    layers = (detail, mapping(detail.get("scope")), event, mapping(event.get("scope")))
    child_scope = {}
    for key in ("task_id", "run_id", "execution_id"):
        value = next((layer[f"child_{key}"] for layer in layers if layer.get(f"child_{key}") is not None), None)
        child_scope[key] = identifier(value) if key == "execution_id" else _event_id(value)
    relation = _record_relation(detail, event)
    if relation is None and stage == "cleanup":
        relation = "cleanup"
    return _Event(identity, raw_type, state, stage, location, ref, issue, relation, child_scope, plan_country)


def _ref_index(rows: Sequence[Mapping], events: list[_Event]) -> dict:
    # 本批已读取但归属校验失败的行，不能从归档引用路径重新进入。
    index = {
        (field, key): None for row in rows
        for field, key in (
            ("event_id", _event_id(row.get("id") or row.get("event_id"))),
            ("event_uuid", identifier(row.get("event_uuid"))),
        ) if key
    }
    index.update({
        (field, event.ref[field]): event
        for event in events if event.ref
        for field in ("event_id", "event_uuid") if event.ref.get(field)
    })
    return index


def _same_action(left: _Event, right: _Event) -> bool:
    if not left.location or not right.location or left.stage != right.stage:
        return False
    if left.plan_country != right.plan_country:
        return False
    fields = ("execution_id", "attempt_id", "step_instance_id", *_ACTION_IDS)
    return (
        left.location["operation"] == right.location["operation"]
        and any(left.identity.get(key) is not None for key in fields)
        and all(left.identity.get(key) == right.identity.get(key) for key in fields)
    )


def _mark_recoveries(events: Sequence[_Event]) -> None:
    pending = []
    for event in events:
        if event.relation is not None:
            continue
        if event.state == "failed":
            pending.append(event)
        elif event.state == "success":
            for failure in pending:
                if _same_action(failure, event):
                    failure.relation = "recovered"
            pending = [failure for failure in pending if failure.relation is None]


def _verified_ref(
    ref: Mapping, *, identity: Mapping, event_index: Mapping, target: str | None = None,
    claimed_issue: Mapping | None = None,
) -> dict | None:
    ref_ids = _merge_identity(ref)
    if ref_ids is None or not _compatible(ref_ids, identity):
        return None
    if ref.get("kind") != "event":
        return dict(ref)
    keys = [(key, ref[key]) for key in ("event_id", "event_uuid") if ref.get(key)]
    if any(key in event_index and event_index[key] is None for key in keys):
        return None
    matching = [event_index.get(key) for key in keys]
    event = next((found for found in matching if found is not None), None)
    if event is None:
        # 归档引用仍可凭已有 Run 身份保留。
        in_run = any(identity.get(key) is not None and identity[key] == ref_ids.get(key)
                     for key in ("run_id", "run_uuid"))
        return dict(ref) if in_run and (target != "failure" or _current_request(ref_ids, identity)) else None
    if any(found is not event for found in matching if found is not None):
        return None
    if any(ref.get(key) and event.ref.get(key) != ref[key] for key in ("event_id", "event_uuid")):
        return None
    if not _compatible(ref_ids, event.identity) or not _compatible(event.identity, identity):
        return None
    if target == "failure" and (
        (event.state != "failed" and event.raw_type != "diagnostic.observation")
        or event.relation is not None or not _current_request(event.identity, identity)
    ):
        return None
    if claimed_issue is not None and not _supports_claimed_location(event, claimed_issue):
        return None
    if target == "success" and (event.state != "success" or event.relation is not None):
        return None
    return {**event.ref, **({"summary": ref["summary"]} if ref.get("summary") else {})}


def _supports_claimed_location(event: _Event, claim: Mapping) -> bool:
    location = event.location or {}
    claimed_location = claim.get("location") or {}
    stage, claimed_stage = location.get("stage"), claimed_location.get("stage")
    if stage and claimed_stage and normalize_stage(stage) != normalize_stage(claimed_stage):
        return False
    operations = issue_operations(claim)
    operation = location.get("operation")
    return not (operation and operations and operation not in operations)


def _cause_ref(event: _Event, relation: str) -> dict:
    issue = event.issue
    target = event.child_scope if relation == "child" else event.identity
    return {
        "relation": relation, **{key: target.get(key) for key in ("task_id", "run_id", "execution_id")},
        "reason_code": issue["reason_code"], "resolution": issue["resolution"], "evidence_ref": event.ref,
    }
