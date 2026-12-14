"""停用邮件扫描投影的集合 SQL，保持单条写入的证据与解封语义。"""
from __future__ import annotations

from sqlalchemy import Text, bindparam, func, select, true, update
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.array_predicates import array_member
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.record_statements import promoted_values
from core.storage.orm.session import orm_session
from core.storage.orm.operation_commands import operation_session
from core.storage.orm.operation_entities import OperationRun, OperationTask

from core.storage import postgres as pg, records as store
from core.storage.email.bulk_mutations import _patch_many
from core.storage.operations import common


def load_many(account_ids, *, conn):
    model = record_model(store.ACCOUNTS)
    statement = select(model).where(array_member(model.id, sorted(set(account_ids)))).order_by(model.id).with_for_update()
    with orm_session(conn) as session:
        return {int(row.id): store.merge_row(store.ACCOUNTS, entity_row(store.ACCOUNTS, row)) for row in session.scalars(statement)}


def hme_anchor(*, conn):
    model = record_model(store.ACCOUNTS)
    statement = select(model.id, model.email).where(model.archived.is_(False),
        func.lower(func.btrim(model.email_source)) == 'icloud_hide').order_by(model.id).limit(1)
    with orm_session(conn) as session:
        row = session.execute(statement).mappings().first()
        return dict(row) if row is not None else None


def lock_submission_targets(account_ids, *, conn):
    """仅在选中有效 HME 地址时追加共享锚点，并保持账号锁顺序。"""
    with conn.cursor() as cur:
        # 回滚保存点只释放本轮账号锁，保留调用方已持有的锁和未提交修改。
        cur.execute("SAVEPOINT deactivation_mail_targets")
        lock_ids = account_ids
        accounts = load_many(lock_ids, conn=conn)
        anchor = None
        if any(str(account.get("email_source") or "").strip().lower() == "icloud_hide"
               and "@" in str(account.get("email") or "") for account in accounts.values()):
            cur.execute("ROLLBACK TO SAVEPOINT deactivation_mail_targets")
            anchor = hme_anchor(conn=conn)
            lock_ids = sorted(set(account_ids) | ({int(anchor["id"])} if anchor else set()))
            accounts = load_many(lock_ids, conn=conn)
        cur.execute("RELEASE SAVEPOINT deactivation_mail_targets")
    return accounts, lock_ids, anchor


def submission_runs(lock_ids, source_ids, *, first_run, conn):
    """按原请求或旧幂等键读取归属 Run，再读取已锁账号的活动扫描。"""
    task, run = OperationTask, OperationRun
    with operation_session(conn) as session:
        prior = {}
        if source_ids:
            order = (run.run_no.asc(), run.id.asc()) if first_run else (run.run_no.desc(), run.id.desc())
            selected = select(run.id, run.status).where(run.task_id == task.id).order_by(*order).limit(1).lateral('r')
            statement = select(task.source_id, task.data, task.batch_id, task.id.label('task_id'),
                selected.c.id.label('run_id'), selected.c.status).outerjoin(selected, true()).where(
                    task.source_system == 'native_operations', array_member(task.source_id, source_ids))
            prior = {row['source_id']: dict(row) for row in session.execute(statement).mappings()}
        statement = select(run.account_id, run.task_id, run.id.label('run_id'), run.status).where(
            array_member(run.account_id, lock_ids), run.resource_family == 'mailbox_scan',
            run.status.in_(list(common._ACTIVE_RUN_STATUSES))).order_by(run.id)
        return prior, {int(row['account_id']): dict(row) for row in session.execute(statement).mappings()}


def update_many(results, *, conn=None, accounts=None):
    """一个事务保存一块结果；仅返回实际存在且已写入的账号。"""
    if not results:
        return []
    if conn is None:
        with store.transaction() as own:
            return update_many(results, conn=own)
    from core.storage.accounts.lifecycle import deactivation_mail_precedes_restoration
    rows = accounts if accounts is not None else load_many(results, conn=conn)
    now = store._now()
    changes, dead_emails = {}, set()
    for account_id, result in results.items():
        row = rows.get(int(account_id))
        if row is None:
            continue
        result = result or {}
        status = str(result.get('status') or 'failed')
        patch = {'deactivation_mail_scan_status': status,
                 'deactivation_mail_scan_trigger': str(result.get('trigger') or ''), 'updated_at': now}
        if status == 'queued':
            patch['deactivation_mail_scan_queued_at'] = now
        elif status == 'running':
            patch['deactivation_mail_scan_started_at'] = now
        elif status == 'success':
            patch.update(deactivation_mail_checked_at=result.get('checked_at') or now, deactivation_mail_error=None)
            if bool(result.get('detected')) and not deactivation_mail_precedes_restoration(row, result):
                patch.update(deactivation_mail_detected=True,
                    deactivation_mail_received_at=result.get('received_at') or '',
                    deactivation_mail_subject=str(result.get('subject') or '')[:300],
                    deactivation_mail_sender=str(result.get('sender') or '')[:200],
                    deactivation_mail_message_id=str(result.get('message_id') or '')[:300],
                    deactivation_mail_confidence=str(result.get('confidence') or 'high'),
                    account_status='deactivated', account_status_reason='account_deactivated',
                    account_status_at=now, account_status_source='deactivation_mail', codex_status='deactivated',
                    codex_credential_state='deactivated', codex_error='account_deactivated')
                email = str(row.get('email') or '').strip().lower()
                if email:
                    dead_emails.add(email)
        elif status in {'failed', 'unsupported'}:
            if not result.get('preserve_checked_at'):
                patch['deactivation_mail_checked_at'] = result.get('checked_at') or now
            patch['deactivation_mail_error'] = str(result.get('error') or '')[:500]
        # 用 records 的字段派生规则计算账号筛选投影，避免 account_status 已变而 is_deactivated 未变。
        promoted, rest = store._split(store.ACCOUNTS, patch, partial=True)
        changes[int(account_id)] = {**promoted, **rest}
    _patch_many(conn, store.ACCOUNTS, changes)
    if dead_emails:
        patch = {'oauth_status': 'deactivated', 'oauth_account_status': 'deactivated',
                 'oauth_account_status_reason': 'account_deactivated', 'oauth_account_status_at': now,
                 'oauth_reauth_required': True, 'oauth_refresh_error': 'account_deactivated', 'updated_at': now}
        promoted, rest = store._split(store.CODEX_CREDENTIALS, patch, partial=True)
        model = record_model(store.CODEX_CREDENTIALS)
        statement = update(model).where(array_member(func.lower(func.btrim(model.email)), sorted(dead_emails), Text())).values(
            **promoted_values(store.CODEX_CREDENTIALS, promoted),
            data=func.coalesce(model.data, bindparam('empty_data', {}, type_=JSONB)).op('||')(
                bindparam('deactivation_changes', rest, type_=JSONB)),
        ).execution_options(synchronize_session=False)
        with orm_session(conn) as session:
            session.execute(statement)
    return list(changes)
