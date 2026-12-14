"""投影块的固定次数集合持久化；沿用原事务与原生记录集写入。"""

from sqlalchemy import update, func
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationProjectionOutbox as Outbox,
    OperationTargetRound as Target,
)
from core.storage.operations.bulk_common import table, dumps


def _write_projection_changes(cur, target_updates, root_updates, audit_events, target_ids):
    if target_updates:
        cur.execute(
            f"""UPDATE {table("operation_batch_target_rounds")} target SET outcome=x.outcome,result=x.result,
          reason_code=x.reason_code,applied_contribution=x.applied_contribution,
          applied_revision=target.source_revision,projected_at=now()
          FROM jsonb_to_recordset(%s::jsonb) x(id bigint,outcome text,result jsonb,reason_code text,applied_contribution jsonb)
          WHERE target.id=x.id""",
            (dumps(target_updates),),
        )
    if root_updates:
        cur.execute(
            f"""UPDATE {table("operation_selection_targets")} root SET current_contribution=x.current_contribution,
          current_projection_revision=root.current_projection_revision+1
          FROM jsonb_to_recordset(%s::jsonb) x(id bigint,current_contribution jsonb) WHERE root.id=x.id""",
            (dumps(root_updates),),
        )
    if audit_events:
        cur.execute(
            f"""INSERT INTO {table("operation_events")}
          (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
          SELECT event_uuid,task_id,run_id,'bulk_projection',source_id,'INFO','complete','bulk.result_revised',
            '批次历史结果已依据原执行回执修订',detail
          FROM jsonb_to_recordset(%s::jsonb) x(event_uuid text,task_id bigint,run_id bigint,source_id text,detail jsonb)
          ON CONFLICT(source_system,source_id) DO NOTHING""",
            (dumps(audit_events),),
        )
    # 按目标版本确认，较小事件ID晚提交时仍能被下一轮发现。
    orm.execute(
        cur,
        update(Outbox)
        .values(processed_at=func.now())
        .where(
            Outbox.target_round_id == Target.id,
            array_member(Target.id, target_ids),
            Outbox.consumer_kind == "bulk_target",
            Outbox.source_revision <= Target.source_revision,
            Outbox.processed_at.is_(None),
        ),
    )
