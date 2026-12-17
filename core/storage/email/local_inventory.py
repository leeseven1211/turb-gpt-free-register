"""本地邮箱库存读取及领取、容量共用的资格条件。"""
from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal

from core.email.inventory_errors import LocalEmailInventoryError
from core.storage.email.resource_lifetime import eligibility_sql
from core.storage import postgres as postgres_store, records as record_store
from sqlalchemy import Float, Numeric, case, cast, extract, func, literal, select, union_all
from sqlalchemy.orm import aliased
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.session import orm_session

TABLES = {
    'outlook': record_store.OUTLOOK_POOL,
    'generic_api': record_store.GENERIC_API_POOL,
    'cloudflare_domain': record_store.DOMAIN_POOL,
    'icloud_hide': record_store.ICLOUD_HIDE_POOL,
    'email_butler': record_store.EMAIL_BUTLER_POOL,
}
_COUNT_FIELDS = ('total', 'available', 'used', 'failed', 'disabled')


@contextmanager
def _connection(conn=None):
    if conn is not None:
        yield conn
    else:
        with record_store.transaction() as current:
            yield current


def table_for_source(source: str):
    if source not in TABLES:
        raise LocalEmailInventoryError('local_inventory_source_required', '新注册只允许从已导入的本地邮箱库存领取')
    return TABLES[source]


def find_local_email(address: str, *, conn=None) -> tuple[str, dict] | None:
    """按完整邮箱查询，供固定收件恢复及跨来源导入去重使用。"""
    address = str(address or '').strip().lower()
    fields = tuple(dict.fromkeys(name for spec in TABLES.values() for name in spec.promoted))
    candidates = []
    for priority, (source, spec) in enumerate(TABLES.items()):
        model = record_model(spec)
        # 各池独有的提升列只在还原本来源时使用，不能覆盖其他来源的同名扩展字段。
        columns = [getattr(model, name) if name in spec.promoted else literal(None).label(name)
                   for name in fields]
        candidates.append(select(literal(priority).label('priority'), literal(source).label('source'),
                                 model.id, model.data, *columns)
                          .where(func.lower(model.email) == func.lower(address)).limit(1))
    hits = union_all(*candidates).subquery()
    with _connection(conn) as current, orm_session(current) as session:
        row = session.execute(select(hits).order_by(hits.c.priority).limit(1)).mappings().first()
        if not row:
            return None
        source = row['source']
        return source, record_store.merge_row(TABLES[source], dict(row))


def import_conflict(address: str, *, conn=None) -> str:
    """导入方持有 registered-account 地址锁后调用；不访问远端服务。"""
    address = str(address or '').strip().lower()
    with _connection(conn) as current:
        if find_local_email(address, conn=current):
            return 'local_email_duplicate'
        if record_store.get_row_by(record_store.ACCOUNTS, 'email', address, lower=True, conn=current):
            return 'registered_email'
        if record_store.get_row_by(record_store.EMAIL_ADDRESS_ALLOCATIONS, 'address_norm', address, conn=current):
            return 'email_address_allocated'
        if record_store.get_row_by(record_store.LOCAL_EMAIL_CLAIMS, 'address_norm', address, conn=current):
            return 'local_email_claimed'
        if record_store.get_row_by(record_store.EMAIL_SERVICE_SYNC, 'address_norm', address, conn=current):
            return 'local_email_imported_before'
        model = record_model(record_store.EMAIL_BUTLER_CLAIM_INTENTS)
        statement = select(model.id).where(func.lower(func.coalesce(model.address_norm,
            model.data['mailbox']['email'].astext, '')) == address, model.status.not_in(('prepared', 'rejected'))).limit(1)
        with orm_session(current) as session:
            if session.scalar(statement) is not None:
                return 'email_remote_claimed'
    return ''


def _profile_reference_sql(reference: str) -> str:
    """保留有效的收件配置主键，避免把畸形 JSON 字段转换为 bigint。"""
    return (f"CASE WHEN {reference} ~ '^[1-9][0-9]{{0,18}}$' THEN "
            f"CASE WHEN ({reference})::numeric <= 9223372036854775807 "
            f"THEN ({reference})::bigint END END")


def inventory_eligibility(source: str, *, alias: str = 'p', batch_id: str = '') -> tuple[str, list]:
    """容量与领取共用同一 SQL 条件，旧占用记录不能被重新导入或重置复用。"""
    table_for_source(source)
    email = f'lower({alias}.email)'
    conditions = [f"{alias}.status = 'available'", f'{alias}.registered_account_id IS NULL',
        f"COALESCE({alias}.data->>'pool_deleted_at','')=''",
        f"NULLIF(BTRIM({alias}.used_at), '') IS NULL",
        f"COALESCE({alias}.data->>'service_sync_state', 'delivered') IN ('delivered','local_only')",
        f"lower(COALESCE({alias}.data->>'email_invalid', 'false')) NOT IN ('true', '1', 'yes')",
        f"lower(COALESCE({alias}.data->>'remote_active', 'true')) NOT IN ('false', '0', 'no')",
        f"lower(COALESCE({alias}.data->>'archived', 'false')) NOT IN ('true', '1', 'yes')",
        eligibility_sql(alias)]
    handoff = f"{alias}.data->'butler_handoff'"
    confirmed_handoff = (f"{handoff}->>'version' = '1' AND {handoff}->>'state' = 'issued' "
        f"AND {handoff}->>'owner_kind' = 'local_inventory' "
        + ''.join(f"AND NULLIF(BTRIM({handoff}->>'{field}'), '') IS NOT NULL "
                  for field in ('acquisition_id', 'owner_id', 'identity_id')))
    if source == 'email_butler':
        profiles = postgres_store.qualified(record_store.EMAIL_INBOX_PROFILES.name)
        profile_id = _profile_reference_sql(f"{alias}.data->>'inbox_profile_id'")
        v2_handoff = (f"{handoff}->>'version' = '2' AND {handoff}->>'state' = 'issued' "
            f"AND {handoff}->>'service' = 'openai' AND {handoff}->>'email' = {email} "
            f"AND {alias}.data->>'provider' IN ('icloud_hme','outlook_graph','cloudflare','mailcom') "
            f"AND NULLIF(BTRIM({handoff}->>'lease_id'), '') IS NOT NULL "
            f"AND NULLIF(BTRIM({handoff}->>'client_id'), '') IS NOT NULL "
            f"AND {handoff}->>'expires_at' IS NULL")
        legacy_handoff = (f"{alias}.data->>'provider' = 'icloud_hme' AND "
            f"{alias}.data->>'recipient_mode' = 'forwarded_exact_v1' AND "
            f"{alias}.data->>'strict_family' = 'true' AND ({confirmed_handoff})")
        conditions += [f"(({v2_handoff}) OR ({legacy_handoff}))",
            f"EXISTS (SELECT 1 FROM {profiles} profile WHERE profile.id = {profile_id} "
            f"AND profile.state = 'active' AND profile.connector = 'forward_butler' "
            f"AND NULLIF(BTRIM(profile.credential_ref), '') IS NOT NULL "
            f"AND NULLIF(BTRIM(profile.data->'inbox_locator'->>'api_base'), '') IS NOT NULL "
            f"AND (({handoff}->>'version'='2') OR "
            f"strpos(COALESCE(profile.data->'inbox_locator'->>'mailbox_email', ''), '@') > 1))"]
    if source == 'icloud_hide':
        profiles = postgres_store.qualified(record_store.EMAIL_INBOX_PROFILES.name)
        profile_id = _profile_reference_sql(f"{alias}.data->'derivation_policy'->>'inbox_profile_id'")
        conditions.append(f"EXISTS (SELECT 1 FROM {profiles} profile WHERE profile.id = {profile_id} AND profile.state = 'active' AND profile.connector IN ('forward_butler', 'forward_imap') AND NULLIF(BTRIM(profile.credential_ref), '') IS NOT NULL AND ((profile.connector = 'forward_butler' AND NULLIF(BTRIM(profile.data->'inbox_locator'->>'api_base'), '') IS NOT NULL AND strpos(COALESCE(profile.data->'inbox_locator'->>'mailbox_email', ''), '@') > 1 AND ({confirmed_handoff})) OR (profile.connector = 'forward_imap' AND NULLIF(BTRIM(profile.data->'inbox_locator'->>'server'), '') IS NOT NULL AND strpos(COALESCE(profile.data->'inbox_locator'->>'email', ''), '@') > 1)))")
    for spec, column in ((record_store.ACCOUNTS, 'email'),
                         (record_store.EMAIL_ADDRESS_ALLOCATIONS, 'address_norm'),
                         (record_store.LOCAL_EMAIL_CLAIMS, 'address_norm')):
        table = postgres_store.qualified(spec.name)
        conditions.append(f'NOT EXISTS (SELECT 1 FROM {table} held WHERE lower(held.{column}) = {email})')
    remote = postgres_store.qualified(record_store.EMAIL_BUTLER_CLAIM_INTENTS.name)
    conditions.append(f"NOT EXISTS (SELECT 1 FROM {remote} held WHERE lower(COALESCE(held.address_norm, held.data->'mailbox'->>'email', '')) = {email} AND held.status NOT IN ('prepared', 'rejected'))")
    # 历史重复导入的地址只归首个来源。前序池的任意同地址已包含占用，后序池只查占用。
    earlier = True
    for other, spec in TABLES.items():
        if other == source:
            earlier = False
            continue
        occupied = '' if earlier else (
            " AND (COALESCE(held.status, '') <> 'available' OR held.registered_account_id IS NOT NULL "
            "OR NULLIF(BTRIM(held.used_at), '') IS NOT NULL)"
        )
        conditions.append(f'NOT EXISTS (SELECT 1 FROM {postgres_store.qualified(spec.name)} held '
                          f'WHERE lower(held.email) = {email}{occupied})')
    params = []
    if batch_id:
        claims = postgres_store.qualified(record_store.REGISTRATION_BATCH_EMAIL_CLAIMS.name)
        jobs = postgres_store.qualified(record_store.JOBS.name)
        conditions += [f'NOT EXISTS (SELECT 1 FROM {claims} prior WHERE prior.batch_id = %s AND lower(prior.email) = {email})',
                       f'NOT EXISTS (SELECT 1 FROM {jobs} prior WHERE prior.batch_id = %s AND lower(prior.email) = {email})']
        params = [batch_id, batch_id]
    return ' AND '.join(conditions), params


def availability(source: str | None = None, *, conn=None) -> bool | dict[str, bool]:
    """只读检查本地库存是否存在一行可领取邮箱，不读取汇总计数。"""
    selected = [source] if source is not None else list(TABLES)
    candidates = []
    with _connection(conn) as current, orm_session(current) as session:
        for item in selected:
            model = aliased(record_model(table_for_source(item)), name='p')
            eligible, params = inventory_eligibility(item)
            candidates.append(select(model.id).where(trusted_clause(eligible, params)).exists().label(item))
        result = dict(session.execute(select(*candidates)).mappings().one())
    return result[source] if source is not None else result


def summary(source: str | None = None, *, include_next_expiry: bool = False) -> dict:
    """只汇总本地五池；available 使用与领取一致的健康和占用过滤。"""
    selected = [source] if source is not None else list(TABLES)
    statements = []
    expiries = []
    with _connection() as conn, orm_session(conn) as session:
        for item in selected:
            model = aliased(record_model(table_for_source(item)), name='p')
            eligible, params = inventory_eligibility(item)
            expiry_column = None
            if include_next_expiry:
                # 展示缓存不能跨过可用库存的绝对有效期；畸形字段不参与数值转换。
                epoch = model.data['expires_at_epoch'].astext
                numeric = cast(epoch, Numeric)
                future = case(((numeric > extract('epoch', func.statement_timestamp())) &
                    (numeric <= Decimal('253402300799.999999')), cast(epoch, Float)))
                expiry_column = func.min(case(((model.status == 'available') &
                    epoch.op('~')('^[0-9]+([.][0-9]+)?$'), future)))
            columns = [literal(item).label('source'), func.count().label('total'),
                func.count().filter(trusted_clause(eligible, params)).label('available'),
                func.count().filter(model.status.in_(('used', 'reserved', 'registered', 'request_unknown', 'unknown', 'replaced'))).label('used'),
                func.count().filter(model.status == 'failed').label('failed'),
                func.count().filter(model.status == 'disabled').label('disabled')]
            if expiry_column is not None:
                columns.append(expiry_column.label('next_expiry_epoch'))
            statement = select(*columns).select_from(model).where(func.coalesce(model.status, '') != 'tombstone',
                func.coalesce(model.data['pool_deleted_at'].astext, '') == '')
            statements.append(statement)
        # 同一快照汇总，按来源键重排，不能依赖并行 UNION ALL 的返回顺序。
        by_source = {row['source']: row for row in session.execute(union_all(*statements)).mappings()}
    rows = []
    for item in selected:
        counts = by_source[item]
        rows.append({'source': item, **{field: int(counts[field] or 0) for field in _COUNT_FIELDS}})
        if include_next_expiry and counts.get('next_expiry_epoch') is not None:
            expiries.append(float(counts['next_expiry_epoch']))
    result = {**{field: sum(row[field] for row in rows) for field in _COUNT_FIELDS}, 'sources': rows}
    if include_next_expiry:
        result['next_expiry_epoch'] = min(expiries) if expiries else None
    return result


def has_claim(address: str, *, conn=None) -> bool:
    with _connection(conn) as current:
        return record_store.get_row_by(record_store.LOCAL_EMAIL_CLAIMS, 'address_norm',
            str(address or '').strip().lower(), conn=current) is not None


def sources() -> tuple[str, ...]:
    """有序来源名供业务选择，不返回表定义。"""
    return tuple(TABLES)


def validate_source(source: str) -> None:
    """只验证来源；SQL 与表定义留在本模块。"""
    table_for_source(source)
