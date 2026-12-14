"""导入本地素材与 Butler 已确认租约，完整地址保持独立。"""
from __future__ import annotations

from core.storage.orm.array_predicates import array_member
from core.storage.email.service_fact_work import publication_work
from core.storage.email.butler_bindings import LeaseBindingWork

from datetime import datetime
from contextlib import nullcontext
import hashlib
import logging
import re
from sqlalchemy import Text, func, literal, select, union_all
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session

from core.storage import records as record_store

logger = logging.getLogger(__name__)

_ADDRESS = re.compile(r'[^\s<>@,;]+@[^\s<>@,;]+\Z')


def _import_snapshot(conn, source, addresses, *, registered=False, exclude_item_ids=()):
    """一次集合读取跨来源历史；注册兼容路径还锁原池行。"""
    from core.storage.email.local_inventory import TABLES
    from core.storage import postgres as pg
    if registered:
        spec = TABLES[source]
        model = record_model(spec)
        statement = select(model).where(array_member(func.lower(model.email), addresses, Text())).order_by(model.id).with_for_update()
        with orm_session(conn) as session:
            existing = {row.email.lower(): record_store.merge_row(spec, entity_row(spec, row)) for row in session.scalars(statement)}
    else:
        existing = {}
    from core.storage.email.collections import lock_keys
    lock_keys(conn, ['registered-account:' + email for email in addresses])
    branches = []
    tables = [(spec, 'email', 'pool') for spec in TABLES.values()] + [
        (record_store.ACCOUNTS, 'email', 'account'),
        (record_store.EMAIL_ADDRESS_ALLOCATIONS, 'address_norm', 'allocation'),
        (record_store.LOCAL_EMAIL_CLAIMS, 'address_norm', 'claim'),
        (record_store.EMAIL_SERVICE_SYNC, 'address_norm', 'sync')]
    for spec, field, kind in tables:
        model = record_model(spec)
        branches.append(select(func.lower(getattr(model, field)).label('address'), literal(kind).label('kind')))
    model = record_model(record_store.EMAIL_BUTLER_CLAIM_INTENTS)
    branches.append(select(func.lower(func.coalesce(model.address_norm, model.data['mailbox']['email'].astext, '')).label('address'),
        literal('remote').label('kind')).where(model.status.not_in(('prepared', 'rejected'))))
    occupied = {}
    history = union_all(*branches).subquery('all_history')
    with orm_session(conn) as session:
        for row in session.execute(select(history.c.address, history.c.kind).distinct().where(array_member(history.c.address, addresses, Text()))).mappings():
            occupied.setdefault(row['address'], set()).add(row['kind'])
        model = record_model(record_store.EMAIL_BUTLER_IMPORT_ITEMS)
        statement = select(model.address_norm, model.id).where(array_member(model.address_norm, addresses), model.status != 'skipped',
            ~array_member(model.id, list(exclude_item_ids)))
        for row in session.execute(statement).mappings():
            occupied.setdefault(row['address_norm'], set()).add('manual')
    return existing, occupied


def import_resources(records: list[dict], *, source: str, _fixed_profile=None,
                     _handoffs=None, _manual_item_id=None, _manual_item_ids=(), _conn=None, _as_registered=False) -> tuple[int, int]:
    """集合预检、集合插入与本地服务事实同事务；远端原租约核验保持逐地址。"""
    from core.storage.email.local_inventory import TABLES
    from core.email.resource_lifetime import normalize_expiry
    from core.email.email_butler import service_facts
    from core.storage.email.collections import insert_many, patch_many
    if source not in {'outlook', 'generic_api', 'email_butler'}:
        raise ValueError('不支持的手动邮箱导入来源')
    candidates, skipped = {}, 0
    for raw in sorted(records, key=lambda item: str(item.get('email') or '').strip().lower()):
        email = str(raw.get('email') or '').strip().lower()
        if not _ADDRESS.fullmatch(email):
            skipped += 1
            continue
        if source == 'email_butler':
            email = butler_forward_address(email)
        if source == 'generic_api' and not str(raw.get('code_url') or raw.get('url') or '').strip():
            skipped += 1
            continue
        if _as_registered and source == 'outlook' and not all(str(raw.get(key) or raw.get(alias) or '').strip()
                for key, alias in (('password','password'),('client_id','clientId'),('refresh_token','refreshToken'))):
            skipped += 1
            continue
        lifetime = {} if _as_registered else normalize_expiry(raw.get('expires_at'), reject_expired=True)
        if email in candidates:
            skipped += 1
        else:
            candidates[email] = (raw, lifetime)
    if not candidates:
        return 0, skipped
    profile = _fixed_profile
    with (nullcontext(_conn) if _conn is not None else record_store.transaction()) as conn:
        if _as_registered:
            from core.storage.email.validity import lock_email_validity
            lock_email_validity(conn, shared=True)
        excluded = tuple(_manual_item_ids) + ((_manual_item_id,) if _manual_item_id else ())
        existing, occupied = _import_snapshot(conn, source, list(candidates), registered=_as_registered,
            exclude_item_ids=excluded)
        payloads, staged, staged_rows = [], {}, []
        for email, (raw, lifetime) in candidates.items():
            previous = existing.get(email)
            if _as_registered and previous and previous.get('status') not in {
                    'pending_sync','replaced','tombstone','request_unknown','reserved','running'} and not (
                    occupied.get(email, set()) & {'account','allocation','claim'}):
                changes = _registered_material(raw, source)
                staged[previous['id']] = changes
                staged_rows.append({**previous, **changes})
                continue
            if occupied.get(email):
                skipped += 1
                continue
            code_url = str(raw.get('code_url') or raw.get('url') or '').strip()
            # 永久标签与成功次数独立，退号不会清除导入事实。
            service_tags = raw.get('service_tags')
            service_tags = service_facts.permanent_tags(service_tags if isinstance(service_tags, list) else [])
            payload = {'email': email, 'status': 'available', 'used_at': None, 'note': None,
                       'service_tags': [str(tag).strip() for tag in service_tags if str(tag).strip()],
                       'imported_at': datetime.now().isoformat(timespec='seconds'), **lifetime}
            if source == 'email_butler':
                if profile is None:
                    profile = _fixed_butler_profile(conn)
                from core.email.email_butler.inventory_handoff import handoff_for_import
                handoff = (_handoffs[email] if _handoffs is not None
                           else handoff_for_import(email, profile, conn=LeaseBindingWork(conn)))
                payload['inbox_profile_id'] = profile['id']
                if handoff.get('version') == 2:
                    payload.update(_v2_handoff_payload(email, handoff))
                else:
                    # 仅兼容已持久保存的旧回执，不再调用退役接口领取地址。
                    if (handoff.get('state') != 'issued' or handoff.get('owner_kind') != 'local_inventory'
                            or handoff.get('version') != 1 or not all(handoff.get(key) for key in
                            ('acquisition_id', 'owner_id', 'identity_id'))):
                        raise ValueError('handoff_identity_mismatch: 未确认完整交接身份')
                    payload.update(butler_handoff=handoff, identity_id=handoff['identity_id'],
                        parent_email=handoff['parent_email'], provider='icloud_hme',
                        identity_type='plus_alias' if '+' in email.partition('@')[0] else 'primary',
                        mailbox_email=profile['inbox_locator'].get('mailbox_email', ''),
                        recipient_mode='forwarded_exact_v1', strict_family=True)
                    service_facts.validate_fact(handoff.get('service_fact'), expected_address=email)
                    payload.update(service_sync_state='delivered', service_fact_permanent=True)
            elif source == 'generic_api':
                payload.update(code_url=code_url)
            else:
                payload.update(password=str(raw.get('password') or '').strip(),
                    client_id=str(raw.get('client_id') or raw.get('clientId') or '').strip(),
                    refresh_token=str(raw.get('refresh_token') or raw.get('refreshToken') or '').strip())
            if source != 'email_butler':
                payload.update(access_token=str(raw.get('access_token') or raw.get('token') or '').strip(),
                               totp_secret=str(raw.get('totp_secret') or raw.get('totp') or '').strip())
            if _as_registered:
                payload['registered_expires_at'] = raw.get('expires_at')
                payload.update({key: raw[key] for key in ('user_id', 'user_name', 'plan_type', 'device_id',
                    'proxy_used', 'codex_status', 'codex_error') if key in raw})
            payloads.append(payload)
        patch_many(conn, TABLES[source], staged)
        fresh = insert_many(conn, TABLES[source], payloads, conflict_key='email')
        skipped += len(payloads) - len(fresh)
        accepted = [*staged_rows, *fresh]
        if source != 'email_butler':
            service_facts.enqueue_import_many(source, accepted, conn=publication_work(conn), as_registered=_as_registered)
        return len(accepted), skipped


from .local_import_bindings import (
    butler_forward_address as butler_forward_address,
    _fixed_butler_profile as _fixed_butler_profile,
    _existing_v2_handoff as _existing_v2_handoff,
    _v2_handoff_payload as _v2_handoff_payload,
)

from .local_import_publication import (
    _registered_material as _registered_material,
    publish_registered_many as publish_registered_many,
    _stage_existing_registered as _stage_existing_registered,
)

from .local_butler_inventory import (
    get_butler_email as get_butler_email,
    pool_mutation_protected as pool_mutation_protected,
    set_butler_status as set_butler_status,
    delete_butler_email as delete_butler_email,
    butler_email_secret as butler_email_secret,
)
