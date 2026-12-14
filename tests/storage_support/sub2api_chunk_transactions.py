"""Sub2API 固定集合操作的载荷观测与第二块失败；原断言由测试负责。"""

import json
from collections.abc import Mapping
from unittest.mock import patch
from psycopg import Cursor
from core.storage import records, sub2api, sub2api_monitor
from tests.storage_support.isolation import require_isolated


def json_rows(query, params):
    if "jsonb_to_recordset" not in str(query):
        return None
    values = params.values() if isinstance(params, Mapping) else params or ()
    for value in values:
        # ORM 通过 Psycopg Jsonb 绑定，旧原生语句仍可能传 JSON 文本。
        payload = getattr(value, "obj", value)
        if isinstance(payload, list):
            return payload
        if isinstance(payload, str) and payload.startswith("["):
            return json.loads(payload)
    return None


def _apply(conn, data, kind, payload):
    if kind == "repairs":
        return sub2api_monitor.save_repairs(conn, data.backend, payload)
    if kind == "new_jobs":
        return sub2api_monitor.queue_sync_many(conn, data.backend, [data.intent()])
    if kind != "job_patches":
        raise ValueError("未知巡检集合场景")
    patches = list(
        conn.execute(
            f"SELECT * FROM {sub2api._table()} WHERE backend=%s ORDER BY id FOR UPDATE",
            (data.backend,),
        ).fetchall()
    )
    for row in patches:
        row.update(
            generation="new-generation",
            status="pending",
            stage="collection-updated",
            error_code=None,
            error=None,
            dispatch_requested=True,
        )
    return sub2api_monitor._update_jobs(conn, patches)


def execute_bounded(data, kind, payload=None):
    require_isolated()
    sizes, same_connections = [], []
    execute = Cursor.execute
    with records.transaction() as conn:

        def bounded(cursor, query, params=None, **kwargs):
            rows = json_rows(query, params)
            if rows is not None:
                same_connections.append(cursor.connection is conn)
                sizes.append(len(rows))
            return execute(cursor, query, params, **kwargs)

        with patch.object(Cursor, "execute", bounded):
            _apply(conn, data, kind, payload)
    return sizes, same_connections


def fail_second_chunk(data, kind, writes, payload=None):
    require_isolated()
    execute = Cursor.execute

    def fail_second(cursor, query, params=None, **kwargs):
        if json_rows(query, params) is not None:
            writes.append(1)
            if len(writes) == 2:
                raise RuntimeError("second chunk failed")
        return execute(cursor, query, params, **kwargs)

    with records.transaction() as conn:
        conn.execute(
            f"""UPDATE {records._qualified(records.ACCOUNTS)}
            SET data=data||'{{"wave_note":"must roll back"}}'::jsonb WHERE id=%s""",
            (data.owner,),
        )
        with patch.object(Cursor, "execute", fail_second):
            _apply(conn, data, kind, payload)
