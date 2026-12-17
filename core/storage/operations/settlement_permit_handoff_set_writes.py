"""最多八项精确移交归还的映射集合语句。"""
from sqlalchemy import and_, cast, exists, func, literal, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_runtime_entities import OperationResource as Resource
from core.storage.orm.settlement_entities import SettlementCleanup as Cleanup, SettlementHandoff as Handoff
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt

_IDENTITY = ('domain_id', 'run_id', 'run_uuid', 'task_id', 'execution_id', 'permit_id', 'ticket_id')


def _source(values):
    return entities.recordset(values,
        text='request_id domain_id run_uuid execution_id permit_id ticket_id reason handoff_uuid',
        bigint='run_id task_id receipt_id', json_fields='ticket owner')


def _permit_locks(values):
    source = _source(values)
    return select(source.c.request_id, Permit.permit_id, Permit.execution_id, Permit.run_id,
        Permit.execution_key, Permit.task_type, Permit.metadata_payload.label('metadata'), Permit.released_at,
    ).select_from(source.join(Permit, and_(Permit.permit_id == source.c.permit_id,
        Permit.execution_id == source.c.execution_id))).order_by(
        Permit.permit_id, Permit.execution_id).with_for_update(of=Permit, skip_locked=True)


def _receipt_rows(values):
    source = _source(values)
    return select(source.c.request_id, *entities.columns(Receipt)).select_from(source.join(Receipt, and_(
        *(getattr(Receipt, key) == getattr(source.c, key) for key in _IDENTITY),
        Receipt.transition_kind == 'terminal',
    ))).order_by(Receipt.id)


def _handoffs(values):
    source = _source(values)
    receipts = source.join(Receipt, and_(Receipt.id == source.c.receipt_id,
        *(getattr(Receipt, key) == getattr(source.c, key) for key in _IDENTITY),
        Receipt.transition_kind == 'terminal'))
    return insert(Handoff).from_select(
        ['receipt_id', 'domain_id', 'run_uuid', 'execution_id', 'permit_id', 'ticket_id', 'owner',
         'callback_exited', 'actors_stopped', 'handoff_uuid'],
        select(Receipt.id, Receipt.domain_id, Receipt.run_uuid, Receipt.execution_id,
            Receipt.permit_id, Receipt.ticket_id, source.c.owner, literal(True), literal(True),
            source.c.handoff_uuid).select_from(receipts).order_by(Receipt.id),
    ).on_conflict_do_nothing(index_elements=[Handoff.receipt_id]).returning(*entities.columns(Handoff))


def _release_guards(values):
    source = _source(values)
    receipts = select(source.c.request_id, source.c.reason, source.c.ticket,
        *entities.columns(Receipt)).select_from(source.join(Receipt, and_(Receipt.id == source.c.receipt_id,
            *(getattr(Receipt, key) == getattr(source.c, key) for key in _IDENTITY),
            Receipt.transition_kind == 'terminal'))).cte('release_set_receipts')
    cleanup_pending = exists(select(Cleanup.id).where(Cleanup.receipt_id == receipts.c.id,
        Cleanup.blocks_permit, Cleanup.state.not_in(('done', 'superseded'))).correlate(receipts))
    confirmed = or_(Resource.state == 'released', and_(Resource.resource_type == 'sms_activation',
        Resource.provider == 'grizzly', Resource.state == 'completed', Resource.released_at.is_not(None)))
    resource_pending = exists(select(Resource.id).where(Resource.run_id == receipts.c.run_id,
        ~confirmed).correlate(receipts))
    guard = select(receipts.c.request_id.label('_request_id'), receipts.c.reason.label('_reason'),
        receipts.c.ticket.label('_expected_ticket'),
        *[getattr(receipts.c, field.key).label('_receipt_' + field.key)
          for field in entities.columns(Receipt)],
        *[field.label('_handoff_' + field.key) for field in entities.columns(Handoff)],
        Permit.metadata_payload.label('_guard_metadata'), Permit.run_id.label('_guard_run_id'),
        Permit.execution_key.label('_guard_execution_key'), Permit.task_type.label('_guard_task_type'),
        Permit.released_at.label('_guard_released_at'),
        cleanup_pending.label('_cleanup_pending'), resource_pending.label('_resource_pending'),
    ).select_from(receipts.join(Permit, and_(Permit.permit_id == receipts.c.permit_id,
        Permit.execution_id == receipts.c.execution_id)).outerjoin(Handoff,
            Handoff.receipt_id == receipts.c.id)).cte('release_set_guard')
    valid_handoff = and_(guard.c._handoff_receipt_id == guard.c._receipt_id,
        *(getattr(guard.c, '_handoff_' + key) == getattr(guard.c, '_receipt_' + key)
          for key in ('domain_id', 'run_uuid', 'execution_id', 'permit_id', 'ticket_id')),
        guard.c._handoff_callback_exited.is_(True), guard.c._handoff_actors_stopped.is_(True))
    released = update(Permit).where(Permit.permit_id == guard.c._receipt_permit_id,
        Permit.execution_id == guard.c._receipt_execution_id, Permit.run_id == guard.c._receipt_run_id,
        Permit.execution_key == 'operation_run:' + cast(guard.c._receipt_run_id, Permit.execution_key.type),
        Permit.task_type == 'plan_check', Permit.released_at.is_(None),
        Permit.metadata_payload['settlement_ticket'] == guard.c._expected_ticket,
        valid_handoff, ~guard.c._cleanup_pending, ~guard.c._resource_pending,
    ).values(released_at=func.now(), release_reason=guard.c._reason, state='released').returning(
        *entities.columns(Permit)).cte('released_set_permits')
    return select(*guard.c, *[field.label('_released_' + field.key) for field in released.c]).select_from(
        guard.outerjoin(released, and_(released.c.permit_id == guard.c._receipt_permit_id,
            released.c.execution_id == guard.c._receipt_execution_id)))


def _final_facts(values):
    """集合副作用结束后，覆盖全部已锁成员；不能只读本次 UPDATE 的子集。"""
    source = _source(values)
    cleanup_pending = exists(select(Cleanup.id).where(Cleanup.receipt_id == Receipt.id,
        Cleanup.blocks_permit, Cleanup.state.not_in(('done', 'superseded'))).correlate(Receipt))
    confirmed = or_(Resource.state == 'released', and_(Resource.resource_type == 'sms_activation',
        Resource.provider == 'grizzly', Resource.state == 'completed', Resource.released_at.is_not(None)))
    resource_pending = exists(select(Resource.id).where(Resource.run_id == Receipt.run_id,
        ~confirmed).correlate(Receipt))
    return select(source.c.request_id,
        *[field.label('_permit_' + field.key) for field in entities.columns(Permit)],
        *[field.label('_receipt_' + field.key) for field in entities.columns(Receipt)],
        *[field.label('_handoff_' + field.key) for field in entities.columns(Handoff)],
        cleanup_pending.label('_cleanup_pending'), resource_pending.label('_resource_pending'),
    ).select_from(source.join(Permit, and_(Permit.permit_id == source.c.permit_id,
        Permit.execution_id == source.c.execution_id)).outerjoin(Receipt, and_(Receipt.id == source.c.receipt_id,
            *(getattr(Receipt, key) == getattr(source.c, key) for key in _IDENTITY)))
        .outerjoin(Handoff, Handoff.receipt_id == Receipt.id)).order_by(Permit.permit_id)
