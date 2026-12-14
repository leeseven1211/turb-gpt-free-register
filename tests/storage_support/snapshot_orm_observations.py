"""设备快照的独立 mapper 事件观测，只返回实体名称。"""

from contextlib import contextmanager

from sqlalchemy import event
from sqlalchemy.orm import Session

from tests.storage_support.isolation import require_isolated


@contextmanager
def flushed_entities():
    require_isolated()
    mapped = []

    def capture(session, flush_context, instances):
        mapped.extend(type(entity).__name__ for entity in session.new)

    event.listen(Session, "before_flush", capture)
    try:
        yield mapped
    finally:
        event.remove(Session, "before_flush", capture)


@contextmanager
def selected_entities():
    require_isolated()
    mapped = []

    def capture(state):
        if state.is_select and state.bind_mapper is not None:
            mapped.append(state.bind_mapper.class_.__name__)

    event.listen(Session, "do_orm_execute", capture)
    try:
        yield mapped
    finally:
        event.remove(Session, "do_orm_execute", capture)
