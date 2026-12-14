"""Team 仓储按表、索引职责拆分，初始化仍由原模块唯一持有。"""
from tests.storage_support import team_internal_probes
import importlib


def test_schema_definitions_are_split_and_share_original_initializer():
    schema = importlib.import_module('core.storage.teams.schema')
    tables = importlib.import_module('core.storage.teams.schema_tables')
    workflow = importlib.import_module('core.storage.teams.schema_workflow')
    indexes = importlib.import_module('core.storage.teams.schema_indexes')
    calls = []
    original = (tables.apply, workflow.apply, indexes.apply)
    try:
        tables.apply = lambda cur: calls.append(('tables', cur))
        workflow.apply = lambda cur: calls.append(('workflow', cur))
        indexes.apply = lambda cur: calls.append(('indexes', cur))
        token = object()
        team_internal_probes.apply_schema_parts(token)
    finally:
        tables.apply, workflow.apply, indexes.apply = original
    assert calls == [('tables', token), ('workflow', token), ('indexes', token)]


def test_split_definitions_keep_original_table_and_state_replacement_points():
    from unittest.mock import Mock, patch
    from core.storage.teams import schema, schema_tables, schema_workflow, schema_indexes
    cursor = Mock()
    with patch.object(schema, '_table', side_effect=lambda name: f'contract_{name}'):
        with patch.object(schema, '_ROLES', "'contract_role'"):
            schema_tables.apply(cursor)
            schema_workflow.apply(cursor)
            schema_indexes.apply(cursor)
    statements = [call.args[0] for call in cursor.execute.call_args_list]
    assert 'contract_team_workspaces' in statements[0]
    assert "'contract_role'" in statements[0]
    assert any('contract_team_binding_probes' in statement for statement in statements)
    assert 'contract_team_invitations' in statements[-1]
