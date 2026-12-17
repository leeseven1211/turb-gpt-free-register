"""隔离库复现旧派发候选的嵌套配置和双重编码。"""
import json

from psycopg.types.json import Jsonb

from core.storage import postgres, records
from tests.storage_support.isolation import require_isolated


def seed_candidate(label, payload, *, encoded=False, **values):
    require_isolated()
    defaults = {"status": "pending", "job_type": "registration", "job_uuid": label,
                "email": f"{label}@invalid.example", "batch_id": label}
    job_id = records.insert_row(records.JOBS, {**defaults, **values})
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('registration_jobs')} SET data=%s WHERE id=%s",
                     (Jsonb(json.dumps(payload) if encoded else payload), job_id))
    return job_id
