"""账号来源按当前分页契约读取，分页期间总数必须稳定。"""
from __future__ import annotations

import json
from collections.abc import Callable

from .errors import SalesError


def normalize_email(email: str) -> str:
    return str(email or "").strip().casefold()


def _page_data(response: dict, total: int | None, source: str) -> tuple[list, int]:
    if not isinstance(response, dict) or not isinstance(response.get("items"), list):
        message = "本地账号分页响应无效" if source == "本地账号" else "账号来源响应缺少 items"
        raise SalesError("source_response_invalid", message)
    rows = response["items"]
    try:
        current_total = int(response["total"])
    except (KeyError, TypeError, ValueError):
        message = "本地账号分页 total 无效" if source == "本地账号" else "账号来源 total 格式无效"
        raise SalesError("source_response_invalid", message)
    if current_total < 0:
        raise SalesError("source_response_invalid", f"{source}分页 total 不能为负数")
    if total is not None and total != current_total:
        raise SalesError("source_response_invalid", f"{source}分页 total 发生变化")
    return rows, current_total


def remote_pages(request: Callable[..., dict], *, q: str) -> list[dict]:
    page = 1
    total = None
    rows: list[dict] = []
    while True:
        response = request(
            "/api/accounts",
            {"archived": "all", "page": page, "page_size": 500, "include_facets": 0, "q": q},
            method="GET",
        )
        items, total = _page_data(response, total, "账号来源")
        rows.extend(item for item in items if isinstance(item, dict))
        if len(rows) >= total:
            return rows[:total]
        if not items:
            raise SalesError("source_response_incomplete", "账号来源分页在 total 前结束")
        page += 1


def local_candidates(emails: list[str]) -> list[dict]:
    from core.storage import admin_repository

    candidates = []
    for email in emails:
        page_size = 500
        page_number = 1
        total = None
        while True:
            page = admin_repository.list_accounts(
                admin_repository.PageRequest(page=page_number, page_size=page_size),
                archived="all",
                q=f"邮箱:{json.dumps(email, ensure_ascii=False)}",
                include_facets=False,
            )
            rows, total = _page_data(page, total, "本地账号")
            candidates.extend(
                row for row in rows if isinstance(row, dict) and normalize_email(row.get("email")) == email
            )
            if (page_number - 1) * page_size + len(rows) >= total:
                break
            if not rows:
                raise SalesError("source_response_incomplete", "本地账号分页在 total 前结束")
            page_number += 1
    return candidates
