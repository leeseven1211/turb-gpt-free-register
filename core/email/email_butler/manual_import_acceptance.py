"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations

import core.email.email_butler.manual_import_v2 as legacy


def preview(data):
    selected = legacy.filters(data)
    connection = legacy.configuration()
    who = legacy.v2.me(api_base=connection['api_base'], api_key=connection['api_key'])
    client_id = legacy.verify_client(who)
    result = legacy.v2.availability(selected['provider'], service='openai',
        api_base=connection['api_base'], api_key=connection['api_key'])
    available = result.get('available')
    if type(available) is not int or available < 0 or result.get('service') != 'openai':
        raise ValueError('butler_availability_invalid: Butler 可用数量响应无效')
    amount = min(available, selected['count'])
    token = str(legacy.uuid.uuid4())
    legacy.store.save_preview({
        'preview_token': token, 'expires_at': legacy.datetime.now(legacy.timezone.utc) + legacy.timedelta(minutes=15),
        'filters': selected, 'selected': amount, 'candidates': [], 'api_version': 2,
        'config_fingerprint': connection['fingerprint'], 'client_id': client_id,
        'idempotency_retention_seconds': int((who.get('limits') or {}).get('idempotency_retention_seconds') or 604800),
    })
    # 仅公开计数，保留旧响应兼容，不把远端额外字段或地址带入浏览器。
    diagnostics = {}
    total = result.get('resource_total')
    if type(total) is int and total >= 0:
        diagnostics['resource_total'] = total
    buckets = result.get('availability_buckets')
    if isinstance(buckets, dict):
        diagnostics['availability_buckets'] = {
            key: buckets[key] for key in legacy._AVAILABILITY_BUCKETS
            if type(buckets.get(key)) is int and buckets[key] >= 0
        }
    return {'ok': True, 'api_version': 2, 'preview_token': token, 'available': available,
            'selected': amount, 'count': selected['count'], 'items': [], 'filters': selected,
            **diagnostics}



def create(data):
    from core.email.email_butler import manual_import as service

    if not isinstance(data, dict):
        raise ValueError('invalid_import_request')
    request_id = service._uuid(data.get('request_id'), 'request_id')
    token = service._uuid(data.get('preview_token'), 'preview_token')
    with legacy.record_store.transaction() as conn:
        legacy.record_store.advisory_xact_lock(conn, 'butler-import-request:' + request_id)
        previous = legacy.record_store.get_row_by(legacy.record_store.EMAIL_BUTLER_IMPORT_BATCHES, 'request_id', request_id, conn=conn)
        if previous:
            if previous['preview_token'] != token:
                raise ValueError('import_request_conflict')
            return service._public(previous, conn=conn)
        snapshot = legacy.record_store.get_row_by(legacy.record_store.EMAIL_BUTLER_IMPORT_PREVIEWS, 'preview_token', token, conn=conn)
        if not snapshot:
            raise ValueError('import_preview_not_found')
        expires = snapshot['expires_at']
        if isinstance(expires, str):
            expires = legacy.datetime.fromisoformat(expires.replace('Z', '+00:00'))
        if expires <= legacy.datetime.now(legacy.timezone.utc):
            raise ValueError('import_preview_expired')
        connection = legacy.configuration()
        if snapshot.get('api_version') != 2 or snapshot['config_fingerprint'] != connection['fingerprint']:
            raise ValueError('import_snapshot_conflict')
        amount = int(snapshot.get('selected') or 0)
        if amount < 1:
            raise ValueError('import_preview_empty')
        profile = legacy.imports._fixed_butler_profile(conn, _connection=connection)
        batch_id = str(legacy.uuid.uuid4())
        row_id = legacy.record_store.insert_row(legacy.record_store.EMAIL_BUTLER_IMPORT_BATCHES, {
            'batch_id': batch_id, 'request_id': request_id, 'preview_token': token, 'status': 'running',
            'filters': snapshot['filters'], 'profile_id': profile['id'], 'client_id': snapshot['client_id'],
            'api_version': 2, 'error_code': None,
            'idempotency_retention_seconds': snapshot.get('idempotency_retention_seconds', 604800),
        }, conn=conn)
        from core.storage.email.collections import insert_many
        intents = []
        for position in range(amount):
            intent = 'turb-import:' + legacy.hashlib.sha256(f'{batch_id}:{position}'.encode()).hexdigest()
            intents.append({'batch_id': batch_id, 'position': position, 'address_norm': '',
                'acquisition_id': intent, 'idempotency_key': intent, 'external_ref': intent,
                'candidate': None, 'status': 'pending', 'error_code': None,
                'api_version': 2, 'requested_provider': snapshot['filters']['provider']})
        insert_many(conn, legacy.record_store.EMAIL_BUTLER_IMPORT_ITEMS, intents)
        # The request and every frozen remote intent commit together. A Web
        # crash after commit cannot lose execution handoff or allocate again.
        legacy.store.request_execution(batch_id, conn=conn)
        result = service._public(legacy.record_store.get_row(legacy.record_store.EMAIL_BUTLER_IMPORT_BATCHES, row_id, conn=conn), conn=conn)
    service.notify_dispatch()
    return result
