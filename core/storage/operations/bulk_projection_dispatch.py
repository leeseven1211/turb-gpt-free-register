# -*- coding: utf-8 -*-
"""持久outbox增量投影；不扫描或改写注册批次。"""

from __future__ import annotations

from sqlalchemy import select, update, func
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationTargetRound as Target,
    OperationProjectionOutbox as Outbox,
)

import logging
from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import (
    BulkError,
    connect,
)
logger = logging.getLogger(__name__)


def project_pending(*, limit: int = 64) -> int:
    from core.storage.operations.bulk_projection import project_batch

    bulk_schema.init()
    remaining_limit = max(1, int(limit))
    processed = 0
    while processed < remaining_limit:
        with connect() as conn, conn.cursor() as cur:
            orm_result = orm.execute(
                cur,
                select(Target.batch_id)
                .select_from(Outbox)
                .join(Target, Target.id == Outbox.target_round_id)
                .where(
                    Outbox.consumer_kind == "bulk_target",
                    Outbox.processed_at.is_(None),
                    Outbox.available_at <= func.now(),
                )
                .group_by(Target.batch_id)
                .order_by(func.min(Outbox.id), Target.batch_id)
                .limit(20),
            )
            batches = [x["batch_id"] for x in orm_result.fetchall()]
        if not batches:
            break
        round_processed = 0
        for batch_id in batches:
            try:
                chunk = project_batch(batch_id, limit=max(1, min(64, remaining_limit - processed)))
                processed += chunk
                round_processed += chunk
            except Exception as exc:
                from psycopg import OperationalError, ProgrammingError

                if isinstance(exc, OperationalError):
                    # 数据库整体不可用时不伪装成单批数据错误。
                    raise
                code = (
                    exc.code
                    if isinstance(exc, BulkError)
                    else (
                        "projection_query_failed"
                        if isinstance(exc, ProgrammingError)
                        else "projection_adapter_failed"
                    )
                )
                logger.exception("批次结果投影失败，其他批次继续：batch_id=%s code=%s", batch_id, code)
                with connect() as conn, conn.cursor() as cur:
                    orm_result = orm.execute(
                        cur,
                        update(Outbox)
                        .values(
                            attempts=Outbox.attempts + 1,
                            error_code=code,
                            available_at=func.now()
                            + func.make_interval(
                                0,
                                0,
                                0,
                                0,
                                0,
                                0,
                                func.least(300, 5 * func.power(2, func.least(Outbox.attempts, 6))),
                            ),
                        )
                        .where(
                            Outbox.target_round_id == Target.id,
                            Target.batch_id == batch_id,
                            Outbox.consumer_kind == "bulk_target",
                            Outbox.processed_at.is_(None),
                            Outbox.available_at <= func.now(),
                        ),
                    )
            if processed >= remaining_limit:
                break
        if round_processed == 0:
            break
    return processed
