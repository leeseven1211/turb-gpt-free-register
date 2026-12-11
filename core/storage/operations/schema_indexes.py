"""建立统一任务索引、兼容来源索引和任务中心读取投影。"""
from __future__ import annotations


def create(cur, *, common, postgres_store, record_store) -> None:
    indexes = (
        ("idx_operation_batches_created", "operation_batches", "created_at DESC"),
        ("idx_operation_tasks_created", "operation_tasks", "id DESC"),
        ("idx_operation_tasks_batch", "operation_tasks", "batch_id, id"),
        ("idx_operation_tasks_parent", "operation_tasks", "parent_task_id"),
        ("idx_operation_tasks_root", "operation_tasks", "root_task_id"),
        ("idx_operation_tasks_account", "operation_tasks", "account_id, id DESC"),
        ("idx_operation_tasks_status", "operation_tasks", "status, id DESC"),
        ("idx_operation_tasks_retention", "operation_tasks", "status, completed_at, id"),
        ("idx_operation_tasks_type", "operation_tasks", "task_type, id DESC"),
        ("idx_operation_runs_task", "operation_runs", "task_id, run_no"),
        ("idx_operation_runs_queue", "operation_runs", "status, next_attempt_at, created_at, id"),
        ("idx_operation_runs_account", "operation_runs", "account_id, id DESC"),
        ("idx_operation_events_task", "operation_events", "task_id, id"),
        ("idx_operation_events_run", "operation_events", "run_id, id"),
        ("idx_operation_projection_queue_due", "operation_projection_queue", "status, available_at, id"),
        ("idx_operation_batch_items_task", "operation_batch_items", "task_id, id"),
        ("idx_operation_batch_items_task_batch", "operation_batch_items", "task_id, batch_id"),
        ("idx_operation_resources_run", "operation_resources", "run_id, id"),
        ("idx_account_operation_leases_run", "account_operation_leases", "run_id"),
        ("idx_registration_attempts_account", "registration_attempts", "account_id"),
        ("idx_operation_dependencies_ready", "operation_task_dependencies", "status, next_attempt_at, ready_at, id"),
        ("idx_operation_dependencies_child", "operation_task_dependencies", "child_source_system, child_source_id, id"),
    )
    for name, table, columns in indexes:
        cur.execute(f"CREATE INDEX IF NOT EXISTS {common._quote(name)} ON {common._table(table)} ({columns})")
    cur.execute(
        f"CREATE INDEX IF NOT EXISTS {common._quote('idx_operation_runs_completion_child')} "
        f"ON {common._table('operation_runs')} ((data->'completion_handoff'->>'task_id')) "
        "WHERE data ? 'completion_handoff'"
    )
    # Compatibility runs store the legacy identity as text.  These
    # expression indexes keep source-backed status reads bounded when
    # the task center contains thousands of historical rows.
    cur.execute(
        f"CREATE INDEX IF NOT EXISTS {common._quote('idx_registration_jobs_id_text')} "
        f"ON {postgres_store.qualified(record_store.JOBS.name)} ((id::text))"
    )
    cur.execute("SELECT to_regclass(%s) AS name", (f"{common._schema_name()}.account_action_tasks",))
    if cur.fetchone()["name"]:
        cur.execute(
            f"CREATE INDEX IF NOT EXISTS {common._quote('idx_account_action_tasks_id_text')} "
            f"ON {common._table('account_action_tasks')} ((id::text))"
        )
    cur.execute(
        f"""
        CREATE UNIQUE INDEX IF NOT EXISTS {common._quote('uq_operation_runs_active_account_family')}
        ON {common._table('operation_runs')} (account_id, resource_family)
        WHERE account_id IS NOT NULL
          AND status IN ('queued', 'running', 'cancelling', 'settling')
        """
    )


def apply_read_projections(cur, *, common) -> None:
    """补齐任务中心热读路径的窄生成列与覆盖索引，避免全表解压 JSONB。"""
    tasks_table = common._table("operation_tasks")
    runs_table = common._table("operation_runs")
    cur.execute(
        f"""
        ALTER TABLE {tasks_table}
            ADD COLUMN IF NOT EXISTS task_deleted_by_user BOOLEAN GENERATED ALWAYS AS (
                LOWER(COALESCE(data->>'deleted_by_user', 'false')) = 'true'
            ) STORED
        """
    )
    cur.execute(
        f"""
        ALTER TABLE {runs_table}
            ADD COLUMN IF NOT EXISTS run_source_bigint BIGINT GENERATED ALWAYS AS (
                CASE WHEN source_system IN ('registration_jobs', 'account_action_tasks')
                      AND source_id ~ '^-?(0|[1-9][0-9]{{0,18}})$'
                      AND source_id::numeric BETWEEN -9223372036854775808 AND 9223372036854775807
                     THEN source_id::bigint END
            ) STORED,
            ADD COLUMN IF NOT EXISTS run_requested_status TEXT GENERATED ALWAYS AS (
                LOWER(BTRIM(COALESCE(result_summary->>'requested_status', '')))
            ) STORED
        """
    )
    v2_indexes = (
        f"CREATE INDEX IF NOT EXISTS {common._quote('idx_operation_tasks_visible_id')} "
        f"ON {tasks_table} (id DESC) WHERE task_deleted_by_user IS FALSE",
        f"CREATE INDEX IF NOT EXISTS {common._quote('idx_operation_tasks_visible_ordinary_created')} "
        f"ON {tasks_table} (created_at DESC, id DESC) "
        "WHERE task_deleted_by_user IS FALSE "
        "AND source_system NOT IN ('registration_jobs','registration_chains','account_action_tasks')",
        f"CREATE INDEX IF NOT EXISTS {common._quote('idx_operation_tasks_visible_facets')} "
        f"ON {tasks_table} (id) INCLUDE (task_type, status, target_status, current_stage, source_system, created_at) "
        "WHERE task_deleted_by_user IS FALSE",
        f"CREATE INDEX IF NOT EXISTS {common._quote('idx_operation_runs_task_current_cover')} "
        f"ON {runs_table} (task_id, run_no DESC, id DESC) "
        "INCLUDE (source_system, status, progress_stage, run_source_bigint, run_requested_status)",
    )
    for sql in v2_indexes:
        cur.execute(sql)
    for table in (tasks_table, runs_table):
        cur.execute(f"ANALYZE {table}")
