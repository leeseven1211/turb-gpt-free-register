"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated



def parent_retry_creates_new_request_without_rewriting_old_items_facts(new_items, new_request_id):
    require_isolated()
    with postgres.connect() as conn:
        row = conn.execute(
            f"SELECT email_snapshot,input_invitation_id "
            f"FROM {postgres.qualified('team_join_request_items')} "
            "WHERE request_id=%s AND ordinal=%s",
            (int(new_request_id), new_items[0]["ordinal"]),
        ).fetchone()
    return row


def invitation_only_side_effect_counts():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('operation_tasks')} WHERE task_type='team_accept'")
        accepts = cur.fetchone()[0]
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_auth_contexts')}")
        return accepts, cur.fetchone()[0]
