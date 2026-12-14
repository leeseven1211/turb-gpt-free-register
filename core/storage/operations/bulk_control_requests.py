# -*- coding: utf-8 -*-
"""控制请求、后台结算和可恢复租约。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select, update, insert, func, case, or_, BigInteger, literal
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationBatchControl as Control,
    OperationBatchRound as Round,
    OperationBatchControlCommand as ControlCommand,
)

from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import (
    BulkError,
    connect,
    table,
    digest,
    request_guard,
    receipt,
    validate_key,
    require_row,
)
from core.storage.operations.bulk_work_leases import (
    claim_work as claim_work,
    expire_selections as expire_selections,
    renew_work as renew_work,
)


def request_control(
    batch_id: int,
    *,
    request_key: str,
    action: str,
    expected_control_revision: int,
    round_id: int | None = None,
) -> dict:
    bulk_schema.init()
    validate_key(request_key)
    if action not in ("cancel_not_started", "request_stop", "pause", "resume"):
        raise BulkError("invalid_control_action", "不支持的批次控制动作", 422)
    if action in ("pause", "resume") and round_id is not None:
        raise BulkError("invalid_control_scope", "暂停和继续仅支持整个批次", 422)
    hashed = digest(
        {"action": action, "expected_control_revision": expected_control_revision, "round_id": round_id}
    )
    with connect() as conn, conn.cursor() as cur:
        request_guard(cur, f"control:{batch_id}", request_key)
        orm_result = orm.execute(
            cur,
            orm.all_columns(ControlCommand).where(
                ControlCommand.batch_id == batch_id, ControlCommand.request_key == request_key
            ),
        )
        previous = receipt(orm_result.fetchone(), hashed)
        if previous:
            return previous
        controls = require_row(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Control))
            .where(_mapped.Control.batch_id == batch_id)
            .with_for_update(),
        )
        if controls["control_revision"] != expected_control_revision:
            raise BulkError(
                "control_revision_changed",
                "批次控制状态已变化，请刷新",
                detail={"control_revision": controls["control_revision"]},
            )
        if action in ("pause", "resume") and controls["state"] != "active":
            raise BulkError("batch_not_active", "仅执行中的批次可以暂停或继续，请刷新批次状态")
        if round_id:
            orm.required(cur, select(Round.id).where(Round.id == round_id, Round.batch_id == batch_id))
        revision = controls["control_revision"] + 1
        orm_result = orm.execute(
            cur,
            insert(ControlCommand)
            .values(
                batch_id=batch_id,
                request_key=request_key,
                request_hash=hashed,
                action=action,
                scope_kind="round" if round_id else "batch",
                scope_round_id=round_id,
                through_round_no=controls["next_round_no"] - 1,
                expected_control_revision=expected_control_revision,
                result_control_revision=revision,
                state="accepted",
            )
            .returning(*orm.columns(ControlCommand)),
        )
        command = dict(orm_result.fetchone(), reused=False)
        if action in ("pause", "resume"):
            # 暂停与派发共用 controls 行锁；返回后不能再开始新的账号链。
            orm_result = orm.execute(
                cur,
                update(Control)
                .values(is_paused=action == "pause", control_revision=revision, updated_at=func.now())
                .where(Control.batch_id == batch_id),
            )
            orm_result = orm.execute(
                cur,
                update(ControlCommand)
                .values(state="completed", completed_at=func.now(), owner_id=None, lease_until=None)
                .where(ControlCommand.id == command["id"])
                .returning(*orm.columns(ControlCommand)),
            )
            return dict(orm_result.fetchone(), reused=False)
        orm_result = orm.execute(
            cur,
            update(Round)
            .values(
                control_action=case(
                    (Round.control_action == "request_stop", Round.control_action), else_=action
                ),
                control_command_id=command["id"],
                control_revision=Round.control_revision + 1,
            )
            .where(
                Round.batch_id == batch_id,
                Round.round_no <= command["through_round_no"],
                or_(literal(round_id, BigInteger).is_(None), Round.id == round_id),
                Round.state.in_(["preparing", "active", "settling"]),
            ),
        )
        orm_result = orm.execute(
            cur,
            update(Control)
            .values(
                control_revision=revision,
                state=case(
                    (literal(round_id, BigInteger).is_not(None), Control.state),
                    (literal(action) == "request_stop", "stop_requested"),
                    else_="cancel_requested",
                ),
                is_paused=case((literal(round_id, BigInteger).is_(None), False), else_=Control.is_paused),
                updated_at=func.now(),
            )
            .where(Control.batch_id == batch_id),
        )
        return command
