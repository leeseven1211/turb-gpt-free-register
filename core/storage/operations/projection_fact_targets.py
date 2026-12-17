"""按集合确认注册事实的当前目标；有任何差异时保留原有单任务同步。"""
from __future__ import annotations

from sqlalchemy import Text, cast, func, or_, select
from sqlalchemy.orm import Bundle, aliased

from core.operations import run_log
from core.operations.stages import normalize_stage
from core.storage import records
from core.storage.operations import common, projection_orm as orm
from core.storage.operations.projection_event_writer import _same_detail, write_events
from core.storage.operations.projection_registration_attempt import (
    _attempt_delta, _incoming_attempt, _next_registration_actions,
)
from core.storage.operations.projection_registration_run import registration_progress_events
from core.storage.orm.array_predicates import array_member
from core.storage.orm.operation_entities import OperationBatch as Batch, OperationRun as Run, OperationTask as Task
from core.storage.orm.projection_entities import OperationProjectionQueue as Queue
from core.storage.orm.record_entities import AccountIdentity as Account, MODELS
from core.storage.orm.registration_entities import RegistrationFact as Attempt, RegistrationRun as SourceRun
from core.storage.registration.projection_pending import Pending

Job = MODELS['registration_jobs']


class FactTargetChanged(RuntimeError):
    """读取后新增了账号绑定或待办。回滚本次补差，交还原有来源同步。"""


def _targets(job_ids):
    root = func.coalesce(Job.root_job_id, Job.id)
    root_key = cast(root, Text)
    native, parent = aliased(Run), aliased(Task)
    job_pending = select(Pending.id).where(Pending.kind == 'job', Pending.source_id == Job.id)
    other_run = select(native.id).where(
        native.task_id == Task.id, native.source_system.is_distinct_from('registration_jobs'),
    )
    parent_task = select(parent.id).where(
        parent.id == Task.root_task_id, parent.id == Task.parent_task_id,
        parent.source_system == 'registration_chains', parent.source_id == root_key + ':registration',
    )
    # 旧 Job 允许邮件地址反查。出现这种候选时仍由原路径确定最新账号及版本。
    email_match = select(Account.id).where(func.lower(Account.email) == func.lower(Job.email))
    return select(
        Bundle('job', Job.id, *(getattr(Job, key) for key in records.JOBS.promoted), Job.data),
        Bundle('attempt', Attempt.id, Attempt.root_job_id, Attempt.account_id, Attempt.email_snapshot,
               Attempt.checkpoint, Attempt.remote_identity_state, Attempt.remote_account_state,
               Attempt.local_account_state, Attempt.target_status, Attempt.updated_at, Attempt.completed_at, Attempt.data),
        Bundle('task', Task.id, Task.current_stage, Task.next_actions, Task.completed_at, Task.error_category,
               Task.error_code, Task.error_message, Task.data),
        Bundle('run', Run.id, Run.run_no, Run.progress_stage, Run.started_at, Run.completed_at, Run.duration_ms,
               Run.error_category, Run.error_code, Run.error_message, Run.result_summary, Run.log_file,
               Run.progress_steps, Run.data),
        Bundle('batch', Batch.requested_count, Batch.created_at, Batch.title, Batch.batch_type, Batch.data),
    ).select_from(Job).join(Attempt, Attempt.id == Job.attempt_id).join(
        SourceRun, SourceRun.job_id == Job.id,
    ).join(Run, (Run.source_system == 'registration_jobs') & (Run.source_id == cast(Job.id, Text))).join(
        Task, Task.id == Run.task_id,
    ).join(Batch, Batch.id == Task.batch_id).join(Queue, Queue.batch_id == Batch.id).where(
        array_member(Job.id, job_ids), ~job_pending.exists(), ~other_run.exists(),
        Job.job_uuid != '', Job.execution_id != '', Job.batch_id != '',
        Job.job_type.in_(('registration', 'registration_resume')),
        Job.status.in_(('running', 'success', 'partial_success', 'failed')),
        SourceRun.status == Job.status, SourceRun.execution_id == Job.execution_id,
        SourceRun.attempt_id == Attempt.id,
        or_(SourceRun.result_summary.is_(None), func.jsonb_typeof(SourceRun.result_summary) == 'object'),
        SourceRun.result_summary['outcome'].astext.is_distinct_from('request_unknown'),
        Attempt.root_job_id == root, Attempt.source_root_job_id == root,
        Attempt.root_task_id == Task.root_task_id, Attempt.account_id.is_not_distinct_from(Job.account_id),
        or_((Job.status == 'running') & (Attempt.active_execution_id == Job.execution_id),
            (Job.status != 'running') & Attempt.active_execution_id.is_(None)),
        or_(Job.account_id.is_not(None), Job.email.is_(None), Job.email == '', ~email_match.exists()),
        Task.source_system == 'registration_chains', Task.source_id == root_key + ':' + Job.job_type,
        Task.task_type == Job.job_type, Task.attempt_id == Attempt.id,
        Task.target_type == 'registration_attempt', Task.target_id == Attempt.id,
        Task.account_id.is_not_distinct_from(Job.account_id),
        Task.email_snapshot.is_not_distinct_from(Attempt.email_snapshot),
        Task.target_status == Attempt.target_status, Task.status == Job.status, Task.last_run_id == Run.id,
        or_((Job.job_type == 'registration') & (Task.root_task_id == Task.id),
            (Job.job_type == 'registration_resume') & parent_task.exists()),
        Run.status == Job.status, Run.execution_id == Job.job_uuid, Run.cancel_requested_at.is_(None),
        ~Task.data.has_key('completion_handoff'), ~Run.data.has_key('completion_handoff'),
        Batch.source_system == 'registration_batches', Batch.source_id == Job.batch_id,
    ).order_by(Job.id).with_for_update(
        # 同时固定来源、身份和目标，不等候正在更新的行，也不锁批次或队列。
        of=[Job, Attempt, SourceRun, Task, Run], read=True, skip_locked=True,
    )


def _accounts(cur, ids):
    if not ids:
        return {}

    def present(key):
        return func.nullif(func.btrim(Account.data[key].astext), '').is_not(None).label(key)

    statement = select(
        Account.id, Account.email, Account.deactivated, Account.account_status_text.label('account_status'),
        Account.codex_status, Account.codex_credential_state, Account.plan_check_status,
        Account.account_has_access_token.label('access_token'), Account.data['extra_json'].label('extra_json'),
        *(present(key) for key in ('account_password', 'login_password', 'registration_password', 'totp_secret')),
    ).where(
        array_member(Account.id, ids), func.jsonb_typeof(Account.data) == 'object',
        ~Account.data.has_key('deactivated'),
    ).order_by(Account.id).with_for_update(read=True, skip_locked=True)
    accounts = {}
    for item in orm.execute_rows(cur, statement):
        # 完整行读取会移除派生列。旧值与账号状态矛盾或仅凭 Codex 失效时，不能改变目标判断。
        if item['deactivated'] != (item['account_status'] == 'deactivated'):
            continue
        extra = item['extra_json']
        if extra is not None and not isinstance(common._decode(extra), dict):
            continue
        accounts[item['id']] = item
    return accounts


def _contains(current, incoming):
    return isinstance(current, dict) and all(
        key in current and _same_detail(current[key], value) for key, value in common._scrub(incoming).items()
    )


def _same_metadata(job, root, task, run, batch):
    source = job['batch_id']
    if source.strip() != source or batch.requested_count < max(0, int(job.get('batch_size') or 1)):
        return False
    created = common._legacy_registration_timestamp(job['created_at'])
    if not created or not batch.created_at or batch.created_at > created:
        return False
    if not _contains(batch.data, {'legacy_batch_id': source, 'workers': job.get('batch_workers')}):
        return False
    if not job.get('parent_job_id') and root == job['id']:
        identity = ('registration', '注册批次') if job['job_type'] == 'registration' else ('retry', '注册补跑批次')
        if (batch.batch_type, batch.title) != identity:
            return False
    elif batch.batch_type not in {'registration', 'retry'}:
        return False
    route = max(1, int(job.get('route_attempt_no') or 1))
    context = {'route_attempt_no': route, 'selected_route_attempt_no': route}
    if isinstance(job.get('config_snapshot'), dict):
        context['config_snapshot'] = job['config_snapshot']
    return _contains(task.data, {
        **context, 'legacy_root_job_id': root, 'latest_legacy_job_id': job['id'],
    }) and _contains(run.data, {
        **context, 'legacy_job_id': job['id'], 'parent_job_id': job.get('parent_job_id'),
        'route_attempts': job.get('route_attempts') or [], 'failure_stage': job.get('failure_stage'),
    })


def _same_projection(job, account, attempt, task, run, batch):
    root, kind, status = attempt.root_job_id, job['job_type'], job['status']
    incoming = _incoming_attempt(root, job, account)
    delta = _attempt_delta(attempt._mapping, incoming, status)
    # 心跳和收尾可在 Job 落库后单独推进时间，不应因迟到事实把时间调回去。
    if delta and not (delta.keys() == {'updated_at'} and attempt.updated_at >= delta['updated_at']):
        return False
    if not _same_metadata(job, root, task, run, batch):
        return False
    started = common._legacy_registration_timestamp(job.get('started_at'))
    completed = common._legacy_registration_timestamp(job.get('completed_at'))
    if (completed is None) != (status == 'running') or task.completed_at != completed:
        return False
    if (run.started_at, run.completed_at, run.duration_ms) != (started, completed, common._duration(started, completed)):
        return False
    stage = normalize_stage(job.get('progress_stage'))
    if task.current_stage != stage or run.progress_stage != stage:
        return False
    errors = common._error_fields(job.get('error_message'), stage=str(job.get('progress_stage') or ''),
                                  task_type=kind, result_summary={}, task_status=status)
    if any((item.error_category, item.error_code, item.error_message) != errors for item in (task, run)):
        return False
    actions = _next_registration_actions(
        job, account, attempt.target_status, remote_identity_state=attempt.remote_identity_state,
        remote_account_state=attempt.remote_account_state,
    )
    summary = {'account_id': job['account_id'], 'retry_action': job.get('retry_action')}
    if not _same_detail(task.next_actions, common._scrub(actions)) or not _same_detail(
        run.result_summary, common._scrub(summary),
    ):
        return False
    log = str(job.get('log_file') or '').strip() or run_log.build_path(
        task_uuid=common._uuid('task', f'registration_chains:{root}:{kind}'), run_no=run.run_no,
        run_uuid=common._uuid('run', f"registration_jobs:{job['id']}"),
    )
    return run.log_file == log and _same_detail(run.progress_steps, common._scrub(job.get('progress_steps') or {}))


def _check_new_bindings(cur, stable):
    # 共享锁可固定已存在的行，但不能固定空结果。提交前用新快照检查新增的邮件绑定和独立待办。
    pending = select(Pending.id).where(Pending.kind == 'job', Pending.source_id == Job.id)
    email = select(Account.id).where(func.lower(Account.email) == func.lower(Job.email))
    changed = select(Job.id).where(
        array_member(Job.id, stable),
        or_(pending.exists(), Job.account_id.is_(None) & (Job.email != '') & email.exists()),
    ).limit(1)
    if orm.execute_rows(cur, changed):
        raise FactTargetChanged('注册事实回放期间新增了来源绑定')


def replay_stable_targets(cur, job_ids):
    """同值确认仍须补差阶段事件。调用方须在本事务提交前复核事实待办领取代次。"""
    if not job_ids:
        return set()
    rows = orm.execute_rows(cur, _targets(job_ids))
    accounts = _accounts(cur, {row['job'].account_id for row in rows if row['job'].account_id is not None})
    stable, events = set(), []
    for row in rows:
        job = records.merge_row(records.JOBS, row['job']._mapping)
        if not isinstance(job.get('progress_steps'), dict):
            job['progress_steps'] = {}
        account = accounts.get(job['account_id'])
        if job['account_id'] is not None and not account:
            continue
        task, run = row['task'], row['run']
        if not _same_projection(job, account, row['attempt'], task, run, row['batch']):
            continue
        stable.add(job['id'])
        if job.get('progress_steps'):
            events.extend(registration_progress_events(
                job_id=job['id'], task_id=task.id, run_id=run.id, task_type=job['job_type'],
                progress_steps=job['progress_steps'], updated_at=common._legacy_registration_timestamp(job['updated_at']),
            ))
    write_events(cur, events)
    if stable:
        _check_new_bindings(cur, stable)
    return stable
