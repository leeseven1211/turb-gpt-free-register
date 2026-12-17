"""准入五层集合锁的完整依赖链；只借用调用方事务。"""
from sqlalchemy import BigInteger, any_, cast, func, or_, select
from sqlalchemy.dialects.postgresql import ARRAY
from core.operations.managed_admission_contracts import GROUP_LIMIT

from core.storage import records
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_bulk_models import OperationBatchControl as Control
from core.storage.orm.operation_bulk_models import OperationTargetRound as Target
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.record_entities import record_model


_INPUT = {
    "indices": "idx", "batch_ids": "_batch_id", "target_ids": "_target_id",
    "account_ids": "account_id", "task_ids": "task_id", "run_ids": "id",
}
_LAYERS = (
    ("controls", "control", "_batch_id", "batch_ids", Control, "batch_id"),
    ("targets", "target", "_target_id", "target_ids", Target, "id"),
    ("accounts", "account", "account_id", "account_ids", None, "id"),
    ("tasks", "task", "task_id", "task_ids", Task, "id"),
    ("runs", "run", "id", "run_ids", Run, "id"),
)


def _account_model():
    return record_model(records.ACCOUNTS, schema="record")


def _columns(model, *, account=False):
    if account:
        # 等价于原 entity_row；不拉取 deferred 的生成列。
        return [getattr(model, name) for name in ("id", *records.ACCOUNTS.promoted, "data")]
    return entities.columns(model)


def _input(pending):
    if not 1 <= len(pending) <= GROUP_LIMIT:
        raise ValueError(f"受管锁链必须包含一至{GROUP_LIMIT}个已定位候选")
    values = [dict(idx=index, **{field: row[field] for field in _INPUT.values() if field != "idx"})
              for index, row in pending.items()]
    return entities.recordset(values, bigint="idx _batch_id _target_id account_id task_id id") \
        .select().cte("admission_lock_input").prefix_with("MATERIALIZED")


def _ids(source, name):
    return select(func.array_agg(source.c[_INPUT[name]])).scalar_subquery()


def _array(value):
    # ANY (SELECT array) 会被 PostgreSQL 解析成子查询比较，必须显式为数组表达式。
    return cast(value, ARRAY(BigInteger))


def _frontier(source, previous, locked, *, name, field, key):
    """聚合须消费整层至 EOF；下层不能按需逐行穿透前层锁。"""
    same = source.c[field] == locked.c[key]
    absent_account = or_(source.c.account_id.is_(None), source.c.account_id == 0)
    joined = source.outerjoin(locked, same) if name == "accounts" else source.join(locked, same)
    statement = select(*(func.array_agg(source.c[field]).label(array)
                         for array, field in _INPUT.items())).select_from(joined)
    if previous is not None:
        statement = statement.where(source.c.idx == any_(_array(select(previous.c.indices).scalar_subquery())))
    if name == "accounts":
        # 原 retain 只检查 truthy account_id；NULL/0 不在本层剔除。
        statement = statement.where(or_(absent_account, locked.c.id.is_not(None)))
    return statement.cte(f"frontier_{name}").prefix_with("MATERIALIZED")


def _build_statement(pending):
    """五条锁读合成一条；不含首次定位和必须独立的锁后 fresh 复验。"""
    source, previous, layers = _input(pending), None, []
    for name, label, field, array, model, key in _LAYERS:
        model = _account_model() if model is None else model
        wanted = _ids(source, array) if previous is None else select(previous.c[array]).scalar_subquery()
        statement = select(*_columns(model, account=name == "accounts")).where(
            getattr(model, key) == any_(_array(wanted))).order_by(getattr(model, key))
        if name == "accounts":
            statement = statement.where(model.id != 0)
        statement = statement.with_for_update(of=model, read=name == "controls",
            key_share=name == "controls", skip_locked=True)
        locked = statement.cte(f"locked_{name}").prefix_with("MATERIALIZED")
        previous = _frontier(source, previous, locked, name=name, field=field, key=key)
        layers.append((name, label, field, key, locked))
    # 引用最终聚合，连空结果阶段也必须消费完，不让输出顺序决定锁的顺序。
    fields = [source.c.idx, select(previous.c.indices).scalar_subquery().label("_survivors")]
    joined = source
    for _name, label, field, key, locked in layers:
        joined = joined.outerjoin(locked, source.c[field] == locked.c[key])
        fields.extend(column.label(f"{label}__{column.name}") for column in locked.c)
    return select(*fields).select_from(joined).order_by(source.c.idx)


def _lock_layers(conn, pending):
    """返回原五层字典，允许调用方逐层 retain，保留原失败分类。"""
    if not pending:
        return {}, {}, {}, {}, {}
    found = {name: {} for name, *_rest in _LAYERS}
    for row in entities.rows(conn, _build_statement(pending)):
        for name, label, _field, _array, _model, key in _LAYERS:
            prefix = f"{label}__"
            identity = row[f"{prefix}{key}"]
            if identity is None:
                continue
            value = {column[len(prefix):]: item for column, item in row.items() if column.startswith(prefix)}
            if name == "accounts":
                value = records.merge_row(records.ACCOUNTS, value)
            found[name][int(identity)] = value
    return tuple(found[name] for name, *_rest in _LAYERS)
