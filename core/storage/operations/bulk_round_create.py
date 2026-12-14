"""重跑轮次的受理、冻结和准备收口。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select, update, insert, func
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationSelection as Selection,
    OperationBatchControl as Control,
    OperationBatchRound as Round,
)

from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import (
    BulkError,
    digest,
    receipt,
    request_guard,
    require_row,
    table,
    validate_key,
)


def create_round(
    batch_id: int,
    *,
    request_key: str,
    source: dict,
    selection: dict,
    observed_summary_revision: int | None = None,
) -> dict:
    from core.storage.operations import bulk_batches

    bulk_schema.init()
    validate_key(request_key)
    hashed = digest(
        {"source": source, "selection": selection, "observed_summary_revision": observed_summary_revision}
    )
    with bulk_batches.connect() as conn, conn.cursor() as cur:
        request_guard(cur, f"round:{batch_id}", request_key)
        orm_result = orm.execute(
            cur, orm.all_columns(Round).where(Round.batch_id == batch_id, Round.request_key == request_key)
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
        if source.get("view") == "round":
            orm.required(
                cur, select(Round.id).where(Round.id == source.get("round_id"), Round.batch_id == batch_id)
            )
        if controls["purge_started_at"]:
            raise BulkError("batch_history_expired", "该批次历史已进入清理，不能重跑")
        query = {"source": source, "selection": selection}
        orm_result = orm.execute(
            cur,
            insert(Selection)
            .values(
                selection_kind="retry_members",
                request_key=f"round:{batch_id}:{request_key}",
                request_hash=hashed,
                query_version=1,
                query_spec=orm.payload(query),
                action_key=controls["action_key"],
                action_version=controls["action_version"],
                parameters=orm.payload(controls["parameters"]),
                parameters_hash=digest(controls["parameters"]),
                config_revision=controls["config_revision"],
                config_snapshot=orm.payload(controls["config_snapshot"]),
                status="preparing",
                expires_at=func.now() + func.make_interval(0, 0, 0, 7),
                basis_batch_id=batch_id,
                observed_summary_revision=observed_summary_revision
                if observed_summary_revision is not None
                else source.get("observed_summary_revision"),
            )
            .returning(Selection.id),
        )
        selection_id = orm_result.fetchone()["id"]
        orm_result = orm.execute(
            cur,
            insert(Round)
            .values(
                batch_id=batch_id,
                round_no=controls["next_round_no"],
                request_kind="manual_retry",
                request_key=request_key,
                request_hash=hashed,
                state="preparing",
                member_selection_id=selection_id,
            )
            .returning(*orm.columns(Round)),
        )
        result = dict(orm_result.fetchone(), reused=False)
        orm_result = orm.execute(
            cur,
            update(Control)
            .values(
                next_round_no=Control.next_round_no + 1,
                state="active",
                control_revision=Control.control_revision + 1,
                updated_at=func.now(),
            )
            .where(Control.batch_id == batch_id),
        )
        return result
