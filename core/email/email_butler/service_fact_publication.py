"""本地导入事实发布以及原始退租意图的生成。"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from core.storage.email.service_fact_work import publication_work


def _address(value):
    return str(value or '').strip().lower()


def permanent_tags(tags=None):
    """导入后的 OpenAI 标签只能追加，保留其他服务。"""
    return sorted({'openai', *(str(tag).strip().lower() for tag in tags or [] if str(tag).strip())})


def _new_route():
    from config import email as config
    from core.email.derivation import _save_profile_secret
    base = str(getattr(config, 'EMAIL_BUTLER_API_BASE', '') or '').strip().rstrip('/')
    key = str(getattr(config, 'EMAIL_BUTLER_API_KEY', '') or '').strip()
    try:
        from core.email.email_butler.v2 import normalize_base
        base = normalize_base(base)
        valid = bool(base)
    except ValueError:
        valid = False
    if not valid or not key:
        return {'api_base': '', 'credential_ref': '', 'error_code': 'service_fact_configuration_missing'}
    reference = 'EMAIL_SERVICE_FACT_SECRET_' + hashlib.sha256((base + ':' + key).encode()).hexdigest()[:20].upper()
    _save_profile_secret(reference, key)
    return {'api_base': base, 'credential_ref': reference}


def enqueue_import(source, row, *, conn, final_status='available', as_registered=False):
    conn = publication_work(conn)
    return enqueue_import_many(source, [row], conn=conn, final_status=final_status,
        as_registered=as_registered)[0]


def enqueue_import_many(source, rows, *, conn, final_status='available', as_registered=False):
    """集合保存本地永久事实；只发布本次真正新增的事实，不重放旧意图。"""
    conn = publication_work(conn)
    from core.email.email_butler.inventory_handoff import _consumer_instance
    rows = list(rows)
    if not rows:
        return []
    keys = [f"{'registered-import' if as_registered else 'import'}:{source}:{row['id']}" for row in rows]
    existing = conn.events_by_key(keys)
    instance = _consumer_instance() if len(existing) < len(keys) else ''
    fresh = []
    for key, row in zip(keys, rows):
        if key in existing:
            continue
        address = _address(row['email'])
        evidence = 'turb-import:' + hashlib.sha256(f"{instance}:{key}:{address}".encode()).hexdigest()
        fresh.append({'event_key': key, 'kind': 'import', 'address_norm': address,
            'source': source, 'pool_id': row['id'], 'state': 'local_only', 'attempts': 0,
            'api_base': '', 'credential_ref': '', 'error_code': 'service_facts_unsupported',
            'payload': {'address': address, 'service': 'openai', 'fact_type': 'imported',
                'evidence_id': evidence, 'source_instance': instance, 'source_record': f"{source}:{row['id']}",
                'observed_at': datetime.now(timezone.utc).isoformat()},
            'final_status': final_status, 'as_registered': as_registered})
    events = conn.insert_events(fresh)
    by_id = {row['id']: row for row in rows}
    patches, registered = {}, []
    for event in events:
        row = by_id[event['pool_id']]
        if row.get('status') in {'tombstone','replaced','request_unknown','reserved','running'}:
            continue
        final = 'disabled' if source == 'icloud_hide' and row.get('remote_active') is False else final_status
        changes = {'service_sync_state': 'local_only', 'service_sync_error': None,
            'service_fact_scope': 'local', 'service_fact_permanent': True,
            'service_tags': permanent_tags(row.get('service_tags'))}
        if row.get('status') in {'pending_sync','available'}:
            changes['status'] = final
        patches[row['id']] = changes
        if as_registered:
            registered.append({**row, **changes})
    conn.patch_pool_rows(source, patches)
    if registered:
        conn.publish_registered_many(source, registered)
    existing.update({row['event_key']: row for row in events})
    return [existing[key] for key in keys]


def publish_import_local(event, row, *, conn):
    """新导入和旧 pending_sync 共用发布规则，不伪造远端事实回执。"""
    conn = publication_work(conn)
    if not row or _address(row['email']) != event['address_norm']:
        return
    if row.get('status') in {'tombstone', 'replaced', 'request_unknown', 'reserved', 'running'}:
        return
    final_status = event.get('final_status') or 'available'
    if event['source'] == 'icloud_hide' and row.get('remote_active') is False:
        final_status = 'disabled'
    changes = {'service_sync_state': 'local_only', 'service_sync_error': None,
        'service_fact_scope': 'local', 'service_fact_permanent': True,
        'service_tags': permanent_tags(row.get('service_tags'))}
    if row.get('status') in {'pending_sync', 'available'}:
        changes['status'] = final_status
    conn.patch_pool_row(event['source'], row['id'], changes)
    if event.get('as_registered'):
        _publish_registered_import(event, row, conn=conn)


def publish_import_delivered(event, row, *, conn):
    conn = publication_work(conn)
    if row and _address(row['email']) == event['address_norm'] and row.get('status') == 'pending_sync':
        final_status = event.get('final_status') or 'available'
        if event['source'] == 'icloud_hide' and row.get('remote_active') is False:
            final_status = 'disabled'
        conn.patch_pool_row(event['source'], row['id'], {'status': final_status,
            'service_sync_state': 'delivered', 'service_sync_error': None,
            'service_tags': permanent_tags(row.get('service_tags')), 'service_fact_permanent': True})
        if event.get('as_registered'):
            _publish_registered_import(event, row, conn=conn)


def _publish_registered_import(event, row, *, conn):
    conn = publication_work(conn)
    imported, _ = conn.import_registered_account(
        {**row, 'expires_at': row.get('registered_expires_at')}, event['source'])
    if not imported and not conn.registered_account(row['email']):
        raise ValueError('registered_import_conflict: 原已注册账号导入无法完成')


def enqueue_return(source, row, *, conn):
    """删除前固定原远端归属；无远端交接的普通素材无须释放其他客户端资源。"""
    conn = publication_work(conn)
    address = _address(row['email'])
    event_key = f"return:{source}:{row['id']}"
    existing = conn.event_by_key(event_key)
    if existing:
        return existing
    profile_id = row.get('local_inbox_profile_id') or row.get('inbox_profile_id') or (row.get('derivation_policy') or {}).get('inbox_profile_id')
    profile = conn.read_fixed_profile(profile_id) if profile_id else None
    from core.email.email_butler.client import original_handoff_acquisition
    acquisition = original_handoff_acquisition(address, row=row, profile=profile)
    lease_id = str((row.get('butler_handoff') or {}).get('lease_id') or '')
    if source != 'email_butler' and not acquisition and not lease_id:
        return None
    error = None
    if not profile or profile.get('connector') != 'forward_butler' or profile.get('state') != 'active':
        error = 'fixed_route_unavailable'
    elif not acquisition and not lease_id:
        error = 'acquisition_required'
    payload = {'email': address, 'service': 'openai', 'acquisition_id': acquisition}
    if lease_id:
        payload['lease_id'] = lease_id
    client_id = str((row.get('butler_handoff') or {}).get('client_id') or '')
    if client_id:
        payload['client_id'] = client_id

    # 固定删除前的使用状态，发送时不能把 tombstone 当作从未使用的证据。
    evidence = {'version': 1, 'pool_status': row.get('status'), 'used_at': row.get('used_at')}
    safety_reason = conn.return_block_reason(address, pool=row,
        account_id=row.get('registered_account_id'),
        unused_inventory=evidence['pool_status'] == 'available' and not evidence['used_at'])
    retained = safety_reason in {'registration_confirmed', 'registration_result_unverified'}
    if retained:
        state = 'local_only'
    elif safety_reason == 'registration_active':
        state = 'pending'
    else:
        state = 'blocked' if error else 'pending'
    return conn.insert_event({'event_key': event_key, 'kind': 'return', 'address_norm': address,
        'source': source, 'pool_id': row['id'], 'state': state, 'attempts': 0,
        'profile_id': profile_id,
        'api_base': ((profile or {}).get('inbox_locator') or {}).get('api_base', ''),
        'credential_ref': (profile or {}).get('credential_ref') or '',
        'error_code': safety_reason or error, 'payload': payload, 'return_evidence': evidence})


def enqueue_return_many(items, *, conn, snapshot=None, existing=None):
    """固定一组删除前的原归属，以集合 SQL 保存退租意图；不调用远端服务。"""
    conn = publication_work(conn)
    from core.email.email_butler.client import original_handoff_acquisition

    items = list(items)
    if not items:
        return {}
    event_keys = [f"return:{source}:{row['id']}" for source, row in items]
    if existing is None:
        existing = conn.events_by_key(event_keys)
    else:
        existing = dict(existing)
    fresh_items = [(source, row) for source, row in items
                   if f"return:{source}:{row['id']}" not in existing]
    profile_ids = {
        row.get('local_inbox_profile_id') or row.get('inbox_profile_id')
        or (row.get('derivation_policy') or {}).get('inbox_profile_id')
        for _, row in fresh_items
    } - {None, ''}
    profiles = conn.read_fixed_profiles(profile_ids) if profile_ids else {}
    if snapshot is None:
        snapshot = conn.deletion_snapshot([row for _, row in fresh_items])
    payloads = []
    for source, row in fresh_items:
        address = _address(row['email'])
        profile_id = (row.get('local_inbox_profile_id') or row.get('inbox_profile_id')
                      or (row.get('derivation_policy') or {}).get('inbox_profile_id'))
        profile = profiles.get(int(profile_id)) if profile_id else None
        acquisition = original_handoff_acquisition(address, row=row, profile=profile)
        handoff = row.get('butler_handoff') or {}
        lease_id = str(handoff.get('lease_id') or '')
        if source != 'email_butler' and not acquisition and not lease_id:
            continue
        error = None
        if not profile or profile.get('connector') != 'forward_butler' or profile.get('state') != 'active':
            error = 'fixed_route_unavailable'
        elif not acquisition and not lease_id:
            error = 'acquisition_required'
        payload = {'email': address, 'service': 'openai', 'acquisition_id': acquisition}
        if lease_id:
            payload['lease_id'] = lease_id
        if handoff.get('client_id'):
            payload['client_id'] = str(handoff['client_id'])
        evidence = {'version': 1, 'pool_status': row.get('status'), 'used_at': row.get('used_at')}
        safety_reason = snapshot.return_block_reason(row,
            unused_inventory=evidence['pool_status'] == 'available' and not evidence['used_at'])
        if safety_reason in {'registration_confirmed', 'registration_result_unverified'}:
            state = 'local_only'
        elif safety_reason == 'registration_active':
            state = 'pending'
        else:
            state = 'blocked' if error else 'pending'
        payloads.append({'event_key': f"return:{source}:{row['id']}", 'kind': 'return',
            'address_norm': address, 'source': source, 'pool_id': row['id'], 'state': state,
            'attempts': 0, 'profile_id': profile_id,
            'api_base': ((profile or {}).get('inbox_locator') or {}).get('api_base', ''),
            'credential_ref': (profile or {}).get('credential_ref') or '',
            'error_code': safety_reason or error, 'payload': payload, 'return_evidence': evidence})
    created = conn.insert_events(payloads)
    existing.update({row['event_key']: row for row in created})
    # 调用方持有邮箱锁；仍处理其他兼容入口抢先发布同一唯一意图的情况。
    missing = [body['event_key'] for body in payloads if body['event_key'] not in existing]
    if missing:
        existing.update(conn.events_by_key(missing))
    return {(source, row['id']): existing.get(key) for (source, row), key in zip(items, event_keys)}
