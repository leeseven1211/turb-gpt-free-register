"""Team 固定目标进度测试的引用、错误绑定与远端意图事实。"""
import json
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def bind_join_child_refs(parent_run_id, *, invite, accept=None):
    require_isolated()
    refs = {"team_id": 41, "invitation_id": 51, "intent_fence": 7,
            "invite_task_id": int(invite["id"]), "invite_run_id": int(invite["run"]["id"])}
    if accept:
        refs.update(accept_task_id=int(accept["id"]), accept_run_id=int(accept["run"]["id"]))
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET data=%s::jsonb WHERE id=%s",
                    (json.dumps(refs), int(parent_run_id)))


def mark_invite_running(run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET status='running',progress_stage='invite' WHERE id=%s",
                    (int(run_id),))


def misbind_child_run_parent(run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} "
                    "SET data=jsonb_set(data,'{parent_run_id}','999999'::jsonb) WHERE id=%s", (int(run_id),))


def misbind_child_task_parent(task_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_tasks')} "
                    "SET data=jsonb_set(data,'{parent_run_id}','999999'::jsonb) WHERE id=%s", (int(task_id),))


def bind_invite_run_without_task(parent_run_id, invite_run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} "
                    "SET data=jsonb_set(data,'{invite_run_id}',to_jsonb(%s::bigint)) WHERE id=%s",
                    (int(invite_run_id), int(parent_run_id)))


def change_member_run_user(run_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_runs')} "
                     "SET data=jsonb_set(data,'{member,remote_user_id}','\"changed-run-user\"'::jsonb) WHERE id=%s", (run_id,))


def set_member_remove_receipt(run_id, receipt):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_runs')} SET data=data || %s::jsonb WHERE id=%s",
                     (json.dumps({"remote_intent": {"kind": "remote_write", "action": "team_member_remove",
                                                   "receipt_state": receipt}}), run_id))
