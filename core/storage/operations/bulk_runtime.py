# -*- coding: utf-8 -*-
"""批量展开与既有Task/Run执行的事务接缝。"""

from __future__ import annotations

from collections import defaultdict as defaultdict

from core.storage import records as records
from core.storage.operations import bulk_schema, store
from core.storage.operations.bulk_batches import materialize_targets as materialize_targets
from core.storage.operations.bulk_common import (  # noqa: F401
    ACTIVE_RUNS,
    OWNED,
    BulkError,
    connect,
    dumps,
    require_row,
    table,
)
from core.storage.operations.bulk_run_ownership import (  # noqa: F401
    inherit_managed_run,
    record_managed_change,
    record_managed_changes_many,
)
from core.storage.operations.bulk_target_submission import (  # noqa: F401
    _save_receipts,
    _submission_capacity,
    prepare_targets,
    process_batch,
    submit_targets,
)


def _enabled() -> bool:
    return bulk_schema._READY_KEY == store.postgres_store.database_url() + "::" + store._schema_name()


def lock_managed_target(conn, run_id: int) -> dict | None:
    """既有入口先定位精确归属，再先锁target；不在这里初始化schema。"""
    if not _enabled():
        return None
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT t.* FROM {table("operation_batch_run_links")} l
          JOIN {table("operation_batch_target_rounds")} t ON t.id=l.target_round_id
          WHERE l.run_id=%s AND l.relation=ANY(%s) FOR UPDATE OF t""",
            (run_id, list(OWNED)),
        )
        row = cur.fetchone()
        return dict(row) if row else None


def ensure_managed_claim(conn, run_id: int) -> dict | None:
    """在准入锁之后使用NOWAIT检查控制；失败由调用者回滚整个准入事务。"""
    if not _enabled():
        return None
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT t.id,t.batch_id FROM {table("operation_batch_run_links")} l
          JOIN {table("operation_batch_target_rounds")} t ON t.id=l.target_round_id
          WHERE l.run_id=%s AND l.relation=ANY(%s)""",
            (run_id, list(OWNED)),
        )
        identity = cur.fetchone()
        if not identity:
            return None
        cur.execute(
            f"SELECT batch_id,is_paused FROM {table('operation_batch_controls')} WHERE batch_id=%s FOR SHARE NOWAIT",
            (identity["batch_id"],),
        )
        controls = cur.fetchone()
        target = require_row(
            cur,
            f"SELECT * FROM {table('operation_batch_target_rounds')} WHERE id=%s FOR UPDATE NOWAIT",
            (identity["id"],),
        )
        cur.execute(f"SELECT control_action FROM {table('operation_batch_rounds')} WHERE id=%s", (target["round_id"],))
        action = cur.fetchone()["control_action"]
        if action == "request_stop" or (action == "cancel_not_started" and target["chain_started_at"] is None):
            raise BulkError("bulk_claim_cancelled", "该轮次已请求取消，不能开始新的执行")
        if controls["is_paused"] and target["chain_started_at"] is None:
            from core.storage.operations.permits import ClaimUnavailable

            raise ClaimUnavailable("batch_paused")
        if target["chain_state"] == "closed":
            raise BulkError("bulk_chain_closed", "该账号链已经结束")
        if _earlier_chain_open(cur, target):
            raise BulkError("earlier_round_pending", "账号仍在执行更早的请求轮次")
        # 只有真正Run认领成功后record_managed_change才写chain_started_at。
        return target


def _earlier_chain_open(cur, target: dict) -> bool:
    cur.execute(
        f"""SELECT 1 FROM {table("operation_batch_rounds")} earlier
      JOIN {table("operation_batch_rounds")} current ON current.id=%s
      JOIN {table("operation_selection_targets")} member ON member.selection_id=earlier.member_selection_id
      LEFT JOIN {table("operation_batch_target_rounds")} tr ON tr.round_id=earlier.id
        AND tr.canonical_target_id=COALESCE(member.canonical_target_id,member.id)
      WHERE earlier.batch_id=current.batch_id AND earlier.round_no<current.round_no
        AND COALESCE(member.canonical_target_id,member.id)=%s
        AND ((tr.id IS NULL AND earlier.unmaterialized_bucket<>'cancelled') OR (tr.id IS NOT NULL AND tr.chain_state<>'closed'))
      LIMIT 1""",
        (target["round_id"], target["canonical_target_id"]),
    )
    return bool(cur.fetchone())
