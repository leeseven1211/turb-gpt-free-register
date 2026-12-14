"""Butler 维护只读实体查询；复用调用方连接与明确指定的历史 schema。"""
from sqlalchemy import Text, func, select
from core.storage import records
from core.storage.orm.array_predicates import array_member
from core.storage.orm.record_entities import record_model
from core.storage.orm.runtime_entities import RuntimeConfigValue
from core.storage.orm.registration_entities import RegistrationFact
from core.storage.orm.session import orm_session


def rows(conn, schema, statement):
    """仅复制 SELECT 结果，不接管调用方的只读事务或数据库配置。"""
    with orm_session(conn) as session:
        return [dict(row) for row in session.execute(statement,
            execution_options={'schema_translate_map': {'turb': schema}}).mappings()]


def model(name):
    return record_model(next(spec for spec in records.ALL_TABLES if spec.name == name))


def profiles(conn, schema):
    entity = model('email_inbox_profiles')
    return rows(conn, schema, select(*(getattr(entity, column.key) for column in entity.__table__.columns)))


def pool(conn, schema, table, *, bindings=False):
    entity = model(table)
    columns = (entity.id, entity.email, entity.status, entity.data) if bindings else (
        entity.id, entity.email, entity.created_at)
    return rows(conn, schema, select(*columns))


def accounts(conn, schema):
    entity = model('registered_accounts')
    return rows(conn, schema, select(entity.id, entity.email, entity.created_at,
        entity.account_has_access_token, entity.data['extra_json'].astext.label('extra_json'),
        func.split_part(func.coalesce(entity.data['original_email_line'].astext, ''),
            '----', 1).label('original_email')))


def current_addresses(conn, schema):
    entity = model('registered_accounts')
    return rows(conn, schema, select(func.lower(func.trim(entity.email)).label('email')))


def addresses(conn, schema, table):
    entity = model(table)
    statement = select(entity.id, entity.address_norm.label('email'), entity.created_at)
    if table == 'email_butler_import_items':
        statement = statement.where(entity.status == 'imported')
    return rows(conn, schema, statement)


def allocations(conn, schema):
    entity = model('email_address_allocations')
    return rows(conn, schema, select(entity.id, entity.address_norm, entity.parent_address,
        entity.inbox_profile_id, entity.state).order_by(entity.id))


def persisted_attempts(conn, schema):
    entity = RegistrationFact
    return rows(conn, schema, select(entity.id,
        func.coalesce(func.nullif(entity.email_snapshot, ''), entity.email).label('email'),
        entity.created_at).where(entity.local_account_state == 'persisted',
            entity.remote_account_state == 'confirmed'))


def encrypted_values(conn, schema, refs):
    entity = RuntimeConfigValue
    return rows(conn, schema, select(entity.key, entity.value_encrypted).where(
        array_member(entity.key, refs, Text())))
