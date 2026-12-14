"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated



def bind_fixture(bound):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('team_outbox')} SET status='completed' WHERE id=%s",
                     (bound["outbox"]["id"],))


def recovery_does_not_restart_interrupted_tasks_for_deleted_team_fixture(task):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET status='interrupted' WHERE id=%s",
                     (task["id"],))
        conn.execute(f"UPDATE {postgres.qualified('operation_runs')} SET status='interrupted' WHERE id=%s",
                     (task["run"]["id"],))


def projection_cleanup_holds_team_lock_before_updating_invitation_fixture(task, team):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"INSERT INTO {postgres.qualified('team_invitations')} "
                     "(team_id,target_key,execution_status,last_run_id) VALUES (%s,'projection','queued',%s)",
                     (team["id"], task["run"]["id"]))
