"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

import json
from core.storage import postgres, sub2api
from tests.storage_support.isolation import require_isolated


def set_replacement_job_scope(row, email, status):
    require_isolated()
    with postgres.connect() as conn:
        scope = {"email": email, "account_id": "provider-identity", "user_id": "provider-member"}
        conn.execute(
            f"""UPDATE {sub2api._table()} SET status=%s,stage=%s,credential_scope=%s::jsonb,
            dispatch_requested=FALSE WHERE id=%s""",
            (status, status, json.dumps(scope), row["id"]),
        )


def defer_pending_target(backend, target):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(
            f"UPDATE {sub2api._table()} SET error_code='sub2api_timeout',next_attempt_at=now()+interval '1 hour' "
            "WHERE backend=%s AND remote_account_id=%s",
            (backend, target),
        )
