"""首次结算写入和原样回执读取。"""
from __future__ import annotations
import json
from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease, OperationResource as Resource
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt, SettlementCleanup as Cleanup

import hashlib
import uuid
from contextlib import nullcontext
from core.storage.operations import common as _common
from core.storage.operations.settlement_identity import _CLEANUP_KINDS, _RECEIPT_VERSION, _digest, _identity, _json, _protocol, _thaw, _verify_domain_cur
from core.storage.operations.settlement_write_fences import _first_write_fence, _lock_origin, _lock_original_managed_target, _permit_fence, _try_lock_managed_origin
from core.storage.operations.settlement_resource_cleanup import _CONFIRMED_RESOURCE_RELEASE_SQL
from core.storage.operations.settlement_run_log import capture_team_log
from core.storage.operations.settlement_receipt_resources import confirmed_resource_jobs
from core.storage.operations.settlement_terminal_write import _finish_locked
from core.storage.operations.settlement_receipt_ack import _acknowledgement


def _read_cur(cur, intent, origin) -> dict | None:
    entity_rows = entities.rows(cur.connection, select(*entities.columns(Receipt)).where(
        Receipt.domain_id == str(origin['domain_id']), or_(Receipt.transition_id == str(intent.transition_id),
            and_(Receipt.run_uuid == str(origin['run_uuid']), Receipt.execution_id == str(origin['execution_id'])),
            and_(Receipt.run_uuid == str(origin['run_uuid']), Receipt.transition_kind == 'terminal')),
    ).order_by(Receipt.id))
    return _acknowledgement(list(entity_rows), intent, origin)


def read_receipt(intent, *, domain, deadline=None):
    origin = _identity(intent, domain)
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            return _read_cur(cur, intent, origin)


def _obligations(intent):
    values = _thaw(intent.obligations)
    result = []
    for item in values:
        if not isinstance(item, dict):
            raise ValueError('cleanup obligation must be a typed object')
        kind = str(item.get('action_kind') or item.get('kind') or '')
        if kind not in _CLEANUP_KINDS:
            raise ValueError('unsupported settlement cleanup action')
        identity = str(item.get('resource_identity') or item.get('idempotency_key') or '')
        if not identity or len(identity) > 1000:
            raise ValueError('cleanup requires stable exact resource identity')
        payload = item.get('payload') or {}
        if not isinstance(payload, dict):
            raise ValueError('cleanup payload must be an object')
        # Whitelisted local actions receive only safe JSON. Secrets and arbitrary
        # executable names may not be smuggled into durable recovery work.
        safe = _common._scrub(payload)
        if safe != payload:
            raise ValueError('cleanup payload contains non-durable private data')
        result.append((kind, identity, safe, bool(item.get('blocks_permit', True))))
    return result


def _explicit_releases(obligations):
    # 同名请求冲突时数据库保留首条，不能拿后续的阻塞请求当作已落库的证明。
    releases = {}
    for kind, identity, payload, blocking in obligations:
        if kind == 'resource_release':
            releases[identity] = payload if blocking and identity not in releases else None
    return releases


def _proxy_release_covered(resource, payload, origin, releases):
    """只省略与原执行的显式阻塞义务完全等价的代理兜底。"""
    if (resource.get('resource_type') != 'proxy_lease' or payload['resource_id'] <= 0
            or not payload['resource_uuid'] or not payload['external_id']
            or payload.get('execution_id') != origin['execution_id']):
        return False
    explicit = releases.get(f"operation-resource:{payload['resource_uuid']}")
    if not explicit:
        return False
    if 'proxy_pool_child' in payload:
        child = payload['proxy_pool_child']
        keys = ('domain_id', 'task_id', 'run_id', 'run_uuid', 'execution_id')
        if not isinstance(child, dict) or any(child.get(key) != origin.get(key) for key in keys):
            return False
    # 规范化 JSON 区分 1、1.0 和 true，同时覆盖子租约的全部字段。
    return _digest(explicit) == _digest({**payload, 'run_id': int(origin['run_id'])})


def _insert_cleanup(cur, receipt, obligations, *, builtin_task_type=None, completed_resources=(), count_blockers=False):
    values = []
    for kind, identity, payload, blocking in obligations:
        disposition = {}
        if (kind == 'run_log' and builtin_task_type == 'team_outbox_drain'
                and receipt.get('transition_kind') in ('defer', 'terminal')
                and receipt.get('transition_event_uuid') == identity == payload.get('event_uuid')):
            # 本事务的新事件尚未对清理进程可见，现有完整行均早于首次投递。
            disposition = capture_team_log(receipt, payload['log_file'])
        completed = kind == 'resource_release' and identity in completed_resources
        values.append(dict(receipt_id=int(receipt['id']), domain_id=receipt['domain_id'],
            run_id=int(receipt['run_id']), run_uuid=receipt['run_uuid'], execution_id=receipt['execution_id'],
            permit_id=receipt['permit_id'], action_kind=kind, resource_identity=identity,
            payload=json.loads(_json(payload)), blocks_permit=blocking, disposition=json.loads(_json(disposition)),
            state='done' if completed else 'pending', attempts=int(completed),
            completed_at=func.now() if completed else None, claim_token=None, claim_until=None))
    # 保留任意数量的历史输入；每块远低于 PostgreSQL 的绑定参数上限，事务不拆分。
    blockers = 0
    for offset in range(0, len(values), 1000):
        statement = insert(Cleanup).values(values[offset:offset + 1000]).on_conflict_do_nothing(
            index_elements=[Cleanup.receipt_id, Cleanup.action_kind, Cleanup.resource_identity])
        if count_blockers:
            rows = entities.rows(cur.connection, statement.returning(Cleanup.blocks_permit, Cleanup.state))
            blockers += sum(row['blocks_permit'] and row['state'] not in ('done', 'superseded') for row in rows)
        else:
            entities.change(cur.connection, statement)
    return blockers if count_blockers else None


def submit_intent(intent, *, domain, deadline=None):
    from core.bulk_operations import execution as bulk_execution
    from core.storage.operations import runtime
    origin = _identity(intent, domain)
    obligations = _obligations(intent)
    releases = _explicit_releases(obligations)
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            existing = _read_cur(cur, intent, origin)
            if existing is not None:
                return existing
            original_permit = _permit_fence(cur, origin, domain)
            # The native transition below uses emit=False. Acquire the target
            # here from immutable original ownership before account/Task/Run;
            # never mutate a process-global schema-ready cache to make it work.
            fast_locked = _try_lock_managed_origin(conn, intent, origin)
            if fast_locked is None:
                managed = _lock_original_managed_target(cur, origin)
                locked_run = _lock_origin(conn, cur, origin, managed=managed)
            else:
                managed, locked_run = fast_locked
            with nullcontext(managed):
                existing = _read_cur(cur, intent, origin)
                if existing is not None:
                    return existing
                run = _first_write_fence(cur, intent, origin, locked_run=locked_run if managed else None)
                payload = _thaw(intent.payload)
                kwargs = dict(execution_id=str(origin['execution_id']),
                              lease_token=None if origin.get('lease_requirement') == 'step_release_unconfirmed' else origin.get('lease_token'),
                              _settlement_conn=conn)
                result = _finish_locked(cur, intent=intent, payload=payload, origin=origin, run=run, managed=managed)
                terminal_chain = result is not None
                if terminal_chain:
                    pass
                elif intent.kind == 'terminal':
                    if 'diagnostic' in payload:
                        kwargs['diagnostic'] = payload['diagnostic']
                    result = runtime.finish_run(int(origin['run_id']),
                        status=payload['status'], message=payload.get('message', ''),
                        error=payload.get('error'), result_summary=payload.get('result_summary'),
                        force_terminate=bool(payload.get('force_terminate', False)), **kwargs)
                else:
                    result = runtime.requeue_claimed_run(int(origin['run_id']),
                        reason=payload.get('reason', ''), delay_seconds=payload.get('delay_seconds', 1),
                        data=payload.get('data'), stage=payload.get('stage', 'queued'), **kwargs)
                if not result:
                    raise _protocol().OperationSettlementFenced('original defer was not applied')
                token = str(origin.get('lease_token') or '')
                if not terminal_chain:
                    entities.change(conn, delete(Lease).where(Lease.run_id == int(origin['run_id']), Lease.lease_token == token))
                disposition = ('old_step_token_absent' if origin.get('lease_requirement') == 'step_release_unconfirmed'
                               else 'deleted_exact_token' if token else 'not_acquired')
                actual = _common._scrub({
                    key: value for key, value in result.items() if key not in {'diagnostic', 'diagnostic_revision'}
                })
                actual.pop('log_file', None)
                # Remove mutable private context and raw lease material before
                # storing the minimal acknowledgement snapshot.
                allowed = {'id', 'run_uuid', 'task_id', 'run_no', 'status', 'execution_id', 'progress_stage',
                           'next_attempt_at', 'started_at', 'completed_at', 'error_category', 'error_code',
                           'error_message', 'result_summary', 'terminal_event_id', 'terminal_event_uuid',
                           'transition_event_id', 'transition_event_uuid', 'source_system', 'task_type',
                           'parent_task_id', 'data', 'duration_ms'}
                actual = {key: value for key, value in actual.items() if key in allowed}
                actual.pop('data', None)
                if result.get('diagnostic') is not None:
                    # 终态存储已按诊断契约校验，历史回执保留原值和版本。
                    actual['diagnostic'] = result['diagnostic']
                    actual['diagnostic_revision'] = result['diagnostic_revision']
                if intent.kind == 'defer':
                    actual['defer_subtype'] = str(payload.get('subtype') or 'defer')
                    actual['applied_data_patch'] = _common._scrub(dict(payload.get('data') or {}))
                event_id = result.get('terminal_event_id') or result.get('transition_event_id')
                event_uuid = result.get('terminal_event_uuid') or result.get('transition_event_uuid')
                if not event_uuid:
                    raise RuntimeError('settlement transition did not produce an event identity')
                safe_origin = {key: origin[key] for key in (
                    'domain_id','operation_schema','permit_schema','run_id','run_uuid','task_id','task_uuid',
                    'execution_id','permit_id','ticket_id','execution_key','scope_id','scope_kind',
                    'lease_requirement','runtime_instance','runtime_generation') if key in origin}
                safe_origin['owner'] = _common._decode(original_permit.get('metadata'))['settlement_ticket']['owner']
                _verify_domain_cur(cur,domain)
                entity_row = entities.first(conn, insert(Receipt).values(receipt_uuid=uuid.uuid4().hex,
                    domain_id=domain.domain_id, run_id=int(origin['run_id']), run_uuid=str(origin['run_uuid']),
                    task_id=int(run['task_id']), execution_id=str(origin['execution_id']), permit_id=str(origin['permit_id']),
                    ticket_id=str(origin['ticket_id']), transition_id=str(intent.transition_id), transition_kind=intent.kind,
                    transition_subtype=str(payload.get('subtype') or ''), request_digest=intent.request_digest,
                    request_version=int(intent.version), actual_result=json.loads(_json(actual)), actual_digest=_digest(actual),
                    actual_version=1, transition_event_id=event_id, transition_event_uuid=str(event_uuid),
                    origin=json.loads(_json(safe_origin)), lease_fingerprint=hashlib.sha256(token.encode()).hexdigest() if token else '',
                    lease_disposition=disposition, task_projection_applied=int(run.get('last_run_id') or 0) == int(origin['run_id']),
                ).returning(*entities.columns(Receipt)))
                receipt = dict(entity_row)
                builtins = []
                log_file = result.get('log_file')
                if log_file:
                    builtins.append(('run_log', str(event_uuid), {
                        'log_file': str(log_file), 'task_id': int(run['task_id']), 'run_id': int(origin['run_id']),
                        'event_id': event_id, 'event_uuid': str(event_uuid),
                        'level': 'INFO' if result.get('status') in {'success','queued'} else 'WARNING',
                        'stage': result.get('progress_stage') or 'complete',
                        'event_type': 'run.requeued' if intent.kind == 'defer' else f"run.{result['status']}",
                        'message': _common._text(payload.get('message') or payload.get('reason') or result.get('error_message') or f"执行结束：{result['status']}", 1400),
                    }, False))
                if intent.kind == 'terminal':
                    builtins.append(('dependency_ready', str(origin['run_uuid']), {
                        'origin_run_id':int(origin['run_id']), 'origin_run_uuid':str(origin['run_uuid']),
                        'origin_execution_id':str(origin['execution_id']),
                        'origin_task_id':int(run['task_id']),
                        'child_source_system': str(result.get('source_system') or 'native_operations'),
                        'child_source_id': str(run['task_id']), 'child_status': str(result['status']),
                        'child_result': actual.get('result_summary') or {},
                    }, False))
                confirmed = or_(Resource.state == 'released', and_(Resource.resource_type == 'sms_activation',
                    Resource.provider == 'grizzly', Resource.state == 'completed', Resource.released_at.is_not(None)))
                entity_rows = entities.rows(conn, select(Resource.id, Resource.resource_uuid, Resource.external_id,
                    Resource.resource_type, Resource.detail).where(Resource.run_id == int(origin['run_id']), ~confirmed))
                for resource in entity_rows:
                    detail=_common._decode(resource.get('detail')) or {}
                    resource_payload={'resource_id':int(resource['id']),'resource_uuid':str(resource['resource_uuid']),
                                      'external_id':str(resource.get('external_id') or '')}
                    if detail.get('execution_id'):
                        resource_payload['execution_id']=str(detail['execution_id'])
                    if 'proxy_pool_child' in detail:
                        resource_payload['proxy_pool_child']=detail['proxy_pool_child']
                    if _proxy_release_covered(resource, resource_payload, origin, releases):
                        continue
                    builtins.append(('resource_release',str(resource['resource_uuid']),resource_payload,True))
                completed = (confirmed_resource_jobs(conn, [*obligations, *builtins], origin)
                             if intent.kind == 'terminal' else ())
                # 显式义务在先，实际插入的首条记录决定提示值及历史幂等语义。
                blockers = _insert_cleanup(cur, receipt, obligations, completed_resources=completed,
                                           count_blockers=intent.kind == 'terminal')
                # 仅以本次原生写入返回的事件为准，旧的终态快照不得跳过历史内容。
                new_event = (result.get('terminal_event_uuid') if intent.kind == 'terminal'
                             else result.get('transition_event_uuid'))
                task_type = run.get('task_type') if new_event and new_event == event_uuid else None
                builtin_blockers = _insert_cleanup(cur, receipt, builtins, builtin_task_type=task_type,
                    completed_resources=completed, count_blockers=intent.kind == 'terminal')
                if managed:
                    if terminal_chain:
                        from core.storage.operations import settlement_bulk_terminal
                        settlement_bulk_terminal._record_locked_terminal_change(conn, managed)
                    else:
                        from core.storage.operations import bulk
                        bulk.record_managed_change(conn, int(managed['id']), event_kind='fact_changed')
                acknowledgement = _read_cur(cur, intent, origin)
                if intent.kind == 'terminal':
                    acknowledgement['blocking_count_hint'] = blockers + builtin_blockers
                return acknowledgement
