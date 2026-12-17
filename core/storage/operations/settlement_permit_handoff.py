"""在原许可锁内持久移交，再以新快照证明清理完成并精确归还。"""
from collections.abc import Mapping
import json
from uuid import uuid4

from psycopg.rows import dict_row
from sqlalchemy import and_, exists, func, literal, or_, select, true, update
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_runtime_entities import OperationResource as Resource
from core.storage.orm.settlement_entities import SettlementCleanup as Cleanup, SettlementHandoff as Handoff
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt

from . import common
from .domain import SettlementDomain
from .settlement_identity import _digest, _protocol, _thaw, _verify_domain_identity

_IDENTITY = ('domain_id', 'run_id', 'run_uuid', 'task_id', 'execution_id', 'permit_id', 'ticket_id')
_HANDOFF = ('domain_id', 'run_uuid', 'execution_id', 'permit_id', 'ticket_id')


def _same_json(left, right):
    options = dict(sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)
    return json.dumps(_thaw(left), **options) == json.dumps(_thaw(right), **options)


def _receipt_statement(ticket):
    return select(*entities.columns(Receipt)).where(
        *(getattr(Receipt, key) == ticket[key] for key in _IDENTITY), Receipt.transition_kind == 'terminal')


def _handoff_statement(ticket):
    receipt = _receipt_statement(ticket).cte('release_receipt')
    return insert(Handoff).from_select(
        ['receipt_id', 'domain_id', 'run_uuid', 'execution_id', 'permit_id', 'ticket_id', 'owner',
         'callback_exited', 'actors_stopped', 'handoff_uuid'],
        select(receipt.c.id, receipt.c.domain_id, receipt.c.run_uuid, receipt.c.execution_id,
            receipt.c.permit_id, receipt.c.ticket_id, literal(ticket['owner'], Handoff.owner.type),
            literal(True), literal(True), literal(uuid4().hex)),
    ).on_conflict_do_nothing(index_elements=[Handoff.receipt_id]).returning(*entities.columns(Handoff))


def _release_statement(ticket, reason):
    receipt = _receipt_statement(ticket).cte('release_receipt')
    cleanup_pending = exists(select(Cleanup.id).where(
        Cleanup.receipt_id == receipt.c.id, Cleanup.blocks_permit,
        Cleanup.state.not_in(('done', 'superseded')),
    ).correlate(receipt))
    confirmed = or_(Resource.state == 'released', and_(Resource.resource_type == 'sms_activation',
        Resource.provider == 'grizzly', Resource.state == 'completed', Resource.released_at.is_not(None)))
    resource_pending = exists(select(Resource.id).where(
        Resource.run_id == receipt.c.run_id, ~confirmed,
    ).correlate(receipt))
    guard = select(
        *[column.label('_receipt_' + column.key) for column in receipt.c],
        *[column.label('_handoff_' + column.key) for column in entities.columns(Handoff)],
        Permit.metadata_payload.label('_guard_metadata'), Permit.run_id.label('_guard_run_id'),
        Permit.execution_key.label('_guard_execution_key'), Permit.task_type.label('_guard_task_type'),
        Permit.released_at.label('_guard_released_at'),
        cleanup_pending.label('_cleanup_pending'), resource_pending.label('_resource_pending'),
    ).select_from(receipt.join(Permit, and_(Permit.permit_id == receipt.c.permit_id,
        Permit.execution_id == receipt.c.execution_id)).outerjoin(Handoff, Handoff.receipt_id == receipt.c.id)).cte('release_guard')
    valid_handoff = and_(
        guard.c._handoff_receipt_id == guard.c._receipt_id,
        *(getattr(guard.c, '_handoff_' + key) == ticket[key] for key in _HANDOFF),
        guard.c._handoff_callback_exited.is_(True), guard.c._handoff_actors_stopped.is_(True))
    released = update(Permit).where(Permit.permit_id == ticket['permit_id'],
        Permit.execution_id == ticket['execution_id'], Permit.run_id == ticket['run_id'],
        Permit.permit_id == guard.c._receipt_permit_id, Permit.execution_id == guard.c._receipt_execution_id,
        Permit.execution_key == f"operation_run:{ticket['run_id']}", Permit.task_type == 'plan_check',
        Permit.released_at.is_(None), Permit.metadata_payload['settlement_ticket'] == ticket,
        valid_handoff, ~guard.c._cleanup_pending, ~guard.c._resource_pending,
    ).values(released_at=func.now(), release_reason=reason, state='released').returning(
        *entities.columns(Permit)).cte('released_permit')
    return select(*guard.c, *[column.label('_released_' + column.key) for column in released.c]).select_from(
        guard.outerjoin(released, true()))


def _ticket_domain(ticket, permit_id, execution_id, schema, target_url):
    if not isinstance(ticket, Mapping):
        raise _protocol().OperationSettlementFenced('handoff release requires an exact ticket')
    ticket = _thaw(ticket)
    text = ('domain_id', 'run_uuid', 'execution_id', 'permit_id', 'ticket_id', 'task_uuid',
            'operation_schema', 'permit_schema', 'execution_key')
    if (type(ticket.get('version')) is not int or ticket['version'] != 1
            or any(not isinstance(ticket.get(key), str) or not ticket[key] for key in text)
            or any(type(ticket.get(key)) is not int or ticket[key] <= 0 for key in ('run_id', 'task_id'))
            or not isinstance(ticket.get('owner'), Mapping)
            or ticket['permit_id'] != permit_id or ticket['execution_id'] != execution_id
            or ticket['permit_schema'] != schema or ticket['execution_key'] != f"operation_run:{ticket['run_id']}"):
        raise _protocol().OperationSettlementFenced('handoff release ticket identity mismatch')
    domain = SettlementDomain(target_url, ticket['operation_schema'], schema, ticket['domain_id'])
    _verify_domain_identity(domain)
    return ticket, domain


def _validate_ticket(row, ticket):
    metadata = row.get('metadata')
    if (not isinstance(metadata, Mapping) or not _same_json(metadata.get('settlement_ticket'), ticket)
            or row.get('permit_id') != ticket['permit_id'] or row.get('execution_id') != ticket['execution_id']
            or row.get('run_id') != ticket['run_id'] or row.get('execution_key') != ticket['execution_key']
            or row.get('task_type') != 'plan_check'):
        raise _protocol().OperationSettlementFenced('handoff release original permit changed')


def _validate_handoff(row, ticket, receipt_id=None):
    if (not row or any(row.get(key) != ticket[key] for key in _HANDOFF)
            or type(row.get('receipt_id')) is not int or row['receipt_id'] <= 0
            or (receipt_id is not None and row['receipt_id'] != receipt_id)
            or row.get('callback_exited') is not True or row.get('actors_stopped') is not True
            or not row.get('handoff_uuid') or not _same_json(row.get('owner'), ticket['owner'])):
        raise RuntimeError('许可归还缺少精确持久移交事实')


def _validate_receipt(row, ticket):
    origin, actual = common._decode(row.get('origin')), common._decode(row.get('actual_result'))
    if (any(row.get(key) != ticket[key] for key in _IDENTITY) or row.get('transition_kind') != 'terminal'
            or row.get('receipt_version') != 1 or row.get('actual_version') != 1 or row.get('request_version') != 1
            or not isinstance(origin, Mapping) or not isinstance(actual, Mapping)
            or actual.get('status') != 'success' or actual.get('task_type') != 'plan_check'
            or _digest(actual) != row.get('actual_digest')
            or any(type(origin.get(key)) is not type(ticket[key]) or origin.get(key) != ticket[key]
                   for key in (*_IDENTITY, 'task_uuid'))
            or not _same_json(origin.get('owner'), ticket['owner'])):
        raise _protocol().OperationSettlementFenced('handoff release receipt identity mismatch')
    from core.operations import permit_handoff
    if not permit_handoff.actors_ready_for_ticket(ticket, receipt=row):
        raise _protocol().OperationSettlementPending('handoff release original receipt is not locally confirmed')


def _release_result(rows, ticket, reason):
    if len(rows) != 1:
        raise RuntimeError('许可归还缺少唯一原回执事实')
    row = rows[0]
    receipt = {key.removeprefix('_receipt_'): value for key, value in row.items() if key.startswith('_receipt_')}
    handoff = {key.removeprefix('_handoff_'): value for key, value in row.items() if key.startswith('_handoff_')}
    _validate_receipt(receipt, ticket)
    _validate_handoff(handoff, ticket, receipt['id'])
    _validate_ticket(dict(permit_id=ticket['permit_id'], execution_id=ticket['execution_id'],
        run_id=row['_guard_run_id'], execution_key=row['_guard_execution_key'],
        task_type=row['_guard_task_type'], metadata=row['_guard_metadata']), ticket)
    if row['_guard_released_at'] is not None:
        raise RuntimeError('持久移交期间原许可被意外归还')
    blocked = row['_cleanup_pending'] or row['_resource_pending']
    released = {key.removeprefix('_released_'): value for key, value in row.items() if key.startswith('_released_')}
    if blocked:
        if released.get('permit_id') is not None:
            raise RuntimeError('清理仍阻塞时许可被错误归还')
        return False
    _validate_ticket(released, ticket)
    if (released.get('released_at') is None or released.get('state') != 'released'
            or released.get('release_reason') != reason):
        raise RuntimeError('许可归还缺少精确写入事实')
    return True


def _release_handoff(permit_id, execution_id, *, ticket, reason, schema, database_url, deadline):
    from core.operations import permit_handoff
    from core.operations.concurrency import local_renewal_pending
    from core.storage.database_identity import resolve_database
    from . import permits

    target_url = resolve_database(database_url) if database_url is not None else permits.postgres.database_url()
    target_schema = schema or permits.postgres.schema_name()
    ticket, domain = _ticket_domain(ticket, permit_id, execution_id, target_schema, target_url)
    options = {'deadline': deadline} if deadline is not None else {}
    result = False
    with common.settlement_scope(domain, deadline=deadline):
        with permits.postgres.connect(target_url, row_factory=dict_row, **options) as conn:
            rows = entities.rows(conn, select(Permit.permit_id, Permit.execution_id, Permit.run_id,
                Permit.execution_key, Permit.task_type, Permit.metadata_payload.label('metadata'),
                Permit.released_at).where(Permit.permit_id == permit_id, Permit.execution_id == execution_id)
                .with_for_update(), permit_schema=target_schema)
            if len(rows) != 1:
                raise _protocol().OperationSettlementFenced('handoff release original permit missing')
            row = rows[0]
            _validate_ticket(row, ticket)
            if local_renewal_pending(permit_id, execution_id, schema=target_schema, database_url=target_url):
                if row['released_at'] is not None:
                    raise _protocol().OperationSettlementPending('released permit renewal exit is unproved')
                return False
            if row['released_at'] is not None:
                result = True
            elif permit_handoff.actors_ready_for_ticket(ticket):
                handoffs = entities.rows(conn, _handoff_statement(ticket))
                if len(handoffs) > 1:
                    raise RuntimeError('许可归还出现多个持久移交事实')
                if handoffs:
                    _validate_handoff(handoffs[0], ticket)
                # 必须独立发出新SQL，才能看见移交触发器新增的资源和清理义务。
                result = _release_result(entities.rows(conn, _release_statement(ticket, reason),
                                                     permit_schema=target_schema), ticket, reason)
    return result
