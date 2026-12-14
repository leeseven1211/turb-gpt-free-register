"""同步账号时邮箱事实锁与账号锁的独立数据库观测。"""

import time
from core.storage import records
from core.storage.email.validity import lock_email_validity
from tests.storage_support.isolation import require_isolated


def wait_and_invalidate_parent(worker, email, parent_id):
    require_isolated()
    observed_wait = False
    with records.transaction() as blocker, blocker.cursor() as cur:
        lock_email_validity(blocker)
        cur.execute("SELECT pg_backend_pid() AS pid")
        blocker_pid = cur.fetchone()["pid"]
        worker.start()
        with records._connect() as observer, observer.cursor() as poll:
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and worker.is_alive():
                poll.execute(
                    "SELECT count(*) AS n FROM pg_locks WHERE NOT granted "
                    "AND %s=ANY(pg_blocking_pids(pid))",
                    (blocker_pid,),
                )
                if poll.fetchone()["n"]:
                    observed_wait = True
                    break
                time.sleep(0.01)
        cur.execute(
            "SELECT pg_try_advisory_xact_lock(hashtextextended(%s, 0)) AS acquired",
            (f"registered-account:{email}",),
        )
        account_lock_available = cur.fetchone()["acquired"]
        records.patch_row(
            records.ICLOUD_HIDE_POOL,
            parent_id,
            {
                "email_invalid": True,
                "email_invalid_reason": "事务内确认失效",
            },
            conn=blocker,
        )
    return observed_wait, account_lock_available
