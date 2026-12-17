"""正常受管终态的有限集合事务；确认整笔提交后才返回对齐结果。"""
from collections import defaultdict
from uuid import uuid4
import time

from sqlalchemy import and_, or_, select

from core.operations.settlement_contracts import SettlementIntent
from core.storage import postgres
from core.storage.orm import runtime_access as entities
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt
from . import common
from .managed_terminal_chains import _refresh_many
from .managed_terminal_errors import _stage_contexts
from .managed_terminal_locks import _Fallback, _lock, _validate_leases
from .managed_terminal_resources import _fresh_resources, _lock_resources
from .managed_terminal_writes import _write
from .settlement_identity import _identity, _protocol, _thaw, _verify_domain_cur, _verify_domain_identity
from .settlement_managed_lock import _request_matches
from .settlement_receipt_ack import _acknowledgement
from .settlement_receipts import _obligations
from .terminal_errors import legacy_terminal_error_fields


def _receipt_statement(candidates, domain):
    predicates = []
    for intent, origin in candidates.values():
        predicates.extend((Receipt.transition_id == str(intent.transition_id),
            and_(Receipt.run_uuid == str(origin['run_uuid']), Receipt.execution_id == str(origin['execution_id'])),
            and_(Receipt.run_uuid == str(origin['run_uuid']), Receipt.transition_kind == 'terminal')))
    return select(*entities.columns(Receipt)).where(Receipt.domain_id == str(domain.domain_id),
        or_(*predicates)).order_by(Receipt.id)


def _receipt_rows(connection, candidates, domain):
    rows = entities.rows(connection, _receipt_statement(candidates, domain))
    return {index: [row for row in rows if str(row['transition_id']) == str(intent.transition_id)
        or (str(row['run_uuid']) == str(origin['run_uuid']) and (
            str(row['execution_id']) == str(origin['execution_id']) or row['transition_kind'] == 'terminal'))]
        for index, (intent, origin) in candidates.items()}


def _preflight(intents, domain):
    if not isinstance(intents, (list, tuple)) or not 1 <= len(intents) <= 8:
        raise ValueError('受管终态集合必须包含一至八个意图')
    _verify_domain_identity(domain)
    candidates = {}
    for index, intent in enumerate(intents):
        if not isinstance(intent, SettlementIntent):
            continue
        try:
            origin = _identity(intent, domain)
            if _request_matches(intent, origin):
                candidates[index] = intent, origin
        except (ValueError, TypeError, KeyError, _protocol().OperationSettlementFenced):
            # 本项由自身原入口分类，不将坏输入的永久错误传播给同组健康账号。
            continue
    return candidates


def _write_values(connection, locked, resources):
    by_run = defaultdict(list)
    for row in resources.values():
        by_run[row['run_id']].append(row['id'])
    pairs = []
    for item in locked.values():
        payload, run = _thaw(item.intent.payload), item.run
        summary = dict(payload.get('result_summary') or {})
        summary.update(task_type=str(run['task_type']), task_id=int(run['task_id']), run_id=int(run['id']))
        pairs.append((run, summary))
    contexts = _stage_contexts(connection, pairs)
    result = []
    for item, (run, summary) in zip(locked.values(), pairs):
        payload = _thaw(item.intent.payload)
        fields, failure = legacy_terminal_error_fields(None, str(run['task_type']), 'success', summary, contexts[run['id']])
        summary.update(failure)
        result.append(dict(run_id=run['id'], run_uuid=run['run_uuid'], execution_id=run['execution_id'],
            task_id=run['task_id'], task_uuid=run['_task_uuid'], account_id=run['account_id'],
            resource_family=run['resource_family'], lease_token=str(item.origin['lease_token']),
            task_type=run['task_type'], summary=summary, failure=failure, event_uuid=uuid4().hex,
            error_category=fields[0], error_code=fields[1], error_message=fields[2],
            message=payload.get('message') or fields[2] or 'Codex 凭证已确认并保存',
            resource_ids=by_run[run['id']]))
    return result


def _new_receipts(connection, locked, resources, domain):
    from .managed_terminal_receipts import _write_many
    from . import projection
    results = _write(connection, _write_values(connection, locked, resources))
    with connection.cursor() as cursor:
        projection._refresh_batches(cursor, {item.run['batch_id'] for item in locked.values()})
    run_ids = [item.run['id'] for item in locked.values()]
    fresh = _fresh_resources(connection, run_ids, resources)
    by_run = defaultdict(list)
    for row in fresh:
        by_run[row['run_id']].append(row)
    _refresh_many(connection, [item.target for item in locked.values()])
    values = [dict(intent=item.intent, origin=item.origin, run=result,
        original_permit=item.permit, obligations=_obligations(item.intent),
        resources=by_run[item.run['id']], current_task_run_id=item.run['last_run_id'])
        for item, result in zip(locked.values(), results)]
    return _write_many(connection, values, domain=domain)


def _transaction(connection, candidates, outcomes, domain):
    if not candidates:
        return
    remaining = dict(candidates)
    for index, rows in _receipt_rows(connection, remaining, domain).items():
        intent, origin = remaining[index]
        try:
            receipt = _acknowledgement(rows, intent, origin)
        except (_protocol().OperationSettlementConflict, _protocol().OperationSettlementFenced, ValueError):
            del remaining[index]
            continue
        if receipt is not None:
            outcomes[index] = {'receipt': receipt}
            del remaining[index]
    if not remaining:
        return
    try:
        with connection.transaction():
            locked = _lock(connection, remaining, domain=domain)
            # 锁后新语句必须先处理重放，再检查活动状态与租约。
            if any(_receipt_rows(connection, remaining, domain).values()):
                raise _Fallback()
            resources = _lock_resources(connection, [item.run['id'] for item in locked.values()])
            if not _validate_leases(connection, locked):
                raise _Fallback()
    except _Fallback:
        return
    with connection.cursor() as cursor:
        _verify_domain_cur(cursor, domain)
    inserted = _new_receipts(connection, locked, resources, domain)
    found = _receipt_rows(connection, remaining, domain)
    for index, (intent, origin) in remaining.items():
        try:
            receipt = _acknowledgement(found[index], intent, origin)
        except (_protocol().OperationSettlementConflict, _protocol().OperationSettlementFenced) as exc:
            raise _protocol().OperationSettlementPending('终态集合写入回执未通过完整确认') from exc
        if receipt is None:
            raise RuntimeError('受管终态集合缺少持久回执确认')
        receipt['blocking_count_hint'] = inserted[int(origin['run_id'])]['blocking_count_hint']
        outcomes[index] = {'receipt': receipt}


def submit_managed_terminals(intents, *, domain, deadline):
    """只读预筛不授予权限；任何写后失败或未知提交均不得返回成功前缀。"""
    candidates = _preflight(intents, domain)
    outcomes = [{'fallback': True} for _ in intents]
    if not domain.operation_schema == domain.permit_schema == postgres.schema_name():
        return tuple(outcomes)
    commit_started = False
    try:
        with common.settlement_scope(domain, deadline=deadline), common._connect() as connection:
            _transaction(connection, candidates, outcomes, domain)
            if time.monotonic() >= deadline:
                raise TimeoutError('终态集合提交截止时间已到')
            commit_started = True
            connection.commit()
    except Exception as exc:
        if commit_started:
            exc.commit_uncertain = True
        raise
    return tuple(outcomes)
