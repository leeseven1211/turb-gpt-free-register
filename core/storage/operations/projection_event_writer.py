"""同一投影事务中，按来源键补写缺失或已更正的事件。"""
from __future__ import annotations

from sqlalchemy import case, select, tuple_
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm.operation_commands import operation_session
from core.storage.orm.operation_entities import OperationEvent as Event

# 每行 13 个参数，每块远低于 PostgreSQL 的 65535 个绑定参数上限。
_CHUNK_SIZE = 1000
_SCALARS = ("task_id", "run_id", "level", "stage", "event_type", "error_category", "error_code", "message")
_FIELDS = (*_SCALARS, "detail")
_PROGRESS_SOURCES = {"registration_progress", "registration_progress_events"}


def _source_key(item):
    return item["source_system"], item["source_id"]


def _same_detail(left, right):
    """对齐 JSONB：布尔值严格区分，数值按 PostgreSQL 数值语义比较。"""
    if left is right:
        return True
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(_same_detail(value, right[key]) for key, value in left.items())
    if isinstance(left, list):
        return len(left) == len(right) and all(_same_detail(a, b) for a, b in zip(left, right))
    return left == right


def _coalesce_events(values):
    """保留首次插入顺序、最后一条内容和最近一次有效时间。"""
    pending = {}
    known_times = set()
    for item in values:
        key = _source_key(item)
        previous = pending.get(key)
        if key[0] not in _PROGRESS_SOURCES or item["detail"].get("event_time_known") is True:
            known_times.add(key)
        elif previous:
            item = {**item, "created_at": previous["created_at"]}
        if previous:
            item = {**item, "event_uuid": previous["event_uuid"]}
        pending[key] = item
    return pending, known_times


def _read_existing(session, keys):
    statement = select(
        Event.source_system, Event.source_id, Event.created_at, *(getattr(Event, field) for field in _FIELDS),
    ).where(tuple_(Event.source_system, Event.source_id).in_(keys))
    return {_source_key(row): row for row in session.execute(statement).mappings()}


def _write_chunk(session, items, known_times):
    statement = insert(Event).values(items)
    excluded = statement.excluded
    changes = {field: getattr(excluded, field) for field in _FIELDS}
    # 缺时间的重放不允许用阶段起点或 Job 更新时间替换数据库中的时间。
    known = [_source_key(item) for item in items if _source_key(item) in known_times]
    if len(known) == len(items):
        changes["created_at"] = excluded.created_at
    elif known:
        changes["created_at"] = case(
            (tuple_(excluded.source_system, excluded.source_id).in_(known), excluded.created_at),
            else_=Event.created_at,
        )
    else:
        changes["created_at"] = Event.created_at
    statement = statement.on_conflict_do_update(
        index_elements=[Event.source_system, Event.source_id],
        set_=changes,
        where=tuple_(*(getattr(Event, field) for field in changes)).is_distinct_from(tuple_(*changes.values())),
    )
    session.execute(statement)


def write_events(cur, values: list[dict]) -> int:
    """按输入行数返回处理量，包括重复来源及未变更行。"""
    if not values:
        return 0
    pending, known_times = _coalesce_events(values)
    keys = list(pending)
    corrections, additions = [], []
    with operation_session(cur.connection) as session:
        for offset in range(0, len(keys), _CHUNK_SIZE):
            chunk = keys[offset:offset + _CHUNK_SIZE]
            existing = _read_existing(session, chunk)
            for key in chunk:
                previous = existing.get(key)
                item = pending[key]
                if previous is None:
                    additions.append(item)
                elif ((key in known_times and previous["created_at"] != item["created_at"])
                      or any(previous[field] != item[field] for field in _SCALARS)
                      or not _same_detail(previous["detail"], item["detail"])):
                    corrections.append(item)
        # 更正按全局来源键序锁行，新事件按首次出现顺序取 ID，保留同秒审计顺序。
        corrections.sort(key=_source_key)
        writes = corrections + additions
        for offset in range(0, len(writes), _CHUNK_SIZE):
            _write_chunk(session, writes[offset:offset + _CHUNK_SIZE], known_times)
    return len(values)
