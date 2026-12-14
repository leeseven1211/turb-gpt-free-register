"""批量命令的 Durable Worker；业务写入和完整块回执在同一事务提交。"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from contextlib import nullcontext
from dataclasses import asdict, dataclass
import json
import logging
import threading
from typing import Any

from . import task_gateway
from .bulk_mutations import execute_chunked_bulk, normalize_bulk_targets
from .bulk_mutation_payloads import (
    _chunk_items,
    _digest,
    _json_value,
    _operation_name,
    _receipt_value as _receipt_value,
    _sensitive_name,
)
from .contracts import BulkItemResult
from .phase_reporting import report_phase
from .runtime import OperationAccountDeactivated, OperationCancelled
from .diagnostics.adapters.aggregates import command_observation, problem
from .task_gateway import OperationResult
from core.storage.operations import bulk_mutations as commands

TASK_TYPE = 'bulk_mutation'
_SOURCE_SYSTEM = 'native_operations'
_MAX_TARGETS = 100_000
_HANDLER_LOCK = threading.RLock()
_RUNTIME_REGISTERED = False
logger = logging.getLogger(__name__)


class BulkChunkFailed(RuntimeError):
    """领域明确拒绝整块；技术故障不得使用该业务失败标记。"""


@dataclass(frozen=True)
class _Definition:
    parameter_allowlist: frozenset[str]
    chunk_size: int


@dataclass(frozen=True)
class _Handler:
    callback: Callable[..., Any]
    after_commit: Callable[..., Any] | None = None


_DEFINITIONS: dict[str, _Definition] = {}
_HANDLERS: dict[str, _Handler] = {}


def registered_bulk_mutation_operations() -> tuple[str, ...]:
    with _HANDLER_LOCK:
        return tuple(sorted(_HANDLERS))


def register_runtime_handler() -> bool:
    global _RUNTIME_REGISTERED
    with _HANDLER_LOCK:
        if _RUNTIME_REGISTERED and TASK_TYPE in task_gateway.registered_operation_types():
            return False
        from . import concurrency
        concurrency.register_admission_alias(TASK_TYPE, 'maintenance_check')
        task_gateway.register_operation_handler(TASK_TYPE, _handle_claimed_bulk_mutation,
            source_systems=(_SOURCE_SYSTEM,), config_allowlist=())
        _RUNTIME_REGISTERED = True
        return True


def register_bulk_mutation_definition(operation: str, _handler=None, *,
        parameter_allowlist: Iterable[str] = (), chunk_size: int = 500, after_commit=None) -> None:
    """Install the acceptance contract and discard execution callbacks."""
    name = _operation_name(operation)
    if type(chunk_size) is not int or not 1 <= chunk_size <= 500:
        raise ValueError('invalid_bulk_chunk_size')
    allowed = frozenset(parameter_allowlist)
    if any(not isinstance(key, str) for key in allowed):
        raise TypeError('bulk_parameter_allowlist_must_be_strings')
    with _HANDLER_LOCK:
        _DEFINITIONS[name] = _Definition(allowed, chunk_size)


def register_bulk_mutation_handler(operation: str, handler: Callable[..., Any], *,
        parameter_allowlist: Iterable[str] = (), chunk_size: int = 500,
        after_commit: Callable[..., Any] | None = None) -> None:
    """handler 固定接收 ``(chunk, parameters, *, conn)``，连接由块事务拥有。"""
    if not callable(handler):
        raise TypeError('bulk_handler_not_callable')
    if after_commit is not None and not callable(after_commit):
        raise TypeError('bulk_after_commit_not_callable')
    name = _operation_name(operation)
    with _HANDLER_LOCK:
        register_bulk_mutation_definition(name, parameter_allowlist=parameter_allowlist, chunk_size=chunk_size)
        _HANDLERS[name] = _Handler(handler, after_commit)


def submit_bulk_mutation(operation: str, targets: Iterable[object], parameters: Mapping[str, Any] | None,
        *, idempotency_key: str, trigger: str, conn=None) -> dict[str, Any]:
    """完整命令与 durable task/run 在同一事务内创建；同键异内容显式冲突。"""
    name = _operation_name(operation)
    with _HANDLER_LOCK:
        definition = _DEFINITIONS.get(name)
    if definition is None:
        raise ValueError('bulk_handler_not_registered')
    if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 200:
        raise ValueError('invalid_idempotency_key')
    if parameters is not None and not isinstance(parameters, Mapping):
        raise TypeError('bulk_parameters_must_be_mapping')
    supplied = parameters or {}
    if set(supplied) - definition.parameter_allowlist:
        raise ValueError('bulk_parameter_not_allowed')
    if any(not isinstance(key,str) or _sensitive_name(key) for key in supplied):
        raise ValueError('bulk_sensitive_field')
    # note 属于用户明确提交的业务内容；完整保存，不复制到日志或回执。
    safe_parameters = {key:_json_value(value,business_text=key=='note') for key,value in supplied.items()}
    if isinstance(targets, (str, bytes, Mapping)) or not isinstance(targets, Iterable):
        raise TypeError('bulk_targets_must_be_iterable')
    raw = []
    for value in targets:
        raw.append(_json_value(value))
        if len(raw) > _MAX_TARGETS:
            raise ValueError('bulk_target_limit_exceeded')
    normalized = normalize_bulk_targets(raw, max_targets=_MAX_TARGETS)
    request_hash = _digest([name,idempotency_key.strip()])
    canonical_targets = sorted({_digest(value):value for value in raw}.values(),
        key=lambda value:json.dumps(value,sort_keys=True,ensure_ascii=False))
    payload_hash = _digest({'operation':name,'targets':canonical_targets,'parameters':safe_parameters})
    commands.init()
    supplied_connection = conn is not None
    with nullcontext(conn) if supplied_connection else task_gateway._operation()._connect() as conn:
        command, reused = commands.create_command(operation=name, request_key_hash=request_hash,
            payload_hash=payload_hash,input_targets=raw,targets=list(normalized.targets),
            parameters=safe_parameters,chunk_size=definition.chunk_size,
            duplicate_count=normalized.duplicate_count,conn=conn)
        command_id = int(command['id'])
        submitted = task_gateway.submit_durable_operation(task_type=TASK_TYPE, account_id=None, email='',
            trigger=str(trigger or 'manual'), source_system=_SOURCE_SYSTEM,
            source_id=f'bulk-command:{command_id}', idempotency_key=request_hash,
            resource_family='bulk_mutation', data={'bulk_mutation':True,'command_id':command_id,'operation':name},
            dispatch=False, conn=conn)
        if not submitted.get('accepted') or not submitted.get('task_id'):
            raise RuntimeError('bulk_durable_submission_failed')
        commands.attach_task(command_id, submitted['task_id'], conn=conn)
    # 外层事务提交后由调用方通知，不能在清单尚未提交时提前唤醒 worker。
    if not reused and not supplied_connection:
        task_gateway.notify_dispatch()
    return {**submitted,'command_id':command_id,'operation':name,'reused':reused,'busy':False}


def run_bulk_mutation(run_id: int) -> dict[str, Any]:
    """校验类型和来源后，才允许共享 gateway 认领批量命令。"""
    run = task_gateway._operation().get_run(int(run_id))
    if not run:
        return {'status':'not_claimed','run_id':int(run_id)}
    if (run.get('task_type') != TASK_TYPE or run.get('source_system') != _SOURCE_SYSTEM
            or not isinstance(run.get('data'), Mapping) or not run['data'].get('command_id')):
        return {'status':'not_bulk_mutation','run_id':int(run_id)}
    register_runtime_handler()
    return task_gateway._execute_operation_handler(TASK_TYPE, int(run_id))


def _retryable_storage_error(error: Exception) -> bool:
    """只将连接与事务竞争等明确基础设施错误延期；契约错误形成稳定回执。"""
    import psycopg
    from psycopg_pool import PoolTimeout
    if isinstance(error,(psycopg.OperationalError,psycopg.InterfaceError,PoolTimeout,
            ConnectionError,TimeoutError)):
        return True
    return getattr(error,'sqlstate',None) in {
        '40001', '40P01', '55P03', '57014',  # 序列化、死锁、锁超时、语句超时
    }


def _checkpoint(context) -> None:
    context.checkpoint()
    execution = getattr(context, '_execution', None)
    if execution is not None:
        from . import concurrency
        if not concurrency.validate_execution(execution):
            raise task_gateway.OperationLeaseLost('bulk_execution_permit_lost')


def _handle_claimed_bulk_mutation(context) -> OperationResult:
    data = context.run.get('data') or {}
    if (context.run.get('task_type') != TASK_TYPE or context.run.get('source_system') != _SOURCE_SYSTEM
            or not data.get('command_id')):
        raise PermissionError('bulk_command_identity_mismatch')
    commands.init()
    command_id = int(data['command_id'])
    command = commands.get_command(command_id)
    name = command['operation']
    with _HANDLER_LOCK:
        spec = _HANDLERS.get(name)
    if spec is None:
        report_phase(context.report, stage='bulk_mutation', state='failed',
            message='批量操作 handler 未注册', detail={'command_id':command_id,
                'operation':name,'reason_code':'bulk_handler_not_registered'})
        return OperationResult.failed('批量操作 handler 未注册',
            {'command_id':command_id,'operation':name,'reason_code':'bulk_handler_not_registered'},
            diagnostic={'primary': problem('bulk_handler_not_registered', component='runtime', stage='bulk_mutation')})
    control_errors = (OperationCancelled, OperationAccountDeactivated, task_gateway.OperationLeaseLost,
        task_gateway.OperationLeaseUnavailable,
        PermissionError, *task_gateway.SETTLEMENT_CONTROL_ERRORS)
    receipts = {}
    outcomes = []
    total_chunks = (len(command['targets']) + command['chunk_size'] - 1) // command['chunk_size']
    report_phase(context.report, stage='bulk_mutation', state='running',
        message='开始执行批量命令', detail={'command_id':command_id,'operation':name,
            'target_count':len(command['targets']),'chunk_count':total_chunks})
    for index in range(total_chunks):
        _checkpoint(context)
        def apply(chunk, parameters, *, conn):
            return _chunk_items(chunk, spec.callback(chunk, parameters, conn=conn))
        try:
            items, reused, outcome = commands.execute_chunk(command_id,index,run_id=context.run_id,
                execution_id=context.execution_id,apply_chunk=apply,parameters=command['parameters'])
        except control_errors:
            raise
        except Exception as error:
            if _retryable_storage_error(error):
                logger.warning('批量块基础设施异常，保留重试：command_id=%s chunk_index=%s error_type=%s',
                    command_id,index,type(error).__name__)
                return context.defer(delay_seconds=1,reason='bulk_storage_retry',stage='bulk_mutation')
            # 原异常事务已经回滚；确定性应用错误与明确领域拒绝保存稳定失败，
            # 文案不复制异常消息，避免把敏感参数带入持久诊断或日志。
            reason = 'bulk_chunk_failed' if isinstance(error,BulkChunkFailed) else 'bulk_handler_error'
            error_type = type(error).__name__
            def failure(chunk, parameters, *, conn):
                return [asdict(BulkItemResult(key, 'failed', reason, '当前分块执行失败',
                                              {'exception_type': error_type})) for key in chunk]
            try:
                items, reused, outcome = commands.execute_chunk(command_id,index,run_id=context.run_id,
                    execution_id=context.execution_id,apply_chunk=failure,parameters=command['parameters'],
                    outcome='failed' if reason=='bulk_chunk_failed' else 'handler_error')
            except control_errors:
                raise
            except Exception as receipt_error:
                if _retryable_storage_error(receipt_error):
                    return context.defer(delay_seconds=1,reason='bulk_storage_retry',stage='bulk_mutation')
                raise
        outcomes.append(outcome)
        if spec.after_commit is not None:
            start = index * command['chunk_size']
            chunk = tuple(command['targets'][start:start + command['chunk_size']])
            try:
                # 已提交块重入也重发幂等导出调度，补偿提交后进程退出的通知缺口。
                spec.after_commit(chunk, command['parameters'], items)
            except control_errors:
                raise
            except Exception:
                logger.warning('批量命令提交后通知暂未完成：command_id=%s chunk_index=%s',command_id,index)
        receipts.update({item['key']:item for item in items})
        if not reused:
            # 分块提交不代表整个批次完成；最终状态只由完整回执确认。
            try:
                context.report(stage='bulk_mutation', state='running', event_type='bulk.chunk.completed',
                    message=f'批量分块 {index + 1} 已提交', detail={'command_id':command_id,'chunk_index':index,
                        'requested_count':len(items),'updated_count':sum(item['status']=='updated' for item in items),
                        'skipped_count':sum(item['status']=='skipped' for item in items),
                        'failed_count':sum(item['status']=='failed' for item in items)})
            except control_errors:
                raise
            except Exception:
                logger.warning('批量命令摘要事件暂未写入：command_id=%s chunk_index=%s',command_id,index)
    _checkpoint(context)
    # 此处只合并已经提交的回执，不调用业务 handler，控制异常不进入宽泛分块捕获。
    result = execute_chunked_bulk(name,command['input_targets'],
        lambda chunk:[receipts[key] for key in chunk],max_targets=_MAX_TARGETS,
        chunk_size=command['chunk_size'],idempotency_key=command['request_key_hash'])
    complete = {**asdict(result),'command_id':command_id}
    complete['chunks'] = [{**chunk,'status':'failed' if outcomes[index] in {'failed','handler_error'} else outcomes[index],
        **({'reason_code':'bulk_chunk_failed'} if outcomes[index]=='failed' else
            {'reason_code':'bulk_handler_error'} if outcomes[index]=='handler_error' else {})}
        for index,chunk in enumerate(complete['chunks'])]
    commands.save_result(command_id,complete,run_id=context.run_id,execution_id=context.execution_id)
    summary = {key:value for key,value in complete.items() if key not in {'items','chunks'}}
    summary['chunk_count'] = total_chunks
    status = ('partial_success' if result.updated_count else 'failed') if result.failed_count else 'success'
    report_phase(context.report, stage='bulk_mutation', state='failed' if result.failed_count else 'success',
        message='批量命令执行完成，存在失败目标' if result.failed_count else '批量命令执行完成',
        detail={**summary,'result_status':status})
    return OperationResult(status,summary,'批量命令执行完成', diagnostic=command_observation(
        context, command_id, complete['items'], stage='bulk_mutation'))


__all__ = ['TASK_TYPE','register_runtime_handler','register_bulk_mutation_definition','register_bulk_mutation_handler',
    'registered_bulk_mutation_operations','submit_bulk_mutation','run_bulk_mutation','BulkChunkFailed']
