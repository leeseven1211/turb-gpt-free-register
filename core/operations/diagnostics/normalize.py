"""组织当前 Run 的诊断证据、主因裁决和结果投影。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date

from .contracts import CATALOG_VERSION, SCHEMA_VERSION, serialize_observation
from .legacy import adapt_legacy, identifier, issue_from_code, mapping
from .normalization_arbitration import (
    _RESOLUTION_RANK as _RESOLUTION_RANK,
    _Candidate,
    _arbitrate,
    _choose as _choose,
    _event_refs,
    _referenced_identity,
    _refines as _refines,
    _same_attempt as _same_attempt,
    _shared_location as _shared_location,
    _supports_primary as _supports_primary,
    _with_support as _with_support,
)
from .normalization_evidence import (
    _MAX_PRIMARY_REFS,
    _NON_BUSINESS_STAGES as _NON_BUSINESS_STAGES,
    _Event as _Event,
    _cause_ref,
    _event_fact,
    _event_state as _event_state,
    _location,
    _mark_recoveries,
    _ref_index,
    _reference as _reference,
    _same_action as _same_action,
    _supports_claimed_location as _supports_claimed_location,
    _unique_refs,
    _verified_ref,
)
from .normalization_identity import (
    _ACTION_IDS as _ACTION_IDS,
    _ATTEMPT_KEYS as _ATTEMPT_KEYS,
    _ID_FIELDS as _ID_FIELDS,
    _RELATED_EVENT_KINDS as _RELATED_EVENT_KINDS,
    _SCOPE_IDS,
    _compatible,
    _current_record_identity,
    _current_request,
    _event_id,
    _identity,
    _merge_identity,
    _record_identity as _record_identity,
    _record_relation as _record_relation,
)


_GAP = "task_failure_diagnostics_missing"
_FAILURE_STATUSES = frozenset({
    "failed", "stopped", "cancelled", "canceled", "interrupted", "deactivated",
    "unsupported", "attention_required", "request_unknown", "manual_reconcile", "partial_success",
    "unknown", "unconfirmed", "password_result_unknown", "password_confirmation_pending",
    "credential_pending_confirmation",
})
_SUCCESS_STATUSES = frozenset({"success", "succeeded"})
_ACTION_DEFAULTS = {
    "request_id": None, "evidence_ref": None, "submission": "unobserved", "response": "unobserved",
    "business_result": "unconfirmed", "local_result": "unobserved",
}


def _structured_issue(authored: Mapping, *, current: Mapping, event_index: Mapping) -> dict | None:
    code = authored.get("reason_code")
    if not code:
        return None
    evidence = mapping(authored.get("evidence"))
    location = _location(authored.get("location"))
    supplied_refs = list(evidence.get("refs", []))
    if location and location["evidence_ref"]:
        supplied_refs.insert(0, location["evidence_ref"])
    refs = []
    for original in supplied_refs:
        ref = _verified_ref(original, identity=current, event_index=event_index,
                            target="failure", claimed_issue=authored)
        if (location or {}).get("evidence_ref") == original:
            location = _location({**location, "evidence_ref": ref}) if ref else None
        if ref:
            refs.append(ref)
    if supplied_refs and not refs:
        return None
    return issue_from_code(
        code, source=evidence.get("source") or "structured", authored=authored,
        location=location, refs=_unique_refs(refs)[:_MAX_PRIMARY_REFS], fields=evidence,
    )


def _scope_and_basis(context: Mapping) -> tuple[dict, dict, dict]:
    declared = {**mapping(context.get("scope")), **context}
    identity = _identity(declared)
    scope = {
        "task_type": identifier(declared.get("task_type")) or "unknown",
        **{key: identity.get(key) for key in _SCOPE_IDS},
    }
    completed_at = context.get("completed_at")
    if isinstance(completed_at, date):
        completed_at = completed_at.isoformat()
    basis = {
        "source_token": context.get("source_token"),
        "terminal_status": identifier(context.get("status") or context.get("terminal_status")),
        "execution_id": scope["execution_id"], "completed_at": completed_at,
        "evidence_tokens": list(context.get("evidence_tokens") or []),
    }
    return scope, basis, identity


def normalize_diagnostic(
    *, context: Mapping, observation: Mapping | None, evidence: Sequence[Mapping], legacy: Mapping,
) -> dict:
    """规范化当前 Run 的证据。原结算和旧恢复策略独立保留。"""
    scope, basis, identity = _scope_and_basis(context)
    observation = serialize_observation(observation) or {}
    observed_scope = mapping(observation.get("scope"))
    merged_scope = _merge_identity(identity, observed_scope)
    if merged_scope is None or observed_scope.get("task_type") not in (None, scope["task_type"]):
        observation, merged_scope = {}, identity

    ordered = list(evidence)
    if ordered and all(_event_id(row.get("id")) for row in ordered):
        ordered.sort(key=lambda row: int(row["id"]))
    scope_ids = {key: merged_scope[key] for key in _SCOPE_IDS if key in merged_scope}
    events = [fact for row in ordered if (fact := _event_fact(row, scope=scope, scope_ids=scope_ids)) is not None]
    _mark_recoveries(events)
    index = _ref_index(ordered, events)

    observed_primary = mapping(observation.get("primary"))
    location = mapping(observed_primary.get("location"))
    observed_identity = _merge_identity(merged_scope, mapping(location.get("evidence_ref")), location)
    anchor = None
    if observed_identity is not None:
        primary_observation = _structured_issue(observed_primary, current=observed_identity, event_index=index)
        if primary_observation:
            referenced = _referenced_identity(primary_observation, index)
            anchor = _Candidate(primary_observation, _merge_identity(observed_identity, referenced) or observed_identity)
    current = anchor.identity if anchor else merged_scope
    primary_refs = _event_refs(anchor.issue) if anchor else set()

    failures, candidates = [], [anchor] if anchor else []
    related = [*observation.get("related_causes", [])]
    for event in events:
        if event.state != "failed":
            continue
        if event.relation:
            if event.issue:
                related.append(_cause_ref(event, event.relation))
        elif _current_request(event.identity, current) or (
            event.ref and any((key, event.ref.get(key)) in primary_refs for key in ("event_id", "event_uuid"))
        ):
            failures.append(event)
            if event.issue:
                candidates.append(_Candidate(event.issue, event.identity))

    def legacy_identity(*records: Mapping) -> dict | None:
        resolved = _current_record_identity(*records)
        return resolved if resolved is not None and _current_request(resolved, current) else None

    summary = mapping(legacy.get("result_summary"))
    if (legacy_ids := _current_record_identity(legacy)) is None or not _compatible(legacy_ids, current):
        legacy, summary = {}, {}
    elif (summary_ids := _current_record_identity(legacy, summary)) is None or not _compatible(summary_ids, current):
        legacy, summary = {**legacy, "result_summary": {}}, {}
    old_event = _event_id(legacy.get("failure_event_id") or summary.get("failure_event_id"))
    referred = index.get(("event_id", old_event)) if old_event else None
    if referred is None or referred.relation is None:
        old_candidates = adapt_legacy(
            legacy, scope=scope, terminal_status=basis["terminal_status"],
            resolve_identity=legacy_identity,
        )
        candidates.extend(_Candidate(issue, ids) for issue, ids in old_candidates)

    primary, issues = _arbitrate(candidates, anchor)
    issues.extend(issue for item in observation.get("issues", [])
                  if (issue := _structured_issue(item, current=scope_ids, event_index=index)) is not None)
    status = basis["terminal_status"]
    if status in _SUCCESS_STATUSES and primary:
        if primary["reason_code"] != _GAP:
            issues.insert(0, primary)
        primary = None
    if primary is None and status in _FAILURE_STATUSES:
        # 单个明确失败事件可证明位置，其正文和其它事件不参与推断具体原因。
        positions = [event for event in failures if event.location]
        failure = positions[0] if len(positions) == 1 else None
        primary = issue_from_code(_GAP, source="failure_event" if failure else "legacy_adapter",
                                  location=failure.location if failure else None,
                                  refs=[failure.ref] if failure and failure.ref else [])

    last_success = _location(observation.get("last_success"))
    if last_success and last_success["evidence_ref"]:
        ref = _verified_ref(last_success["evidence_ref"], identity=scope_ids, event_index=index, target="success")
        last_success = _location({**last_success, "evidence_ref": ref}) if ref else None
    if last_success is None:
        last_success = next((event.location for event in reversed(events)
                             if event.state == "success" and event.location and event.relation is None), None)
    progress = next((event.stage for event in reversed(events) if event.stage), None)
    actions = []
    for fact in observation.get("actions", []):
        ref = fact.get("evidence_ref")
        if ref:
            action_identity = _merge_identity(scope_ids, fact)
            ref = _verified_ref(ref, identity=action_identity, event_index=index) if action_identity is not None else None
            if not ref:
                continue
        actions.append({**_ACTION_DEFAULTS, **fact, "evidence_ref": ref})

    origin = "legacy_adapter"
    if observation.get("origin") == "correction":
        origin = "correction"
    elif primary is not None:
        origin = "legacy_adapter" if primary["evidence"]["source"].startswith("legacy") else "structured"
    elif observation or last_success:
        origin = "structured"

    def unique_records(records):
        # 同一规范结果可再次穿过存储核验；只合并完全相同的事实，保留不同身份或证据。
        result = []
        for record in records:
            if record not in result:
                result.append(record)
        return result

    return {
        "schema_version": SCHEMA_VERSION, "catalog_version": CATALOG_VERSION,
        "origin": origin, "scope": scope, "basis": basis,
        "primary": primary, "last_success": last_success,
        "last_observed_stage": progress or observation.get("last_observed_stage") or identifier(legacy.get("progress_stage")),
        "actions": actions, "related_causes": unique_records(related), "issues": unique_records(issues),
        "aggregate": observation.get("aggregate"),
    }
