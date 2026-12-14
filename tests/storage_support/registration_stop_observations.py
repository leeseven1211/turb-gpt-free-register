"""批量停止的有限 SQL 预算与锁竞争观测。"""

from contextlib import contextmanager
import json
import re
import threading
from unittest.mock import patch

from psycopg import Cursor

from core.storage import postgres, records
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def mark_jobs_running(job_ids):
    require_isolated()
    return records.patch_rows_where_returning(
        records.JOBS,
        changes={"status": "running"},
        where="id=ANY(%s)",
        params=(job_ids,),
    )


@contextmanager
def orphan_run_chunks(sizes, fail_second_chunk):
    require_isolated()
    execute, owner_thread = Cursor.execute, threading.get_ident()

    def bounded(cursor, query, params=None, **kwargs):
        text = str(query)
        run_update = re.match(
            r'^\s*UPDATE\s+(?:"[^"]+"|[A-Za-z_][A-Za-z0-9_]*)\.'
            r'(?:"registration_runs"|registration_runs)(?:\s|$)', text,
        )
        if threading.get_ident() == owner_thread and run_update:
            values = params.values() if isinstance(params, dict) else (params or ())
            chunks = [value for value in values if isinstance(value, (list, tuple))]
            if len(chunks) != 1:
                raise AssertionError("Run 收口必须携带唯一Job集合绑定")
            sizes.append(len(chunks[0]))
            if sizes[-1] > 500:
                raise AssertionError("Run 收口块超过500项")
            if fail_second_chunk and len(sizes) == 2:
                raise RuntimeError("第二块 Run 收口故障")
        return execute(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", bounded):
        yield


@contextmanager
def projection_payload_sizes(sizes):
    require_isolated()
    execute, owner_thread = Cursor.execute, threading.get_ident()

    def bounded(cursor, query, params=None, **kwargs):
        if threading.get_ident() == owner_thread and "jsonb_to_recordset" in str(query):
            for value in params or ():
                if isinstance(value, str) and value.startswith("["):
                    payload = json.loads(value)
                    if isinstance(payload, list):
                        sizes.append(len(payload))
                        if len(payload) > 500:
                            raise AssertionError("投影块超过500项")
        return execute(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", bounded):
        yield


@contextmanager
def batch_lock_before_job_read(batch_id, observed):
    require_isolated()
    execute = Cursor.execute

    def check_lock(cursor, query, params=None, **kwargs):
        text = str(query)
        if "FOR UPDATE" in text and records.JOBS.name in text:
            with postgres.connect() as other, other.cursor() as current:
                current.execute("SET LOCAL lock_timeout='100ms'")
                try:
                    current.execute(
                        f"SELECT id FROM {common._table('operation_batches')} WHERE id=%s FOR UPDATE", (batch_id,)
                    )
                except Exception as error:
                    observed.append(error)
                else:
                    raise AssertionError("读取Job之前未持有批次锁")
        return execute(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", check_lock):
        yield
