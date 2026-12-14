"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations

from core.storage.email.service_fact_work import publication_work



def _registered_material(raw, source):
    import core.storage.email.local_imports as legacy
    changes = {'access_token': str(raw.get('access_token') or raw.get('token') or '').strip(),
        'totp_secret': str(raw.get('totp_secret') or raw.get('totp') or '').strip(),
        'registered_expires_at': raw.get('expires_at')}
    changes.update({key: raw[key] for key in ('user_id','user_name','plan_type','device_id',
        'proxy_used','codex_status','codex_error') if key in raw})
    if source == 'generic_api':
        changes['code_url'] = str(raw.get('code_url') or raw.get('url') or '').strip()
    else:
        changes.update(password=str(raw.get('password') or '').strip(),
            client_id=str(raw.get('client_id') or raw.get('clientId') or '').strip(),
            refresh_token=str(raw.get('refresh_token') or raw.get('refreshToken') or '').strip())
    return changes



def publish_registered_many(source, rows, *, conn):
    """已确认本地永久事实后集合创建兼容账号；保留原池失效证据。"""
    import core.storage.email.local_imports as legacy
    import json
    from core.storage.email.pool_repository import (
        generic_api_email_line as _generic_api_email_line,
        outlook_line as _outlook_line,
    )
    from core.storage.email.collections import insert_many, patch_many
    from core.storage.email.validity import lock_email_validity
    from core.storage.email.local_inventory import TABLES
    lock_email_validity(conn, shared=True)
    addresses = [row['email'].lower() for row in rows]
    existing = legacy.record_store.list_rows(legacy.record_store.ACCOUNTS, where='lower(email)=ANY(%s)', params=(addresses,), conn=conn)
    allocated = legacy.record_store.list_rows(legacy.record_store.EMAIL_ADDRESS_ALLOCATIONS, where='address_norm=ANY(%s)', params=(addresses,), conn=conn)
    blocked = {row['email'].lower() for row in existing} | {row['address_norm'] for row in allocated}
    if blocked:
        raise ValueError('registered_import_conflict: 原已注册账号导入无法完成')
    payloads, pool_by_email, changes = [], {}, {}
    for row in rows:
        email, now = row['email'], legacy.record_store._now()
        pool_by_email[email.lower()] = row
        patch = {'status': 'used', 'used_at': row.get('used_at') or now,
            'completed_at': row.get('completed_at') or now,
            'note': row.get('note') or '导入为已注册账号，用于 Codex 授权'}
        material = {**row, **patch}
        account = {'email': email, 'created_at': now, 'updated_at': now,
            'access_token': str(row.get('access_token') or '').strip(),
            'totp_secret': str(row.get('totp_secret') or '').strip() or None,
            'user_id': row.get('user_id'), 'user_name': row.get('user_name') or 'Imported Account',
            'plan_type': row.get('plan_type'), 'expires_at': row.get('registered_expires_at'),
            'device_id': row.get('device_id'), 'proxy_used': row.get('proxy_used'), 'email_source': source,
            'extra_json': json.dumps({'imported_registered': True}, ensure_ascii=False),
            'codex_status': row.get('codex_status') or '', 'codex_error': row.get('codex_error'),
            'original_email_line': _outlook_line(material) if source == 'outlook' else _generic_api_email_line(material)}
        if source == 'outlook':
            account.update({key: row.get(key) for key in ('password','client_id','refresh_token')})
        if row.get('email_invalid') is True:
            account.update({key: row.get(key) for key in ('email_invalid','email_invalid_reason',
                'email_invalid_source','email_invalid_at')})
            account['email_invalid_email'] = email
        payloads.append(account)
        changes[row['id']] = patch
    accounts = insert_many(conn, legacy.record_store.ACCOUNTS, payloads)
    for account in accounts:
        row = pool_by_email[account['email'].lower()]
        changes[row['id']].update(registered_account_id=account['id'], access_token=account.get('access_token') or '')
        if account.get('totp_secret'):
            changes[row['id']]['totp_secret'] = account['totp_secret']
    patch_many(conn, TABLES[source], changes)
    return accounts



def _stage_existing_registered(conn, source, row, raw):
    """兼容把已有素材导入为账号，仍等待永久事实且不覆盖运行中的任务。"""
    import core.storage.email.local_imports as legacy
    from core.email.email_butler import service_facts
    address = str(row['email']).strip().lower()
    if row.get('status') in {'pending_sync', 'replaced', 'tombstone', 'request_unknown', 'reserved', 'running'}:
        return False
    for table, field in ((legacy.record_store.ACCOUNTS, 'email'),
                         (legacy.record_store.EMAIL_ADDRESS_ALLOCATIONS, 'address_norm'),
                         (legacy.record_store.LOCAL_EMAIL_CLAIMS, 'address_norm')):
        if legacy.record_store.get_row_by(table, field, address, lower=True, conn=conn):
            return False
    changes = {'access_token': str(raw.get('access_token') or raw.get('token') or '').strip(),
               'totp_secret': str(raw.get('totp_secret') or raw.get('totp') or '').strip()}
    changes['registered_expires_at'] = raw.get('expires_at')
    changes.update({key: raw[key] for key in ('user_id', 'user_name', 'plan_type', 'device_id',
        'proxy_used', 'codex_status', 'codex_error') if key in raw})
    if source == 'generic_api':
        changes['code_url'] = str(raw.get('code_url') or raw.get('url') or '').strip()
    else:
        changes.update(password=str(raw.get('password') or '').strip(),
                       client_id=str(raw.get('client_id') or raw.get('clientId') or '').strip(),
                       refresh_token=str(raw.get('refresh_token') or raw.get('refreshToken') or '').strip())
    legacy.record_store.patch_row(legacy.record_store.OUTLOOK_POOL if source == 'outlook' else legacy.record_store.GENERIC_API_POOL,
                           row['id'], changes, conn=conn)
    service_facts.enqueue_import(source, {**row, **changes}, conn=publication_work(conn), as_registered=True)
    return True
