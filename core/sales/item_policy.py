"""销售条目的释放及成交状态校验。"""
from __future__ import annotations

from .errors import _error


def require_unreleased(item: dict) -> None:
    if item["sync_status"] == "released":
        raise _error("sales_item_released", "条目已释放，不再参与销售", 409)


def require_unsold(item: dict) -> None:
    if item["status"] == "sold" or any(item.get(field) for field in (
        "order_ref", "paid_at", "order_status", "sold_at",
    )) or item.get("order_amount") is not None:
        raise _error("sales_release_sold", "条目已有成交或订单事实，不能释放", 409)
