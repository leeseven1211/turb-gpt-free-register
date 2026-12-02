"""公开任务结果与内部远端回执状态的展示边界。"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy

from core.operations.diagnostics import CATALOG_VERSION, diagnostic_error_info, project_diagnostic


def diagnostic_failure(record: Mapping) -> dict | None:
    """以读模型的有效性和规范主原因生成公开失败摘要。"""
    if record.get('diagnostic_state') == 'stale':
        return {'message': record['error_message'], 'reason_code': None, 'stage': None,
                'step_id': None, 'event_id': None, 'error_info': None} if record.get('error_message') else None
    diagnostic = record.get('diagnostic') or {}
    issue = diagnostic.get('primary') or {}
    if not issue:
        return None
    location = issue.get('location') or {}
    ref = location.get('evidence_ref') or {}
    labels = project_diagnostic(diagnostic, catalog_version=CATALOG_VERSION)
    policy = record.get('error_info') or (record.get('result_summary') or {}).get('error_info') or {}
    return {'reason_code': issue['reason_code'], 'step_id': location.get('step_id'), 'stage': location.get('stage'),
            'label': labels['step_label'] or labels['stage_label'], 'event_id': ref.get('event_id'),
            'message': labels['summary'], 'error_info': diagnostic_error_info(diagnostic, legacy_policy=policy)}


UNCONFIRMED_RESULT_STATUSES = frozenset({
    "attention_required", "request_unknown", "manual_reconcile", "unknown",
    "unconfirmed", "password_result_unknown", "password_confirmation_pending",
    "credential_pending_confirmation",
})


def public_result_status(status, summary: Mapping | None = None) -> str:
    """公开结果必须明确失败；已记录的部分成功保留独立成果。"""
    value = str(status or "").strip().lower()
    if value not in UNCONFIRMED_RESULT_STATUSES:
        return value
    requested = str((summary or {}).get("requested_status") or "").strip().lower()
    return "partial_success" if requested == "partial_success" else "failed"


def public_result_status_sql(
    expression: str, summary_expression: str | None = None, *, requested_status_expression: str | None = None,
) -> str:
    """生成与 Python 投影等价的 SQL，保证分页、筛选和统计一致。"""
    statuses = ",".join(repr(value) for value in sorted(UNCONFIRMED_RESULT_STATUSES))
    if requested_status_expression is None and summary_expression is not None:
        requested_status_expression = f"({summary_expression})->>'requested_status'"
    partial = (
        f"LOWER(BTRIM(COALESCE({requested_status_expression},'')))='partial_success'"
        if requested_status_expression else "FALSE"
    )
    return (
        f"CASE WHEN LOWER(BTRIM(COALESCE(({expression})::text,''))) IN ({statuses}) "
        f"THEN CASE WHEN {partial} THEN 'partial_success' ELSE 'failed' END "
        f"ELSE LOWER(BTRIM(COALESCE(({expression})::text,''))) END"
    )


def public_progress_snapshot(value):
    """公开进度副本只转换任务状态；条件/重试的 unknown 属于关系证据。"""
    if isinstance(value, Mapping):
        summary = value.get("result_summary")
        summary = summary if isinstance(summary, Mapping) else value
        result = {
            key: ({field: deepcopy(detail) if field in {"condition", "retry"} else public_progress_snapshot(detail)
                   for field, detail in item.items()} if key == "execution" and isinstance(item, Mapping)
                  else deepcopy(item) if key in {
                "result_summary", "data", "remote_raw", "remote_intent", "remote_receipt",
                "auth_diagnostics", "cause_diagnostics",
            } else public_result_status(item, summary)
                  if key in {"status", "state", "display_status", "run_status"}
                  and isinstance(item, str) and item.strip().lower() in UNCONFIRMED_RESULT_STATUSES
                  else public_progress_snapshot(item))
            for key, item in value.items()
        }
        terminal = next((result[key] for key in ("status", "display_status")
                         if isinstance(value.get(key), str)
                         and value[key].strip().lower() in UNCONFIRMED_RESULT_STATUSES), None)
        if terminal and str(value.get("state") or "").strip().lower() in {
            "pending", *UNCONFIRMED_RESULT_STATUSES,
        }:
            result["state"] = "success" if terminal == "partial_success" else "failed"
        return result
    if isinstance(value, list):
        return [public_progress_snapshot(item) for item in value]
    if isinstance(value, tuple):
        return tuple(public_progress_snapshot(item) for item in value)
    return value
