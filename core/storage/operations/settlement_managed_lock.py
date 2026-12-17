"""正常受管终态的单候选依赖锁；回执及租约仍在锁后另取新快照。"""
from collections.abc import Mapping

from sqlalchemy import Text, cast, func, select

from core.storage import records
from core.storage.operations import common
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_bulk_models import OperationRunLink as Link, OperationTargetRound as Target
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.record_entities import record_model


class _Fallback(Exception):
    """保存点内撤销已取得的部分锁，再沿原入口处理历史形态。"""


def _request_matches(intent, origin):
    payload = intent.payload
    return (intent.kind == 'terminal' and payload.get('status') == 'success'
        and 'diagnostic' not in payload and not payload.get('force_terminate') and not payload.get('error')
        and origin.get('lease_requirement') == 'final' and bool(origin.get('lease_token'))
        and bool(origin.get('task_uuid')))


def _statement(origin):
    account = record_model(records.ACCOUNTS, schema='record')
    source = select(Run.id, Run.run_uuid, Run.execution_id, Run.account_id, Run.task_id,
        Run.resource_family, Run.data).where(Run.id == int(origin['run_id'])).cte('terminal_located_run') \
        .prefix_with('MATERIALIZED')
    target = select(*entities.columns(Target), source.c.id.label('_located_run_id'),
        source.c.run_uuid.label('_located_run_uuid'), source.c.execution_id.label('_located_execution'),
        source.c.account_id.label('_located_account'), source.c.task_id.label('_located_task'),
        source.c.resource_family.label('_located_family'), Link.task_id.label('_link_task'),
        Link.run_id_snapshot.label('_link_snapshot'),
    ).select_from(Target).join(Link, Link.target_round_id == Target.id).join(source,
        (Link.run_id == source.c.id) & (Link.run_id_snapshot == source.c.id),
    ).where(Link.relation.in_(('owned_root', 'owned_child', 'owned_continuation')),
        cast(Target.id, Text) == source.c.data['bulk_target_round_id'].astext,
    ).with_for_update(of=Target).cte('terminal_target_lock').prefix_with('MATERIALIZED')
    locked_account = select(account.id.label('_locked_account'), *target.c).select_from(account).join(
        target, account.id == target.c._located_account,
    ).with_for_update(of=account).cte('terminal_account_lock').prefix_with('MATERIALIZED')
    task = select(Task.id.label('_locked_task'), Task.last_run_id, Task.task_type,
        Task.parent_task_id, Task.email_snapshot, Task.trigger, Task.task_uuid.label('_task_uuid'),
        Task.data.label('_task_data'), *locked_account.c,
    ).select_from(Task).join(locked_account, Task.id == locked_account.c._located_task) \
        .with_for_update(of=Task).cte('terminal_task_lock').prefix_with('MATERIALIZED')
    run = select(*entities.columns(Run), task.c.last_run_id, task.c.task_type, task.c.parent_task_id,
        task.c.email_snapshot, task.c.trigger, task.c._task_uuid, task.c._task_data,
        task.c._locked_account, task.c._locked_task, task.c._located_run_uuid,
        task.c._located_execution, task.c._located_family, task.c._link_task, task.c._link_snapshot,
        task.c.id.label('_target_id'),
    ).select_from(Run).join(task, Run.id == task.c._located_run_id).where(
        Run.run_uuid == task.c._located_run_uuid, Run.execution_id == task.c._located_execution,
        Run.account_id == task.c._locked_account, Run.task_id == task.c._locked_task,
        Run.resource_family == task.c._located_family,
        Run.data['bulk_target_round_id'].astext == cast(task.c.id, Text),
    ).with_for_update(of=Run).cte('terminal_run_lock').prefix_with('MATERIALIZED')
    # 每层至多一行且只锁本表；下层必须消费上层，不能把独立 CTE 在末尾拼接。
    return select(*run.c, *(target.c[column.key].label('_managed_' + column.key)
        for column in entities.columns(Target)), func.current_setting('transaction_isolation').label('_isolation')) \
        .select_from(run).join(target, target.c.id == run.c._target_id)


def _context(rows, origin):
    if len(rows) != 1:
        raise _Fallback()
    row = rows[0]
    target = {column.key: row['_managed_' + column.key] for column in entities.columns(Target)}
    data, task_data = common._decode(row.get('data')), common._decode(row.get('_task_data'))
    if (row['_isolation'] != 'read committed' or row.get('source_system') != 'native_operations'
            or row.get('task_type') != 'plan_check' or row.get('resource_family') != 'openai_interactive'
            or row.get('status') not in {'running', 'cancelling', 'settling'}
            or row.get('last_run_id') != row.get('id') or row.get('parent_task_id')
            or row.get('_task_uuid') != origin.get('task_uuid')
            or str(row.get('run_uuid')) != str(origin['run_uuid'])
            or str(row.get('execution_id')) != str(origin['execution_id'])
            or row.get('_locked_account') != row.get('account_id')
            or row.get('_locked_task') != row.get('task_id')
            or row.get('_link_task') != row.get('task_id') or row.get('_link_snapshot') != row.get('id')
            or not isinstance(data, Mapping) or not isinstance(task_data, Mapping)
            or not isinstance(common._decode(row.get('progress_steps')), Mapping)
            or str(data.get('bulk_target_round_id')) != str(target['id'])
            or {'remote_intent', 'remote_receipt'}.intersection(data)
            or {'source_job_id', 'registration_run_id'}.intersection(task_data)):
        raise _Fallback()
    run = {key: value for key, value in row.items() if not key.startswith('_')}
    run.update({key: row[key] for key in ('_task_uuid', '_task_data')})
    return target, run


def _try_lock_managed_origin(conn, intent, origin):
    """仅减少正常形态的锁往返；返回值不证明回执不存在或租约仍有效。"""
    if not _request_matches(intent, origin):
        return None
    try:
        with conn.transaction():
            return _context(entities.rows(conn, _statement(origin)), origin)
    except _Fallback:
        # 正常退出保存点会保留部分锁，必须抛出后在此捕获，才允许旧入口重新取锁。
        return None
