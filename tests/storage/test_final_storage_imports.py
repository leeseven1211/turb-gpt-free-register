"""仓储搬迁后的固定导入与同事务许可读取，不进行基准建数。"""
from types import SimpleNamespace
from unittest.mock import Mock, patch, sentinel

from core.operations import concurrency
from core.storage.accounts import query
from core.storage.benchmarks import bulk
from core.storage.operations import permits
from core.storage.operations import bulk as bulk_store
from core.storage.registration import standalone


def test_benchmark_query_freeze_resolves_compiler_from_storage():
    spec = {'q': 'synthetic'}
    with patch.object(bulk, 'require_isolated'), \
            patch.object(query, 'compile_query', return_value=(sentinel.condition, sentinel.parameters)) as compile_query, \
            patch.object(bulk_store, 'freeze_selection', return_value=sentinel.receipt) as freeze:
        assert bulk.freeze_query_selection('synthetic-selection', spec, {}) is sentinel.receipt
    compile_query.assert_called_once_with(spec)
    assert freeze.call_args.kwargs['where_sql'] is sentinel.condition
    assert freeze.call_args.kwargs['params'] is sentinel.parameters
    assert freeze.call_args.kwargs['preflight_identity_only'] is True


def test_cli_recovery_reads_active_permits_directly_on_original_connection():
    cursor = Mock()
    run = {'id': 2, 'execution_id': 'old', 'data': {'execution_key': 'synthetic-key'}}
    with patch.object(standalone.orm, 'rows', return_value=[run]) as read, \
            patch.object(concurrency, 'current_execution', return_value=None), \
            patch.object(concurrency, 'has_active_execution', side_effect=AssertionError('裸连接不得进入业务层')), \
            patch.object(permits, 'active_execution_keys', return_value={'synthetic-key'}) as keys, \
            patch.object(standalone, '_local_pid_exited') as probe, \
            patch.object(standalone.orm, 'change') as change:
        standalone._recover_exited_cli_run(cursor, {'id': 1})
    keys.assert_called_once_with(conn=cursor.connection)
    assert read.call_args.kwargs['lock'] is True
    probe.assert_not_called()
    change.assert_not_called()


def test_cli_recovered_execution_owner_preserves_permit_read_short_circuit():
    cursor = Mock()
    run = {'id': 2, 'execution_id': 'old', 'data': {'execution_key': 'synthetic-key'}}
    current = SimpleNamespace(execution_key='synthetic-key', execution_id='new')
    with patch.object(standalone.orm, 'rows', return_value=[run]), \
            patch.object(concurrency, 'current_execution', return_value=current), \
            patch.object(permits, 'active_execution_keys') as keys, \
            patch.object(standalone.orm, 'change') as change:
        standalone._recover_exited_cli_run(cursor, {'id': 1})
    keys.assert_not_called()
    change.assert_not_called()
