"""从规范诊断投影展示文字和旧接口的展示字段。"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy

from core.operations.stages import stage_label

from .catalog import CATEGORY_LABELS, REASON_ALIASES, get_reason
from .contracts import CATALOG_VERSION
from .legacy import mapping

_LEGACY_POLICY_FIELDS = ("retryability", "remote_state_impact", "next_action", "reconcile_required")
_DISPLAY_CODES: dict[str, str] = {}
for _alias, _canonical in REASON_ALIASES.items():
    _DISPLAY_CODES.setdefault(_canonical, _alias)


def project_diagnostic(diagnostic: Mapping, *, catalog_version: int) -> dict:
    """当前目录下的展示字段由原因码和实际失败位置生成。"""
    if type(catalog_version) is not int or catalog_version != CATALOG_VERSION:
        raise ValueError("不支持的诊断目录版本")
    primary = mapping(diagnostic.get("primary"))
    reason = get_reason(primary["reason_code"]) if primary.get("reason_code") else None
    location = mapping(primary.get("location"))
    return {
        "reason_label": reason.short_label if reason else None,
        "category_label": CATEGORY_LABELS[reason.category] if reason else None,
        "summary": reason.summary_template if reason else None,
        "step_label": stage_label(location["step_id"]) if location.get("step_id") else None,
        "stage_label": stage_label(location["stage"]) if location.get("stage") else None,
    }


def diagnostic_error_info(diagnostic: Mapping, *, legacy_policy: Mapping) -> dict:
    """生成兼容展示。策略字段逐项复制已有旧策略。"""
    primary = mapping(diagnostic.get("primary"))
    code = primary.get("reason_code")
    if not code:
        return {}
    labels = project_diagnostic(diagnostic, catalog_version=CATALOG_VERSION)
    display_code = _DISPLAY_CODES.get(code, code)
    return {
        "code": code, "cause_code": code, "display_code": display_code, "cause_display_code": display_code,
        "summary": labels["summary"], "cause_summary": labels["summary"],
        "category": primary["category"], "stage": mapping(primary.get("location")).get("stage"),
        **{key: deepcopy(legacy_policy[key]) for key in _LEGACY_POLICY_FIELDS if key in legacy_policy},
    }
