"""固定目标的准备窗口和更早轮次阻塞读取表达式。"""

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import aliased

from core.storage.orm.array_predicates import array_member
from core.storage.orm.operation_bulk_models import (
    OperationBatchControl as Control,
    OperationBatchRound as Round,
    OperationSelectionTarget as Member,
    OperationTargetRound as Target,
)
from core.storage.orm.operation_entities import OperationRun as Run
from core.storage.orm.runtime_access import columns


def prepared_targets(batch_id, limit):
    root = aliased(Member)
    return (
        select(
            *columns(Target),
            Target.id.label("target_round_id"),
            Member.target_id,
            Member.target_id.label("account_id"),
            Member.display_snapshot,
            Member.baseline,
            Member.source_run_id_snapshot,
            Run.task_id.label("source_task_id"),
            root.ordinal.label("root_ordinal"),
        )
        .join(Round, Round.id == Target.round_id)
        .join(Control, Control.batch_id == Target.batch_id)
        .join(Member, Member.id == Target.member_target_id)
        .join(root, root.id == Target.canonical_target_id)
        .outerjoin(Run, Run.id == Member.source_run_id_snapshot)
        .where(
            Target.batch_id == batch_id,
            Target.admission_state.in_(["pending_submit", "waiting_account"]),
            Target.chain_state == "not_started",
            Target.next_prepare_at <= func.now(),
            Round.control_action == "none",
            ~Control.is_paused,
        )
        .order_by(Target.next_prepare_at, Target.id)
        .limit(max(1, min(1000, limit)))
    )


def blocked_targets(identities):
    own, earlier, old = aliased(Round), aliased(Round), aliased(Target)
    return (
        select(Target.id)
        .distinct()
        .join(own, own.id == Target.round_id)
        .join(earlier, and_(earlier.batch_id == Target.batch_id, earlier.round_no < own.round_no))
        .join(
            Member,
            and_(
                Member.selection_id == earlier.member_selection_id,
                func.coalesce(Member.canonical_target_id, Member.id) == Target.canonical_target_id,
            ),
        )
        .outerjoin(
            old, and_(old.round_id == earlier.id, old.canonical_target_id == Target.canonical_target_id)
        )
        .where(
            array_member(Target.id, identities),
            or_(
                and_(old.id.is_(None), earlier.unmaterialized_bucket != "cancelled"),
                and_(old.id.is_not(None), old.chain_state != "closed"),
            ),
        )
    )


def earlier_chain(target):
    current = aliased(Round)
    return (
        select(Round.id)
        .join(current, current.id == target["round_id"])
        .join(Member, Member.selection_id == Round.member_selection_id)
        .outerjoin(
            Target,
            and_(
                Target.round_id == Round.id,
                Target.canonical_target_id == func.coalesce(Member.canonical_target_id, Member.id),
            ),
        )
        .where(
            Round.batch_id == current.batch_id,
            Round.round_no < current.round_no,
            func.coalesce(Member.canonical_target_id, Member.id) == target["canonical_target_id"],
            or_(
                and_(Target.id.is_(None), Round.unmaterialized_bucket != "cancelled"),
                and_(Target.id.is_not(None), Target.chain_state != "closed"),
            ),
        )
        .limit(1)
    )
