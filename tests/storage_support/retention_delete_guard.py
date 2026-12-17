"""隔离历史资料的真实引用、通用计划及删除回滚检查。"""
from time import perf_counter

from psycopg.errors import CheckViolation, ForeignKeyViolation

from core.storage import postgres
from core.storage.operations import bulk_schema, common
from tests.storage_support.isolation import require_isolated


def prepare_references():
    require_isolated(common._schema_name())
    bulk_schema.reset_ready()
    bulk_schema.init()
    q = postgres.qualified
    with postgres.connect() as conn:
        selection = conn.execute(f"""INSERT INTO {q('operation_selections')}
            (selection_kind,request_key,request_hash,query_version,query_spec,action_key,action_version,
             parameters_hash,config_revision,status,expires_at)
            VALUES ('explicit_ids','archive','archive',1,'{{}}','test',1,'test','test','preparing',now())
            RETURNING id""").fetchone()[0]
        member = conn.execute(f"""INSERT INTO {q('operation_selection_targets')}
            (selection_id,target_kind,target_id,ordinal) VALUES (%s,'account',1,1) RETURNING id""",
            (selection,)).fetchone()[0]
        batch = conn.execute(f"""INSERT INTO {q('operation_batches')}
            (batch_uuid,source_system,source_id,batch_type,title,status)
            VALUES ('history','bulk_manager','history','test','test','success') RETURNING id""").fetchone()[0]
        conn.execute(f"""INSERT INTO {q('operation_batch_controls')}
            (batch_id,manager_version,selection_id,action_key,action_version,result_version,parameters,
             config_snapshot,config_revision,request_key,request_hash,state,desired_workers,counts)
            VALUES (%s,1,%s,'test',1,1,'{{}}','{{}}','test','test','test','ended',1,'{{}}')""",
            (batch, selection))
        round_id = conn.execute(f"""INSERT INTO {q('operation_batch_rounds')}
            (batch_id,round_no,request_kind,request_key,request_hash,state,member_selection_id)
            VALUES (%s,1,'initial','archive','archive','completed',%s) RETURNING id""",
            (batch, selection)).fetchone()[0]
        return conn.execute(f"""INSERT INTO {q('operation_batch_target_rounds')}
            (batch_id,round_id,member_target_id,canonical_target_id,ordinal,admission_state,result_version)
            VALUES (%s,%s,%s,%s,1,'submitted',1) RETURNING id""",
            (batch, round_id, member, member)).fetchone()[0]


def attach(target, task, run, relation):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"""INSERT INTO {postgres.qualified('operation_batch_run_links')}
            (target_round_id,task_id,run_id,task_id_snapshot,run_id_snapshot,step_key,execution_generation,relation)
            VALUES (%s,%s,%s,%s,%s,'archive',%s,%s)""", (target, task, run, task, run or 999, run or 999, relation))


def mark_purge():
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_batch_controls')} SET purge_started_at=now()")


def deletion_outcome(task, run=None):
    require_isolated()
    with postgres.connect() as conn:
        try:
            with conn.transaction():
                if run is not None:
                    result = conn.execute(f"DELETE FROM {postgres.qualified('operation_runs')} "
                                          "WHERE task_id=%s AND id=%s", (task, run))
                else:
                    result = conn.execute(f"DELETE FROM {postgres.qualified('operation_tasks')} WHERE id=%s",
                                          (task,))
                return result.rowcount
        except ForeignKeyViolation as exc:
            if "批次仍保留执行资料" not in str(exc):
                raise
            return "protected"


def references():
    require_isolated()
    with postgres.connect() as conn:
        return conn.execute(f"""SELECT task_id,run_id,task_id_snapshot,run_id_snapshot
            FROM {postgres.qualified('operation_batch_run_links')} ORDER BY id""").fetchall()


def populate_runs(task_ids):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"""INSERT INTO {postgres.qualified('operation_runs')}
            (run_uuid,task_id,run_no,source_system,source_id,status,completed_at)
            SELECT 'archived-'||id,id,1,'ordinary',id::text,'success',now()-interval '8 days'
            FROM {postgres.qualified('operation_tasks')} WHERE id=ANY(%s)""", (task_ids,))


def generic_plan_probe(target, task_ids):
    """只在隔离库内执行真实行触发器，回滚试删，随后由正式归档入口验证全部数据。"""
    schema = require_isolated()
    links = postgres.qualified('operation_batch_run_links')
    with postgres.connect() as conn:
        conn.execute(f"""INSERT INTO {links}
            (target_round_id,task_id_snapshot,run_id_snapshot,step_key,execution_generation,relation)
            SELECT %s,n,n,'snapshot',n,'owned_root' FROM generate_series(1,5000) n""", (target,))
        conn.execute(f"ANALYZE {links}")
        with conn.transaction(force_rollback=True):
            conn.execute("SET LOCAL plan_cache_mode=force_generic_plan")

            def scans():
                return conn.execute("""SELECT seq_scan,seq_tup_read,coalesce(idx_scan,0),coalesce(idx_tup_fetch,0)
                    FROM pg_stat_xact_user_tables WHERE schemaname=%s AND relname='operation_batch_run_links'""",
                    (schema,)).fetchone()

            before = scans()
            start = perf_counter()
            deleted = conn.execute(f"DELETE FROM {postgres.qualified('operation_tasks')} WHERE id=ANY(%s)",
                                   (task_ids,)).rowcount
            elapsed = perf_counter() - start
            after = scans()
            return deleted, tuple(a-b for a, b in zip(after, before)), round(elapsed, 4)


def rejects_live_detach(task):
    require_isolated()
    with postgres.connect() as conn:
        try:
            with conn.transaction(force_rollback=True):
                conn.execute(f"UPDATE {postgres.qualified('operation_batch_run_links')} "
                             "SET task_id=NULL WHERE task_id=%s", (task,))
        except CheckViolation as exc:
            if "批量执行与逻辑任务归属不一致" not in str(exc):
                raise
            return True
    return False
