"""同批多来源事实回放的隔离数据和版本观察点。"""
from contextlib import contextmanager
from dataclasses import dataclass
from uuid import uuid4

from core.storage import postgres as pg, records
from core.storage.operations import projection
from core.storage.registration import projection_pending
from tests.storage_support import record_fixtures, registration_stable_sync
from tests.storage_support.isolation import require_isolated


@dataclass(frozen=True)
class Target:
    job: int
    source_run: int
    fact: int
    account: int | None
    task: int
    run: int


def prepare(*statuses):
    require_isolated()
    jobs = registration_stable_sync.create_jobs(len(statuses))
    result = []
    for job, status in zip(jobs, statuses):
        key = uuid4().hex
        email = f'{key}@example.test'
        account = record_fixtures.create_account({
            'email': email, 'access_token': 'synthetic', 'extra_json': {'account_password_state': 'confirmed'},
            'codex_status': 'success', 'plan_check_status': 'success', 'totp_secret': 'synthetic',
            'registration_password': 'synthetic',
        }) if status in {'success', 'partial_success'} else None
        with pg.connect() as conn:
            records.patch_row(records.JOBS, job, {
                'status': status, 'email': email, 'account_id': account, 'execution_id': key,
                'started_at': '2026-12-01T01:03:00Z', 'progress_stage': 'email',
                'completed_at': None if status == 'running' else '2026-12-01T01:04:00Z',
                'progress_steps': {'email': {'state': 'success', 'transition_id': key}},
            }, conn=conn)
            run, attempt = conn.execute(
                f"""UPDATE {pg.qualified('registration_runs')} SET execution_id=%s,status=%s
                    WHERE job_id=%s RETURNING id,attempt_id""", (key, status, job),
            ).fetchone()
            if status == 'running':
                conn.execute(
                    f"UPDATE {pg.qualified('registration_attempts')} SET active_execution_id=%s WHERE id=%s",
                    (key, attempt),
                )
            fact = conn.execute(f"""INSERT INTO {pg.qualified('registration_events')}
                (event_uuid,attempt_id,run_id,job_id,checkpoint,event_type,created_at)
                VALUES (%s,%s,%s,%s,'created','synthetic.fact',now()) RETURNING id""",
                (uuid4().hex, attempt, run, job)).fetchone()[0]
            projection_pending.enqueue(conn, 'job', job)
        projection.sync_registration_job(job)
        with pg.connect() as conn:
            task, projected = conn.execute(f"""SELECT task_id,id FROM {pg.qualified('operation_runs')}
                WHERE source_system='registration_jobs' AND source_id=%s""", (str(job),)).fetchone()
        result.append(Target(job, run, fact, account, task, projected))
    return result


def enqueue(*targets):
    require_isolated()
    with pg.connect() as conn:
        return projection_pending.enqueue_many(conn, 'fact', [item.fact for item in targets])


def claim():
    require_isolated()
    return projection_pending.claim()


def replay_claim(rows):
    from core.storage.operations.projection_replay import _project_sources
    require_isolated()
    return _project_sources(rows)


def versions():
    require_isolated()
    with pg.connect() as conn:
        return {name: conn.execute(f"SELECT id,xmin::text FROM {pg.qualified(name)} ORDER BY id").fetchall()
                for name in ('registration_attempts', 'operation_batches', 'operation_projection_queue',
                             'operation_projection_requests', 'operation_tasks', 'operation_runs', 'operation_events')}


def alter_sources(*, identity, action, pending, state):
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"UPDATE {pg.qualified('registration_runs')} SET execution_id=NULL WHERE id=%s",
                     (identity.source_run,))
        records.patch_row(records.ACCOUNTS, action.account, {'plan_check_status': 'failed'}, conn=conn)
        projection_pending.enqueue(conn, 'job', pending.job)
        conn.execute(f"""UPDATE {pg.qualified('registration_attempts')} SET target_status='request_unknown'
                     WHERE root_job_id=%s""", (state.job,))


def break_events(missing, wrong):
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"DELETE FROM {pg.qualified('operation_events')} "
                     "WHERE task_id=%s AND source_system='registration_progress_events'", (missing.task,))
        conn.execute(f"UPDATE {pg.qualified('operation_events')} SET message='待更正' "
                     "WHERE task_id=%s AND source_system='registration_progress_events'", (wrong.task,))


def progress_messages():
    require_isolated()
    with pg.connect() as conn:
        return dict(conn.execute(f"SELECT task_id,message FROM {pg.qualified('operation_events')} "
                                 "WHERE source_system='registration_progress_events'").fetchall())


@contextmanager
def block_source(target):
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"SELECT id FROM {pg.qualified('registration_jobs')} WHERE id=%s FOR UPDATE", (target.job,))
        yield


def set_legacy_fields(*, blank_time, encoded_account, encoded_cause, derived_flag, old_steps):
    require_isolated()
    from psycopg.types.json import Jsonb

    with pg.connect() as conn:
        conn.execute(f"UPDATE {pg.qualified('registration_jobs')} SET created_at='' WHERE id=%s", (blank_time.job,))
        # 隔离 schema 内模拟升级前的历史账号，当前触发器已拒绝新写入这种标量 JSONB。
        accounts = pg.qualified('registered_accounts')
        conn.execute(f"ALTER TABLE {accounts} DISABLE TRIGGER maintain_account_token_revision")
        conn.execute(f"UPDATE {accounts} SET data=to_jsonb(data::text) WHERE id=%s", (encoded_account.account,))
        conn.execute(f"ALTER TABLE {accounts} ENABLE TRIGGER maintain_account_token_revision")
        conn.execute(f"UPDATE {pg.qualified('registration_runs')} SET result_summary=%s WHERE id=%s",
                     (Jsonb('{"outcome":"request_unknown"}'), encoded_cause.source_run))
        conn.execute(f"UPDATE {pg.qualified('registered_accounts')} SET deactivated=true WHERE id=%s",
                     (derived_flag.account,))
        conn.execute(f"""UPDATE {pg.qualified('registration_jobs')}
            SET data=jsonb_set(data,'{{progress_steps}}','[]'::jsonb) WHERE id=%s""", (old_steps.job,))
    projection.sync_registration_job(old_steps.job)


@contextmanager
def insert_account_before_commit(target):
    require_isolated()
    from unittest.mock import patch
    from core.storage.operations import projection_fact_targets

    original = projection_fact_targets.write_events
    job = records.get_row(records.JOBS, target.job)

    def insert(*args, **kwargs):
        written = original(*args, **kwargs)
        record_fixtures.create_account({'email': job['email'], 'access_token': 'synthetic'})
        return written

    with patch.object(projection_fact_targets, 'write_events', insert):
        yield
