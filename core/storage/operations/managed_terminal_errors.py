"""按原线路和阶段规则集合读取旧错误证据，不改变终态错误字段口径。"""
from collections import defaultdict

from sqlalchemy import Numeric, and_, case, cast, func, literal, or_, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import aliased

from core.operations.stages import is_task_lifecycle_stage
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationEvent as Event
from .terminal_errors import _CLOSED_STAGES, _failed_child, _mapping, _positive_route
from . import common


_DETAIL_KEYS = ('raw_stage', 'step_state', 'evidence', 'child_task_id',
                'main_step_id', 'step_id', 'failure_stage', 'failure_event_id')


def _inputs(pairs):
    pairs = tuple(pairs)
    if not 1 <= len(pairs) <= 8:
        raise ValueError('受管终态阶段证据必须包含一至八项')
    contexts, values = {}, []
    for run, summary in pairs:
        run_id = run['id']
        if type(run_id) is not int or run_id <= 0 or run_id in contexts:
            raise ValueError('受管终态阶段证据缺少唯一执行身份')
        data = _mapping(common._decode(run.get('data')))
        progress = _mapping(common._decode(run.get('progress_steps')))
        stage, task_type = run.get('progress_stage'), run.get('task_type')
        stages = set(progress)
        if stage and stage not in _CLOSED_STAGES and not is_task_lifecycle_stage(task_type, stage):
            stages.add(stage)
        stages = sorted(name for name in stages if name not in _CLOSED_STAGES
                        and not is_task_lifecycle_stage(task_type, name))
        contexts[run_id] = {
            'progress_stage': stage,
            'saved_stage': run.get('failure_stage') or data.get('failure_stage') or summary.get('failure_stage'),
            'saved_event_id': run.get('failure_event_id') or data.get('failure_event_id') or summary.get('failure_event_id'),
            'child_failure': _failed_child(summary, data, run), 'events': [],
        }
        route = _positive_route(run, data) if stages else None
        values.extend(dict(run_id=run_id, stage=name, selected_route=str(route) if route else None)
                      for name in stages)
    return contexts, values


def _route_value(detail):
    value = func.btrim(detail['route_attempt_no'].astext)
    return case((value.op('~')('^[+]?[0-9]{1,19}$'), func.nullif(cast(value, Numeric), 0)))


def _statement(values):
    inputs = entities.recordset(values, bigint='run_id', text='stage selected_route')
    stages = select(*inputs.c).cte('terminal_stage_inputs').prefix_with('MATERIALIZED')
    runs = select(stages.c.run_id, stages.c.selected_route).distinct().cte('terminal_stage_runs')
    history = aliased(Event)
    maximum = select(func.max(_route_value(history.detail))).where(
        history.run_id == runs.c.run_id, history.event_type != 'diagnostic.observation',
    ).correlate(runs).scalar_subquery()
    effective = select(runs.c.run_id, func.coalesce(cast(runs.c.selected_route, Numeric), maximum)
                       .label('selected')).cte('terminal_stage_routes')
    route = _route_value(Event.detail)
    scope = func.lower(func.btrim(func.coalesce(func.nullif(Event.detail['scope'].astext, ''),
                                               Event.detail['route_scope'].astext)))
    job_scope = or_(Event.detail['job_level'] == literal(True, JSONB), scope.in_(('job', 'task')))
    final = Event.event_type.in_(('stage.failed', 'stage.success'))
    latest = select(Event.run_id, Event.id, Event.stage, Event.event_type, Event.detail, Event.created_at) \
        .select_from(Event).join(stages, and_(Event.run_id == stages.c.run_id, Event.stage == stages.c.stage)) \
        .join(effective, effective.c.run_id == Event.run_id).where(
            Event.event_type.like('stage.%'),
            or_(effective.c.selected.is_(None), route == effective.c.selected,
                and_(route.is_(None), job_scope)),
        ).distinct(Event.run_id, Event.stage, final) \
        .order_by(Event.run_id, Event.stage, final, Event.created_at.desc(), Event.id.desc()) \
        .cte('terminal_latest_stages')
    detail = func.jsonb_build_object(*(value for key in _DETAIL_KEYS
                                      for value in (key, latest.c.detail[key])))
    return select(latest.c.run_id, latest.c.id, latest.c.stage, latest.c.event_type, detail.label('detail')) \
        .order_by(latest.c.run_id, latest.c.created_at.desc(), latest.c.id.desc())


def _stage_contexts(connection, pairs):
    """一组只发一次证据读取；无业务阶段时保持原入口的零查询行为。"""
    contexts, values = _inputs(pairs)
    if not values:
        return contexts
    events = defaultdict(list)
    for row in entities.rows(connection, _statement(values)):
        events[row['run_id']].append({key: row[key] for key in ('id', 'stage', 'event_type', 'detail')})
    for run_id, context in contexts.items():
        context['events'] = events[run_id]
    return contexts
