"""历史重跑测试的来源事实、目标状态和独立投影读数。"""
import uuid
from core.storage import records
from core.storage.operations import legacy_task_store, store
from tests.storage_support.isolation import require_isolated


def create_failed_sources(kind="plan_check", count=100, account_offset=0):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        targets = []
        for index in range(1, count + 1):
            account_id = index + account_offset
            cur.execute(f"""INSERT INTO {legacy_task_store._table('account_action_tasks')}
                (task_uuid,task_type,account_id,email_snapshot,trigger,status,queued_at,result_summary)
                VALUES (%s,%s,%s,%s,'manual','failed',now()::text,'{{}}') RETURNING id""",
                (uuid.uuid4().hex, kind, account_id, f"legacy-center-{account_id}@example.test"))
            legacy_id = cur.fetchone()["id"]
            operation = store.create_runtime_task(task_type=kind, account_id=account_id,
                email=f"legacy-center-{account_id}@example.test", source_system="account_action_tasks",
                source_id=str(legacy_id), conn=conn)
            cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed',source_id=%s WHERE id=%s",
                        (str(legacy_id), operation["run"]["id"]))
            cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s", (operation["id"],))
            targets.append({"id": operation["id"], "legacy_id": legacy_id, "account_id": account_id})
    return targets


def create_native_source(*, account_id=1, family="openai_interactive", status="failed"):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        task = store.create_runtime_task(task_type="center_mixed_retry", account_id=account_id,
            email=f"legacy-center-{account_id}@example.test", source_system="native_operations",
            source_id=uuid.uuid4().hex, resource_family=family, conn=conn)
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status=%s WHERE id=%s", (status, task["run"]["id"]))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s", (task["id"],))
    return {"id": task["id"], "run_id": task["run"]["id"]}


def native_task_projections():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT trigger,data FROM {store._table('operation_tasks')} WHERE source_system='native_operations'")
        return list(cur.fetchall())


def setup_task_projections():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT task_type,data FROM {store._table('operation_tasks')} "
                    "WHERE source_system='webui_runtime' ORDER BY account_id")
        return list(cur.fetchall())


def set_run_status(run_id, status):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status=%s WHERE id=%s", (status, run_id))


def native_task_count():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_tasks')} WHERE source_system='native_operations'")
        return cur.fetchone()["n"]


def all_task_count():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_tasks')}")
        return cur.fetchone()["n"]


def set_refresh_filename(legacy_id, filename):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {legacy_task_store._table('account_action_tasks')} SET result_summary=%s::jsonb WHERE id=%s",
                    ('{"filename":"' + filename + '"}', legacy_id))


def account_snapshots():
    require_isolated()
    return {row["id"]: row for row in records.list_rows(records.ACCOUNTS)}


def commit_regular(specs, accounts):
    require_isolated()
    from core.operations import task_center_legacy_retry as legacy
    with store._connect() as conn:
        return legacy.commit_regular(conn, specs, accounts)


def update_account_fields(account_id, *, changes):
    require_isolated()
    return records.patch_row(records.ACCOUNTS, account_id, changes=changes)


def create_wave_native(account, *, family="openai_interactive", prior_status="failed"):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        task = store.create_runtime_task(task_type="wave_native", account_id=account["id"],
            email=account["email"], source_system="native_operations", resource_family=family, conn=conn)
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status=%s WHERE id=%s", (prior_status, task["run"]["id"]))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s", (task["id"],))
    return task["id"]


def queued_task_ids(*, ordered=False):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT task_id FROM {store._table('operation_runs')} WHERE status='queued'"
                    + (" ORDER BY task_id" if ordered else ""))
        return [row["task_id"] for row in cur.fetchall()]
