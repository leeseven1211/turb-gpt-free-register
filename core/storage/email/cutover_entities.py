"""固定收件路由的实体读写；借用迁移事务并保留逐行锁序。"""
from sqlalchemy import Text, bindparam, func, select, update
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from core.storage import records
from core.storage.orm.record_entities import record_model
from core.storage.orm.session import orm_session

Allocation = record_model(records.EMAIL_ADDRESS_ALLOCATIONS)
Profile = record_model(records.EMAIL_INBOX_PROFILES)
Parent = record_model(records.ICLOUD_HIDE_POOL)


def allocations(conn, *, lock):
    statement = select(Allocation.id, Allocation.inbox_profile_id.label('old_profile_id')).join(
        Profile, Profile.id == Allocation.inbox_profile_id).where(
        Allocation.source == 'icloud_hide', Profile.connector == 'forward_imap').order_by(Allocation.id)
    if lock:
        statement = statement.with_for_update(of=Allocation)
    with orm_session(conn) as session:
        return [dict(row) for row in session.execute(statement).mappings()]


def allocation_route(conn, key):
    statement = select(Allocation.inbox_profile_id).where(Allocation.id == key,
        Allocation.source == 'icloud_hide').with_for_update()
    with orm_session(conn) as session:
        row = session.execute(statement).mappings().first()
        return dict(row) if row is not None else None


def set_allocation(conn, key, value, *, previous=None):
    statement = update(Allocation).where(Allocation.id == key)
    if previous is not None:
        statement = statement.where(Allocation.inbox_profile_id == previous)
    with orm_session(conn) as session:
        session.execute(statement.values(inbox_profile_id=value).execution_options(synchronize_session=False))


def parent_policy(conn, key):
    statement = select(Parent.data.has_key('derivation_policy').label('policy_present'),
        Parent.data['derivation_policy'].label('policy')).where(Parent.id == key).with_for_update()
    with orm_session(conn) as session:
        row = session.execute(statement).mappings().first()
        return dict(row) if row is not None else None


def _path(*names):
    return bindparam('policy_path', list(names), type_=ARRAY(Text))


def _json(value):
    return bindparam(None, value, type_=JSONB(none_as_null=False))


def set_parent(conn, key, value, *, merge=False, state='object', present=True):
    if merge:
        policy = func.coalesce(func.nullif(Parent.data['derivation_policy'], _json(JSONB.NULL)),
            bindparam('empty_policy', {}, type_=JSONB)).op('||')(_json({'inbox_profile_id': value}))
        data = func.jsonb_set(Parent.data, _path('derivation_policy'), policy)
    elif state == 'missing':
        data = Parent.data.op('-')('derivation_policy')
    elif state == 'null':
        data = func.jsonb_set(Parent.data, _path('derivation_policy'), _json(JSONB.NULL))
    elif present:
        data = func.jsonb_set(Parent.data, _path('derivation_policy', 'inbox_profile_id'), _json(value))
    else:
        data = Parent.data.op('#-')(_path('derivation_policy', 'inbox_profile_id'))
    with orm_session(conn) as session:
        session.execute(update(Parent).where(Parent.id == key).values(data=data).execution_options(
            synchronize_session=False))
