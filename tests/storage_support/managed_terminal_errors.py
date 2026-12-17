"""阶段集合读取的真实隔离事件与旧入口对照，不向外返回数据库能力。"""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import insert, select

from core.storage.operations import common, managed_terminal_errors, store
from core.storage.operations.terminal_errors import legacy_terminal_error_fields, read_legacy_stage_context
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationEvent as Event, OperationRun as Run
from tests.storage_support.isolation import require_isolated


def compare_cases(prepared, cases, domain):
    require_isolated()
    if len(prepared) != len(cases):
        raise ValueError('用例数量不匹配')
    run_ids = [ticket['run_id'] for ticket, _ in prepared]
    with common.settlement_scope(domain), store._connect() as connection:
        runs = {row['id']: row for row in entities.rows(connection, select(*entities.columns(Run)).where(
            Run.id.in_(run_ids)))}
        pairs, names = [], {}
        baseline = datetime(2026, 1, 1, tzinfo=timezone.utc)
        for (ticket, _), case in zip(prepared, cases):
            run = dict(runs[ticket['run_id']], task_type='plan_check',
                       progress_stage='plan_check', progress_steps={'plan_check': {}})
            run.update(case.get('run') or {})
            pairs.append((run, dict(case.get('summary') or {})))
            names[run['id']] = {}
            for index, item in enumerate(case.get('events') or []):
                event_uuid = uuid4().hex
                row = entities.first(connection, insert(Event).values(
                    event_uuid=event_uuid, source_id=event_uuid, source_system='native_operations',
                    task_id=ticket['task_id'], run_id=run['id'], level='INFO',
                    stage=item.get('stage', 'plan_check'), event_type=item.get('type', 'stage.failed'),
                    message='阶段集合隔离证据', detail=item.get('detail') or {},
                    created_at=baseline + timedelta(seconds=item.get('at', index)),
                ).returning(Event.id))
                names[run['id']][item.get('name', str(index))] = row['id']
        with connection.cursor() as cursor:
            original = {run['id']: read_legacy_stage_context(cursor, run, summary) for run, summary in pairs}
        count, real_rows = 0, entities.rows

        def observed(*args, **kwargs):
            nonlocal count
            count += 1
            return real_rows(*args, **kwargs)

        with patch.object(managed_terminal_errors.entities, 'rows', observed):
            candidate = managed_terminal_errors._stage_contexts(connection, pairs)
        result = []
        for run, summary in pairs:
            run_id = run['id']
            result.append(dict(run_id=run_id, original=original[run_id], candidate=candidate[run_id],
                old_fields=legacy_terminal_error_fields(None, run['task_type'], 'success', summary, original[run_id]),
                new_fields=legacy_terminal_error_fields(None, run['task_type'], 'success', summary, candidate[run_id]),
                event_ids=names[run_id]))
    return {'comparisons': result, 'queries': count}
