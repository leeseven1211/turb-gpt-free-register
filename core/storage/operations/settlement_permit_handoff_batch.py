"""在原调用者冻结下集合证明移交和许可归还。"""
from collections import defaultdict
from collections.abc import Mapping
from time import monotonic
import math
from uuid import uuid4

from psycopg.rows import dict_row

from core.storage.database_identity import resolve_database
from core.storage.operations import common
from core.storage.operations.domain import SettlementDomain
from core.storage.operations.settlement_identity import _protocol, _thaw, _verify_domain_identity
from core.storage.operations.settlement_permit_handoff import (
    _release_result, _same_json, _ticket_domain, _validate_handoff, _validate_receipt, _validate_ticket,
)
from core.storage.orm import runtime_access as entities

from core.storage.operations.settlement_permit_handoff_set_writes import (
    _final_facts, _handoffs, _permit_locks, _receipt_rows, _release_guards,
)


def _outcome(request, state):
    ticket = request['ticket']
    return {'request_id': request['request_id'], 'permit_id': ticket['permit_id'],
            'execution_id': ticket['execution_id'], 'state': state}


def _validated_requests(requests, domain):
    if type(requests) is not tuple or not 1 <= len(requests) <= 8:
        raise ValueError('集合归还必须包含一至八个明确请求')
    if type(domain) is not SettlementDomain:
        raise ValueError('集合归还必须指定精确结算域')
    _verify_domain_identity(domain)
    target_url, rows, identities = resolve_database(domain.database_url), [], [set() for _ in range(7)]
    required = {'request_id', 'ticket', 'receipt_fingerprint', 'reason'}
    for request in requests:
        if (not isinstance(request, Mapping) or set(request) != required
                or not isinstance(request['request_id'], str) or not request['request_id']
                or not isinstance(request['reason'], str) or not isinstance(request['ticket'], Mapping)):
            raise ValueError('集合归还请求形态无效')
        ticket = request['ticket']
        ticket, captured = _ticket_domain(ticket, ticket.get('permit_id'), ticket.get('execution_id'),
            domain.permit_schema, target_url)
        if captured != domain:
            raise ValueError('集合归还不能跨结算域')
        fingerprint = request['receipt_fingerprint']
        if (not isinstance(fingerprint, Mapping)
                or set(fingerprint) != {'receipt_id', 'receipt_uuid', 'transition_id', 'request_digest', 'actual_digest'}
                or type(fingerprint['receipt_id']) is not int or fingerprint['receipt_id'] <= 0
                or any(not isinstance(fingerprint[key], str) or not fingerprint[key]
                       for key in fingerprint if key != 'receipt_id')):
            raise ValueError('集合归还必须保留原回执指纹')
        keys = (request['request_id'], ticket['permit_id'], ticket['execution_id'], ticket['ticket_id'],
                ticket['run_id'], ticket['run_uuid'], fingerprint['receipt_id'])
        if any(key in seen for key, seen in zip(keys, identities)):
            raise ValueError('集合归还不能重复原请求或执行身份')
        for key, seen in zip(keys, identities):
            seen.add(key)
        rows.append({'request_id': request['request_id'], 'ticket': ticket,
                     'receipt_fingerprint': _thaw(fingerprint), 'reason': request['reason']})
    return tuple(rows)


def _values(requests):
    return [{'request_id': request['request_id'], **{key: request['ticket'][key] for key in
            ('domain_id', 'run_id', 'run_uuid', 'task_id', 'execution_id', 'permit_id', 'ticket_id')},
            'reason': request['reason'], 'ticket': request['ticket'], 'owner': request['ticket']['owner'],
            'receipt_id': request['receipt_fingerprint']['receipt_id'], 'handoff_uuid': uuid4().hex}
            for request in requests]


def _fingerprint_matches(receipt, request):
    expected = request['receipt_fingerprint']
    return (type(receipt.get('id')) is int and receipt['id'] == expected['receipt_id']
            and all(receipt.get(key) == expected[key] for key in expected if key != 'receipt_id'))


def _locked_candidates(rows, requests, results, domain):
    from core.operations import permit_handoff
    from core.operations.concurrency import local_renewal_pending

    by_id = {request['request_id']: request for request in requests}
    if len({row['request_id'] for row in rows}) != len(rows):
        raise RuntimeError('集合归还缺少唯一原许可锁事实')
    selected = []
    for row in rows:
        request = by_id.get(row['request_id'])
        if request is None:
            raise RuntimeError('集合归还返回了其他请求的许可')
        ticket = request['ticket']
        try:
            _validate_ticket(row, ticket)
        except _protocol().OperationSettlementFenced:
            results[request['request_id']] = _outcome(request, 'fenced')
            continue
        renewal = local_renewal_pending(ticket['permit_id'], ticket['execution_id'],
            schema=domain.permit_schema, database_url=domain.database_url)
        if row['released_at'] is not None:
            # 与单项一样，renewal 未退出的已释放许可不能伪作 active False。
            results[request['request_id']] = _outcome(request, 'pending' if renewal else 'released')
            if not renewal:
                selected.append(request)  # 新集合合同的 ACK 仍须证明原回执指纹。
        elif renewal or not permit_handoff.actors_ready_for_ticket(ticket):
            results[request['request_id']] = _outcome(request, 'active')
        else:
            selected.append(request)
    return tuple(selected)


def _with_receipts(rows, requests, results):
    by_request = defaultdict(list)
    for row in rows:
        by_request[row['request_id']].append({key: value for key, value in row.items() if key != 'request_id'})
    expected = {request['request_id'] for request in requests}
    if set(by_request) - expected:
        raise RuntimeError('集合归还返回了其他请求的回执')
    selected = []
    for request in requests:
        candidates = by_request.get(request['request_id'], ())
        if len(candidates) != 1 or not _fingerprint_matches(candidates[0], request):
            results[request['request_id']] = _outcome(request, 'fenced')
            continue
        try:
            _validate_receipt(candidates[0], request['ticket'])
        except _protocol().OperationSettlementFenced:
            results[request['request_id']] = _outcome(request, 'fenced')
            continue
        except _protocol().OperationSettlementPending:
            state = 'pending' if results[request['request_id']]['state'] == 'released' else 'active'
            results[request['request_id']] = _outcome(request, state)
            continue
        if results[request['request_id']]['state'] != 'released':
            selected.append(request)
    return tuple(selected)


def _write_handoffs(connection, selected):
    by_receipt = {request['receipt_fingerprint']['receipt_id']: request for request in selected}
    if len(by_receipt) != len(selected):
        raise RuntimeError('集合归还不能共享原回执')
    rows = entities.rows(connection, _handoffs(_values(selected)))
    seen = set()
    for row in rows:
        request = by_receipt.get(row['receipt_id'])
        if request is None or row['receipt_id'] in seen:
            raise RuntimeError('集合归还缺少唯一精确移交事实')
        seen.add(row['receipt_id'])
        _validate_handoff(row, request['ticket'], row['receipt_id'])
    # 零 RETURNING 可能是精确历史冲突；最终独立 SQL 必须证明真实 Handoff。


def _release_selected(connection, selected, results, domain):
    rows = entities.rows(connection, _release_guards(_values(selected)), permit_schema=domain.permit_schema)
    by_id = {request['request_id']: request for request in selected}
    if len(rows) != len(selected) or {row['_request_id'] for row in rows} != set(by_id):
        raise RuntimeError('集合归还缺少完整且唯一的最终证明')
    for row in rows:
        request = by_id[row['_request_id']]
        if (row['_reason'] != request['reason'] or not _same_json(row['_expected_ticket'], request['ticket'])
                or not _fingerprint_matches({key.removeprefix('_receipt_'): value
                    for key, value in row.items() if key.startswith('_receipt_')}, request)):
            raise RuntimeError('集合归还最终证明身份不匹配')
        released = _release_result([row], request['ticket'], request['reason'])
        results[request['request_id']] = _outcome(request, 'released' if released else 'active')


def _final_validate(connection, requests, locked, selected, results, domain):
    """SQL5 重新证明所有已锁结果，防其他成员 trigger 改动提前分流的事实。"""
    initial = {row['request_id']: row for row in locked}
    members = tuple(request for request in requests if request['request_id'] in initial)
    rows = entities.rows(connection, _final_facts(_values(members)), permit_schema=domain.permit_schema)
    by_id = {request['request_id']: request for request in members}
    if len(rows) != len(members) or {row['request_id'] for row in rows} != set(by_id):
        raise RuntimeError('集合归还缺少最终完整原许可事实')
    changed = {request['request_id'] for request in selected}
    for row in rows:
        request = by_id[row['request_id']]
        permit = {key.removeprefix('_permit_'): value for key, value in row.items() if key.startswith('_permit_')}
        state = results[request['request_id']]['state']
        if state == 'fenced':
            before = initial[request['request_id']]
            if (any(permit.get(key) != value for key, value in before.items() if key not in ('request_id', 'metadata'))
                    or not _same_json(permit.get('metadata'), before.get('metadata'))):
                raise RuntimeError('集合归还改动了预先隔离的其他许可')
            continue
        _validate_ticket(permit, request['ticket'])
        if (state == 'active' and permit['released_at'] is not None
                or state == 'released' and permit['released_at'] is None):
            raise RuntimeError('集合归还的最终许可状态与返回证明不符')
        if request['request_id'] not in changed and state != 'released':
            continue
        receipt = {key.removeprefix('_receipt_'): value for key, value in row.items() if key.startswith('_receipt_')}
        handoff = {key.removeprefix('_handoff_'): value for key, value in row.items() if key.startswith('_handoff_')}
        if not _fingerprint_matches(receipt, request):
            raise RuntimeError('集合归还的最终回执指纹发生变化')
        _validate_receipt(receipt, request['ticket'])
        if request['request_id'] not in changed:
            continue  # 原已释放 ACK 只证明原回执，不追加或更改历史 Handoff。
        _validate_handoff(handoff, request['ticket'], receipt['id'])
        if state == 'released' and (row['_cleanup_pending'] or row['_resource_pending']
                or permit['state'] != 'released' or permit['release_reason'] != request['reason']):
            raise RuntimeError('集合归还后仍存在未证明的清理或写入事实')


def release_handoffs(requests, *, domain, deadline):
    """一至八项有限归还请求；只在全部证明及同一 COMMIT 确认后返回独立结果。"""
    from . import permits

    if type(deadline) not in (int, float) or not math.isfinite(deadline):
        raise ValueError('集合归还必须指定有效绝对期限')
    requests = _validated_requests(requests, domain)
    if monotonic() >= deadline:
        raise TimeoutError('集合归还原期限已到')
    results = {request['request_id']: _outcome(request, 'pending') for request in requests}
    # SQL1 未取得的行统一保持 pending，不能将 SKIP LOCKED / 缺行冒作 active。
    with common.settlement_scope(domain, deadline=deadline):
        with permits.postgres.connect(domain.database_url, row_factory=dict_row, deadline=deadline) as connection:
            locked = entities.rows(connection, _permit_locks(_values(requests)), permit_schema=domain.permit_schema)
            selected = _locked_candidates(locked, requests, results, domain)
            if selected:
                # SQL2 必须在取锁后另起语句，不能复用 SQL1 等锁前的 Receipt 快照。
                receipts = entities.rows(connection, _receipt_rows(_values(selected)))
                selected = _with_receipts(receipts, selected, results)
            if selected:
                _write_handoffs(connection, selected)  # SQL3，缺失结果不提前授予归还。
                # SQL4 必须使用新快照，看见 Handoff trigger 新增阻断或改动 Permit。
                _release_selected(connection, selected, results, domain)
                # 也核提前分流成员与 UPDATE trigger 的跨成员副作用，绝不返回过时 active。
                _final_validate(connection, requests, locked, selected, results, domain)
    return tuple(results[request['request_id']] for request in requests)
