"""套餐活动的有限脱敏证据和诊断快照。"""
from __future__ import annotations

import math
import re
from typing import Any, Mapping


MAX_CAMPAIGNS_PER_PLAN = 16
_MAX_TEXT_LENGTH = 512
_MAX_DIAGNOSTIC_FIELDS = 32
_MAX_EVIDENCE_CAMPAIGNS = 64
_METADATA_FIELDS = ("title", "summary", "promotion_type", "promotion_type_label")


def sanitize_promotion_text(value: Any) -> str | None:
    """证据只接收有限文本，并移除夹带在文案里的凭据与邮箱。"""
    if not isinstance(value, str):
        return None
    text = value[:_MAX_TEXT_LENGTH]
    text = re.sub(r"(?i)\bBearer\s+[^\s,;]+", "[已脱敏]", text)
    text = re.sub(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*", "[已脱敏]", text)
    text = re.sub(r"(?i)\b(?:access_token|refresh_token|token|password|cookie|otp)\s*[:=]\s*[^\s,;]+", "[已脱敏]", text)
    text = re.sub(r"(?i)\bsk-[A-Za-z0-9_-]{8,}", "[已脱敏]", text)
    text = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[邮箱已脱敏]", text)
    text = re.sub(r"(?i)(https?://)[^\s/@]+:[^\s/@]+@", r"\1[已脱敏]@", text)
    return text


def _safe_scalar(value: Any) -> Any:
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str):
        return sanitize_promotion_text(value)
    if isinstance(value, int):
        return value if value.bit_length() <= 1024 else None
    if isinstance(value, float) and math.isfinite(value):
        return value
    return None


def _field_names(value: Mapping[str, Any]) -> list[str]:
    """只保留字段名，未知结构的值不进入诊断证据。"""
    return [
        key for key in value
        if isinstance(key, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", key)
        and sanitize_promotion_text(key) == key
    ][:_MAX_DIAGNOSTIC_FIELDS]


def _value_type(value: Any) -> str:
    if isinstance(value, Mapping):
        return "object"
    if isinstance(value, list):
        return "array"
    return "null" if value is None else ("string" if isinstance(value, str) else "scalar")


def _campaign_shape(plan: str, value: Any, *, index: int | None = None) -> dict:
    """诊断形状保持扁平，避免任务摘要的深度裁剪丢失活动证据。"""
    shape = {"plan": plan, "type": _value_type(value)}
    if index is not None:
        shape["index"] = index
    if isinstance(value, list):
        shape["length"] = len(value)
    if isinstance(value, Mapping):
        shape["fields"] = _field_names(value)
        metadata = value.get("metadata")
        shape["metadata_type"] = _value_type(metadata)
        if isinstance(metadata, Mapping):
            shape["metadata_fields"] = _field_names(metadata)
            for key in ("discount", "duration"):
                nested = metadata.get(key)
                shape[f"{key}_type"] = _value_type(nested)
                if isinstance(nested, Mapping):
                    shape[f"{key}_fields"] = _field_names(nested)
    return shape


def _flat_campaign_evidence(plan: str, campaign: Mapping[str, Any], *, index: int | None = None) -> dict:
    """白名单证据保留原标量类型，活动文本只保存有限脱敏内容。"""
    result = {"plan": plan}
    if index is not None:
        result["index"] = index
    if "id" in campaign:
        result["campaign_id"] = _safe_scalar(campaign["id"])
    metadata = campaign.get("metadata")
    if isinstance(metadata, Mapping):
        result.update({key: _safe_scalar(metadata[key]) for key in _METADATA_FIELDS if key in metadata})
        discount = metadata.get("discount")
        if isinstance(discount, Mapping) and "percentage" in discount:
            result["discount_percentage"] = _safe_scalar(discount["percentage"])
        duration = metadata.get("duration")
        if isinstance(duration, Mapping):
            for field in ("num_periods", "period"):
                if field in duration:
                    result[f"duration_{field}"] = _safe_scalar(duration[field])
    return result


def promotion_evidence_snapshot(campaigns: Any, mapping: Mapping[str, Any]) -> dict:
    """保留上游活动的形状和白名单字段，用于查询诊断。"""
    evidence = []
    shapes = []
    truncated = len(mapping) > _MAX_DIAGNOSTIC_FIELDS
    sources = (
        [(key, mapping[key]) for key in _field_names(mapping)]
        if isinstance(campaigns, Mapping) else [("unknown", campaigns)]
    )
    for plan, campaign in sources:
        shapes.append(_campaign_shape(plan, campaign))
        values = campaign[:MAX_CAMPAIGNS_PER_PLAN] if isinstance(campaign, list) else [campaign]
        truncated = truncated or (isinstance(campaign, list) and len(campaign) > MAX_CAMPAIGNS_PER_PLAN)
        for index, value in enumerate(values):
            if len(evidence) >= _MAX_EVIDENCE_CAMPAIGNS:
                truncated = True
                break
            array_index = index if isinstance(campaign, list) else None
            if array_index is not None:
                shapes.append(_campaign_shape(plan, value, index=array_index))
            if isinstance(value, Mapping):
                evidence.append(_flat_campaign_evidence(plan, value, index=array_index))
    return {
        "version": 1,
        "source": "accounts_check",
        "campaign_keys": _field_names(mapping),
        "container_type": _value_type(campaigns),
        "campaigns": evidence,
        "campaign_shapes": shapes,
        "truncated": bool(truncated),
    }
