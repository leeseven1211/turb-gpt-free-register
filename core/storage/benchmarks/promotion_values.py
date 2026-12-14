"""优惠分面读模型的报告投影。"""
from typing import Any


def _normalize_facets(payload: Any) -> dict[str, int]:
    if not isinstance(payload, dict):
        return {}
    raw = payload.get("promotion", [])
    if isinstance(raw, dict):
        raw = raw.get("values", [])
    result: dict[str, int] = {}
    for item in raw if isinstance(raw, list) else []:
        if isinstance(item, dict):
            value = str(item.get("value") or "").strip().lower()
            count = int(item.get("count") or 0)
        else:
            value, count = str(item).strip().lower(), 0
        if value:
            result[value] = count
    return result

def _normalize_all_facets(payload: Any) -> dict[str, dict[str, int]]:
    if not isinstance(payload, dict):
        return {}
    result: dict[str, dict[str, int]] = {}
    for facet, rows in payload.items():
        values: dict[str, int] = {}
        for item in rows if isinstance(rows, list) else []:
            if not isinstance(item, dict):
                continue
            value = str(item.get("value") or "").strip().lower()
            if value:
                values[value] = int(item.get("count") or 0)
        result[str(facet)] = values
    return result
