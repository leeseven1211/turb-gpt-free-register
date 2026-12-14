"""执行身份只含不透明引用，DSN解析限于存储层且不随环境漂移。"""
from dataclasses import asdict
from unittest.mock import patch

from core.operations.execution_context import ExecutionContext
from core.operations.settlement_contracts import SettlementDomain
from core.storage.operations.identity import resolve_database


def test_domain_and_execution_context_do_not_store_database_address():
    address = 'postgresql://synthetic-user:synthetic-pass@offline/original'
    domain = SettlementDomain(address, 'test_operation', 'test_permit', 'test-domain')
    context = ExecutionContext('p', 'e', 'operation_run:1', 'plan_check', {'id': 1}, _domain_url=address)
    assert address not in repr(asdict(domain))
    assert address not in str(context._domain_url)
    assert resolve_database(domain.database_url) == address
    with patch('core.storage.postgres.database_url', return_value='changed'):
        assert resolve_database(context._domain_url) == address
