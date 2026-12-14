"""注册补全重跑的固定历史建数；保留原表写入及事务边界。"""
from core.storage.operations import store
from tests.storage_support import bulk_record_facts
from tests.storage_support.isolation import require_isolated


def fixture( count=1, *, job_status="partial_success", child_status="queued", batch=True):
    require_isolated()
    batch_row = store.create_runtime_batch(batch_type="registration_resume", title="isolated",
        requested_count=count) if batch else None
    pairs = []
    for index in range(1, count + 1):
        job_id = bulk_record_facts.create_registration_job( {"email": f"handoff-{index}@example.test",
            "account_id": index, "status": job_status, "job_type": "registration_resume"})
        parent = store.create_runtime_task(task_type="registration_resume", account_id=index,
            email=f"handoff-{index}@example.test", source_system="registration_chains",
            source_id=str(job_id), resource_family="registration_chain",
            batch_id=batch_row["id"] if batch_row else None)
        child = store.create_runtime_task(task_type="password_setup", account_id=index,
            email=f"handoff-{index}@example.test", source_system="webui_runtime",
            resource_family="registration_completion",
            data={"registration_completion": True, "steps": ["password"]})
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute(f"""UPDATE {store._table('operation_runs')}
                SET status='partial_success',source_id=%s,
                    data=%s::jsonb,result_summary='{{"prior_fact":"preserved"}}'::jsonb,
                    error_message='old error',completed_at=now()
                WHERE id=%s""", (str(job_id), store._json({"completion_handoff": {
                    "task_id": child["id"], "run_id": child["run"]["id"], "remaining_error": ""}}),
                    parent["run"]["id"]))
            cur.execute(f"""UPDATE {store._table('operation_tasks')}
                SET status='partial_success',completed_at=now() WHERE id=%s""", (parent["id"],))
            cur.execute(f"""UPDATE {store._table('operation_runs')}
                SET status=%s,completed_at=CASE WHEN %s='queued' THEN NULL ELSE now() END
                WHERE id=%s""", (child_status, child_status, child["run"]["id"]))
            cur.execute(f"UPDATE {store._table('operation_tasks')} SET status=%s WHERE id=%s",
                        (child_status, child["id"]))
        pairs.append({"job_id": job_id, "parent": parent, "child": child})
    return pairs, batch_row
