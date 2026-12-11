"""管理页只读查询共用的分页、连接与结果工具。"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from psycopg.rows import dict_row

from core.storage import postgres as postgres_store, records as record_store
from core.storage.task_query_context import readonly_task_query


@dataclass(frozen=True)
class PageRequest:
    page: int = 1
    page_size: int = 20
    filters: dict[str, str] = field(default_factory=dict)

    @property
    def limit(self) -> int:
        return max(1, min(500, int(self.page_size or 20)))

    @property
    def offset(self) -> int:
        return (max(1, int(self.page or 1)) - 1) * self.limit


def _connect():
    if not readonly_task_query():
        record_store.init()
    return postgres_store.connect(row_factory=dict_row)


def _q(spec: record_store.TableSpec) -> str:
    return postgres_store.qualified(spec.name)


def _text(value: Any) -> str:
    return str(value or "").strip()


def _facet_dict(rows: list[dict]) -> dict[str, list[dict]]:
    # 需改密是附加事实，本地已保存/未保存的原筛选与计数继续保留。
    expanded = []
    for row in rows:
        if row.get("facet") == "password":
            expanded.extend({**row, "value": value} for value in str(row.get("value") or "").split(","))
        else:
            expanded.append(row)
    grouped: dict[str, dict[str, dict]] = {}
    for row in expanded:
        facet = str(row.get("facet") or "")
        value = str(row.get("value") or "").strip().lower()
        if not facet or not value:
            continue
        item = grouped.setdefault(facet, {}).setdefault(
            value, {"value": value, "count": 0},
        )
        item["count"] += int(row.get("count") or 0)
        if facet == "promotion" and value.startswith("offer_v1_"):
            offer_row = {
                "plan": row.get("offer_plan") or row.get("plan"),
                "kind": row.get("offer_kind") or row.get("kind"),
                "discount_percentage": row.get("offer_percentage"),
                "duration_num_periods": row.get("offer_periods"),
                "duration_period": row.get("offer_period"),
            }
            from core.storage.accounts import promotion_offers
            item["label"] = promotion_offers.offer_label(offer_row)
            item["group"] = str(offer_row.get("plan") or "").strip().lower()
    result = {}
    for facet, values in grouped.items():
        items = list(values.values())
        items.sort(key=lambda item: (-int(item["count"]), str(item["value"])))
        result[facet] = items
    return result


def _revision(total: int, latest: Any, visible_state: Any = None) -> str:
    """生成不会漏掉同一秒内连续更新的列表版本号。

    业务表里的 ``updated_at`` 仍有一部分历史写法只有秒级精度。只使用
    ``COUNT + MAX(updated_at)`` 时，queued -> running -> success 如果发生在同一秒，
    前端会误判为没有变化。当前页本来就已经读进内存，顺手对可见状态做短签名，
    不增加 SQL，也不随全表规模增长。
    """
    base = f"{int(total)}:{str(latest or '')}"
    if visible_state is None:
        return base
    payload = json.dumps(
        visible_state,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return f"{base}:{hashlib.sha1(payload.encode('utf-8')).hexdigest()[:12]}"
