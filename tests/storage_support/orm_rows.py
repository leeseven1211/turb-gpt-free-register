"""共享行表 ORM 的独立观测与合成建数，不由业务代码导入。"""
from contextlib import contextmanager

from sqlalchemy import event
from sqlalchemy.orm import Session


@contextmanager
def mapped_operations():
    observed = {"flush": [], "select": [], "write": []}

    def flush(session, context, instances):
        observed["flush"].extend(type(entity).__table__.name for entity in session.new)

    def execute(state):
        if state.bind_mapper is not None:
            kind = "select" if state.is_select else "write"
            observed[kind].append(state.bind_mapper.local_table.name)

    event.listen(Session, "before_flush", flush)
    event.listen(Session, "do_orm_execute", execute)
    try:
        yield observed
    finally:
        event.remove(Session, "before_flush", flush)
        event.remove(Session, "do_orm_execute", execute)


def required_payload(spec, suffix="one"):
    """逐表产生合法最小记录，保留服务端默认值的验证空间。"""
    values = {}
    for key, declaration in spec.promoted.items():
        if "NOT NULL" not in declaration or "DEFAULT" in declaration:
            continue
        if declaration.startswith(("BIGINT", "INTEGER")):
            values[key] = 1
        elif declaration.startswith("TIMESTAMPTZ"):
            values[key] = "2026-12-14T00:00:00+00:00"
        else:
            values[key] = f"synthetic-{key}-{suffix}"
    return values
