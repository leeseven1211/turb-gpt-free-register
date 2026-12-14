"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated



def identity_changed_after_submission_is_not_removed_fixture(members):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_members')} SET remote_user_id=%s WHERE id=%s",
                    ("changed-user", members["user-1"]["id"]))
