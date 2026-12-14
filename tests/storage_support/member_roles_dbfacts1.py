"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from core.storage.teams import repository as fixture_store
from core.storage import postgres
from core.storage.operations import store as operations
from tests.storage_support.isolation import require_isolated


def facts_role_progress_preserves_more_than_120_real_child_tasks_1(parent):
    require_isolated()
    with fixture_store.transaction() as conn:
        for index in range(121):
            operations.create_runtime_task(task_type='team_member_roles', account_id=None, email='', source_system='team_management', source_id=f'role-progress-child-{index}', team_id=41, parent_task_id=parent['id'], conn=conn, data={'team_id': 41, 'workspace_id': 'progress-workspace', 'manager_account_id': 1, 'manager_revision': 1, 'role': 'admin', 'identity_child': True, 'coordinator_run_id': parent['run']['id'], 'member': {'member_id': index + 1, 'remote_user_id': f'progress-member-{index}'}})


def facts_manager_revision_change_fails_fixed_task_without_using_new_manager_2(team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_workspaces')} SET manager_revision=manager_revision+1 WHERE id=%s", (team['id'],))


def facts_manager_change_during_remote_keeps_receipt_without_writing_new_identity_3(team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_execution_receipts')} WHERE team_id=%s AND kind='member_role'", (team['id'],))

        observed_3_1 = cur.fetchone()[0]
    return observed_3_1


def facts_manager_change_during_remote_keeps_receipt_without_writing_new_identity_4(team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_workspaces')} SET manager_revision=manager_revision+1 WHERE id=%s", (team['id'],))


def facts_cancelled_parent_cannot_create_following_role_child_5(submission):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('operation_tasks')} WHERE parent_task_id=%s", (int(submission['task_id']),))

        observed_5_1 = cur.fetchone()[0]
    return observed_5_1
