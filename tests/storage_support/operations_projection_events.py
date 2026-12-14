"""批量注册事件投影的合成集合、重复来源和迟到Run注入。"""
from psycopg.rows import dict_row
from core.storage import postgres as pg
from core.storage.operations import projection
from tests.storage_support.isolation import require_isolated

def create_mapping_chunk(fixture, prefix, fixed_time):
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn:
        source = conn.execute(f'SELECT source_id FROM {pg.qualified("operation_batches")} WHERE id=%s',
                              (fixture['batch'],)).fetchone()['source_id']
        conn.execute(f'''INSERT INTO {pg.qualified('registration_jobs')}
            (job_uuid,email,created_at,updated_at,status,batch_id,data)
            SELECT %s||n,n||'@example.test',%s,%s,'failed',%s,'{{}}'::jsonb
            FROM generate_series(1,1001)n''', (prefix, fixed_time, fixed_time, source))
        conn.execute(f'''INSERT INTO {pg.qualified('registration_attempts')}
            (attempt_uuid,root_job_id,source_root_job_id,checkpoint)
            SELECT job_uuid,id,id,'created' FROM {pg.qualified('registration_jobs')}
            WHERE job_uuid LIKE %s''', (prefix + '%',))
        conn.execute(f'''INSERT INTO {pg.qualified('operation_tasks')}
            (task_uuid,source_system,source_id,batch_id,attempt_id,task_type,target_type,requested_action,status)
            SELECT attempt_uuid,'projection_chunk',attempt_uuid,%s,id,'registration','synthetic','registration','failed'
            FROM {pg.qualified('registration_attempts')} WHERE attempt_uuid LIKE %s''',
                     (fixture['batch'], prefix + '%'))
        conn.execute(f'''INSERT INTO {pg.qualified('operation_runs')}
            (run_uuid,task_id,run_no,source_system,source_id,batch_id,status)
            SELECT t.task_uuid,t.id,1,'registration_jobs',a.root_job_id::text,%s,'failed'
            FROM {pg.qualified('operation_tasks')} t JOIN {pg.qualified('registration_attempts')} a ON a.id=t.attempt_id
            WHERE t.source_system='projection_chunk' ''', (fixture['batch'],))
        conn.execute(f'''INSERT INTO {pg.qualified('registration_events')}
            (event_uuid,attempt_id,job_id,created_at,checkpoint,event_type,message,detail)
            SELECT attempt_uuid,id,root_job_id,%s,'created','synthetic.checkpoint','chunk event','{{}}'::jsonb
            FROM {pg.qualified('registration_attempts')} WHERE attempt_uuid LIKE %s''',
                     (fixed_time, prefix + '%'))
        expected = {row['source_id']: (row['task_id'], row['run_id']) for row in conn.execute(f'''
            SELECT t.task_uuid AS source_id,t.id AS task_id,r.id AS run_id
            FROM {pg.qualified('operation_tasks')} t JOIN {pg.qualified('operation_runs')} r ON r.task_id=t.id
            WHERE t.source_system='projection_chunk' ''').fetchall()}
    return expected


class DuplicateSourceCursor:
    """Normal DB uniqueness stays enabled; simulate an old duplicate input export only."""
    def __init__(self, cursor):
        self.cursor = cursor
        self.is_source = False

    def execute(self, query, params=None):
        self.is_source = 'SELECT e.*, rr.job_id AS run_job_id' in query
        return self.cursor.execute(query, params)

    def fetchone(self):
        return self.cursor.fetchone()

    def fetchall(self):
        rows = self.cursor.fetchall()
        if self.is_source:
            return [dict(rows[0], message='first source version'), dict(rows[0], message='last source version')]
        return rows



def project_events(batch):
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        return projection._project_registration_fact_events(cur, batch)


def project_duplicate_events(batch):
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        return projection._project_registration_fact_events(DuplicateSourceCursor(cur), batch)


def project_with_late_run(batch, add_late_run):
    require_isolated()
    added = False
    with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        class LateRunCursor:
            def execute(self, query, params=None):
                nonlocal added
                value = cur.execute(query, params)
                if not added and query.lstrip().startswith('SELECT') and 'operation_runs' in query and "source_system='registration_jobs'" in query:
                    added = True
                    add_late_run()
                return value

            def fetchone(self):
                return cur.fetchone()

            def fetchall(self):
                return cur.fetchall()

        return projection._project_registration_fact_events(LateRunCursor(), batch)
