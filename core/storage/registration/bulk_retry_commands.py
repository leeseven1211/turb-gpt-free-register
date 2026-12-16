"""注册重试的集合建单和投影写入；沿用调用方事务。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped


def _insert_facts(cur, plans, attempts, run_state, history, projected, batch_ids):
    jobs = owner.postgres.qualified('registration_jobs')
    registration_attempts = owner.postgres.qualified('registration_attempts')
    registration_runs = owner.postgres.qualified('registration_runs')
    tasks = owner.common._table('operation_tasks')
    runs = owner.common._table('operation_runs')
    queue = owner.common._table('operation_projection_queue')
    batches = owner.common._table('operation_batches')
    serialized = []
    columns = {}
    stage = owner.normalize_stage(None)
    for p in plans:
        retry_no = history[p.root_id]['retry_no'] + 1
        row = owner.db._new_job_row(job_type=p.action, parent_job_id=p.source_id, root_job_id=p.root_id,
                             retry_attempt=retry_no, retry_action=p.action, email=p.email,
                             email_source=p.email_source, account_id=p.account_id, batch_id=p.batch_id,
                             batch_index=p.batch_index, batch_size=p.batch_size, batch_workers=p.workers,
                             data={'config_snapshot': p.config_snapshot, 'registration_dispatch_ready': False})
        row.update(attempt_id=attempts[p.root_id]['id'], updated_at=row['created_at'])
        if p.debug_enabled:
            row.update(debug_enabled=True, debug_state='pending', debug_policy=dict(p.source.get('debug_policy') or {
                'capture_network': True, 'hold_on_failure': True, 'preserve_success_browser': False,
            }))
        promoted, data = owner.records._split(owner.records.JOBS, row, partial=False)
        columns = {key: owner.records.JOBS.promoted[key].split()[0] for key in promoted}
        serialized.append({**promoted, 'data': data})
    names = ', '.join(owner.postgres.quote_identifier(name) for name in (*columns, 'data'))
    record_type = ', '.join(f'{owner.postgres.quote_identifier(name)} {kind}' for name, kind in columns.items())
    cur.execute(f"""INSERT INTO {jobs} ({names})
                  SELECT {names} FROM jsonb_to_recordset(%s::jsonb) AS src({record_type},data jsonb)
                  RETURNING *""", (owner._json(serialized),))
    inserted = {row['root_job_id']: owner.records.merge_row(owner.records.JOBS, row) for row in cur.fetchall()}
    facts = []
    for p in plans:
        job = inserted[p.root_id]
        fact = projected[p.root_id]
        snapshot = owner.registration._json_value({'config_snapshot': p.config_snapshot, 'registration_dispatch_ready': False})
        facts.append({
            'job_id': job['id'], 'root_id': p.root_id, 'parent_id': p.source_id, 'job_uuid': job['job_uuid'],
            'created_at': job['created_at'], 'log_file': job['log_file'], 'action': p.action,
            'attempt_id': job['attempt_id'], 'projection_attempt_id': fact['id'], 'root_task_id': fact['root_task_id'],
            'account_id': p.account_id, 'email': p.email or '', 'batch_id': batch_ids[p.batch_id],
            'run_no': run_state[job['attempt_id']]['next_run_no'], 'retry_attempt': job['retry_attempt'],
            'registration_uuid': str(owner.uuid.uuid4()), 'run_uuid': owner.common._uuid('run', f"registration_jobs:{job['id']}"),
            'task_uuid': owner.common._uuid('task', f'registration_chains:{p.root_id}:{p.action}'),
            'projection_config': owner.common._scrub(p.config_snapshot), 'registration_config': snapshot,
            'attempt_config': {k: v for k, v in snapshot.items() if not (
                k == 'config_snapshot' and p.config_snapshot.get('retry_proxy_country_override'))},
            'target_status': fact['target_status'],
        })
    payload = owner._json(facts)
    fact_type = '''job_id bigint,root_id bigint,parent_id bigint,job_uuid text,created_at timestamptz,
        log_file text,action text,attempt_id bigint,projection_attempt_id bigint,root_task_id bigint,
        account_id bigint,email text,batch_id bigint,run_no integer,retry_attempt integer,
        registration_uuid text,run_uuid text,task_uuid text,projection_config jsonb,registration_config jsonb,
        attempt_config jsonb,target_status text'''
    source = f'jsonb_to_recordset(%s::jsonb) AS f({fact_type})'
    cur.execute(f"""INSERT INTO {registration_runs}
        (run_uuid,attempt_id,job_id,run_no,action_type,status,heartbeat_at,data)
        SELECT registration_uuid,attempt_id,job_id,run_no,action,'queued',now(),registration_config
        FROM {source}""", (payload,))
    cur.execute(f"""UPDATE {registration_attempts} a
        SET updated_at=now(),data=a.data || f.attempt_config
        FROM {source} WHERE a.id=f.attempt_id""", (payload,))
    cur.execute(f"""INSERT INTO {tasks} AS task
        (task_uuid,source_system,source_id,batch_id,root_task_id,parent_task_id,task_type,target_type,target_id,
         attempt_id,account_id,email_snapshot,requested_action,status,target_status,current_stage,trigger,
         created_at,updated_at,data)
        SELECT task_uuid,'registration_chains',root_id::text || ':' || action,batch_id,root_task_id,
               CASE WHEN action='registration_resume' THEN root_task_id END,action,'registration_attempt',
               projection_attempt_id,projection_attempt_id,account_id,left(email,320),action,'queued',
               target_status,%s,'manual_retry',created_at,created_at,
               jsonb_build_object('legacy_root_job_id',root_id,'latest_legacy_job_id',job_id,
                                  'route_attempt_no',1,'selected_route_attempt_no',1,'config_snapshot',projection_config)
        FROM {source}
        ON CONFLICT (source_system,source_id) DO UPDATE SET
          batch_id=EXCLUDED.batch_id,account_id=COALESCE(EXCLUDED.account_id,task.account_id),
          email_snapshot=COALESCE(NULLIF(EXCLUDED.email_snapshot,''),task.email_snapshot),
          target_status=EXCLUDED.target_status,data=task.data || EXCLUDED.data""", (stage, payload))
    cur.execute(f"""WITH added AS (
        INSERT INTO {runs}
            (run_uuid,task_id,run_no,source_system,source_id,status,execution_id,progress_stage,
             result_summary,log_file,created_at,data)
        SELECT f.run_uuid,t.id,GREATEST(f.retry_attempt+1,COALESCE(prior.max_no,0)+1),
               'registration_jobs',f.job_id::text,'queued',f.job_uuid,%s,
               jsonb_build_object('account_id',f.account_id,'retry_action',f.action),f.log_file,f.created_at,
               jsonb_build_object('legacy_job_id',f.job_id,'parent_job_id',f.parent_id,
                                  'route_attempt_no',1,'selected_route_attempt_no',1,
                                  'route_attempts','[]'::jsonb,'failure_stage',null,'config_snapshot',f.projection_config)
        FROM {source} JOIN {tasks} t ON t.task_uuid=f.task_uuid
        LEFT JOIN LATERAL (SELECT MAX(run_no) AS max_no FROM {runs} r WHERE r.task_id=t.id) prior ON true
        RETURNING id,task_id,progress_stage
    ) UPDATE {tasks} t SET last_run_id=added.id,status='queued',current_stage=added.progress_stage,
        updated_at=now(),completed_at=NULL,next_actions='[]'::jsonb,
        error_category=NULL,error_code=NULL,error_message=NULL
      FROM added WHERE t.id=added.task_id""", (stage, payload))
    cur.execute(f"""WITH dirty_batches AS (
        INSERT INTO {queue} AS q (batch_id,reason,source_system,source_id,status,requested_at,available_at)
        SELECT batch_id,'registration_job_updated','registration_jobs',max(job_id)::text,'queued',now(),now()
        FROM {source} WHERE batch_id IS NOT NULL GROUP BY batch_id ORDER BY batch_id
        ON CONFLICT (batch_id) DO UPDATE SET
            reason=EXCLUDED.reason,source_system=EXCLUDED.source_system,source_id=EXCLUDED.source_id,
            requested_at=CASE WHEN q.status='succeeded' THEN EXCLUDED.requested_at
                              ELSE LEAST(q.requested_at,EXCLUDED.requested_at) END,
            dirty_requested_at=CASE WHEN q.status='running' THEN LEAST(q.dirty_requested_at,EXCLUDED.requested_at) END,
            status=CASE WHEN q.status='running' THEN 'running' ELSE 'queued' END,
            dirty=q.status='running',
            available_at=CASE WHEN q.status='running' THEN q.available_at
                              WHEN q.status='queued' THEN LEAST(q.available_at,EXCLUDED.available_at)
                              ELSE EXCLUDED.available_at END,
            completed_at=CASE WHEN q.status='running' THEN q.completed_at END,
            last_error=CASE WHEN q.status='running' THEN q.last_error END,updated_at=now()
        WHERE q.status<>'failed'
        RETURNING batch_id,requested_at
    ) UPDATE {batches} b SET projection_status=CASE WHEN b.projection_status='running' THEN 'running' ELSE 'queued' END,
        projection_requested_at=dirty_batches.requested_at,projection_next_retry_at=NULL,
        projection_error=CASE WHEN b.projection_status='running' THEN b.projection_error END
      FROM dirty_batches WHERE b.id=dirty_batches.batch_id""", (payload,))
    result = _mapped.registration(
        cur,
        _mapped.update(_mapped.Job)
        .values(
            data=_mapped.Job.data.op("||")(
                _mapped.cast(
                    {"registration_dispatch_ready": True, "registration_account_task_id": None}, _mapped.JSONB
                )
            ),
        )
        .where(_mapped.any_values(_mapped.Job.id, [row["id"] for row in inserted.values()]))
        .returning(*_mapped.columns(_mapped.Job)),
    )
    return {row["root_job_id"]: owner.records.merge_row(owner.records.JOBS, row) for row in result.fetchall()}


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.registration.bulk_retry as owner
