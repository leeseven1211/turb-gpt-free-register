"""Run 诊断的只读有效性检查，复用写入时的来源与主事件指纹。"""

from core.operations.diagnostics import CATALOG_VERSION, SCHEMA_VERSION
from core.storage.operations import common
from core.storage.operations.diagnostics import diagnostic_basis_sql, diagnostic_event_token_sql, diagnostic_source_join_sql


def include_diagnostic_sources(query: str, source_sql: str) -> str:
    """多个当前 Run 查询共用一次事务内探测，CTE 可直接内联到旧表索引查询。"""
    cte = f'WITH diagnostic_registration_source AS NOT MATERIALIZED ({source_sql})'
    stripped = query.lstrip()
    return cte + ', ' + stripped[5:] if stripped.startswith('WITH ') else cte + ' ' + query


def diagnostic_validity_sql(*, run_alias: str) -> str:
    """返回公开状态、有效主原因以及当前用于缓存的证据版本。"""
    run = common._quote(run_alias)
    source_join = diagnostic_source_join_sql(run_alias=run_alias, source_alias='effective_source',
                                            registration_source='SELECT * FROM diagnostic_registration_source')
    basis = diagnostic_basis_sql(run_alias=run_alias, source_alias='effective_source')
    event_token = diagnostic_event_token_sql(event_alias='e')
    tokens = f"{run}.diagnostic #> '{{basis,evidence_tokens}}'"
    scope = f"{run}.diagnostic->'scope'"
    return f"""CASE WHEN {run}.diagnostic IS NULL THEN jsonb_build_object('state','legacy')
        ELSE (SELECT jsonb_build_object('state', CASE WHEN validity.ok THEN 'ready' ELSE 'stale' END,
                         'source_token', facts.source_token, 'evidence_tokens', ev.tokens,
                         'primary', CASE WHEN validity.ok THEN {run}.diagnostic->'primary' END)
            FROM {common._table('operation_tasks')} owner {source_join}
            CROSS JOIN LATERAL (SELECT {basis} AS source_token OFFSET 0) facts
            CROSS JOIN LATERAL (
                SELECT COALESCE(jsonb_agg({event_token} ORDER BY e.id), '[]'::jsonb) AS tokens
                FROM generate_series(0,3) slot(i)
                CROSS JOIN LATERAL (SELECT ({tokens})->>slot.i AS token) ref
                JOIN {common._table('operation_events')} e ON e.task_id={run}.task_id AND e.run_id={run}.id
                    AND e.id=CASE WHEN ref.token ~ '^[1-9][0-9]{{0,18}}:[0-9a-f]{{32}}$'
                        AND pg_input_is_valid(split_part(ref.token, ':', 1), 'bigint')
                        THEN split_part(ref.token, ':', 1)::bigint END
            ) ev
            CROSS JOIN LATERAL (SELECT (
                {run}.diagnostic->>'schema_version'='{SCHEMA_VERSION}'
                AND {run}.diagnostic->>'catalog_version'='{CATALOG_VERSION}'
                AND {scope}->>'task_type'=owner.task_type AND {scope}->>'task_id'={run}.task_id::text
                AND {scope}->>'run_id'={run}.id::text AND {scope}->>'run_uuid'={run}.run_uuid::text
                AND ({scope}->>'execution_id') IS NOT DISTINCT FROM NULLIF({run}.execution_id,'')
                AND ({scope}->>'attempt_id') IS NOT DISTINCT FROM owner.attempt_id::text
                AND {run}.diagnostic #>> '{{basis,source_token}}'=facts.source_token
                AND {tokens}=ev.tokens) AS ok) validity
            WHERE owner.id={run}.task_id)
        END"""


def apply_read_state(run: dict, *, keep_cache_basis=False) -> dict:
    """对 SQL 已判 stale 的对象隐藏过期主原因；源库和归档保存完整原件。"""
    check = run.pop('diagnostic_check', None)
    if check is None:
        return run
    run['diagnostic_state'] = check['state']
    if check['state'] != 'ready':
        run['diagnostic'] = None
    if keep_cache_basis:
        run['_diagnostic_cache_basis'] = (check.get('source_token'), tuple(check.get('evidence_tokens') or []))
    return run
