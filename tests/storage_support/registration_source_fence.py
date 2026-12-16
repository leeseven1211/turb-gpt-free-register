"""注册源行与投影行反向占用时的隔离数据库写者。"""
from contextlib import contextmanager
from dataclasses import dataclass, field
from threading import Event
from unittest.mock import patch

from core.storage import postgres as pg, records
from tests.storage_support.isolation import require_isolated


def update_source_then_lock_task(job_id, task_id, locked):
    require_isolated()
    with pg.connect() as conn:
        conn.execute("SET LOCAL lock_timeout='4s'")
        records.patch_row(records.JOBS, job_id, {'progress_stage': 'email'}, conn=conn)
        locked.set()
        conn.execute(f"SELECT id FROM {pg.qualified('operation_tasks')} WHERE id=%s FOR UPDATE", (task_id,))


def change_source_reason(source_run_id):
    require_isolated()
    from psycopg.types.json import Jsonb
    with pg.connect() as conn:
        conn.execute(
            f"UPDATE {pg.qualified('registration_runs')} SET result_summary=%s WHERE id=%s",
            (Jsonb({'outcome': 'request_unknown', 'cause_code': 'user_register_result_unknown'}), source_run_id),
        )


@dataclass
class FencePause:
    entered: Event = field(default_factory=Event)
    resume: Event = field(default_factory=Event)
    calls: int = 0


@contextmanager
def pause_before_source_fence():
    """测试仅接收阶段信号，原连接及围栏回调留在隔离支撑层。"""
    require_isolated()
    from core.storage.operations import projection_registration_sync

    state = FencePause()
    original = projection_registration_sync._fence

    def paused(*args, **kwargs):
        state.calls += 1
        if state.calls == 1:
            state.entered.set()
            if not state.resume.wait(15):
                raise AssertionError('等待来源围栏测试继续超时')
        return original(*args, **kwargs)

    with patch.object(projection_registration_sync, '_fence', paused):
        try:
            yield state
        finally:
            state.resume.set()
