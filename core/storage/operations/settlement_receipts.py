"""首次结算写入和原样回执读取。"""
from __future__ import annotations

import hashlib
import uuid
from contextlib import nullcontext
from core.storage.operations import common as _common
from core.storage.operations.settlement_identity import _CLEANUP_KINDS, _RECEIPT_VERSION, _digest, _identity, _json, _protocol, _thaw, _verify_domain_cur
from core.storage.operations.settlement_write_fences import _first_write_fence, _lock_origin, _lock_original_managed_target, _permit_fence
from core.storage.operations.settlement_resource_cleanup import _CONFIRMED_RESOURCE_RELEASE_SQL
from core.storage.operations.settlement_run_log import capture_team_log


def _read_cur(cur, intent, origin) -> dict | None:
    cur.execute(f'''SELECT * FROM {_common._table('operation_settlement_receipts')}
        WHERE domain_id=%s AND (transition_id=%s OR (run_uuid=%s AND execution_id=%s)
            OR (run_uuid=%s AND transition_kind='terminal')) ORDER BY id''',
        (str(origin['domain_id']), str(intent.transition_id), str(origin['run_uuid']),
         str(origin['execution_id']), str(origin['run_uuid'])))
    rows = list(cur.fetchall())
    if not rows:
        return None
    exact = next((dict(row) for row in rows if str(row['transition_id']) == str(intent.transition_id)), None)
    if exact is None:
        raise _protocol().OperationSettlementConflict('execution already handed off or Run already terminal')
    for field, expected in (
        ('domain_id', origin['domain_id']), ('run_id', origin['run_id']),
        ('run_uuid', origin['run_uuid']), ('execution_id', origin['execution_id']),
        ('permit_id', origin['permit_id']), ('ticket_id', origin['ticket_id']),
        ('transition_kind', intent.kind), ('request_digest', intent.request_digest),
        ('request_version', intent.version),
        ('receipt_version', _RECEIPT_VERSION), ('actual_version', _RECEIPT_VERSION),
    ):
        if str(exact.get(field)) != str(expected):
            raise _protocol().OperationSettlementConflict('settlement request identity conflict')
    actual = _common._decode(exact['actual_result'])
    if not isinstance(actual, dict) or _digest(actual) != exact['actual_digest']:
        raise _protocol().OperationSettlementConflict('settlement actual result integrity conflict')
    # Snapshot fields are the actual original acknowledgement, never today's Run.
    result = dict(actual)
    result.update({key: exact.get(key) for key in (
        'receipt_uuid', 'transition_id', 'transition_kind', 'request_digest', 'actual_digest',
        'transition_event_id', 'transition_event_uuid', 'lease_disposition', 'task_projection_applied',
    )})
    result['receipt_id'] = int(exact['id'])
    result['actual_result'] = actual
    result['committed_at'] = _common._row({'committed_at': exact.get('committed_at')})['committed_at']
    return result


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


def _insert_cleanup(cur, receipt, obligations, *, builtin_task_type=None):
    for kind, identity, payload, blocking in obligations:
        disposition = {}
        if (kind == 'run_log' and builtin_task_type == 'team_outbox_drain'
                and receipt.get('transition_kind') in ('defer', 'terminal')
                and receipt.get('transition_event_uuid') == identity == payload.get('event_uuid')):
            # 本事务的新事件尚未对清理进程可见，现有完整行均早于首次投递。
            disposition = capture_team_log(receipt, payload['log_file'])
        cur.execute(f'''INSERT INTO {_common._table('operation_settlement_cleanup')}
            (receipt_id,domain_id,run_id,run_uuid,execution_id,permit_id,
             action_kind,resource_identity,payload,blocks_permit,disposition)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s::jsonb)
            ON CONFLICT(receipt_id,action_kind,resource_identity) DO NOTHING''',
            (int(receipt['id']), receipt['domain_id'], int(receipt['run_id']), receipt['run_uuid'],
             receipt['execution_id'], receipt['permit_id'], kind, identity, _json(payload), blocking,
             _json(disposition)))


def submit_intent(intent, *, domain, deadline=None):
    from core.bulk_operations import execution as bulk_execution
    from core.storage.operations import runtime
    origin = _identity(intent, domain)
    obligations = _obligations(intent)
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            existing = _read_cur(cur, intent, origin)
            if existing is not None:
                return existing
            original_permit = _permit_fence(cur, origin, domain)
            # The native transition below uses emit=False. Acquire the target
            # here from immutable original ownership before account/Task/Run;
            # never mutate a process-global schema-ready cache to make it work.
            managed = _lock_original_managed_target(cur, origin)
            with nullcontext(managed):
                _lock_origin(conn, cur, origin, managed=managed)
                existing = _read_cur(cur, intent, origin)
                if existing is not None:
                    return existing
                run = _first_write_fence(cur, intent, origin)
                payload = _thaw(intent.payload)
                kwargs = dict(execution_id=str(origin['execution_id']),
                              lease_token=None if origin.get('lease_requirement') == 'step_release_unconfirmed' else origin.get('lease_token'),
                              _settlement_conn=conn)
                if intent.kind == 'terminal':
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
                cur.execute(f'''DELETE FROM {_common._table('account_operation_leases')}
                    WHERE run_id=%s AND lease_token=%s''', (int(origin['run_id']), token))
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
                cur.execute(f'''INSERT INTO {_common._table('operation_settlement_receipts')}
                    (receipt_uuid,domain_id,run_id,run_uuid,task_id,execution_id,permit_id,ticket_id,
                     transition_id,transition_kind,transition_subtype,request_digest,request_version,
                     actual_result,actual_digest,actual_version,transition_event_id,transition_event_uuid,
                     origin,lease_fingerprint,lease_disposition,task_projection_applied)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s::jsonb,%s,%s,%s)
                    RETURNING *''',
                    (uuid.uuid4().hex, domain.domain_id, int(origin['run_id']), str(origin['run_uuid']),
                     int(run['task_id']), str(origin['execution_id']), str(origin['permit_id']), str(origin['ticket_id']),
                     str(intent.transition_id), intent.kind, str(payload.get('subtype') or ''), intent.request_digest,
                     int(intent.version), _json(actual), _digest(actual), 1, event_id, str(event_uuid),
                     _json(safe_origin), hashlib.sha256(token.encode()).hexdigest() if token else '', disposition,
                     int(run.get('last_run_id') or 0) == int(origin['run_id'])))
                receipt = dict(cur.fetchone())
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
                    }, True))
                cur.execute(f'''SELECT id,resource_uuid,external_id,detail FROM {_common._table('operation_resources')}
                    WHERE run_id=%s AND NOT {_CONFIRMED_RESOURCE_RELEASE_SQL}''',(int(origin['run_id']),))
                for resource in cur.fetchall():
                    detail=_common._decode(resource.get('detail')) or {}
                    resource_payload={'resource_id':int(resource['id']),'resource_uuid':str(resource['resource_uuid']),
                                      'external_id':str(resource.get('external_id') or '')}
                    if detail.get('execution_id'):
                        resource_payload['execution_id']=str(detail['execution_id'])
                    if 'proxy_pool_child' in detail:
                        resource_payload['proxy_pool_child']=detail['proxy_pool_child']
                    builtins.append(('resource_release',str(resource['resource_uuid']),resource_payload,True))
                # 自定义清理请求始终全量查重，不能从请求中声明内置事件身份。
                _insert_cleanup(cur, receipt, obligations)
                # 仅以本次原生写入返回的事件为准，旧的终态快照不得跳过历史内容。
                new_event = (result.get('terminal_event_uuid') if intent.kind == 'terminal'
                             else result.get('transition_event_uuid'))
                task_type = run.get('task_type') if new_event and new_event == event_uuid else None
                _insert_cleanup(cur, receipt, builtins, builtin_task_type=task_type)
                if managed:
                    from core.storage.operations import bulk
                    bulk.record_managed_change(conn, int(managed['id']), event_kind='fact_changed')
                return _read_cur(cur, intent, origin)
