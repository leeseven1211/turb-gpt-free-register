"""正常受管终态的回执与清理集合写；只消费原事务已锁定的事实。"""
import hashlib
import json
from uuid import uuid4

from sqlalchemy import Boolean, case, cast, func, select
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm import runtime_access as entities
from core.storage.orm.settlement_entities import SettlementCleanup as Cleanup, SettlementReceipt as Receipt

from . import common
from .settlement_identity import _digest, _json, _RECEIPT_VERSION
from .settlement_receipt_resources import _confirmed_resource_jobs
from .settlement_resource_cleanup import _resource_release_confirmed


_ACTUAL_FIELDS = frozenset({
    'id', 'run_uuid', 'task_id', 'run_no', 'status', 'execution_id', 'progress_stage',
    'next_attempt_at', 'started_at', 'completed_at', 'error_category', 'error_code',
    'error_message', 'result_summary', 'terminal_event_id', 'terminal_event_uuid',
    'transition_event_id', 'transition_event_uuid', 'source_system', 'task_type',
    'parent_task_id', 'duration_ms',
})
_ORIGIN_FIELDS = (
    'domain_id', 'operation_schema', 'permit_schema', 'run_id', 'run_uuid', 'task_id', 'task_uuid',
    'execution_id', 'permit_id', 'ticket_id', 'execution_key', 'scope_id', 'scope_kind',
    'lease_requirement', 'runtime_instance', 'runtime_generation',
)
_JOB_FIELDS = (
    'id', 'receipt_id', 'domain_id', 'run_id', 'run_uuid', 'execution_id', 'permit_id',
    'action_kind', 'resource_identity', 'payload', 'blocks_permit', 'disposition',
    'state', 'attempts', 'claim_token', 'claim_until', 'last_error_code', 'completed_at',
)


def _receipt_values(value, domain):
    intent, origin, run = value['intent'], value['origin'], value['run']
    if intent.kind != 'terminal' or run['status'] != 'success':
        raise ValueError('集合回执只接受普通受管成功终态')
    actual = common._scrub({key: item for key, item in run.items()
                            if key not in {'diagnostic', 'diagnostic_revision'}})
    actual = {key: item for key, item in actual.items() if key in _ACTUAL_FIELDS}
    if run.get('diagnostic') is not None:
        actual['diagnostic'] = run['diagnostic']
        actual['diagnostic_revision'] = run['diagnostic_revision']
    event_id = run.get('terminal_event_id') or run.get('transition_event_id')
    event_uuid = run.get('terminal_event_uuid') or run.get('transition_event_uuid')
    if not event_uuid or not event_id or not origin.get('lease_token'):
        raise ValueError('集合回执缺少原事件或精确租约')
    safe_origin = {key: origin[key] for key in _ORIGIN_FIELDS if key in origin}
    metadata = common._decode(value['original_permit'].get('metadata'))
    safe_origin['owner'] = metadata['settlement_ticket']['owner']
    return dict(receipt_uuid=uuid4().hex, domain_id=domain.domain_id,
        run_id=int(origin['run_id']), run_uuid=str(origin['run_uuid']), task_id=int(run['task_id']),
        execution_id=str(origin['execution_id']), permit_id=str(origin['permit_id']),
        ticket_id=str(origin['ticket_id']), transition_id=str(intent.transition_id), transition_kind='terminal',
        transition_subtype=str(intent.payload.get('subtype') or ''), request_digest=intent.request_digest,
        request_version=int(intent.version), actual_result=json.loads(_json(actual)), actual_digest=_digest(actual),
        actual_version=1, transition_event_id=event_id, transition_event_uuid=str(event_uuid),
        origin=json.loads(_json(safe_origin)), lease_fingerprint=hashlib.sha256(str(origin['lease_token']).encode()).hexdigest(),
        lease_disposition='deleted_exact_token',
        task_projection_applied=int(value['current_task_run_id'] or 0) == int(origin['run_id']))


def _obligation_values(value, receipt):
    from .settlement_receipts import _explicit_releases, _proxy_release_covered

    origin, run, explicit = value['origin'], value['run'], value['obligations']
    resources = value['resources']
    if (len({row['id'] for row in resources}) != len(resources)
            or any(row.get('run_id') != origin['run_id'] for row in resources)):
        raise RuntimeError('受管终态集合资源事实归属不完整')
    builtins = []
    log_file = run.get('log_file')
    if log_file:
        payload = value['intent'].payload
        builtins.append(('run_log', receipt['transition_event_uuid'], {
            'log_file': str(log_file), 'task_id': int(run['task_id']), 'run_id': int(origin['run_id']),
            'event_id': receipt['transition_event_id'], 'event_uuid': receipt['transition_event_uuid'],
            'level': 'INFO' if run.get('status') in {'success', 'queued'} else 'WARNING',
            'stage': run.get('progress_stage') or 'complete', 'event_type': f"run.{run['status']}",
            'message': common._text(payload.get('message') or payload.get('reason') or run.get('error_message')
                                    or f"执行结束：{run['status']}", 1400),
        }, False))
    builtins.append(('dependency_ready', str(origin['run_uuid']), {
        'origin_run_id': int(origin['run_id']), 'origin_run_uuid': str(origin['run_uuid']),
        'origin_execution_id': str(origin['execution_id']), 'origin_task_id': int(run['task_id']),
        'child_source_system': str(run.get('source_system') or 'native_operations'),
        'child_source_id': str(run['task_id']), 'child_status': str(run['status']),
        'child_result': receipt['actual_result'].get('result_summary') or {},
    }, False))
    releases = _explicit_releases(explicit)
    for resource in resources:
        if _resource_release_confirmed(resource):
            continue
        detail = common._decode(resource.get('detail')) or {}
        payload = dict(resource_id=int(resource['id']), resource_uuid=str(resource['resource_uuid']),
                       external_id=str(resource.get('external_id') or ''))
        if detail.get('execution_id'):
            payload['execution_id'] = str(detail['execution_id'])
        if 'proxy_pool_child' in detail:
            payload['proxy_pool_child'] = detail['proxy_pool_child']
        if not _proxy_release_covered(resource, payload, origin, releases):
            builtins.append(('resource_release', str(resource['resource_uuid']), payload, True))
    obligations = [*explicit, *builtins]
    completed = _confirmed_resource_jobs(obligations, origin, resources)
    return [dict(receipt_uuid=receipt['receipt_uuid'], ordinal=ordinal, action_kind=kind,
                 resource_identity=identity, payload=json.loads(_json(payload)), blocking=blocking,
                 completed=kind == 'resource_release' and identity in completed, disposition={})
            for ordinal, (kind, identity, payload, blocking) in enumerate(obligations)]


def _statement(receipt_values, jobs):
    receipts = insert(Receipt).values(receipt_values).returning(*entities.columns(Receipt)).cte('terminal_receipts')
    source = entities.recordset(jobs, text='receipt_uuid action_kind resource_identity',
        bigint='group_ordinal ordinal', json_fields='payload blocking completed disposition')
    done = cast(source.c.completed, Boolean)
    cleanup = insert(Cleanup).from_select(
        ['receipt_id', 'domain_id', 'run_id', 'run_uuid', 'execution_id', 'permit_id', 'action_kind',
         'resource_identity', 'payload', 'blocks_permit', 'disposition', 'state', 'attempts',
         'completed_at', 'claim_token', 'claim_until'],
        select(receipts.c.id, receipts.c.domain_id, receipts.c.run_id, receipts.c.run_uuid,
            receipts.c.execution_id, receipts.c.permit_id, source.c.action_kind, source.c.resource_identity,
            source.c.payload, cast(source.c.blocking, Boolean), source.c.disposition,
            case((done, 'done'), else_='pending'), case((done, 1), else_=0),
            case((done, func.now()), else_=None), None, None,
        ).select_from(receipts.join(source, source.c.receipt_uuid == receipts.c.receipt_uuid))
        .order_by(source.c.group_ordinal, source.c.ordinal),
    ).on_conflict_do_nothing(index_elements=[Cleanup.receipt_id, Cleanup.action_kind, Cleanup.resource_identity]) \
        .returning(*entities.columns(Cleanup)).cte('terminal_cleanup')
    fields = [item for name in _JOB_FIELDS for item in (name, cleanup.c[name])]
    fields.extend(('completed_now', cleanup.c.completed_at == func.now(),
                   'created_now', cleanup.c.created_at == func.now(),
                   'next_attempt_now', cleanup.c.next_attempt_at == func.now()))
    facts = select(cleanup.c.receipt_id, func.jsonb_agg(func.jsonb_build_object(*fields)).label('jobs')) \
        .group_by(cleanup.c.receipt_id).cte('terminal_cleanup_facts')
    return select(*receipts.c, (receipts.c.committed_at == func.now()).label('_committed_now'),
        func.coalesce(facts.c.jobs, func.jsonb_build_array()).label('_jobs')) \
        .select_from(receipts.outerjoin(facts, facts.c.receipt_id == receipts.c.id))


def _same(actual, expected):
    return type(actual) is type(expected) and (actual == expected)


def _validate_job(receipt, expected, row):
    identity = {key: receipt[key] for key in ('domain_id', 'run_id', 'run_uuid', 'execution_id', 'permit_id')}
    identity.update(receipt_id=receipt['id'], action_kind=expected['action_kind'],
        resource_identity=expected['resource_identity'], blocks_permit=expected['blocking'],
        state='done' if expected['completed'] else 'pending', attempts=int(expected['completed']),
        claim_token=None, claim_until=None, last_error_code=None,
        created_now=True, next_attempt_now=True, completed_now=True if expected['completed'] else None)
    if (type(row.get('id')) is not int or row['id'] <= 0
            or any(not _same(row.get(key), item) for key, item in identity.items())
            or any(_digest(row.get(key)) != _digest(expected[key]) for key in ('payload', 'disposition'))
            or (row.get('completed_at') is not None) is not expected['completed']):
        raise RuntimeError('受管终态集合清理缺少精确写入事实')


def _validate(receipt_values, groups, rows):
    if len(rows) != len(receipt_values):
        raise RuntimeError('受管终态集合回执缺少候选')
    keys = ('id', 'receipt_uuid', 'transition_id', 'run_id')
    if any(len({row[key] for row in rows}) != len(rows) for key in keys):
        raise RuntimeError('受管终态集合回执身份重复')
    by_uuid, results = {row['receipt_uuid']: row for row in rows}, {}
    all_job_ids = set()
    for expected in receipt_values:
        row = by_uuid.get(expected['receipt_uuid'])
        if (row is None or type(row.get('id')) is not int or row['id'] <= 0
                or row.get('_committed_now') is not True or row.get('committed_at') is None
                or not _same(row.get('receipt_version'), _RECEIPT_VERSION)
                or any(not _same(row.get(key), item) for key, item in expected.items()
                       if key not in {'actual_result', 'origin'})
                or any(_digest(row.get(key)) != _digest(expected[key]) for key in ('actual_result', 'origin'))):
            raise RuntimeError('受管终态集合回执缺少精确写入事实')
        winners = {}
        for job in groups[expected['receipt_uuid']]:
            winners.setdefault((job['action_kind'], job['resource_identity']), job)
        jobs = row.pop('_jobs')
        if (not isinstance(jobs, list) or len(jobs) != len(winners)
                or len({(job['action_kind'], job['resource_identity']) for job in jobs}) != len(jobs)):
            raise RuntimeError('受管终态集合清理缺少完整义务')
        for job in jobs:
            key = job['action_kind'], job['resource_identity']
            if key not in winners or job['id'] in all_job_ids:
                raise RuntimeError('受管终态集合清理身份重复或多余')
            _validate_job(row, winners[key], job)
            all_job_ids.add(job['id'])
        row.pop('_committed_now')
        results[row['run_id']] = dict(receipt=row, blocking_count_hint=sum(
            job['blocks_permit'] and job['state'] not in ('done', 'superseded') for job in jobs))
    return results


def _write_many(connection, values, *, domain):
    """至多八个首次终态共享一条写入；缺失 sink 只能回滚整个外事务。"""
    if not 1 <= len(values) <= 8:
        raise ValueError('受管终态集合回执只接受一至八个候选')
    receipts, jobs, groups = [], [], {}
    for index, value in enumerate(values):
        receipt = _receipt_values(value, domain)
        group = _obligation_values(value, receipt)
        groups[receipt['receipt_uuid']] = group
        receipts.append(receipt)
        jobs.extend(dict(job, group_ordinal=index) for job in group)
    return _validate(receipts, groups, entities.rows(connection, _statement(receipts, jobs)))
