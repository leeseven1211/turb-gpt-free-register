"""任务中心 API 基准的隔离历史数据和事件。"""
from core.storage import postgres

from .isolation import require_isolated


def _seed_legacy_history(*, rows: int, events: int, account_ids: list[int], postgres) -> int:
    """只写独立 schema 的旧任务终态与事件，不经过提交、投影或 dispatcher。"""
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cursor:
        cursor.execute(f"""INSERT INTO {postgres.qualified('account_action_tasks')}
            (task_uuid,task_type,account_id,email_snapshot,trigger,status,result_summary,error,
             queued_at,started_at,finished_at,duration_ms,log_file)
            SELECT 'legacy-api-task-'||n,
                CASE WHEN mod(n,3)=0 THEN 'token_refresh' ELSE 'account_setup_retry' END,
                (%s::bigint[])[mod(n,%s)::integer+1],
                'legacy-history-'||n||'@example.test','performance_history',
                (ARRAY['success','failed','interrupted','attention_required','partial_success','unsupported'])[mod(n,6)+1],
                jsonb_build_object('synthetic',true,'ordinal',n,'failure_stage','network',
                    'outcome',CASE WHEN mod(n,6)=3 THEN 'request_unknown' ELSE 'recorded' END),
                CASE WHEN mod(n,6)=0 THEN NULL ELSE 'synthetic network timeout' END,
                '2026-01-01T00:00:00','2026-01-01T00:00:01','2026-01-01T00:00:02',1000,''
            FROM generate_series(1,%s) n""", (account_ids, len(account_ids), rows))
        cursor.execute(f"SELECT MAX(id) FROM {postgres.qualified('account_action_tasks')} "
                       "WHERE status='attention_required'")
        task_id = int(cursor.fetchone()[0])
        cursor.execute(f"""INSERT INTO {postgres.qualified('account_action_events')}
            (task_id,created_at,level,stage,message,detail,event_type,visibility)
            SELECT %s,'2026-01-01T00:00:01','INFO','network','合成旧任务事件 '||n,
                jsonb_build_object('synthetic',true,'ordinal',n),'note.info','timeline'
            FROM generate_series(1,%s) n""", (task_id, events))
        for table in ("registered_accounts", "account_action_tasks", "account_action_events"):
            cursor.execute("ANALYZE " + postgres.qualified(table))
    return task_id


def seed_events(events):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cursor:
        cursor.execute(f"SELECT id,last_run_id FROM {postgres.qualified('operation_tasks')} ORDER BY id DESC LIMIT 1")
        task_id, run_id = cursor.fetchone()
        cursor.execute(f"""INSERT INTO {postgres.qualified('operation_events')}
            (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
            SELECT 'task-api-event-'||n,%s,%s,'performance_history','task-api-event-'||n,
                'INFO','complete','note.info','合成任务事件 '||n,
                jsonb_build_object('synthetic',true,'ordinal',n)
            FROM generate_series(1,%s) n""", (task_id, run_id, events))
        for table in ("registered_accounts", "operation_tasks", "operation_runs", "operation_events"):
            cursor.execute("ANALYZE " + postgres.qualified(table))
    return task_id


def seed_legacy_history(*, rows, events, account_ids):
    from core.storage import postgres
    return _seed_legacy_history(rows=rows, events=events, account_ids=account_ids, postgres=postgres)
