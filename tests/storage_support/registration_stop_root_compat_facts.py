"""停止投影的历史列形态夹具，数据库准备限隔离测试层。"""

from core.storage import postgres
from core.storage.registration import stop_projection_reads
from tests.storage_support.isolation import require_isolated


def read_historical_attempts(*, additive_root: bool) -> dict[int, dict]:
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        table = postgres.qualified('registration_attempts')
        cur.execute(f'DROP TABLE IF EXISTS {table}')
        if additive_root:
            cur.execute(f'''CREATE TABLE {table} (
                id bigint PRIMARY KEY, source_root_job_id bigint, root_job_id bigint,
                target_status text, retained_future_column text)''')
            cur.execute(f'''INSERT INTO {table} VALUES
                (1, 100, 999, 'pending', '保留基础列外字段'),
                (2, NULL, 200, 'pending', '保留回退身份'),
                (3, NULL, NULL, 'pending', '不匹配')''')
        else:
            cur.execute(f'''CREATE TABLE {table} (
                id bigint PRIMARY KEY, source_root_job_id bigint,
                target_status text, retained_future_column text)''')
            cur.execute(f'''INSERT INTO {table} VALUES
                (1, 100, 'pending', '保留基础列外字段'),
                (2, 200, 'pending', '保留历史身份'),
                (3, NULL, 'pending', '不匹配')''')
        return stop_projection_reads.attempts_by_root(cur, [100, 200])
