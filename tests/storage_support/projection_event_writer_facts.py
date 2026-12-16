"""在隔离库内仅更正一条注册事实的详情，其他字段和历史邻行不动。"""

from psycopg.types.json import Jsonb

from core.storage import postgres
from tests.storage_support import operations_projection_records as records
from tests.storage_support.isolation import require_isolated
from tests.storage_support.projection_replay_fencing import STAMP


def add_neighbor(item):
    require_isolated()
    return records.create_source_event(dict(
        event_uuid='unchanged-neighbor', attempt_id=item.attempt, job_id=item.job, created_at=STAMP,
        checkpoint='created', event_type='synthetic.checkpoint', message='相邻事件', detail={'value': 0},
    ))


def change_detail(item, detail):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('registration_events')} SET detail=%s WHERE id=%s",
                     (Jsonb(detail), item.fact))


def snapshot():
    require_isolated()
    return {row['source_id']: row for row in records.projected_events(xmin=True)}
