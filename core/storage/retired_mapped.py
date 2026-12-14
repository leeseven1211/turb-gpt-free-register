"""历史退役迁移中的普通实体读写；字段由既有 schema 清单限定。"""
from sqlalchemy import delete, func, null, or_, select, update

from core.storage.orm.execution_entities import ExecutionDispatchCursor
from core.storage.orm.operation_bulk_models import (
    OperationMutationCommand, OperationMutationReceipt, OperationTerminateTarget,
)
from core.storage.orm.operation_entities import DiagnosticManifest, OperationRun, OperationTask
from core.storage.orm.runtime_entities import RuntimeConfigHistory, RuntimeConfigValue, RuntimeWorker
from core.storage.orm.session import orm_session


def _execute(cleanup, model, statement, schema):
    with orm_session(cleanup.conn) as session:
        session.bind.execution_options(schema_translate_map={model.__table__.schema: schema})
        result = session.execute(statement, execution_options={'synchronize_session': False})
        return [dict(row) for row in result.mappings()] if getattr(result, 'returns_rows', True) else []


def command_rows(cleanup):
    model = OperationMutationCommand
    fields = [getattr(model, column.name) for column in model.__table__.columns
              if cleanup.has(model.__tablename__, column.name)]
    return _execute(cleanup, model, select(*fields).where(model.operation.in_(
        ('operation_terminate', 'task_center_team_retry', 'task_diagnostic_correct'))), cleanup.operation_schema)


def update_command(cleanup, command_id, values):
    model = OperationMutationCommand
    values = {key: null() if value is None else value for key, value in values.items()}
    _execute(cleanup, model, update(model).where(model.id == command_id).values(**values), cleanup.operation_schema)


def detach_manifest_command(cleanup, command_id):
    model = DiagnosticManifest
    _execute(cleanup, model, update(model).where(model.command_id == command_id).values(command_id=None),
             cleanup.operation_schema)


def manifests(cleanup):
    model = DiagnosticManifest
    return _execute(cleanup, model, select(model.id, model.manifest).where(
        func.jsonb_typeof(model.manifest['entries']) == 'array'), cleanup.operation_schema)


def update_manifest(cleanup, identifier, values):
    model = DiagnosticManifest
    _execute(cleanup, model, update(model).where(model.id == identifier).values(**values), cleanup.operation_schema)


def trim_dispatch_task_type(cleanup, retired):
    model = ExecutionDispatchCursor
    _execute(cleanup, model, update(model).where(model.task_type.in_(retired)).values(task_type=''),
             cleanup.record_schema)


def trim_worker_component(cleanup):
    model = RuntimeWorker
    _execute(cleanup, model, update(model).where(func.jsonb_typeof(model.status) == 'object')
             .values(status=model.status.delete_path(['components', 'extract_executor'])), cleanup.record_schema)


def delete_config_prefixes(cleanup, table, prefixes):
    model = RuntimeConfigValue if table == 'runtime_config_values' else RuntimeConfigHistory
    _execute(cleanup, model, delete(model).where(or_(*(func.starts_with(model.key, prefix) for prefix in prefixes))),
             cleanup.record_schema)


def delete_command_records(cleanup, table, command_id):
    models = {
        'operation_bulk_mutation_commands': OperationMutationCommand,
        'operation_bulk_mutation_receipts': OperationMutationReceipt,
        'operation_bulk_terminate_targets': OperationTerminateTarget,
    }
    if not cleanup.exists(table):
        return
    model = models[table]
    field = model.id if model is OperationMutationCommand else model.command_id
    _execute(cleanup, model, delete(model).where(field == command_id), cleanup.operation_schema)


def delete_manifest(cleanup, identifier):
    model = DiagnosticManifest
    _execute(cleanup, model, delete(model).where(model.id == identifier), cleanup.operation_schema)


def refuse_command_active(cleanup, task_id):
    terminal = ('success', 'partial_success', 'failed', 'stopped', 'cancelled', 'interrupted',
                'deactivated', 'unsupported', 'attention_required', 'skipped')
    for model, field in ((OperationTask, OperationTask.id), (OperationRun, OperationRun.task_id)):
        if not cleanup.has(model.__tablename__, 'status'):
            continue
        rows = _execute(cleanup, model, select(field).where(
            field == task_id, func.coalesce(model.status, '').not_in(terminal)).limit(1), cleanup.operation_schema)
        if rows:
            raise RuntimeError('retired_features_active: 移除模块仍有非终态任务，须先排空')
