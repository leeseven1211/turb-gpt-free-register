"""退租判定保留注册与使用事实；本地删除另按现存账号归属保护。"""
from __future__ import annotations

from core.storage import postgres as pg, records as store
from sqlalchemy import func, or_, select
from sqlalchemy.orm import aliased
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.registration_entities import RegistrationFact, RegistrationRun
from core.storage.orm.session import orm_session


def _exists(cur, name):
    cur.execute('SELECT to_regclass(%s) AS relation', (pg.qualified(name),))
    return bool(cur.fetchone()['relation'])


def registration_confirmed(address, *, conn, account_id=None):
    """判断注册完成事实；远端身份和邮箱使用报告不等于注册成功。"""
    from core.storage.email.ownership import (
        normalize_address, fetch_accounts_for_addresses, account_registration_confirmed,
    )
    from core.storage.email.ownership_queries import listing_ctes

    address = normalize_address(address)
    if not address:
        return False
    # 缓存账号 ID 不能扩大地址归属；历史成功同样使用列表的精确地址规则。
    accounts = fetch_accounts_for_addresses([address], conn=conn).get(address, [])
    if any(account_registration_confirmed(account) for account in accounts):
        return True
    ctes = listing_ctes(conn)
    with conn.cursor() as cur:
        cur.execute(f"{ctes} SELECT 1 FROM address_history WHERE address=%s LIMIT 1", (address,))
        return bool(cur.fetchone())


def lease_return_block_reason(address, *, conn, pool=None, account_id=None, unused_inventory=False):
    """本地可删除不代表租约可退；仅完整确认从未使用的库存自动退租。

    unused_inventory 只能来自删除事务保存的原始 available/used_at 快照。
    not_started、失败状态或缺少事件均不能证明注册请求从未发出。
    """
    address = str(address or '').strip().lower()
    if not address:
        return 'registration_result_unverified'
    if str((pool or {}).get('access_token') or '').strip() or registration_confirmed(
            address, conn=conn, account_id=account_id):
        return 'registration_confirmed'
    if registration_active(address, conn=conn):
        return 'registration_active'
    if not unused_inventory or (pool or {}).get('used_at') or (pool or {}).get('registered_account_id'):
        return 'registration_result_unverified'
    with conn.cursor() as cur:
        from core.storage.email.ownership import account_identity_sql
        identity = account_identity_sql("a", "%s")
        account = aliased(record_model(store.ACCOUNTS), name='a')
        statement = select(account.id).where(trusted_clause(identity, (address, address))).limit(1)
        with orm_session(conn) as session:
            found = session.scalar(statement)
        if found is not None:
            return 'registration_result_unverified'
        for table, field in ((store.LOCAL_EMAIL_CLAIMS, 'address_norm'),
                             (store.REGISTRATION_BATCH_EMAIL_CLAIMS, 'email'),
                             (store.JOBS, 'email'),
                             (store.EMAIL_USAGE_REPORTS, 'address_norm'),
                             (store.EMAIL_OTP_REQUESTS, 'address_key'),
                             (store.EMAIL_ADDRESS_ALLOCATIONS, 'address_norm')):
            model = record_model(table)
            statement = select(model.id).where(func.lower(getattr(model, field)) == address).limit(1)
            with orm_session(conn) as session:
                found = session.scalar(statement)
            if found is not None:
                return 'registration_result_unverified'
        model = record_model(store.EMAIL_BUTLER_CLAIM_INTENTS)
        statement = select(model.id).where(func.lower(func.coalesce(func.nullif(model.address_norm, ''),
            model.data['mailbox']['email'].astext, '')) == address).limit(1)
        with orm_session(conn) as session:
            found = session.scalar(statement)
        if found is not None:
            return 'registration_result_unverified'
        if _exists(cur, 'registration_attempts'):
            statement = select(RegistrationFact.id).where(or_(func.lower(RegistrationFact.email) == address,
                func.lower(RegistrationFact.email_snapshot) == address)).limit(1)
            with orm_session(conn) as session:
                found = session.scalar(statement)
            if found is not None:
                return 'registration_result_unverified'
        # 跨来源重复库存也可能保留旧领取记录，不替它释放共享的原租约。
        from core.storage.email.local_inventory import TABLES
        matches = 0
        for table in TABLES.values():
            model = record_model(table)
            statement = select(model.status, model.used_at, model.registered_account_id).where(func.lower(model.email) == address)
            with orm_session(conn) as session:
                rows = session.execute(statement).mappings().all()
            for row in rows:
                matches += 1
                if row['status'] not in {'available', 'tombstone'} or row['used_at'] or row['registered_account_id']:
                    return 'registration_result_unverified'
        if matches != 1:
            return 'registration_result_unverified'
    return ''


def registration_active(address, *, conn):
    """本地可先移除；活跃执行结束前不提前退还它仍在读取的租约。"""
    address = str(address or '').strip().lower()
    with conn.cursor() as cur:
        model = record_model(store.JOBS)
        statement = select(model.id).where(func.lower(model.email) == address,
            model.status.in_(('pending', 'queued', 'running', 'stopping', 'cancelling'))).limit(1)
        with orm_session(conn) as session:
            if session.scalar(statement) is not None:
                return True
        model = record_model(store.EMAIL_OTP_REQUESTS)
        statement = select(model.id).where(func.lower(model.address_key) == address,
            model.state == 'active', model.lease_expires_at > store._now()).limit(1)
        with orm_session(conn) as session:
            if session.scalar(statement) is not None:
                return True
        if _exists(cur, 'registration_attempts') and _exists(cur, 'registration_runs'):
            statement = select(RegistrationRun.id).join(RegistrationFact, RegistrationFact.id == RegistrationRun.attempt_id).where(
                or_(func.lower(RegistrationFact.email) == address, func.lower(RegistrationFact.email_snapshot) == address),
                RegistrationRun.status.in_(('queued', 'running'))).limit(1)
            with orm_session(conn) as session:
                return session.scalar(statement) is not None
    return False


def pool_deleted(address, *, conn):
    from core.storage.email.local_inventory import TABLES

    with orm_session(conn) as session:
        for spec in TABLES.values():
            model = record_model(spec)
            statement = select(model.id).where(func.lower(model.email) == str(address or '').strip().lower(),
                or_(model.status == 'tombstone', func.coalesce(model.data['pool_deleted_at'].astext, '') != '')).limit(1)
            if session.scalar(statement) is not None:
                return True
    return False
