"""换绑事务的独立断言和隔离恢复夹具。"""
from __future__ import annotations

import uuid

from core.storage import postgres
from core.storage.accounts import password_recovery
from core.storage.operations import store as operations
from tests.storage_support import password_change_completion_store_scenario as scenario
from tests.storage_support.isolation import require_isolated


def cache_snapshot(account_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT normalized_email, encrypted_payload, updated_at, expires_at "
            f"FROM {postgres.qualified('account_protocol_sessions')} WHERE account_id=%s", (account_id,),
        )
        return cur.fetchone()


def orphan_cache(account_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {postgres.qualified('account_protocol_sessions')} SET normalized_email=%s WHERE account_id=%s",
            ("history@example.test", account_id),
        )


def recovery_checkpoint(account_id, email, *, pending):
    """通过真实恢复事务创建候选，随后释放执行租约以模拟跨任务恢复。"""
    require_isolated()
    operations.init()
    execution = uuid.uuid4().hex
    family = "openai_interactive"
    run_id = scenario.make_owner_database_3(execution, account_id, email, family, uuid.uuid4().hex, None)
    owner = {
        "account_id": account_id, "email": email, "purpose": "manual",
        "operation_run_id": run_id, "operation_execution_id": execution,
        "operation_lease_token": operations.acquire_account_lease(
            account_id=account_id, run_id=run_id, resource_family=family,
        ),
    }
    try:
        candidate = password_recovery.prepare_password_recovery(
            **owner, candidate_factory=lambda: "synthetic-candidate",
        )
        if pending is None:
            return
        started = password_recovery.transition_password_recovery(
            candidate.recovery_id, **owner, expected_version=candidate.version, state="started",
        )
        password_recovery.transition_password_recovery(
            started.recovery_id, **owner, expected_version=started.version, state="confirmed",
            confirmation="password_change_response", completion_pending=pending,
        )
    finally:
        scenario.end_owner_database_1(owner)
