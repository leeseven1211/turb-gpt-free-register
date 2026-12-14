"""注册列表主体分页的映射读取；分面和批次窗口仍由原复杂读模型提供。"""

from sqlalchemy import Text, and_, case, cast, func, or_, select
from sqlalchemy.dialects.postgresql import ARRAY

from core.operations.presentation import UNCONFIRMED_RESULT_STATUSES, public_result_status
from core.storage import records
from core.storage.orm.operation_commands import jsonb_object
from core.storage.orm.record_entities import MODELS
from core.storage.orm.session import orm_read_session
from core.storage.query_support import _text

Job, Account = MODELS['registration_jobs'], MODELS['registered_accounts']


def display_status(*, public: bool):
    setup = and_(
        or_(~func.coalesce(Job.job_config_password_enabled, True), func.coalesce(Account.account_has_password, False)),
        or_(~func.coalesce(Job.job_config_plan_check_enabled, True), func.coalesce(Account.plan_check_status, '') == 'success'),
        or_(~func.coalesce(Job.job_config_twofa_enabled, True), and_(
            func.coalesce(Account.account_totp_enabled, False), ~func.coalesce(Account.account_totp_setup_pending, False))),
    )
    complete = and_(or_(~func.coalesce(Job.job_config_codex_enabled, True),
                       func.coalesce(Account.codex_status, '') == 'success'), setup)
    status = case((and_(Account.id.is_not(None), Job.account_id.is_not(None)),
                   case((complete, 'success'), else_='partial_success')), else_=func.coalesce(Job.status, ''))
    if not public:
        return status
    normalized = func.lower(func.btrim(func.coalesce(cast(status, Text), '')))
    partial = func.lower(func.btrim(func.coalesce(Job.job_requested_status, ''))) == 'partial_success'
    return case((normalized.in_(sorted(UNCONFIRMED_RESULT_STATUSES)),
                 case((partial, 'partial_success'), else_='failed')), else_=normalized)


def predicates(filters: dict[str, str], *, public: bool):
    result = []
    value = _text(filters.get('q'))
    if value:
        fields = [cast(Job.id, Text), Job.email, Job.batch_id, Job.job_email_source, Job.status,
                  *(Job.data[key].astext for key in ('error_message', 'proxy_provider', 'proxy_endpoint', 'proxy_exit_ip'))]
        result.append(or_(*(func.coalesce(field, '').ilike(f'%{value}%') for field in fields)))
    for key, expression in (('id', cast(Job.id, Text)), ('email', func.coalesce(Job.email, '')),
                            ('error', func.coalesce(Job.data['error_message'].astext, ''))):
        value = _text(filters.get(key)).lstrip('#') if key == 'id' else _text(filters.get(key))
        if value:
            result.append(expression.ilike(f'%{value}%'))
    value = _text(filters.get('email_source')).lower()
    if value:
        result.append(func.lower(func.coalesce(Job.job_email_source, '')) == value)
    value = _text(filters.get('proxy'))
    if value:
        result.append(func.concat_ws(' ', *(Job.data[key].astext for key in (
            'proxy_provider', 'proxy_endpoint', 'proxy_region', 'proxy_status'))).ilike(f'%{value}%'))
    value = _text(filters.get('date_from'))
    if value:
        result.append(func.left(func.coalesce(Job.data['started_at'].astext, Job.created_at), 10) >= value[:10])
    value = _text(filters.get('date_to'))
    if value:
        result.append(func.left(func.coalesce(Job.data['completed_at'].astext, Job.created_at), 10) <= value[:10])
    value = _text(filters.get('status')).lower()
    if value:
        result.append(display_status(public=public) == (public_result_status(value) if public else value))
    return result


def table_data():
    stripped = Job.data.op('-')(cast([
        'plan_check_result_json', 'plan_last_success_result_json', 'plan_check_country_results',
    ], ARRAY(Text))).op('-')(cast(['progress_steps', 'route_attempts', 'occurrences'], ARRAY(Text)))
    steps = jsonb_object('progress_steps', jsonb_object(
        'codex', jsonb_object('state', Job.data[('progress_steps', 'codex', 'state')].astext),
        'twofa', jsonb_object('state', func.nullif(Job.job_twofa_state, '')),
    ))
    return case((func.jsonb_typeof(Job.data['progress_steps']) == 'object', stripped.op('||')(steps)), else_=stripped)


def _rows(cur, statement):
    with orm_read_session(cur.connection) as session:
        return [dict(row) for row in session.execute(statement).mappings()]


def aggregate(cur, *, filters: dict[str, str], public: bool, batch: bool, relation: str) -> dict:
    fields = [func.count().label('total'), func.max(Job.updated_at).label('latest')]
    if batch:
        fields.append(func.count().filter(Job.status.in_(('pending', 'running', 'stopping'))).label('active'))
    fields.append(select(func.to_regclass(relation)).scalar_subquery().label('operation_runs_relation'))
    statement = select(*fields).select_from(Job)
    if not batch:
        statement = statement.outerjoin(Account, Account.id == Job.account_id).where(*predicates(filters, public=public))
    return _rows(cur, statement)[0]


def page(cur, request, *, public: bool, table: bool) -> list[dict]:
    fields = [getattr(Job, name) for name in ('id', *records.JOBS.promoted)]
    fields.append((table_data() if table else Job.data).label('data'))
    # 非窄表格保持原 j.* 的生成列范围。
    if not table:
        fields.extend(getattr(Job, name) for name in records.JOBS.generated)
    statement = select(*fields, display_status(public=public).label('projected_display_status'))
    return _rows(cur, statement.outerjoin(Account, Account.id == Job.account_id)
                 .where(*predicates(request.filters, public=public))
                 .order_by(Job.id.desc()).limit(request.limit).offset(request.offset))
