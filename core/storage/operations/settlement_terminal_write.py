"""受管正常终态复用已锁事实，并用依赖写入证明完整终态。"""
from collections.abc import Mapping
from uuid import uuid4

from sqlalchemy import BigInteger, Text, cast, delete, exists, extract, func, insert, literal, select, update
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationEvent as Event, OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease, OperationResource as Resource
from . import common, projection
from .terminal_errors import legacy_terminal_error_fields, read_legacy_stage_context


def _eligible(intent, payload, origin, run, managed):
    data, task_data = common._decode(run.get('data')), common._decode(run.get('_task_data'))
    return bool(
        managed and intent.kind == 'terminal' and payload.get('status') == 'success'
        and 'diagnostic' not in payload and not payload.get('force_terminate') and not payload.get('error')
        and run.get('source_system') == 'native_operations' and run.get('task_type') == 'plan_check'
        and run.get('resource_family') == 'openai_interactive'
        and run.get('status') in {'running', 'cancelling', 'settling'}
        and run.get('last_run_id') == run.get('id') and not run.get('parent_task_id')
        and run.get('_task_uuid') and run['_task_uuid'] == origin.get('task_uuid')
        and isinstance(data, Mapping) and isinstance(task_data, Mapping)
        and isinstance(common._decode(run.get('progress_steps')), Mapping)
        and not {'remote_intent', 'remote_receipt'}.intersection(data)
        and not {'source_job_id', 'registration_run_id'}.intersection(task_data)
        and run.get('_lease_count') == 1
        and run.get('_lease_account_id') == run.get('account_id')
        and run.get('_lease_resource_family') == run.get('resource_family')
        and origin.get('lease_requirement') == 'final' and origin.get('lease_token')
    )


def _statement(run, origin, summary, failure, fields, event_uuid, message):
    category, code, error_message = fields
    valid_lease = exists(select(Lease.run_id).where(
        Lease.run_id == int(run['id']), Lease.lease_token == str(origin['lease_token']), Lease.expires_at > func.now()))
    finished = update(Run).where(
        Run.id == int(run['id']), Run.run_uuid == str(origin['run_uuid']),
        Run.execution_id == str(origin['execution_id']), Run.status.in_(['running', 'cancelling', 'settling']),
        valid_lease,
    ).values(status='success', completed_at=func.now(), heartbeat_at=func.now(), progress_stage='complete',
        duration_ms=func.greatest(0, cast(extract('epoch', func.now() - func.coalesce(
            Run.started_at, Run.created_at)) * 1000, BigInteger)),
        error_category=category, error_code=code, error_message=error_message,
        result_summary=entities.payload(summary), data=Run.data.op('||')(entities.payload(failure)),
    ).returning(*entities.columns(Run)).cte('terminal_run')
    task = update(Task).where(Task.id == finished.c.task_id, Task.last_run_id == finished.c.id).values(
        status='success', target_status='completed', current_stage='complete', updated_at=func.now(),
        completed_at=func.now(), error_category=category, error_code=code, error_message=error_message,
        next_actions=entities.payload([]), data=Task.data.op('||')(entities.payload(failure)),
    ).returning(Task.id.label('task_id'), Task.task_uuid, Task.last_run_id).cte('terminal_task')
    event = insert(Event).from_select(
        ['event_uuid', 'task_id', 'run_id', 'source_system', 'source_id', 'level', 'stage',
         'event_type', 'error_category', 'error_code', 'message', 'detail'],
        select(literal(event_uuid), finished.c.task_id, finished.c.id, finished.c.source_system,
            literal(event_uuid), literal('INFO'), literal('complete'), literal('run.success'),
            literal(category, Text), literal(code, Text), literal(common._text(message, 1400)),
            literal(entities.payload({'status': 'success'}), Event.detail.type),
        ).select_from(finished.join(task, task.c.task_id == finished.c.task_id)),
    ).returning(Event.id.label('event_id'), Event.run_id, Event.task_id, Event.event_uuid).cte('terminal_event')
    resources = update(Resource).where(Resource.run_id == event.c.run_id, Resource.state == 'acquired').values(
        state='reconciliation_required',
        detail=Resource.detail.op('||')(entities.payload({'terminal_run_status': 'success'})),
    ).returning(Resource.id).cte('terminal_resources')
    changed_resources = select(func.count()).select_from(resources).scalar_subquery()
    # 依赖聚合允许零个资源，但必须先执行资源写入，再删除精确 final lease。
    lease = delete(Lease).where(Lease.run_id == event.c.run_id,
        Lease.lease_token == str(origin['lease_token']), Lease.expires_at > func.now(),
        Lease.account_id == int(run['account_id']), Lease.resource_family == str(run['resource_family']),
        changed_resources >= 0,
    ).returning(Lease.run_id.label('lease_run_id'), Lease.lease_token, Lease.account_id,
                Lease.resource_family).cte('terminal_lease')
    return select(*finished.c, event.c.event_id.label('_terminal_event_id'),
        event.c.run_id.label('_event_run_id'), event.c.task_id.label('_event_task_id'),
        event.c.event_uuid.label('_event_uuid'), task.c.task_uuid.label('_task_uuid'),
        task.c.last_run_id.label('_task_last_run_id'), lease.c.lease_token.label('_lease_token'),
        lease.c.account_id.label('_lease_account_id'), lease.c.resource_family.label('_lease_family'),
    ).select_from(
        finished.join(task, task.c.task_id == finished.c.task_id)
        .join(event, event.c.run_id == finished.c.id).join(lease, lease.c.lease_run_id == finished.c.id),
    )


def _finish_locked(cur, *, intent, payload, origin, run, managed):
    """仅首次窄形态可进入；写入后的缺失事实必须回滚，不能降级重写。"""
    if not _eligible(intent, payload, origin, run, managed):
        return None
    summary = dict(payload.get('result_summary') or {})
    summary.update(task_type=str(run['task_type']), task_id=int(run['task_id']), run_id=int(run['id']))
    context = read_legacy_stage_context(cur, run, summary)
    fields, failure = legacy_terminal_error_fields(None, str(run['task_type']), 'success', summary, context)
    summary.update(failure)
    event_uuid = uuid4().hex
    message = payload.get('message') or fields[2] or 'Codex 凭证已确认并保存'
    found = entities.first(cur.connection, _statement(run, origin, summary, failure, fields, event_uuid, message))
    expected = {
        'id': int(run['id']), 'run_uuid': str(origin['run_uuid']), 'execution_id': str(origin['execution_id']),
        'task_id': int(run['task_id']), 'status': 'success', '_event_run_id': int(run['id']),
        '_event_task_id': int(run['task_id']), '_event_uuid': event_uuid, '_task_uuid': run['_task_uuid'],
        '_task_last_run_id': int(run['id']), '_lease_token': str(origin['lease_token']),
        '_lease_account_id': int(run['account_id']), '_lease_family': str(run['resource_family']),
    }
    if found is None or any(found.get(key) != value for key, value in expected.items()):
        raise RuntimeError('受管终态的依赖写入缺少执行、任务、事件或精确租约事实')
    event_id = int(found.pop('_terminal_event_id'))
    for key in expected:
        if key.startswith('_'):
            found.pop(key)
    if found.get('batch_id'):
        projection._refresh_batches(cur, [int(found['batch_id'])])
    result = common._row(found) or {}
    result.update(task_type=str(run['task_type']), parent_task_id=None,
                  terminal_event_id=event_id, terminal_event_uuid=event_uuid)
    return result
