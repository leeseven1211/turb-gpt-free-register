"""仓储搬迁后的固定导入与同事务许可读取，不进行基准建数。"""
from unittest.mock import patch, sentinel

from core.storage.accounts import query
from core.storage.benchmarks import bulk
from core.storage.operations import bulk as bulk_store
from tests.storage_support.final_storage_probes import cli_recovery_facts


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
    facts = cli_recovery_facts()
    assert facts['permit_reads'] == 1
    assert facts['original_connection'] and facts['locked']
    assert facts['pid_probes'] == facts['changes'] == 0


def test_cli_recovered_execution_owner_preserves_permit_read_short_circuit():
    facts = cli_recovery_facts(replaces_owner=True)
    assert facts['permit_reads'] == facts['changes'] == 0
