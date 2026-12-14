"""Sub2API 旧泛上传与精确定向任务共存的历史行。"""

from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def create_exact_success(filename, account_id, credential_id, email, generation):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {postgres.qualified('sub2api_sync_jobs')} "
            "(filename,backend,target_key,remote_account_id,account_id,credential_id,email,generation,status) "
            "VALUES (%s,'backend-a',41,41,%s,%s,%s,%s,'success') RETURNING id",
            (filename, account_id, credential_id, email, generation),
        )
        return cur.fetchone()[0]
