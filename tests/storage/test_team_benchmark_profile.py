"""Team 基准只输出计量，热点解释不接受外部查询文本。"""
import json
from unittest.mock import MagicMock, patch

import pytest

from core.storage import postgres
from core.storage.benchmarks import team_preview
from tests.storage_support import benchmark_audit, benchmark_boundary_probes as probes


def test_profile_owns_query_and_plan_and_exposes_only_measurements():
    connection = MagicMock()
    cursor = connection.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = ([{
        'Plan': {'Node Type': 'Result', 'Actual Total Time': .1,
                 'Output': ['private_expression'], 'Filter': 'private_expression = 1'},
        'Planning Time': .2, 'Execution Time': .3, 'Query Text': 'private query text',
    }],)
    with probes.mock_cursor_execute() as execute, \
            patch.object(team_preview, 'require_isolated'), \
            patch.object(postgres, 'connect', return_value=connection):
        with team_preview.read_statement_audit(profile=True) as state:
            benchmark_audit.timed_read()
            assert 'statements' not in state
            assert 'sql_profile' not in state
        assert execute.call_count == 1
    profile, = state['sql_profile']
    assert profile['command'] == 'SELECT'
    assert len(profile['statement_id']) == 64
    assert profile['p95_ms'] >= 0
    query = cursor.execute.call_args.args[0]
    assert query.startswith('EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT ')
    assert cursor.execute.call_args.args[1] == ('synthetic-private',)
    rendered = json.dumps(state)
    for private in ('private_expression', 'synthetic-private', 'private query text', 'params', 'sql"'):
        assert private not in rendered
    assert state['hotspot_explain'][0]['Plan']['Node Type'] == 'Result'
    assert state['hotspot_explain'][0]['Execution Time'] == .3


def test_removed_public_explain_entry_cannot_accept_external_sql():
    assert not hasattr(team_preview, 'explain_hotspot')
    with patch.object(postgres, 'connect') as connect:
        with pytest.raises(TypeError):
            with team_preview.read_statement_audit(hotspot={'sql': 'external'}):
                pass
    connect.assert_not_called()


def test_empty_profile_has_no_explain_connection():
    with patch.object(postgres, 'connect') as connect:
        with team_preview.read_statement_audit(profile=True) as state:
            pass
    assert state['sql_profile'] == []
    assert state['hotspot_explain'] is None
    connect.assert_not_called()
