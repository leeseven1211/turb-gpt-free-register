"""批次列表条件和汇总的 ORM 表达式；历史结果修正仍由原查询负责。"""

from sqlalchemy import BigInteger, Text, and_, cast, func, or_, select

from core.storage.orm.operation_bulk_models import OperationBatchControl as Control
from core.storage.orm.operation_entities import OperationBatch as Batch
from core.storage.orm.runtime_access import columns


def batch_conditions(operation_key, filters, date_bounds):
    conditions = [Control.purge_started_at.is_(None)]
    if operation_key:
        conditions.append(
            Control.action_key.in_([operation_key] if isinstance(operation_key, str) else list(operation_key))
        )
    if filters.get("control_state"):
        values = filters["control_state"]
        values = [values] if isinstance(values, str) else values
        states = []
        for value in values:
            if value == "paused":
                states.append(and_(Control.state == "active", Control.is_paused))
            elif value == "active":
                states.append(and_(Control.state == "active", ~Control.is_paused))
            else:
                states.append(Control.state == value)
        conditions.append(or_(*states))
    for operator, value in date_bounds:
        conditions.append(Control.created_at.op(operator)(value))
    if filters.get("q"):
        query = str(filters["q"])[:120]
        conditions.append(or_(Batch.title.ilike("%" + query + "%"), cast(Control.batch_id, Text) == query))
    return conditions


def batch_page(conditions, after_id, page_size):
    statement = select(*columns(Control), Batch.title.label("name")).join(Batch, Batch.id == Control.batch_id)
    if after_id:
        statement = statement.where(Control.batch_id < int(after_id))
    return statement.where(*conditions).order_by(Control.batch_id.desc()).limit(page_size + 1)


def batch_summary(conditions):
    totals = [
        func.count().label("total_batches"),
        func.count()
        .filter(
            and_(
                Control.state.in_(["active", "settling", "cancel_requested", "stop_requested"]),
                ~Control.is_paused,
            )
        )
        .label("active_batches"),
        func.count().filter(and_(Control.state == "active", Control.is_paused)).label("paused_batches"),
        func.count().filter(Control.state == "ended").label("ended_batches"),
    ]
    for bucket in ("success", "partial_success", "failed", "attention_required"):
        total = func.coalesce(
            func.sum(func.coalesce(cast(func.nullif(Control.counts[bucket].astext, ""), BigInteger), 0)), 0
        )
        totals.append(
            total.label("attention_targets" if bucket == "attention_required" else bucket + "_targets")
        )
    return select(*totals).join(Batch, Batch.id == Control.batch_id).where(*conditions)
