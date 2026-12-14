"""注册补全收口的固定不完整证据、旧任务门控和排队状态。"""
from core.storage import records
from core.storage.operations import store, runtime
from tests.storage_support.registration_retry_transactions import _handles


def incomplete_password(pairs):
    conn, cur = _handles()
    records.patch_row(records.ACCOUNTS, 2,
        {"extra_json": {"account_password": "candidate", "account_password_state": "candidate"}}, conn=conn)
    cur.execute(f"""UPDATE {store._table('operation_runs')}
        SET data=jsonb_set(data,'{{completion_handoff,remaining_error}}','"postprocessing still pending"'::jsonb)
        WHERE id=%s""", (pairs[2]["parent"]["run"]["id"],))


def historical_job_gates(pairs):
    conn, cur = _handles()
    for pair, status in zip(pairs, ["success", "partial_success", "failed", "cancelled",
                                 "running", "pending", "success"], strict=True):
        records.patch_row(records.JOBS, pair["job_id"], {"status": status}, conn=conn)
    cur.execute(f"UPDATE {store._table('operation_tasks')} SET task_type='registration' WHERE id=%s", (pairs[-1]["parent"]["id"],))


def failed_child(run_id):
    cur = _handles()[1]
    cur.execute(f"""UPDATE {store._table('operation_runs')} SET error_category='remote',
        error_code='isolated_child_failure',error_message='child operation failed' WHERE id=%s""", (run_id,))


def running_queue(batch_id):
    cur = _handles()[1]
    cur.execute(f"""INSERT INTO {store._table('operation_projection_queue')}
        (batch_id,status,available_at,completed_at,last_error,dirty)
        VALUES (%s,'running','2020-01-01T00:00:00Z','2020-01-02T00:00:00Z','old writer failure',FALSE)""", (batch_id,))
    cur.execute(f"UPDATE {store._table('operation_batches')} SET projection_status='running',"
                "projection_error='old batch error',projection_next_retry_at=now() WHERE id=%s", (batch_id,))


def newer_parent_run(pair, batch_id):
    return runtime._insert_runtime_run(_handles()[1], task_id=pair["parent"]["id"], run_no=2,
        source_system="registration_chains", account_id=1, batch_id=batch_id,
        resource_family="registration_chain", data={"later_fact": "untouched"})


def many_handoffs():
    conn, cur = _handles()
    cur.execute(f"""INSERT INTO {records._qualified(records.JOBS)}
        (id,created_at,updated_at,status,data)
        SELECT n,now()::text,now()::text,'partial_success','{{}}'::jsonb
        FROM generate_series(1,501) n""")
    children = store.create_runtime_tasks_many([
        {"task_type": "password_setup", "account_id": index, "email": f"chunk-{index}@example.test",
         "source_system": "webui_runtime", "source_id": f"child-{index}",
         "resource_family": "registration_completion", "data": {"bulk_target_round_id": index}}
        for index in range(1, 502)], conn=conn)
    parents = store.create_runtime_tasks_many([
        {"task_type": "registration_resume", "account_id": index, "email": f"chunk-{index}@example.test",
         "source_system": "registration_chains", "source_id": str(index), "resource_family": "registration_chain",
         "data": {"bulk_target_round_id": index + 1000, "completion_handoff": {
            "task_id": children[index - 1]["task_id"], "run_id": children[index - 1]["run_id"]}}}
        for index in range(1, 502)], conn=conn)
    cur.execute(f"UPDATE {store._table('operation_runs')} r SET source_id=t.source_id,status='partial_success' "
                f"FROM {store._table('operation_tasks')} t WHERE t.id=r.task_id AND t.task_type='registration_resume'")
    return children, parents
