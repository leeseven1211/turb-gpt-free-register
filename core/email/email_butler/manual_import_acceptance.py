"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations

from core.storage.email.butler_import_work import request_scope


def preview(data):
    import core.email.email_butler.manual_import_v2 as legacy
    selected = legacy.filters(data)
    butler_config = legacy.configuration()
    who = legacy.v2.me(api_base=butler_config['api_base'], api_key=butler_config['api_key'])
    client_id = legacy.verify_client(who)
    result = legacy.v2.availability(selected['provider'], service='openai',
        api_base=butler_config['api_base'], api_key=butler_config['api_key'])
    available = result.get('available')
    if type(available) is not int or available < 0 or result.get('service') != 'openai':
        raise ValueError('butler_availability_invalid: Butler 可用数量响应无效')
    amount = min(available, selected['count'])
    token = str(legacy.uuid.uuid4())
    legacy.store.save_preview({
        'preview_token': token, 'expires_at': legacy.datetime.now(legacy.timezone.utc) + legacy.timedelta(minutes=15),
        'filters': selected, 'selected': amount, 'candidates': [], 'api_version': 2,
        'config_fingerprint': butler_config['fingerprint'], 'client_id': client_id,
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
    import core.email.email_butler.manual_import_v2 as legacy
    from core.email.email_butler import manual_import as service

    if not isinstance(data, dict):
        raise ValueError('invalid_import_request')
    request_id = service._uuid(data.get('request_id'), 'request_id')
    token = service._uuid(data.get('preview_token'), 'preview_token')
    with request_scope(request_id) as conn:
        previous = conn.previous_request(request_id)
        if previous:
            if previous['preview_token'] != token:
                raise ValueError('import_request_conflict')
            return service._public(previous, conn=conn)
        snapshot = conn.preview(token)
        if not snapshot:
            raise ValueError('import_preview_not_found')
        expires = snapshot['expires_at']
        if isinstance(expires, str):
            expires = legacy.datetime.fromisoformat(expires.replace('Z', '+00:00'))
        if expires <= legacy.datetime.now(legacy.timezone.utc):
            raise ValueError('import_preview_expired')
        butler_config = legacy.configuration()
        if snapshot.get('api_version') != 2 or snapshot['config_fingerprint'] != butler_config['fingerprint']:
            raise ValueError('import_snapshot_conflict')
        amount = int(snapshot.get('selected') or 0)
        if amount < 1:
            raise ValueError('import_preview_empty')
        profile = conn.fixed_profile(butler_config)
        batch_id = str(legacy.uuid.uuid4())
        batch = conn.create_batch({
            'batch_id': batch_id, 'request_id': request_id, 'preview_token': token, 'status': 'running',
            'filters': snapshot['filters'], 'profile_id': profile['id'], 'client_id': snapshot['client_id'],
            'api_version': 2, 'error_code': None,
            'idempotency_retention_seconds': snapshot.get('idempotency_retention_seconds', 604800),
        })
        intents = []
        for position in range(amount):
            intent = 'turb-import:' + legacy.hashlib.sha256(f'{batch_id}:{position}'.encode()).hexdigest()
            intents.append({'batch_id': batch_id, 'position': position, 'address_norm': '',
                'acquisition_id': intent, 'idempotency_key': intent, 'external_ref': intent,
                'candidate': None, 'status': 'pending', 'error_code': None,
                'api_version': 2, 'requested_provider': snapshot['filters']['provider']})
        conn.insert_items(intents)
        # The request and every frozen remote intent commit together. A Web
        # crash after commit cannot lose execution handoff or allocate again.
        conn.request_execution(batch_id)
        result = service._public(batch, conn=conn)
    service.notify_dispatch()
    return result
