"""与公开任务状态 Python 投影等价的存储表达式。"""
from __future__ import annotations

from core.operations.presentation import UNCONFIRMED_RESULT_STATUSES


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

