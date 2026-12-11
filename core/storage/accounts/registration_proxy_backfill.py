"""已有账号的注册代理上下文补齐。"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage._common import (
    _now,
)


@dataclass(frozen=True)
class RegistrationProxyBackfillPage:
    """完整处理到的账号位置，以及本页实际写过字段的账号数。"""

    scanned: int
    changed: int
    next_after_id: int | None
    exhausted: bool


def backfill_account_registration_proxy_context(
    *,
    limit: int | None = None,
    deadline: float | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> int:
    """从历史成功注册任务补齐账号的代理来源/实际国家；已有值不覆盖。"""
    return _backfill_account_registration_proxy_context(
        paginated=False, after_id=None, limit=limit, deadline=deadline, cancelled=cancelled,
    ).changed


def backfill_account_registration_proxy_context_page(
    *,
    after_id: int | None,
    limit: int,
    deadline: float | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> RegistrationProxyBackfillPage:
    """先取一页账号再补齐代理字段，部分完成的账号留给下一次重试。"""
    return _backfill_account_registration_proxy_context(
        paginated=True, after_id=after_id, limit=int(limit), deadline=deadline, cancelled=cancelled,
    )


def _backfill_account_registration_proxy_context(
    *,
    paginated: bool,
    after_id: int | None,
    limit: int | None,
    deadline: float | None,
    cancelled: Callable[[], bool] | None,
) -> RegistrationProxyBackfillPage:
    from psycopg.rows import dict_row

    if limit is not None:
        limit = int(limit)
        if limit <= 0:
            raise ValueError("backfill_limit_invalid")
    total_deadline = time.monotonic() + 5.0 if deadline is None else float(deadline)

    def stopped() -> bool:
        return (cancelled is not None and cancelled()) or time.monotonic() >= total_deadline

    if stopped():
        return RegistrationProxyBackfillPage(scanned=0, changed=0, next_after_id=after_id, exhausted=False)

    accounts_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    jobs_table = postgres_store.qualified(record_store.JOBS.name)
    raw_provider = "NULLIF(a.data->>'registration_proxy_provider', '')"
    raw_region = "NULLIF(a.data->>'registration_proxy_region', '')"
    if paginated:
        # 先限制原始账号页，再检查字段与历史任务，避免稀疏的候选迫使查询遍历全表。
        # CTE 仅投影需要的两个代理字段，避免把整段大 JSONB data 复制进物化缓冲区。
        cursor_filter = "WHERE a.id > %s" if after_id is not None else ""
        account_page = f"""
            WITH account_page AS MATERIALIZED (
                SELECT a.id, a.email,
                       {raw_provider} AS account_provider,
                       {raw_region} AS account_region
                FROM {accounts_table} AS a
                {cursor_filter}
                ORDER BY a.id
                LIMIT %s
            )
        """
        accounts_source = "account_page"
        account_provider = "a.account_provider"
        account_region = "a.account_region"
        lateral_join = "LEFT JOIN"
        needs_proxy_context = f"({account_provider} IS NULL OR {account_region} IS NULL)"
        candidate_guard = f"{needs_proxy_context} AND "
        result_filter = ""
        can_fill = f"""(
            ({account_provider} IS NULL AND latest.proxy_provider IS NOT NULL)
            OR ({account_region} IS NULL AND LENGTH(latest.proxy_region) = 2)
        )"""
        eligibility_projection = f", {can_fill} AS can_fill"
        result_limit = ""
        params = (after_id, limit) if after_id is not None else (limit,)
    else:
        account_page = ""
        accounts_source = accounts_table
        account_provider = raw_provider
        account_region = raw_region
        lateral_join = "JOIN"
        needs_proxy_context = f"({account_provider} IS NULL OR {account_region} IS NULL)"
        candidate_guard = ""
        can_fill = f"""(
            ({account_provider} IS NULL AND latest.proxy_provider IS NOT NULL)
            OR ({account_region} IS NULL AND LENGTH(latest.proxy_region) = 2)
        )"""
        # 旧入口的批次只计入可补齐字段的候选。
        result_filter = f"WHERE {needs_proxy_context} AND {can_fill}"
        eligibility_projection = ""
        result_limit = "LIMIT %s" if limit is not None else ""
        params = (limit,) if limit is not None else ()

    # 每个账号分别按关联 ID 与规范邮箱查询最新候选，用较大的任务 ID 决定来源。
    candidate_fields = """
        job.id,
        NULLIF(BTRIM(job.data->>'proxy_provider'), '') AS proxy_provider,
        UPPER(NULLIF(BTRIM(job.data->>'proxy_region'), '')) AS proxy_region
    """
    has_proxy_context = """(
        NULLIF(BTRIM(job.data->>'proxy_provider'), '') IS NOT NULL
        OR LENGTH(BTRIM(job.data->>'proxy_region')) = 2
    )"""
    query = f"""
        {account_page}
        SELECT
            a.id,
            {account_provider} AS account_provider,
            {account_region} AS account_region,
            latest.proxy_provider,
            latest.proxy_region{eligibility_projection}
        FROM {accounts_source} AS a
        {lateral_join} LATERAL (
            (SELECT {candidate_fields}
             FROM {jobs_table} AS job
             WHERE {candidate_guard}job.account_id = a.id AND {has_proxy_context}
             ORDER BY job.id DESC
             LIMIT 1)
            UNION ALL
            (SELECT {candidate_fields}
             FROM {jobs_table} AS job
             WHERE {candidate_guard}NULLIF(BTRIM(a.email), '') IS NOT NULL
               AND LOWER(BTRIM(job.email)) = LOWER(BTRIM(a.email))
               AND {has_proxy_context}
             ORDER BY job.id DESC
             LIMIT 1)
            ORDER BY id DESC
            LIMIT 1
        ) AS latest ON TRUE
        {result_filter}
        ORDER BY a.id
        {result_limit}
    """
    # 查询和逐字段 claim 共用总预算，单次借连接和 SQL 等待最多 2 秒。
    with postgres_store.connect(
        row_factory=dict_row, deadline=min(total_deadline, time.monotonic() + 2.0),
    ) as conn, conn.cursor() as cur:
        cur.execute(query, params or None)
        accounts = cur.fetchall()

    scanned = 0
    changed = 0
    next_after_id = after_id
    for row in accounts:
        if stopped():
            break
        account_id = int(row["id"] or 0)
        if paginated and not row["can_fill"]:
            scanned += 1
            next_after_id = account_id
            continue
        provider = str(row["proxy_provider"] or "").strip()
        region = str(row["proxy_region"] or "").strip().upper()
        row_changed = False
        fields = (
            ("registration_proxy_provider", provider if not row["account_provider"] else ""),
            ("registration_proxy_region", region if not row["account_region"] and len(region) == 2 else ""),
        )
        for field, value in fields:
            if not value:
                continue
            if stopped():
                return RegistrationProxyBackfillPage(
                    scanned=scanned, changed=changed + int(row_changed),
                    next_after_id=next_after_id, exhausted=False,
                )
            with postgres_store.connect(
                deadline=min(total_deadline, time.monotonic() + 2.0),
            ) as conn:
                if record_store.claim_row(
                    record_store.ACCOUNTS,
                    account_id,
                    changes={field: value, "updated_at": _now()},
                    guard=f"COALESCE(data->>'{field}', '') = %s",
                    guard_params=("",),
                    conn=conn,
                ):
                    row_changed = True
        changed += int(row_changed)
        scanned += 1
        next_after_id = account_id
    return RegistrationProxyBackfillPage(
        scanned=scanned, changed=changed, next_after_id=next_after_id,
        exhausted=limit is not None and scanned == len(accounts) < limit,
    )
