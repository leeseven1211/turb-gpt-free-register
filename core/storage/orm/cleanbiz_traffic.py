"""浏览器流量的映射过滤、列表及缓存水位查询。"""
from sqlalchemy import DateTime, Text, and_, cast, func, or_, select

from core.storage import records
from core.storage.orm.domain_commands import all_rows, columns, one
from core.storage.orm.record_entities import record_model

Traffic = record_model(records.BROWSER_TRAFFIC)
_SEARCH_FIELDS = (
    "summary_key", "source", "method", "proxy_lease_id", "account_id", "purpose",
    "operation_task_id", "operation_run_id", "registration_job_id",
)


def predicates(*, cutoff, state="all", purpose="", search="", available_only=False):
    conditions = []
    if available_only:
        conditions.append(Traffic.availability == "available")
    state = str(state or "all").strip().lower()[:40]
    if state not in {"", "all"}:
        conditions.append(Traffic.availability == ("available" if state == "observed" else state))
    purpose = str(purpose or "").strip()[:80]
    if purpose and purpose.lower() != "all":
        conditions.append(Traffic.purpose == purpose)
    search = str(search or "").strip()[:160]
    if search:
        conditions.append(or_(*(cast(getattr(Traffic, field), Text).ilike(f"%{search}%") for field in _SEARCH_FIELDS)))
    if cutoff is not None:
        conditions.append(or_(*(cast(func.nullif(getattr(Traffic, field), ""), DateTime(timezone=True)) >= cutoff
            for field in ("started_at", "ended_at"))))
    return conditions


def page(connection, conditions, *, limit, offset):
    rows = all_rows(connection, select(*columns(Traffic)).where(*conditions)
        .order_by(Traffic.id.desc()).limit(limit).offset(offset))
    return [records.merge_row(records.BROWSER_TRAFFIC, row) for row in rows]


def count(connection, conditions):
    return int(one(connection, select(func.count().label("n")).select_from(Traffic).where(*conditions))["n"])


def watermark(connection):
    maximum = select(func.max(Traffic.id)).scalar_subquery()
    present = select(Traffic.id).exists()
    return one(connection, select(func.coalesce(maximum, 0).label("max_id"), present.label("has_rows")))


def metrics(connection, start, end):
    timestamp = cast(func.nullif(Traffic.started_at, ""), DateTime(timezone=True))
    today = and_(timestamp >= start, timestamp < end)
    return one(connection, select(
        func.coalesce(func.sum(Traffic.total_bytes), 0).label("total_observed_bytes"),
        func.coalesce(func.sum(Traffic.total_bytes).filter(today), 0).label("today_observed_bytes"),
        func.count().filter(today, Traffic.source != "protocol_http").label("today_observed_browser_records"),
        func.count().filter(today).label("today_observed_request_records"),
        func.count().filter(today, Traffic.source == "protocol_http").label("today_observed_protocol_records"),
    ).where(Traffic.availability == "available"))
