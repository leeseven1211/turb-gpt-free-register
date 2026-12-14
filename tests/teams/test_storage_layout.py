"""Team 仓储按表、索引职责拆分，初始化仍由原模块唯一持有。"""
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
        schema._apply(token)
    finally:
        tables.apply, workflow.apply, indexes.apply = original
    assert calls == [('tables', token), ('workflow', token), ('indexes', token)]
