"""任务读取优化的混合来源数据、旧查询对照与独立物理读数。"""
from core import operation_task_store
from core.storage.operations import common as operation_common
from core.operations.stages import stage_label
from tests.storage_support.isolation import require_isolated

def seed_mixed_running_sources():
    require_isolated()
    table = operation_task_store._table
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {table('account_action_tasks')}
            (id,task_uuid,task_type,trigger,status,queued_at) VALUES
            (77,'old-account','report','test','running','2020-01-03T00:00:00Z')""")
        cur.execute(f"""INSERT INTO {table('registration_jobs')}
            (id,job_uuid,status,created_at,updated_at,data) VALUES
            (77,'old-job','success','2020-01-01Z','2020-01-01Z','{{}}'),
            (78,'overlay-job','success','2020-01-01Z','2020-01-01Z','{{}}')""")
        cur.execute(f"""INSERT INTO {table('operation_tasks')}
            (id,task_uuid,source_system,source_id,task_type,target_type,requested_action,
             status,created_at,data)
            SELECT id,'task-'||id,'native_operations',id::text,'report','none','read',
                CASE WHEN id IN (3,5,6) THEN ' RUNNING ' ELSE 'failed' END,
                '2020-01-02Z',CASE WHEN id=6 THEN '{{"deleted_by_user":true}}'::jsonb ELSE '{{}}' END
            FROM generate_series(1,8) id""")
        cur.execute(f"""INSERT INTO {table('operation_runs')}
            (id,run_uuid,task_id,run_no,source_system,source_id,status,data,result_summary) VALUES
            (11,'older-active',1,1,'native_operations','11','running','{{}}','{{"marker":11}}'),
            (12,'newer-terminal',1,2,'native_operations','12','failed','{{}}','{{"marker":12}}'),
            (21,'legacy-active',2,1,'account_action_tasks','77','failed','{{}}',NULL),
            (41,'other-active',4,2,'native_operations','41','waiting','{{}}',NULL),
            (42,'old-running',4,1,'native_operations','42','running','{{}}',NULL),
            (51,'legacy-terminal',5,1,'registration_jobs','77','running','{{}}',NULL),
            (71,'mixed-case',7,1,'native_operations','71',' RUNNING ','{{}}',NULL),
            (81,'overlay',8,1,'registration_jobs','78','running',
             '{{"completion_handoff":true}}','{{"completion_handoff":true}}')""")
        cur.execute(f"UPDATE {table('operation_tasks')} SET last_run_id=12 WHERE id=1")


def append_newer_terminal_run(task):
    require_isolated()
    table = operation_task_store._table
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {operation_task_store._table('operation_runs')}
            (run_uuid,task_id,run_no,source_system,source_id,status)
            VALUES ('read-newer-terminal',%s,2,'native_operations','read-newer-terminal','failed') RETURNING id""", (task["id"],))
        newer_id = cur.fetchone()["id"]
        cur.execute(f"UPDATE {operation_task_store._table('operation_tasks')} SET last_run_id=%s WHERE id=%s", (newer_id,task["id"]))
    return newer_id


def source_identity_shapes():
    require_isolated()
    table = operation_task_store._table
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {operation_task_store._table('account_action_tasks')}
                (id,task_uuid,task_type,trigger,status,queued_at,error)
                VALUES (77,'read-source-77','read-source','test','failed',
                        '2026-10-01T01:00:00Z','account-error'),
                       (88,'read-source-88','read-source','test','success',
                        '2026-10-01T01:00:00Z','wrong-source-error')"""
        )
        cur.execute(
            f"""INSERT INTO {operation_task_store._table('registration_jobs')}
                (id,job_uuid,created_at,updated_at,status,data)
                VALUES (77,'read-job-77','2026-10-01T00:00:00Z',
                        '2026-10-01T00:00:00Z','pending',
                        '{{"error_message":"registration-error"}}'::jsonb),
                       (99,'read-job-99','','2026-10-01T00:00:00Z',NULL,'{{}}')"""
        )
        run_rows = """FROM (VALUES
            (1,'registration_jobs','77','success','probe','raw-registration'),
            (2,'account_action_tasks','77','running','probe','raw-account'),
            (3,'native_operations','77','waiting','probe','raw-native'),
            (4,'registration_jobs','88','waiting','probe','raw-missing'),
            (5,'registration_jobs','99','running','probe','raw-null-status'),
            (6,NULL,'77','waiting','probe','raw-null-source'),
            (7,'registration_jobs',NULL,'failed','probe','raw-null-id')
        ) value(id,source_system,source_id,status,progress_stage,error_message)
        CROSS JOIN LATERAL (
            SELECT value.*,NULL::timestamptz AS started_at,NULL::timestamptz AS completed_at,
                '{}'::jsonb AS data,'{}'::jsonb AS result_summary,
                value.id::bigint AS task_id,1 AS run_no
        ) rr"""
        fields = (
            "effective_status", "effective_progress_stage", "effective_error_message",
            "effective_created_at_sort",
        )
        rows_by_shape = []
        for selected in (None, fields):
            cur.execute(
                f"SELECT rr.id,{operation_common._compatibility_run_projection_sql(fields=selected)} "
                f"{run_rows} {operation_common._compatibility_run_joins_sql()} ORDER BY rr.id"
            )
            rows_by_shape.append([dict(row) for row in cur.fetchall()])
    return fields, rows_by_shape


def seed_latest_facet_sources():
    require_isolated()
    table = operation_task_store._table
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        # The two independent historical sources deliberately share ID 77.
        cur.execute(f"""INSERT INTO {table('account_action_tasks')}
            (id,task_uuid,task_type,trigger,status,queued_at)
            VALUES (77,'account-77','imported','test','pending','2026-10-01T01:00:00Z')""")
        cur.execute(f"""INSERT INTO {table('registration_jobs')}
            (id,job_uuid,status,created_at,updated_at,data) VALUES
            (77,'job-77','success','2026-10-01T00:00:00Z','2026-10-01T00:00:00Z','{{}}')""")
        cur.execute(f"""INSERT INTO {table('operation_tasks')}
            (id,task_uuid,source_system,source_id,task_type,target_type,requested_action,
             status,target_status,created_at,data) VALUES
            (1,'account','account_action_tasks','77','imported','none','read','failed','ready','2020-01-01Z','{{}}'),
            (2,'job','registration_chains','77','imported','none','read','failed','attention_required','2020-01-01Z','{{}}'),
            (3,'empty','native_operations','3','native','none','read','running','','2030-01-01Z','{{}}'),
            (4,'hidden','native_operations','4','hidden','none','read','stopped','ready',
             '2030-01-01Z','{{"deleted_by_user":true}}')""")
        cur.execute(f"""INSERT INTO {table('operation_runs')}
            (id,run_uuid,task_id,run_no,source_system,source_id,status,data,result_summary) VALUES
            (11,'account-old',1,1,'account_action_tasks','77','failed','{{}}',NULL),
            (12,'account-new',1,2,'native_operations','12','failed','{{}}',NULL),
            (21,'job-overlay',2,1,'registration_jobs','77','attention_required',
             '{{"completion_handoff":true}}','{{"completion_handoff":true,"requested_status":"partial_success"}}')""")
        cur.execute(f"UPDATE {table('operation_tasks')} SET last_run_id=12 WHERE id=1")


def seed_invalid_historical_timestamp():
    require_isolated()
    table = operation_task_store._table
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {table('registration_jobs')}
            (id,job_uuid,status,created_at,updated_at,data) VALUES
            (77,'old-job','failed','invalid-time','2026-10-01T00:00:00Z','{{}}'),
            (78,'current-job','running','2026-10-01T00:00:00Z','2026-10-01T00:00:00Z','{{}}')""")
        cur.execute(f"""INSERT INTO {table('operation_tasks')}
            (id,task_uuid,source_system,source_id,task_type,target_type,requested_action,
             status,target_status,created_at,data) VALUES
            (1,'job','registration_chains','77','imported','none','read','running','ready','2026-10-01Z','{{}}')""")
        cur.execute(f"""INSERT INTO {table('operation_runs')}
            (id,run_uuid,task_id,run_no,source_system,source_id,status,progress_stage,created_at) VALUES
            (1,'obsolete',1,1,'registration_jobs','77','failed','complete','2026-10-01Z'),
            (2,'current',1,2,'registration_jobs','78','running','probe','2026-10-01Z')""")


def reference_list(filters):
    """独立按旧全集合SQL计算预期，测试不依赖Git历史或当前页快捷分支。"""
    require_isolated()
    query = operation_task_store._operation_task_query_base(include_current_run=True, include_run_count=True)
    count_expression = "COALESCE(run_counts.run_count,0)"
    where, params = operation_task_store._operation_task_where(**filters, run_count_expression=count_expression)
    clause = " WHERE " + " AND ".join(where)
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) AS n {query}{clause}", params)
        total = cur.fetchone()["n"]
        cur.execute(f"SELECT t.id,r.id AS last_run_id,COALESCE(r.effective_status,t.status) AS status,"
                    f"{count_expression} AS run_count,COALESCE(r.effective_progress_stage,t.current_stage) AS current_stage "
                    f"{query}{clause} ORDER BY COALESCE(r.effective_created_at_sort,t.created_at) DESC,t.id DESC LIMIT 3", params)
        items = [dict(row) for row in cur.fetchall()]
        facets = {}
        for name, expression in (("task_type", "t.task_type"), ("status", "COALESCE(r.effective_status,t.status)"),
            ("target_status", "t.target_status"), ("stage", "LOWER(COALESCE(r.effective_progress_stage,CASE WHEN r.effective_status='queued' THEN 'queued' ELSE t.current_stage END,''))"),
            ("run_count", f"CASE WHEN {count_expression}>=4 THEN '4+' ELSE CAST({count_expression} AS TEXT) END")):
            predicates, values = operation_task_store._operation_task_where(**filters, exclude=name, run_count_expression=count_expression)
            predicates.append(f"NULLIF({expression},'') IS NOT NULL")
            cur.execute(f"SELECT {expression} AS value,COUNT(*) AS count {query} WHERE {' AND '.join(predicates)} GROUP BY 1 ORDER BY 1", values)
            facets[name] = [{"value": str(row["value"]), "count": int(row["count"]),
                             **({"label": stage_label(row["value"])} if name == "stage" else {})} for row in cur.fetchall()]
    return {"total": total, "items": items, "facets": facets}
